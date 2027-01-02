from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class PawlyPet(models.Model):
    _name = "pawly.pet"
    _description = "Pawly Pet"
    _rec_name = "name"
    _order = "name asc"

    name = fields.Char(
        string="Pet Name",
        required=True,
        index=True,
    )

    owner_id = fields.Many2one(
        comodel_name="res.partner",
        string="Primary Owner",
        required=True,
        ondelete="restrict",
        index=True,
        domain=[("pawly_is_customer", "=", True)],
    )

    species = fields.Selection(
        selection=[
            ("dog", "Dog"),
            ("cat", "Cat"),
            ("bird", "Bird"),
            ("rabbit", "Rabbit"),
            ("other", "Other"),
        ],
        string="Species",
        required=True,
        default="dog",
    )

    breed = fields.Char(string="Breed")

    date_of_birth = fields.Date(string="Date of Birth")

    sex = fields.Selection(
        selection=[
            ("male", "Male"),
            ("female", "Female"),
            ("unknown", "Unknown"),
        ],
        string="Sex",
        default="unknown",
    )

    microchip = fields.Char(
        string="Microchip Number",
        copy=False,
        index=True,
    )

    is_anxious = fields.Boolean(
        string="Anxious",
        default=False,
    )

    is_reactive = fields.Boolean(
        string="Reactive",
        default=False,
    )

    notes = fields.Text(string="Notes")

    active = fields.Boolean(
        string="Active",
        default=True,
    )

    _microchip_unique = models.Constraint(
    "UNIQUE(microchip)",
    "This microchip number is already registered.",
    )

    @api.constrains("name")
    def _check_pet_name(self):
        for pet in self:
            if not pet.name or not pet.name.strip():
                raise ValidationError(
                    _("Pet name cannot be empty.")
                )

    @api.constrains("owner_id")
    def _check_pet_owner(self):
        for pet in self:
            if pet.owner_id and not pet.owner_id.pawly_is_customer:
                raise ValidationError(
                    _("The pet owner must be registered as a Pawly customer.")
                )

    @api.constrains("date_of_birth")
    def _check_date_of_birth(self):
        today = fields.Date.context_today(self)
        for pet in self:
            if pet.date_of_birth and pet.date_of_birth > today:
                raise ValidationError(
                    _("Pet date of birth cannot be in the future.")
                )
