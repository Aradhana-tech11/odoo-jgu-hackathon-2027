from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError

import pytz


CLINIC_TIMEZONE = "Asia/Kolkata"
CLINIC_OPEN_HOUR = 9
CLINIC_CLOSE_HOUR = 20

GROOMING_BLOCKING_STATES = ("confirmed", "checked_in", "in_progress")
APPOINTMENT_BLOCKING_STATES = ("confirmed", "checked_in", "in_progress")
GROOMING_ALLOWED_TRANSITIONS = {
    "draft": {"confirmed", "cancelled"},
    "confirmed": {"checked_in", "cancelled"},
    "checked_in": {"in_progress", "cancelled"},
    "in_progress": {"done"},
    "done": set(),
    "cancelled": set(),
}


class PawlyGrooming(models.Model):
    _name = "pawly.grooming"
    _description = "Pawly Grooming"
    _rec_name = "name"
    _order = "start_at desc"

    name = fields.Char(
        string="Grooming Reference",
        required=True,
        readonly=True,
        copy=False,
        default="New",
        index=True,
    )

    pet_id = fields.Many2one(
        comodel_name="pawly.pet",
        string="Pet",
        required=True,
        ondelete="restrict",
        index=True,
    )

    appointment_id = fields.Many2one(
        comodel_name="pawly.appointment",
        string="Grooming Appointment",
        ondelete="restrict",
        index=True,
        domain=[("service_type", "=", "grooming")],
    )

    service_type = fields.Selection(
        selection=[
            ("bath", "Bath"),
            ("haircut", "Haircut"),
            ("nail_trimming", "Nail Trimming"),
            ("ear_cleaning", "Ear Cleaning"),
            ("full_grooming", "Full Grooming"),
            ("de_shedding", "De-shedding"),
        ],
        string="Grooming Service",
        required=True,
        default="full_grooming",
    )

    groomer_user_id = fields.Many2one(
        comodel_name="res.users",
        string="Assigned Groomer",
        ondelete="restrict",
        index=True,
    )

    start_at = fields.Datetime(
        string="Scheduled Start",
        required=True,
        index=True,
    )

    duration_minutes = fields.Integer(
        string="Grooming Duration (Minutes)",
        required=True,
        default=60,
    )

    end_at = fields.Datetime(
        string="Scheduled End",
        compute="_compute_end_at",
        store=True,
        index=True,
    )

    grooming_notes = fields.Text(
        string="Grooming Notes",
    )

    special_instructions = fields.Text(
        string="Special Instructions",
    )

    state = fields.Selection(
        selection=[
            ("draft", "Draft"),
            ("confirmed", "Confirmed"),
            ("checked_in", "Checked In"),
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

    actual_start_at = fields.Datetime(
        string="Actual Start Time",
        copy=False,
    )

    actual_end_at = fields.Datetime(
        string="Actual End Time",
        copy=False,
    )

    _grooming_reference_unique = models.Constraint(
        "UNIQUE(name)",
        "Grooming reference must be unique.",
    )

    _unique_grooming_appointment = models.Constraint(
        "UNIQUE(appointment_id)",
        "An appointment can only be linked to one grooming record.",
    )

    # ---------------------------------------------------------
    # COMPUTED SCHEDULED END TIME
    # ---------------------------------------------------------

    @api.depends("start_at", "duration_minutes")
    def _compute_end_at(self):
        for grooming in self:
            if grooming.start_at and grooming.duration_minutes > 0:
                grooming.end_at = fields.Datetime.add(
                    grooming.start_at,
                    minutes=grooming.duration_minutes,
                )
            else:
                grooming.end_at = False

    # ---------------------------------------------------------
    # CREATE
    # ---------------------------------------------------------

    @api.model_create_multi
    def create(self, vals_list):
        sequence = self.env["ir.sequence"]
        prepared_vals_list = []

        for original_vals in vals_list:
            vals = dict(original_vals)

            if vals.get("state", "draft") != "draft":
                raise ValidationError(
                    _("New grooming records must begin in Draft status.")
                )

            if vals.get("name", "New") == "New":
                vals["name"] = (
                    sequence.next_by_code("pawly.grooming")
                    or "New"
                )

            prepared_vals_list.append(vals)

        return super().create(prepared_vals_list)

    # ---------------------------------------------------------
    # DURATION VALIDATION
    # ---------------------------------------------------------

    @api.constrains("duration_minutes", "start_at")
    def _check_duration(self):
        for grooming in self:
            if grooming.duration_minutes != 60:
                raise ValidationError(
                    _("Grooming duration must be exactly 60 minutes.")
                )

            if not grooming.start_at:
                raise ValidationError(
                    _("A scheduled grooming start time is required.")
                )

    # ---------------------------------------------------------
    # CLINIC HOURS VALIDATION
    # ---------------------------------------------------------

    @api.constrains("start_at", "end_at")
    def _check_clinic_hours(self):
        clinic_tz = pytz.timezone(CLINIC_TIMEZONE)

        for grooming in self:
            if not grooming.start_at or not grooming.end_at:
                continue

            start_utc = pytz.UTC.localize(grooming.start_at)
            end_utc = pytz.UTC.localize(grooming.end_at)

            local_start = start_utc.astimezone(clinic_tz)
            local_end = end_utc.astimezone(clinic_tz)

            if local_start.date() != local_end.date():
                raise ValidationError(
                    _("A grooming booking cannot cross clinic-local dates.")
                )

            opening = local_start.replace(
                hour=CLINIC_OPEN_HOUR,
                minute=0,
                second=0,
                microsecond=0,
            )

            closing = local_start.replace(
                hour=CLINIC_CLOSE_HOUR,
                minute=0,
                second=0,
                microsecond=0,
            )

            if local_start < opening or local_end > closing:
                raise ValidationError(
                    _(
                        "Grooming bookings must be between 9:00 AM "
                        "and 8:00 PM Asia/Kolkata time."
                    )
                )

    # ---------------------------------------------------------
    # APPOINTMENT VALIDATION
    # ---------------------------------------------------------

    @api.constrains(
        "appointment_id",
        "pet_id",
        "start_at",
        "end_at",
        "groomer_user_id",
    )
    def _check_appointment(self):
        for grooming in self:
            appointment = grooming.appointment_id

            if not appointment:
                continue

            if appointment.pet_id != grooming.pet_id:
                raise ValidationError(
                    _(
                        "The linked appointment must belong "
                        "to the same pet."
                    )
                )

            if appointment.service_type != "grooming":
                raise ValidationError(
                    _(
                        "Only grooming appointments can be linked "
                        "to a grooming record."
                    )
                )

            if (
                grooming.start_at != appointment.start_at
                or grooming.end_at != appointment.end_at
            ):
                raise ValidationError(
                    _(
                        "The grooming schedule must match "
                        "its linked appointment."
                    )
                )

            if (
                grooming.groomer_user_id
                and appointment.staff_user_id
                and grooming.groomer_user_id != appointment.staff_user_id
            ):
                raise ValidationError(
                    _(
                        "The assigned groomer must match "
                        "the appointment staff member."
                    )
                )

    # ---------------------------------------------------------
    # GROOMER VALIDATION
    # ---------------------------------------------------------

    @api.constrains("state", "groomer_user_id")
    def _check_groomer(self):
        for grooming in self:
            if (
                grooming.state in GROOMING_BLOCKING_STATES
                and not grooming.groomer_user_id
            ):
                raise ValidationError(
                    _("An assigned groomer is required.")
                )

    # ---------------------------------------------------------
    # OVERLAPPING GROOMING VALIDATION
    # ---------------------------------------------------------

    @api.constrains(
        "start_at",
        "end_at",
        "groomer_user_id",
        "state",
        "appointment_id",
    )
    def _check_grooming_overlap(self):
        for grooming in self:

            if grooming.state not in GROOMING_BLOCKING_STATES:
                continue

            if not grooming.groomer_user_id:
                continue

            grooming_domain = [
                ("id", "!=", grooming.id),
                ("state", "in", GROOMING_BLOCKING_STATES),
                ("groomer_user_id", "=", grooming.groomer_user_id.id),
                ("start_at", "<", grooming.end_at),
                ("end_at", ">", grooming.start_at),
            ]

            if self.search_count(grooming_domain):
                raise ValidationError(
                    _(
                        "This groomer already has an overlapping "
                        "grooming booking."
                    )
                )

            appointment_domain = [
                ("state", "in", APPOINTMENT_BLOCKING_STATES),
                ("staff_user_id", "=", grooming.groomer_user_id.id),
                ("start_at", "<", grooming.end_at),
                ("end_at", ">", grooming.start_at),
            ]

            if grooming.appointment_id:
                appointment_domain.append(
                    ("id", "!=", grooming.appointment_id.id)
                )

            if self.env["pawly.appointment"].search_count(
                appointment_domain
            ):
                raise ValidationError(
                    _(
                        "This groomer already has an overlapping "
                        "appointment."
                    )
                )

    # ---------------------------------------------------------
    # ACTUAL TIME VALIDATION
    # ---------------------------------------------------------

    @api.constrains(
        "actual_start_at",
        "actual_end_at",
        "state",
    )
    def _check_actual_times(self):
        now = fields.Datetime.now()

        for grooming in self:

            if grooming.actual_start_at and grooming.actual_start_at > now:
                raise ValidationError(
                    _("Actual grooming start time cannot be in the future.")
                )

            if grooming.actual_end_at and grooming.actual_end_at > now:
                raise ValidationError(
                    _("Actual grooming end time cannot be in the future.")
                )

            if (
                grooming.actual_start_at
                and grooming.actual_end_at
                and grooming.actual_end_at <= grooming.actual_start_at
            ):
                raise ValidationError(
                    _(
                        "Actual end time must be later "
                        "than actual start time."
                    )
                )

            if (
                grooming.state in ("in_progress", "done")
                and not grooming.actual_start_at
            ):
                raise ValidationError(
                    _("Actual start time is required for this status.")
                )

            if (
                grooming.state == "done"
                and not grooming.actual_end_at
            ):
                raise ValidationError(
                    _("Actual end time is required to complete grooming.")
                )

    # ---------------------------------------------------------
    # WRITE AND STATUS TRANSITIONS
    # ---------------------------------------------------------

    def write(self, vals):
        vals = dict(vals)

        scheduling_fields = {
            "pet_id",
            "appointment_id",
            "service_type",
            "start_at",
            "duration_minutes",
            "groomer_user_id",
        }

        if scheduling_fields.intersection(vals):
            for grooming in self:
                if grooming.state in (
                    "checked_in",
                    "in_progress",
                    "done",
                    "cancelled",
                ):
                    raise UserError(
                        _(
                            "This grooming booking can no longer "
                            "be rescheduled."
                        )
                    )

        if "state" in vals:
            new_state = vals["state"]

            for grooming in self:
                if new_state == grooming.state:
                    continue

                allowed = GROOMING_ALLOWED_TRANSITIONS.get(
                    grooming.state,
                    set(),
                )

                if new_state not in allowed:
                    raise UserError(
                        _("This grooming status transition is not allowed.")
                    )

                if (
                    grooming.state == "checked_in"
                    and new_state == "cancelled"
                    and (
                        grooming.actual_start_at
                        or vals.get("actual_start_at")
                    )
                ):
                    raise UserError(
                        _(
                            "A checked-in grooming booking can only be "
                            "cancelled before work starts."
                        )
                    )

                if new_state == "in_progress":
                    if not vals.get("actual_start_at"):
                        vals["actual_start_at"] = fields.Datetime.now()

                if new_state == "done":
                    if not vals.get("actual_end_at"):
                        vals["actual_end_at"] = fields.Datetime.now()

        return super().write(vals)


# =============================================================
# CROSS-MODEL APPOINTMENT OVERLAP VALIDATION
# =============================================================

class PawlyAppointmentGroomingOverlap(models.Model):
    _inherit = "pawly.appointment"

    @api.constrains(
        "start_at",
        "end_at",
        "staff_user_id",
        "service_type",
        "state",
    )
    def _check_grooming_booking_overlap(self):
        for appointment in self:

            if (
                appointment.service_type != "grooming"
                or appointment.state not in APPOINTMENT_BLOCKING_STATES
                or not appointment.staff_user_id
            ):
                continue

            domain = [
                ("state", "in", GROOMING_BLOCKING_STATES),
                ("groomer_user_id", "=", appointment.staff_user_id.id),
                ("start_at", "<", appointment.end_at),
                ("end_at", ">", appointment.start_at),
                ("appointment_id", "!=", appointment.id),
            ]

            if self.env["pawly.grooming"].search_count(domain):
                raise ValidationError(
                    _(
                        "This groomer already has an overlapping "
                        "grooming booking."
                    )
                )
