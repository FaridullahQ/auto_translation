# -*- coding: utf-8 -*-
"""
Res Config Settings Extension
==============================
Adds Auto Translation configuration to Odoo Settings.
API keys are stored in ir.config_parameter — never in plain model fields.
"""

from odoo import models, fields


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    auto_translation_hf_api_token = fields.Char(
        string='Hugging Face API Token',
        config_parameter='auto_translation.hf_api_token',
        help='Token for the Hugging Face Inference API. '
             'Get a free token at huggingface.co/settings/tokens. '
             'Enable the "Make calls to Inference Providers" permission.',
    )
    auto_translation_deepl_api_key = fields.Char(
        string='DeepL API Key',
        config_parameter='auto_translation.deepl_api_key',
        help='API key for the DeepL translation service. '
             'Obtain one at deepl.com/pro-api. '
             'DeepL offers a free tier with 500,000 characters/month.',
    )
    auto_translation_deepl_is_free = fields.Boolean(
        string='DeepL Free Account',
        config_parameter='auto_translation.deepl_is_free_account',
        default=True,
        help='Enable if your DeepL account is on the free tier. '
             'Routes requests to api-free.deepl.com instead of api.deepl.com.',
    )
    auto_translation_default_engine = fields.Selection(
        [('huggingface', 'Hugging Face'), ('deepl', 'DeepL')],
        string='Default Translation Engine',
        config_parameter='auto_translation.default_engine',
        default='huggingface',
        help='Engine pre-selected when the translation wizard is opened. '
             'Can be changed per translation job.',
    )
