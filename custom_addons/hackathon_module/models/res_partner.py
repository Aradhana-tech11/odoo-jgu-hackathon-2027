from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class ResPartner(models.Model):
    _inherit = "res.partner"

    pawly_is_customer = fields.Boolean(
        string="Pawly Customer",
        default=False,
        index=True,
        copy=False,
        help="Enable this for contacts registered as Pawly clinic customers.",
    )

    @api.constrains("pawly_is_customer", "name")
    def _check_pawly_customer_name(self):
        for partner in self:
            if partner.pawly_is_customer and not (partner.name or "").strip():
                raise ValidationError(
                    _("A Pawly customer must have a name.")
                )
