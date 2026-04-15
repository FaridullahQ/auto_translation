# -*- coding: utf-8 -*-
"""
AI Connector Service
====================
Handles communication with external translation APIs:
  - Hugging Face Inference API (facebook/mbart-large-50-many-to-many-mmt)
  - DeepL API (free + pro)

Design decisions:
  - API keys are NEVER hard-coded; always fetched from ir.config_parameter.
  - Exponential back-off retry (3 attempts) for transient network errors.
  - Tag-safe translation: HTML/XML tags are extracted, only plain text is sent.
"""

import re
import time
import logging
import requests

_logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
HF_BASE_URL = 'https://router.huggingface.co/hf-inference/models'
DEEPL_FREE_URL = 'https://api-free.deepl.com/v2/translate'
DEEPL_PRO_URL = 'https://api.deepl.com/v2/translate'

MAX_RETRIES = 3
RETRY_BACKOFF = 2  # seconds (doubles each retry)

# Map Odoo lang codes -> DeepL target codes
DEEPL_LANG_MAP = {
    'en': 'EN-US',
    'fa': 'FA',
    'ps': None,       # DeepL does not support Pashto
    'ar': 'AR',
    'de': 'DE',
    'fr': 'FR',
    'es': 'ES',
    'ru': 'RU',
    'zh': 'ZH',
    'hi': None,       # DeepL does not support Hindi
    'tr': 'TR',
    'nl': 'NL',
    'it': 'IT',
    'pl': 'PL',
    'pt': 'PT-PT',
    'uk': 'UK',
    'ja': 'JA',
    'ko': 'KO',
}

# Map Odoo lang codes -> mBART-50 language codes
MBART_LANG_MAP = {
    'tr': 'tr_TR',
    'fa': 'fa_IR',
    'ar': 'ar_AR',
    'de': 'de_DE',
    'fr': 'fr_XX',
    'es': 'es_XX',
    'ru': 'ru_RU',
    'zh': 'zh_CN',
    'hi': 'hi_IN',
    'nl': 'nl_XX',
    'it': 'it_IT',
    'pl': 'pl_PL',
    'pt': 'pt_XX',
    'uk': 'uk_UA',
    'ja': 'ja_XX',
    'ko': 'ko_KR',
    'ps': 'fa_IR',    # Pashto fallback to Farsi (closest mBART-50 supports)
}

# Tag pattern that captures HTML/XML tags to preserve them
_TAG_RE = re.compile(r'(<[^>]+>)')


