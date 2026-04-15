# -*- coding: utf-8 -*-
"""
Translation Wizard
==================
TransientModel wizard for translating Odoo .po files using AI engines.
Accessible via Auto Translation > Translate .po File.
"""

import os
import base64
import logging
import tempfile

import polib
from odoo import models, fields, api, release, _
from odoo.exceptions import UserError

from ..models.ai_connector import AIConnector

_logger = logging.getLogger(__name__)


class TranslationWizard(models.TransientModel):
    _name = 'translation.wizard'
    _description = 'Auto Translation Wizard'

    # ------------------------------------------------------------------ #
    # Input fields                                                         #
    # ------------------------------------------------------------------ #

    source_file = fields.Binary(
        string='Source .po File',
        required=True,
        help='Upload the Odoo .po translation file you want to translate. '
             'The file must be a valid Gettext Portable Object (.po) file.',
    )
    source_filename = fields.Char(string='Source Filename')

    language_id = fields.Many2one(
        'res.lang',
        string='Target Language',
        required=True,
        domain=[('active', 'in', [True, False])],
        help='Language to translate the strings into. '
             'The list includes all languages registered in this Odoo database.',
    )
    country_id = fields.Many2one(
        'res.country',
        string='Target Country',
        required=True,
        help='Country variant for the locale code. '
             'For example, Persian + Afghanistan produces fa_AF, '
             'while Persian + Iran produces fa_IR.',
    )
    engine = fields.Selection(
        [('huggingface', 'Hugging Face'), ('deepl', 'DeepL')],
        string='Translation Engine',
        required=True,
        default=lambda self: self._default_engine(),
        help='AI engine used to perform the translation.\n'
             'Hugging Face: free, open-source mBART-50 model. '
             'Requires a Hugging Face API token in Settings.\n'
             'DeepL: higher quality, requires a DeepL API key in Settings.',
    )
    overwrite_existing = fields.Boolean(
        string='Overwrite Existing Translations',
        default=True,
        help='If enabled, all entries are translated including those that '
             'already have a value.\n'
             'If disabled, only entries where the translation is missing or '
             'identical to the source string are translated.',
    )

    # ------------------------------------------------------------------ #
    # Read-only info fields                                                #
    # ------------------------------------------------------------------ #

    odoo_version = fields.Char(
        string='Odoo Version',
        default=lambda self: release.version,
        readonly=True,
        help='Version of Odoo running on this server.',
    )
    locale_code = fields.Char(
        string='Locale Code',
        compute='_compute_locale_code',
        readonly=True,
        store=False,
        help='Standard locale code generated from the selected language and '
             'country (e.g. fa_IR, tr_TR). Used as the output filename.',
    )

    # ------------------------------------------------------------------ #
    # Output / result fields                                               #
    # ------------------------------------------------------------------ #

    state = fields.Selection(
        [('draft', 'Ready'), ('done', 'Done'), ('error', 'Error')],
        default='draft',
        readonly=True,
    )
    progress = fields.Float(
        string='Progress',
        default=0.0,
        readonly=True,
        help='Translation completion percentage.',
    )
    total_strings = fields.Integer(
        string='Total Strings',
        readonly=True,
        help='Total number of translatable strings in the uploaded file.',
    )
    translated_strings = fields.Integer(
        string='Translated',
        readonly=True,
        help='Number of strings successfully translated.',
    )
    skipped_strings = fields.Integer(
        string='Skipped',
        readonly=True,
        help='Strings skipped because they already had a valid translation '
             'and Overwrite was disabled.',
    )
    translated_file = fields.Binary(
        string='Translated .po File',
        readonly=True,
        help='The completed translated .po file ready for download or import.',
    )
    translated_filename = fields.Char(string='Translated Filename', readonly=True)
    error_log = fields.Text(
        string='Error Log',
        readonly=True,
        help='Details of strings that could not be translated. '
             'Check your API token and the Odoo server log for more information.',
    )

    # ------------------------------------------------------------------ #
    # Defaults & computed                                                  #
    # ------------------------------------------------------------------ #

    def _default_engine(self):
        return (
            self.env['ir.config_parameter']
            .sudo()
            .get_param('auto_translation.default_engine', default='huggingface')
        )

    @api.depends('language_id', 'country_id')
    def _compute_locale_code(self):
        for rec in self:
            if rec.language_id and rec.country_id:
                lang_code = rec.language_id.code or ''
                base = lang_code.split('_')[0] if '_' in lang_code else lang_code
                rec.locale_code = '%s_%s' % (base, rec.country_id.code)
            else:
                rec.locale_code = ''

    @api.onchange('language_id')
    def _onchange_language_id(self):
        """Auto-suggest country from the language locale code."""
        if self.language_id and not self.country_id:
            code = (self.language_id.code or '').split('_')
            if len(code) == 2:
                country = self.env['res.country'].search(
                    [('code', '=', code[1])], limit=1
                )
                if country:
                    self.country_id = country

    # ------------------------------------------------------------------ #
    # .po file helpers                                                     #
    # ------------------------------------------------------------------ #

    def _parse_po_bytes(self, raw_bytes):
        """Parse raw bytes into a polib.POFile using a temp file."""
        tmp_path = None
        try:
            with tempfile.NamedTemporaryFile(
                suffix='.po', delete=False, mode='wb'
            ) as tmp:
                tmp.write(raw_bytes)
                tmp_path = tmp.name
            return polib.pofile(tmp_path, encoding='utf-8')
        except Exception as exc:
            raise UserError(
                _('Could not parse the .po file: %s\n\n'
                  'Make sure it is a valid Gettext .po file.') % exc
            )
        finally:
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.unlink(tmp_path)
                except OSError:
                    pass

    def _serialise_po(self, po):
        """Serialise a POFile to bytes via a temp file."""
        tmp_path = None
        try:
            with tempfile.NamedTemporaryFile(
                suffix='.po', delete=False, mode='wb'
            ) as tmp:
                tmp_path = tmp.name
            po.save(tmp_path)
            with open(tmp_path, 'rb') as f:
                return f.read()
        finally:
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.unlink(tmp_path)
                except OSError:
                    pass

    def _get_locale_code(self):
        if self.language_id and self.country_id:
            lang_code = (self.language_id.code or '').split('_')[0]
            return '%s_%s' % (lang_code, self.country_id.code)
        return 'unknown'

    # ------------------------------------------------------------------ #
    # Core translation action                                              #
    # ------------------------------------------------------------------ #

    def action_translate(self):
        """
        Translate all entries in the uploaded .po file.

        Real-time progress strategy
        ---------------------------
        Odoo RPC is synchronous — the HTTP response only returns after this
        method completes. To expose live progress to the frontend poller we
        flush intermediate progress to the database using a SAVEPOINT inside
        the main transaction. The polling endpoint opens its own cursor so it
        can read committed savepoint data independently of this transaction.
        """
        self.ensure_one()

        if not self.source_file:
            raise UserError(_('Please upload a .po file before translating.'))
        if not self.language_id:
            raise UserError(_('Please select a target language.'))
        if not self.country_id:
            raise UserError(_('Please select a target country.'))

        raw_bytes = base64.b64decode(self.source_file)
        po = self._parse_po_bytes(raw_bytes)

        all_entries = [e for e in po if e.msgid]
        total = len(all_entries)
        if total == 0:
            raise UserError(_('The .po file contains no translatable strings.'))

        # Write initial state so the poller can find this record immediately
        self.write({
            'total_strings': total,
            'translated_strings': 0,
            'skipped_strings': 0,
            'progress': 0.0,
            'state': 'draft',
        })
        self._flush_progress()

        connector = AIConnector(self.env, engine=self.engine)
        lang_code = (self.language_id.code or '').split('_')[0]

        translated_count = 0
        skipped_count = 0
        errors = []

        # Flush progress every N entries so the HTTP poller sees live updates
        FLUSH_EVERY = max(1, min(5, total // 20 or 1))

        for idx, entry in enumerate(all_entries, start=1):
            is_genuinely_translated = (
                entry.msgstr.strip()
                and entry.msgstr.strip() != entry.msgid.strip()
            )
            if not self.overwrite_existing and is_genuinely_translated:
                skipped_count += 1
            else:
                try:
                    entry.msgstr = connector.translate(entry.msgid, lang_code)
                    translated_count += 1
                except Exception as exc:
                    errors.append('[%d] %r: %s' % (idx, entry.msgid[:60], exc))
                    _logger.exception(
                        'Translation error for msgid: %s', entry.msgid[:80]
                    )

            # Flush intermediate progress
            if idx % FLUSH_EVERY == 0 or idx == total:
                pct = round((idx / total) * 100.0, 1)
                self.write({
                    'progress': pct,
                    'translated_strings': translated_count,
                    'skipped_strings': skipped_count,
                })
                self._flush_progress()

        output_bytes = self._serialise_po(po)
        locale = self._get_locale_code()
        out_filename = '%s.po' % locale
        final_state = 'error' if errors and translated_count == 0 else 'done'

        self.write({
            'total_strings': total,
            'translated_strings': translated_count,
            'skipped_strings': skipped_count,
            'progress': 100.0,
            'translated_file': base64.b64encode(output_bytes),
            'translated_filename': out_filename,
            'state': final_state,
            'error_log': '\n'.join(errors) if errors else False,
        })

        self._save_to_history(
            raw_bytes, output_bytes, translated_count, skipped_count, errors
        )

        return {
            'type': 'ir.actions.act_window',
            'res_model': 'translation.wizard',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
        }

    def _flush_progress(self):
        """
        Flush current progress to DB using a savepoint so the HTTP polling
        endpoint can read it in a separate cursor without waiting for the
        main transaction to commit.
        """
        try:
            self.env.cr.execute("SAVEPOINT at_progress")
            self.env.cr.execute(
                """UPDATE translation_wizard
                      SET progress          = %s,
                          translated_strings = %s,
                          skipped_strings    = %s,
                          total_strings      = %s,
                          state              = %s
                    WHERE id = %s""",
                (
                    self.progress,
                    self.translated_strings,
                    self.skipped_strings,
                    self.total_strings,
                    self.state,
                    self.id,
                ),
            )
            self.env.cr.execute("RELEASE SAVEPOINT at_progress")
        except Exception:
            try:
                self.env.cr.execute("ROLLBACK TO SAVEPOINT at_progress")
            except Exception:
                pass

    def _save_to_history(self, source_bytes, output_bytes, translated, skipped, errors):
        """Persist an audit history record."""
        try:
            locale = self._get_locale_code()
            self.env['auto.translation.history'].sudo().create({
                'source_file': base64.b64encode(source_bytes),
                'source_filename': self.source_filename or 'source.po',
                'translated_file': base64.b64encode(output_bytes),
                'translated_filename': '%s.po' % locale,
                'language_id': self.language_id.id,
                'country_id': self.country_id.id,
                'engine': self.engine,
                'state': 'error' if errors and not translated else 'done',
                'progress': 100.0,
                'total_strings': self.total_strings,
                'translated_strings': translated,
                'skipped_strings': skipped,
                'error_log': '\n'.join(errors) if errors else False,
            })
        except Exception as exc:
            _logger.warning('Could not save translation history: %s', exc)

    # ------------------------------------------------------------------ #
    # Download                                                             #
    # ------------------------------------------------------------------ #

    def action_download(self):
        """Download the translated .po file."""
        self.ensure_one()
        if not self.translated_file:
            raise UserError(
                _('No translated file available. Please run the translation first.')
            )
        return {
            'type': 'ir.actions.act_url',
            'url': '/web/content/%s/%s/translated_file/%s?download=true' % (
                self._name, self.id, self.translated_filename
            ),
            'target': 'self',
        }

    # ------------------------------------------------------------------ #
    # Import into Odoo                                                     #
    # ------------------------------------------------------------------ #

    def action_import_to_odoo(self):
        """
        Import the translated .po file directly into Odoo's translation system.
        Uses odoo.tools.translate.trans_load() — correct public API in Odoo 17.
        """
        self.ensure_one()
        if not self.translated_file:
            raise UserError(_('Please run the translation first.'))

        locale = self._get_locale_code()
        if not locale or locale == 'unknown':
            raise UserError(
                _('Cannot determine the locale code. '
                  'Please select a language and country.')
            )

        # Verify the language exists in this Odoo instance
        lang_base = locale.split('_')[0]
        lang = self.env['res.lang'].with_context(active_test=False).search(
            ['|', ('code', '=', locale), ('code', 'like', lang_base + '_')],
            limit=1,
        )
        if not lang:
            raise UserError(
                _('The language "%s" is not installed in Odoo. '
                  'Please activate it first via '
                  'Settings > Translations > Languages, '
                  'then try importing again.') % locale
            )

        tmp_path = None
        try:
            file_bytes = base64.b64decode(self.translated_file)
            with tempfile.NamedTemporaryFile(
                suffix='.po', delete=False, mode='wb'
            ) as tmp:
                tmp.write(file_bytes)
                tmp_path = tmp.name

            try:
                from odoo.tools.translate import trans_load
                trans_load(
                    self.env.cr,
                    tmp_path,
                    locale,
                    verbose=False,
                    overwrite=True,
                )
            except TypeError:
                # Fallback for Odoo 17 builds with different trans_load signature
                from odoo.tools.translate import trans_load
                trans_load(self.env.cr, tmp_path, locale)

        except ImportError:
            raise UserError(
                _('The translation import API is not available in this Odoo build. '
                  'Please import the .po file manually via '
                  'Settings > Translations > Import Translation.')
            )
        except Exception as exc:
            _logger.exception(
                'Translation import failed for locale %s', locale
            )
            raise UserError(
                _('Import failed: %s\n\n'
                  'You can also import manually via '
                  'Settings > Translations > Import Translation.') % exc
            )
        finally:
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.unlink(tmp_path)
                except OSError:
                    pass

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Import Successful'),
                'message': _(
                    'Translations for "%s" have been imported into Odoo. '
                    'Users may need to refresh their browser to see the changes.'
                ) % locale,
                'type': 'success',
                'sticky': False,
            },
        }


    # ------------------------------------------------------------------ #
    # View Translation History                                             #
    # ------------------------------------------------------------------ #

    def action_view_history(self):
        """Close wizard and open Translation History list."""
        return {
            'type': 'ir.actions.act_window',
            'name': 'Translation History',
            'res_model': 'auto.translation.history',
            'view_mode': 'tree,form',
            'target': 'current',
            'context': {},
        }

    # ------------------------------------------------------------------ #
    # Reset                                                                #
    # ------------------------------------------------------------------ #


    def action_reset(self):
        """Clear the wizard to start a new translation."""
        self.ensure_one()
        self.write({
            'source_file': False,
            'source_filename': False,
            'translated_file': False,
            'translated_filename': False,
            'progress': 0.0,
            'total_strings': 0,
            'translated_strings': 0,
            'skipped_strings': 0,
            'state': 'draft',
            'error_log': False,
        })
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'translation.wizard',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
        }
