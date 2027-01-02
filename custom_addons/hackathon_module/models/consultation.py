from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError


CONSULTATION_ALLOWED_TRANSITIONS = {
    "draft": {"in_progress", "cancelled"},
    "in_progress": {"done", "cancelled"},
    "done": set(),
    "cancelled": set(),
}


class PawlyConsultation(models.Model):
    _name = "pawly.consultation"
    _description = "Pawly Veterinary Consultation"
    _rec_name = "pet_id"
    _order = "consulted_at desc"

    appointment_id = fields.Many2one(
        comodel_name="pawly.appointment",
        string="Appointment",
        ondelete="restrict",
        index=True,
        domain=[("service_type", "=", "consultation")],
    )

    pet_id = fields.Many2one(
        comodel_name="pawly.pet",
        string="Pet",
        required=True,
        ondelete="restrict",
        index=True,
    )

    vet_user_id = fields.Many2one(
        comodel_name="res.users",
        string="Veterinarian",
        required=True,
        ondelete="restrict",
        index=True,
    )

    consulted_at = fields.Datetime(
        string="Consultation Date & Time",
        required=True,
        default=fields.Datetime.now,
        index=True,
    )

    symptoms = fields.Text(
        string="Symptoms",
    )

    diagnosis = fields.Text(
        string="Diagnosis",
    )

    treatment_notes = fields.Text(
        string="Treatment Notes",
    )

    follow_up_at = fields.Datetime(
        string="Follow-up Date & Time",
    )

    state = fields.Selection(
        selection=[
            ("draft", "Draft"),
            ("in_progress", "In Progress"),
            ("done", "Completed"),
            ("cancelled", "Cancelled"),
        ],
        string="Status",
        required=True,
        default="draft",
        index=True,
        copy=False,
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("state", "draft") != "draft":
                raise ValidationError(
                    _("New consultations must begin in Draft status.")
                )
        return super().create(vals_list)

    def write(self, vals):
        if "state" in vals:
            new_state = vals["state"]
            for consultation in self:
                if new_state == consultation.state:
                    continue
                allowed = CONSULTATION_ALLOWED_TRANSITIONS.get(
                    consultation.state,
                    set(),
                )
                if new_state not in allowed:
                    raise UserError(
                        _("This consultation status transition is not allowed.")
                    )
        return super().write(vals)

    @api.constrains("appointment_id", "pet_id")
    def _check_appointment_pet(self):
        for consultation in self:
            if consultation.appointment_id:
                if consultation.appointment_id.pet_id != consultation.pet_id:
                    raise ValidationError(
                        _(
                            "The selected appointment must belong "
                            "to the same pet as the consultation."
                        )
                    )

                if consultation.appointment_id.service_type != "consultation":
                    raise ValidationError(
                        _(
                            "A consultation record can only be linked "
                            "to a veterinary consultation appointment."
                        )
                    )

    @api.constrains("consulted_at", "follow_up_at")
    def _check_follow_up_date(self):
        for consultation in self:
            if (
                consultation.consulted_at
                and consultation.follow_up_at
                and consultation.follow_up_at < consultation.consulted_at
            ):
                raise ValidationError(
                    _(
                        "Follow-up date and time cannot be earlier "
                        "than the consultation date and time."
                    )
                )
