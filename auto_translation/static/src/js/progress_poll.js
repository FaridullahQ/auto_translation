/** @odoo-module **/

/**
 * Real-time progress bar for the Auto Translation wizard.
 *
 * How it works
 * ------------
 * 1. The user clicks "Translate" — the Odoo RPC fires and the server begins
 *    translating. The main RPC is blocked until the whole job finishes.
 *
 * 2. While the RPC is pending, this script polls
 *    GET /auto_translation/progress/<wizard_id> every 800 ms.
 *    That endpoint opens its own DB cursor and reads savepoint-flushed
 *    progress rows, so it returns live data independently.
 *
 * 3. The poll updates the custom progress bar injected into the wizard form.
 *
 * 4. When the main RPC returns (state = 'done' | 'error') we stop polling
 *    and let Odoo re-render the form normally.
 *
 * Activation
 * ----------
 * We hook into the "Translate" button click by intercepting any form submit
 * on translation.wizard that calls action_translate.
 */

import { patch } from "@web/core/utils/patch";
import { FormController } from "@web/views/form/form_controller";

const POLL_INTERVAL = 800; // ms

function injectProgressUI(formEl, wizardId) {
    // Remove any previous injected bar
    const old = formEl.querySelector('.o_at_live_progress_wrapper');
    if (old) old.remove();

    const wrapper = document.createElement('div');
    wrapper.className = 'o_at_live_progress_wrapper';
    wrapper.innerHTML = `
        <div class="o_at_live_progress_label">
            <span class="o_at_live_pct">0%</span>
            <span class="o_at_live_count text-muted ms-2"></span>
        </div>
        <div class="o_at_live_bar_track">
            <div class="o_at_live_bar_fill" style="width:0%"></div>
        </div>
    `;

    // Insert after the status banner (before the sheet)
    const sheet = formEl.querySelector('.o_form_sheet_bg') || formEl.querySelector('sheet') || formEl;
    formEl.insertBefore(wrapper, sheet);

    return wrapper;
}

function startPolling(wizardId, wrapperEl, onDone) {
    let stopped = false;

    const bar   = wrapperEl.querySelector('.o_at_live_bar_fill');
    const pct   = wrapperEl.querySelector('.o_at_live_pct');
    const count = wrapperEl.querySelector('.o_at_live_count');

    function updateBar(data) {
        const p = Math.min(100, Math.max(0, data.progress || 0));
        bar.style.width   = p + '%';
        pct.textContent   = Math.round(p) + '%';
        if (data.total) {
            count.textContent = `${data.translated || 0} / ${data.total} strings`;
        }
        if (p >= 100) {
            bar.style.background = '#28a745';
        }
    }

    async function poll() {
        if (stopped) return;
        try {
            const res  = await fetch(`/auto_translation/progress/${wizardId}`, {
                credentials: 'same-origin',
            });
            const data = await res.json();
            updateBar(data);

            if (data.state === 'done' || data.state === 'error') {
                stopped = true;
                onDone(data);
                return;
            }
        } catch (e) {
            // Network hiccup — keep polling
        }
        setTimeout(poll, POLL_INTERVAL);
    }

    poll();

    return () => { stopped = true; };
}

// Patch the FormController to intercept the Translate button on translation.wizard
patch(FormController.prototype, {
    async _callButtonAction(params, ...args) {
        const model     = this.model?.config?.resModel || '';
        const method    = params?.name || '';
        const isWizard  = model === 'translation.wizard';
        const isTranslate = method === 'action_translate';

        if (!isWizard || !isTranslate) {
            return super._callButtonAction(params, ...args);
        }

        // Get the wizard record id
        const wizardId = this.model?.root?.resId;
        if (!wizardId) {
            return super._callButtonAction(params, ...args);
        }

        // Inject live progress UI
        const formEl = this.el || document.querySelector('.o_form_view');
        let wrapper  = null;
        if (formEl) {
            wrapper = injectProgressUI(formEl, wizardId);
        }

        // Start polling before the RPC fires
        let stopPoll = () => {};
        if (wrapper) {
            stopPoll = startPolling(wizardId, wrapper, (_data) => {
                // Poll detected completion — Odoo will re-render when RPC returns
            });
        }

        try {
            const result = await super._callButtonAction(params, ...args);
            return result;
        } finally {
            stopPoll();
            // Remove the custom bar — Odoo's re-render will show the native progressbar
            if (wrapper) {
                setTimeout(() => wrapper.remove(), 500);
            }
        }
    },
});
