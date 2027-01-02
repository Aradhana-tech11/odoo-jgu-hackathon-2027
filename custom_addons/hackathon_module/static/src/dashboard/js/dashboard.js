/** @odoo-module **/

import { Component } from "@odoo/owl";
import { registry } from "@web/core/registry";

export class PawlyDashboard extends Component {
    static template = "pawly.PawlyDashboard";
}

registry.category("actions").add(
    "pawly.dashboard",
    PawlyDashboard
);