class AIConnector:
    """
    Stateless translation helper. Instantiate once per wizard call and reuse.

    Parameters
    ----------
    env : odoo.api.Environment
        Active Odoo environment - used to read ir.config_parameter.
    engine : str
        'huggingface' or 'deepl'.
    """

    def __init__(self, env, engine='huggingface'):
        self.env = env
        self.engine = engine
        self._hf_token = None
        self._deepl_key = None
        self._deepl_url = None

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _get_param(self, key, default=''):
        """Safely fetch a system parameter."""
        return (
            self.env['ir.config_parameter']
            .sudo()
            .get_param(key, default=default)
        )

    def _hf_api_token(self):
        if not self._hf_token:
            self._hf_token = self._get_param('auto_translation.hf_api_token')
        return self._hf_token

    def _deepl_credentials(self):
        if not self._deepl_key:
            self._deepl_key = self._get_param('auto_translation.deepl_api_key')
            is_free = self._get_param(
                'auto_translation.deepl_is_free_account', default='True'
            )
            self._deepl_url = (
                DEEPL_FREE_URL
                if is_free.lower() in ('true', '1', 'yes')
                else DEEPL_PRO_URL
            )
        return self._deepl_key, self._deepl_url

    @staticmethod
    def _retry_post(url, **kwargs):
        """POST with exponential back-off; raises RuntimeError on non-200."""
        delay = RETRY_BACKOFF
        last_error = None
        for attempt in range(1, MAX_RETRIES + 1):
            try:
                response = requests.post(url, timeout=30, **kwargs)
                if response.status_code == 200:
                    return response
                if response.status_code == 503:
                    _logger.warning(
                        'HuggingFace model loading (503). '
                        'Attempt %d/%d. Waiting %ds...',
                        attempt, MAX_RETRIES, delay,
                    )
                    time.sleep(delay)
                    delay *= 2
                    continue
                last_error = 'HTTP %s: %s' % (
                    response.status_code, response.text[:300]
                )
                _logger.error(
                    'Translation API error — %s — URL: %s', last_error, url
                )
                # Do not retry auth errors
                if response.status_code in (401, 403):
                    break
                if attempt < MAX_RETRIES:
                    time.sleep(delay)
                    delay *= 2
            except requests.exceptions.RequestException as exc:
                last_error = 'Network error: %s' % exc
                _logger.warning('Network error on attempt %d: %s', attempt, exc)
                if attempt < MAX_RETRIES:
                    time.sleep(delay)
                    delay *= 2
        raise RuntimeError(last_error or 'Unknown API error after retries')

    # ------------------------------------------------------------------
    # Translation helpers
    # ------------------------------------------------------------------

    def _translate_hf(self, text, target_lang):
        """Translate using facebook/mbart-large-50-many-to-many-mmt."""
        token = self._hf_api_token()
        model = 'facebook/mbart-large-50-many-to-many-mmt'
        url = '%s/%s' % (HF_BASE_URL, model)
        headers = {'Content-Type': 'application/json'}
        if token:
            headers['Authorization'] = 'Bearer %s' % token
        else:
            _logger.warning(
                'No HuggingFace token configured. '
                'Configure one in Settings > Auto Translation.'
            )

        tgt_lang_code = MBART_LANG_MAP.get(target_lang)
        if not tgt_lang_code:
            raise RuntimeError(
                "Language '%s' is not in the mBART language map. "
                "Add it to MBART_LANG_MAP in ai_connector.py." % target_lang
            )

        payload = {
            'inputs': text,
            'parameters': {
                'src_lang': 'en_XX',
                'tgt_lang': tgt_lang_code,
            },
        }

        response = self._retry_post(url, headers=headers, json=payload)
        result = response.json()

        if isinstance(result, list) and result:
            item = result[0]
            if isinstance(item, dict) and 'translation_text' in item:
                translated = item['translation_text']
                if translated.strip():
                    return translated
        raise RuntimeError(
            'Unexpected mBART response format: %s' % str(result)[:200]
        )

    def _translate_deepl(self, text, target_lang):
        """Call DeepL Translate API."""
        key, url = self._deepl_credentials()
        if not key:
            _logger.warning('DeepL API key not configured.')
            return None

        deepl_target = DEEPL_LANG_MAP.get(target_lang)
        if not deepl_target:
            _logger.warning(
                "DeepL does not support target lang '%s'. Falling back to HF.",
                target_lang,
            )
            return None

        response = self._retry_post(
            url,
            data={
                'auth_key': key,
                'text': text,
                'target_lang': deepl_target,
                'tag_handling': 'xml',
                'ignore_tags': 'odoo,t',
            },
        )
        try:
            result = response.json()
            translations = result.get('translations', [])
            if translations:
                return translations[0].get('text')
        except Exception as exc:
            _logger.error('DeepL response parse error: %s', exc)
        return None

    def _translate_plain(self, text, target_lang):
        """Dispatch to the configured engine with HF fallback."""
        if not text or not text.strip():
            return text

        translated = None

        if self.engine == 'deepl':
            translated = self._translate_deepl(text, target_lang)

        if translated is None:
            translated = self._translate_hf(text, target_lang)

        if translated is None:
            raise RuntimeError(
                "All translation engines failed for: %r. "
                "Check your API token in Settings > Auto Translation." % text[:80]
            )

        return translated

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def translate(self, text, target_lang):
        """
        Translate text to target_lang while preserving HTML/XML tags.

        Parameters
        ----------
        text : str
            Source text (may contain HTML/XML markup).
        target_lang : str
            Two-letter language code (e.g. 'tr', 'ar', 'fa').

        Returns
        -------
        str
            Translated text with original markup intact.
        """
        if not text or not text.strip():
            return text

        parts = _TAG_RE.split(text)
        translated_parts = []

        for part in parts:
            if _TAG_RE.match(part):
                translated_parts.append(part)
            elif part.strip():
                translated_parts.append(self._translate_plain(part, target_lang))
            else:
                translated_parts.append(part)

        return ''.join(translated_parts)
