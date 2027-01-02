/** @odoo-module **/

import { Component, onWillStart, proxy } from "@odoo/owl";
import { registry } from "@web/core/registry";

export class PetsPage extends Component {
    static template = "hackathon_module.PetsPage";

    setup() {
        this.state = proxy({
            pets: [],
            search: "",
            type: "all",
            status: "all",
            loading: true,
            error: null,
        });

        onWillStart(() => this.loadPets());
    }

    async loadPets() {
        this.state.loading = true;
        this.state.error = null;

        try {
            const response = await fetch("/api/pawly/pets", {
                credentials: "same-origin",
            });
            const result = await response.json();

            if (!response.ok || result.success === false) {
                throw new Error(result.message || "Unable to load pets");
            }

            this.state.pets = result.pets || result.data || [];
        } catch (error) {
            this.state.error = error.message;
        } finally {
            this.state.loading = false;
        }
    }

    get filteredPets() {
        const search = this.state.search.toLowerCase();

        return this.state.pets.filter((pet) => {
            const matchesSearch = (pet.name || "")
                .toLowerCase().includes(search);

            const matchesType = this.state.type === "all" ||
                pet.species === this.state.type;

            const matchesStatus = this.state.status === "all" ||
                (!!pet.active === (this.state.status === "active"));

            return matchesSearch && matchesType && matchesStatus;
        });
    }

    registerPet() {
        this.env.services.action.doAction({
            type: "ir.actions.act_window",
            name: "Register Pet",
            res_model: "pawly.pet",
            views: [[false, "form"]],
            target: "current",
        });
    }
}

registry.category("actions").add(
    "hackathon_module.pets_page",
    PetsPage
);