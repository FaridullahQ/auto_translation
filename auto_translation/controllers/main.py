# -*- coding: utf-8 -*-
"""
HTTP Controller
===============
Polling endpoint that returns live translation progress.

Uses a dedicated database cursor (separate from the wizard's transaction)
so it can read savepoint-flushed progress while the translation RPC
is still running on the other connection.

GET /auto_translation/progress/<wizard_id>
Returns JSON: { progress, state, translated, skipped, total }
"""

import json
import logging

from odoo import http
from odoo.http import request

_logger = logging.getLogger(__name__)


class AutoTranslationController(http.Controller):

    @http.route(
        '/auto_translation/progress/<int:wizard_id>',
        type='http',
        auth='user',
        methods=['GET'],
        csrf=False,
    )
    def get_progress(self, wizard_id, **kwargs):
        """
        Read live progress using a fresh cursor so we see savepoint-flushed
        updates even while the translation transaction is still open.
        """
        try:
            # Use a new cursor so we are not blocked by the translation
            # transaction that is holding the wizard row open.
            with request.env.registry.cursor() as cr:
                cr.execute(
                    """SELECT progress, state, translated_strings,
                              skipped_strings, total_strings
                         FROM translation_wizard
                        WHERE id = %s""",
                    (wizard_id,),
                )
                row = cr.fetchone()

            if not row:
                return request.make_response(
                    json.dumps({'error': 'Not found'}),
                    headers=[('Content-Type', 'application/json')],
                    status=404,
                )

            progress, state, translated, skipped, total = row
            data = {
                'progress':   float(progress or 0),
                'state':      state or 'draft',
                'translated': int(translated or 0),
                'skipped':    int(skipped or 0),
                'total':      int(total or 0),
            }
        except Exception as exc:
            _logger.warning('Progress poll error for wizard %s: %s', wizard_id, exc)
            data = {'progress': 0, 'state': 'draft', 'translated': 0,
                    'skipped': 0, 'total': 0}

        return request.make_response(
            json.dumps(data),
            headers=[('Content-Type', 'application/json')],
        )
