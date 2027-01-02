from odoo import fields, models


class PawlyServiceResource(models.Model):
    _name = "pawly.service.resource"
    _description = "Pawly Service Resource"
    _rec_name = "name"
    _order = "name asc"

    name = fields.Char(
        string="Resource Name",
        required=True,
        index=True,
    )

    resource_type = fields.Selection(
        selection=[
            ("room", "Room"),
            ("kennel", "Kennel"),
        ],
        string="Resource Type",
        required=True,
        default="room",
    )

    active = fields.Boolean(
        string="Active",
        default=True,
    )
