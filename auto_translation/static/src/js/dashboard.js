/** @odoo-module **/

import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { Component, useState, onMounted } from "@odoo/owl";

class AutoTranslationDashboard extends Component {
    static template = "auto_translation.Dashboard";

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.state = useState({
            loading: true,
            total_jobs: 0,
            done_jobs: 0,
            error_jobs: 0,
            total_strings: 0,
            top_language: "—",
            top_engine: "—",
            recent: [],
        });
        onMounted(() => this.loadData());
    }

    async loadData() {
        try {
            const data = await this.orm.call(
                "auto.translation.dashboard",
                "get_dashboard_data",
                []
            );
            Object.assign(this.state, data, { loading: false });
        } catch (e) {
            this.state.loading = false;
        }
    }

    openWizard() {
        this.action.doAction("auto_translation.action_translation_wizard");
    }

    openHistory() {
        this.action.doAction("auto_translation.action_auto_translation_history");
    }

    openHistoryRecord(id) {
        this.action.doAction({
            type: "ir.actions.act_window",
            res_model: "auto.translation.history",
            res_id: id,
            view_mode: "form",
            views: [[false, "form"]],
        });
    }

    get successRate() {
        if (!this.state.total_jobs) return 0;
        return Math.round((this.state.done_jobs / this.state.total_jobs) * 100);
    }
}

registry.category("actions").add("auto_translation_dashboard", AutoTranslationDashboard);
