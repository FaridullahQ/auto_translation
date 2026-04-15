# -*- coding: utf-8 -*-
"""
Auto Translation Dashboard
==========================
Provides aggregated statistics for the dashboard view.
This is a transient/singleton-style model that computes stats on the fly.
"""

from odoo import models, fields, api


class AutoTranslationDashboard(models.TransientModel):
    _name = 'auto.translation.dashboard'
    _description = 'Auto Translation Dashboard'

    total_jobs = fields.Integer(string='Total Jobs', readonly=True)
    done_jobs = fields.Integer(string='Completed Jobs', readonly=True)
    error_jobs = fields.Integer(string='Jobs with Errors', readonly=True)
    total_strings = fields.Integer(string='Total Strings Translated', readonly=True)
    top_language = fields.Char(string='Most Used Language', readonly=True)
    top_engine = fields.Char(string='Most Used Engine', readonly=True)

    @api.model
    def get_dashboard_data(self):
        """Return dashboard statistics as a dict for the client action."""
        History = self.env['auto.translation.history']

        all_jobs = History.search([])
        done = all_jobs.filtered(lambda r: r.state == 'done')
        errors = all_jobs.filtered(lambda r: r.state == 'error')
        total_translated = sum(done.mapped('translated_strings'))

        # Most used language
        lang_counts = {}
        for rec in all_jobs:
            if rec.language_id:
                name = rec.language_id.name
                lang_counts[name] = lang_counts.get(name, 0) + 1
        top_lang = max(lang_counts, key=lang_counts.get) if lang_counts else '—'

        # Most used engine
        engine_counts = {}
        for rec in all_jobs:
            engine_counts[rec.engine] = engine_counts.get(rec.engine, 0) + 1
        top_engine_key = max(engine_counts, key=engine_counts.get) if engine_counts else ''
        top_engine = 'Hugging Face' if top_engine_key == 'huggingface' else ('DeepL' if top_engine_key == 'deepl' else '—')

        # Recent 5 jobs
        recent = History.search([], order='create_date desc', limit=5)
        recent_data = []
        for rec in recent:
            recent_data.append({
                'id': rec.id,
                'name': rec.name or '',
                'language': rec.language_id.name if rec.language_id else '',
                'locale': rec.locale_code or '',
                'engine': 'HF' if rec.engine == 'huggingface' else 'DeepL',
                'translated': rec.translated_strings,
                'total': rec.total_strings,
                'state': rec.state,
                'date': rec.create_date.strftime('%Y-%m-%d') if rec.create_date else '',
            })

        return {
            'total_jobs': len(all_jobs),
            'done_jobs': len(done),
            'error_jobs': len(errors),
            'total_strings': total_translated,
            'top_language': top_lang,
            'top_engine': top_engine,
            'recent': recent_data,
        }
