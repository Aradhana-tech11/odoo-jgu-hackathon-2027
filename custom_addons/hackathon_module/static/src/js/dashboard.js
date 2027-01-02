/** @odoo-module **/

import { Component, onWillStart, proxy } from "@odoo/owl";
import { rpc } from "@web/core/network/rpc";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

export class PawlyDashboard extends Component {
    static template = "pawly.PawlyDashboard";

    setup() {
        this.action = useService("action");
        this.data = proxy({
            loading: true,
            error: null,
            currentUser: "",
            summary: null,
            upcomingAppointments: [],
            recentGroomings: [],
        });

        onWillStart(() => this.loadDashboard());
    }

    async loadDashboard() {
        this.data.loading = true;
        this.data.error = null;

        try {
            const result = await rpc("/api/pawly/dashboard/summary", {});
            if (!result || result.success !== true) {
                this.data.error = this.getErrorMessage(result);
                return;
            }

            this.data.currentUser = result.current_user.name || "";
            this.data.summary = result.summary;
            this.data.upcomingAppointments = result.upcoming_appointments;
            this.data.recentGroomings = result.recent_groomings;
        } catch (error) {
            this.data.error = this.getErrorMessage(error);
        } finally {
            this.data.loading = false;
        }
    }

    getErrorMessage(error) {
        const code = error && error.code;
        const message = String(
            (error && (error.message || error.data?.message)) || ""
        ).toLowerCase();

        if (code === "access_denied" || message.includes("accesserror")) {
            return "You do not have access to dashboard records.";
        }
        if (
            message.includes("session") ||
            message.includes("unauthorized") ||
            message.includes("accessdenied")
        ) {
            return "Your Odoo session may have expired. Sign in and try again.";
        }
        return "Dashboard data could not be loaded. Please try again.";
    }

    formatDateTime(value) {
        if (!value) {
            return "";
        }
        const date = new Date(`${value.replace(" ", "T")}Z`);
        return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
    }

    formatServiceType(value) {
        return value === "consultation" ? "Veterinary consultation" : "Grooming";
    }

    formatGroomingService(value) {
        const labels = {
            bath: "Bath",
            haircut: "Haircut",
            nail_trimming: "Nail trimming",
            ear_cleaning: "Ear cleaning",
            full_grooming: "Full grooming",
            de_shedding: "De-shedding",
        };
        return labels[value] || value;
    }

    openCustomers() {
        return this.action.doAction("hackathon_module.action_pawly_customers");
    }
}

registry.category("actions").add("pawly.dashboard", PawlyDashboard);
