# -*- coding: utf-8 -*-
"""
Auto Translation History
========================
Persists a record for every translation job for audit and re-download purposes.
"""

from odoo import models, fields, api, release
import logging

_logger = logging.getLogger(__name__)


class AutoTranslationHistory(models.Model):
    _name = 'auto.translation.history'
    _description = 'Auto Translation History'
    _order = 'create_date desc'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(
        string='Job Name',
        compute='_compute_name',
        store=True,
        help='Auto-generated name based on language, country and date.',
    )
    source_file = fields.Binary(
        string='Source .po File',
        attachment=True,
        help='The original .po file that was uploaded for translation.',
    )
    source_filename = fields.Char(string='Source Filename')
    translated_file = fields.Binary(
        string='Translated .po File',
        attachment=True,
        readonly=True,
        help='The translated .po file ready for download or import into Odoo.',
    )
    translated_filename = fields.Char(string='Translated Filename', readonly=True)

    language_id = fields.Many2one(
        'res.lang',
        string='Target Language',
        required=True,
        domain=[('active', 'in', [True, False])],
        help='Language the file was translated into.',
    )
    country_id = fields.Many2one(
        'res.country',
        string='Target Country',
        required=True,
        help='Country variant used to build the locale code.',
    )
    locale_code = fields.Char(
        string='Locale Code',
        compute='_compute_locale_code',
        store=True,
        readonly=True,
        help='Standard Odoo locale code (e.g. fa_IR, tr_TR).',
    )
    odoo_version = fields.Char(
        string='Odoo Version',
        default=lambda self: release.version,
        readonly=True,
    )
    engine = fields.Selection(
        [('huggingface', 'Hugging Face'), ('deepl', 'DeepL')],
        string='Translation Engine',
        default='huggingface',
        required=True,
        help='AI engine that was used to perform the translation.',
    )
    state = fields.Selection(
        [
            ('draft', 'Draft'),
            ('in_progress', 'In Progress'),
            ('done', 'Done'),
            ('error', 'Error'),
        ],
        string='Status',
        default='draft',
        tracking=True,
    )
    progress = fields.Float(
        string='Progress (%)',
        default=0.0,
        readonly=True,
    )
    total_strings = fields.Integer(
        string='Total Strings',
        readonly=True,
        help='Total number of translatable strings in the source file.',
    )
    translated_strings = fields.Integer(
        string='Translated Strings',
        readonly=True,
        help='Number of strings successfully translated.',
    )
    skipped_strings = fields.Integer(
        string='Skipped Strings',
        readonly=True,
        help='Strings skipped because they already had a valid translation.',
    )
    error_log = fields.Text(
        string='Error Log',
        readonly=True,
        help='Details of strings that could not be translated.',
    )

    @api.depends('language_id', 'country_id', 'create_date')
    def _compute_name(self):
        for rec in self:
            lang = rec.language_id.name or '?'
            country = rec.country_id.name or '?'
            date = rec.create_date.strftime('%Y-%m-%d') if rec.create_date else ''
            rec.name = '[%s] %s / %s' % (date, lang, country)

    @api.depends('language_id', 'country_id')
    def _compute_locale_code(self):
        for rec in self:
            if rec.language_id and rec.country_id:
                lang_code = rec.language_id.code or ''
                base = lang_code.split('_')[0] if '_' in lang_code else lang_code
                rec.locale_code = '%s_%s' % (base, rec.country_id.code)
            else:
                rec.locale_code = ''
