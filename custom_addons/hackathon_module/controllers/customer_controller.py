from odoo import http
from odoo.http import request
from odoo.exceptions import ValidationError


class PawlyCustomerController(http.Controller):

    def _customer_domain(self):
        return [("pawly_is_customer", "=", True)]

    def _customer_data(self, customer):
        return {
            "id": customer.id,
            "name": customer.name or "",
            "phone": customer.phone or "",
            "email": customer.email or "",
            "street": customer.street or "",
            "city": customer.city or "",
            "active": customer.active,
        }

    @http.route(
        "/api/pawly/customers",
        type="http",
        auth="user",
        methods=["GET"],
        csrf=False
    )
    def get_customers(self, search=None, **kwargs):
        domain = self._customer_domain()

        if search:
            domain += [
                "|", "|",
                ("name", "ilike", search),
                ("phone", "ilike", search),
                ("email", "ilike", search),
            ]

        customers = request.env["res.partner"].sudo().search(
            domain, order="name asc"
        )

        return request.make_json_response({
            "success": True,
            "count": len(customers),
            "customers": [
                self._customer_data(customer)
                for customer in customers
            ],
        })

    @http.route(
        "/api/pawly/customers/<int:customer_id>",
        type="http",
        auth="user",
        methods=["GET"],
        csrf=False
    )
    def get_customer(self, customer_id, **kwargs):
        customer = request.env["res.partner"].sudo().search([
            ("id", "=", customer_id),
            ("pawly_is_customer", "=", True),
        ], limit=1)

        if not customer:
            return request.make_json_response({
                "success": False,
                "message": "Customer not found."
            }, status=404)

        return request.make_json_response({
            "success": True,
            "customer": self._customer_data(customer),
        })

    @http.route(
        "/api/pawly/customers",
        type="http",
        auth="user",
        methods=["POST"],
        csrf=False
    )
    def create_customer(self, **kwargs):
        data = request.get_json_data() or {}

        name = (data.get("name") or "").strip()

        if not name:
            return request.make_json_response({
                "success": False,
                "message": "Customer name is required."
            }, status=400)

        try:
            customer = request.env["res.partner"].sudo().create({
                "name": name,
                "phone": data.get("phone"),
                "email": data.get("email"),
                "street": data.get("street"),
                "city": data.get("city"),
                "pawly_is_customer": True,
            })

            return request.make_json_response({
                "success": True,
                "message": "Customer created successfully.",
                "customer": self._customer_data(customer),
            }, status=201)

        except (ValidationError, ValueError) as error:
            return request.make_json_response({
                "success": False,
                "message": str(error),
            }, status=400)

    @http.route(
        "/api/pawly/customers/<int:customer_id>",
        type="http",
        auth="user",
        methods=["PUT"],
        csrf=False
    )
    def update_customer(self, customer_id, **kwargs):
        data = request.get_json_data() or {}

        customer = request.env["res.partner"].sudo().search([
            ("id", "=", customer_id),
            ("pawly_is_customer", "=", True),
        ], limit=1)

        if not customer:
            return request.make_json_response({
                "success": False,
                "message": "Customer not found."
            }, status=404)

        allowed_fields = ["name", "phone", "email", "street", "city"]
        values = {
            field: data[field]
            for field in allowed_fields
            if field in data
        }

        if "name" in values:
            values["name"] = (values["name"] or "").strip()
            if not values["name"]:
                return request.make_json_response({
                    "success": False,
                    "message": "Customer name cannot be empty."
                }, status=400)

        try:
            customer.write(values)

            return request.make_json_response({
                "success": True,
                "message": "Customer updated successfully.",
                "customer": self._customer_data(customer),
            })

        except (ValidationError, ValueError) as error:
            return request.make_json_response({
                "success": False,
                "message": str(error),
            }, status=400)

    @http.route(
        "/api/pawly/customers/<int:customer_id>",
        type="http",
        auth="user",
        methods=["DELETE"],
        csrf=False
    )
    def archive_customer(self, customer_id, **kwargs):
        customer = request.env["res.partner"].sudo().search([
            ("id", "=", customer_id),
            ("pawly_is_customer", "=", True),
        ], limit=1)

        if not customer:
            return request.make_json_response({
                "success": False,
                "message": "Customer not found."
            }, status=404)

        customer.write({"active": False})

        return request.make_json_response({
            "success": True,
            "message": "Customer archived successfully.",
        })
