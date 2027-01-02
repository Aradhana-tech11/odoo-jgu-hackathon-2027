/** @odoo-module **/
import { Component, onWillStart, proxy } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

export class PawlyCustomer extends Component {
    static template = "hackathon_module.PawlyCustomer";

    setup() {
        this.orm = useService("orm");
        this.notification = useService("notification");

           this.state = proxy({
            customers: [],
            search: "",
            status: "all",
            loading: false,
            showForm: false,
            editingId: false,
            form: this.emptyForm(),
            errors: {},
        });

        onWillStart(() => this.loadCustomers());
    }

    emptyForm() {
        return {
            name: "",
            phone: "",
            email: "",
            city: "",
        };
    }

    async loadCustomers() {
        this.state.loading = true;

        try {
            const domain = [["customer_rank", ">", 0]];

            if (this.state.status === "active") {
                domain.push(["active", "=", true]);
            } else if (this.state.status === "inactive") {
                domain.push(["active", "=", false]);
            }

            if (this.state.search.trim()) {
                const term = this.state.search.trim();

                domain.push(
                    "|", "|",
                    ["name", "ilike", term],
                    ["phone", "ilike", term],
                    ["email", "ilike", term]
                );
            }

            this.state.customers = await this.orm.searchRead(
                "res.partner",
                domain,
                ["name", "phone", "email", "city", "active"],
                {
                    limit: 100,
                    order: "name asc",
                }
            );

        } catch (error) {
            this.notification.add(
                "Unable to load customers. Please try again.",
                { type: "danger" }
            );
        } finally {
            this.state.loading = false;
        }
    }

    onSearchInput(event) {
        this.state.search = event.target.value;
        this.loadCustomers();
    }

    onStatusChange(event) {
        this.state.status = event.target.value;
        this.loadCustomers();
    }

    openCreateForm() {
        this.state.editingId = false;
        this.state.form = this.emptyForm();
        this.state.errors = {};
        this.state.showForm = true;
    }

    openEditForm(customer) {
        this.state.editingId = customer.id;

        this.state.form = {
            name: customer.name || "",
            phone: customer.phone || "",
            email: customer.email || "",
            city: customer.city || "",
        };

        this.state.errors = {};
        this.state.showForm = true;
    }

    closeForm() {
        this.state.showForm = false;
        this.state.errors = {};
    }

    validateForm() {
        const errors = {};
        const form = this.state.form;

        if (!form.name.trim()) {
            errors.name = "Customer name is required.";
        }

        if (!form.phone.trim()) {
            errors.phone = "Phone number is required.";
        } else if (!/^[+0-9\s()-]{7,20}$/.test(form.phone)) {
            errors.phone = "Enter a valid phone number.";
        }

        if (
            form.email &&
            !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email)
        ) {
            errors.email = "Enter a valid email address.";
        }

        this.state.errors = errors;

        return Object.keys(errors).length === 0;
    }

    async saveCustomer() {
        if (!this.validateForm()) {
            return;
        }

        const values = {
            name: this.state.form.name.trim(),
            phone: this.state.form.phone.trim(),
            email: this.state.form.email.trim(),
            city: this.state.form.city.trim(),
            customer_rank: 1,
        };

        try {
            if (this.state.editingId) {
                await this.orm.write(
                    "res.partner",
                    [this.state.editingId],
                    values
                );
            } else {
                await this.orm.create("res.partner", values);
            }

            this.notification.add(
                this.state.editingId
                    ? "Customer updated successfully."
                    : "Customer created successfully.",
                { type: "success" }
            );

            this.closeForm();
            await this.loadCustomers();

        } catch (error) {
            this.notification.add(
                "Could not save customer. Check your access rights and try again.",
                { type: "danger" }
            );
        }
    }

    async toggleStatus(customer) {
        try {
            await this.orm.write(
                "res.partner",
                [customer.id],
                { active: !customer.active }
            );

            await this.loadCustomers();

        } catch (error) {
            this.notification.add(
                "Could not update customer status.",
                { type: "danger" }
            );
        }
    }
}

registry.category("actions").add(
    "pawly_customer_action",
    PawlyCustomer
);
