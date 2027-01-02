from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError

import pytz


CLINIC_TIMEZONE = "Asia/Kolkata"
CLINIC_OPEN_HOUR = 9
CLINIC_CLOSE_HOUR = 20

BLOCKING_STATES = ("confirmed", "checked_in", "in_progress")


class PawlyAppointment(models.Model):
    _name = "pawly.appointment"
    _description = "Pawly Appointment"
    _rec_name = "name"
    _order = "start_at desc"

    name = fields.Char(
        string="Appointment Reference",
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

    owner_id = fields.Many2one(
        comodel_name="res.partner",
        string="Owner",
        related="pet_id.owner_id",
        store=True,
        readonly=True,
        index=True,
    )

    service_type = fields.Selection(
        selection=[
            ("consultation", "Veterinary Consultation"),
            ("grooming", "Grooming"),
        ],
        string="Service Type",
        required=True,
        default="consultation",
        index=True,
    )

    start_at = fields.Datetime(
        string="Start Time",
        required=True,
        index=True,
    )

    end_at = fields.Datetime(
        string="End Time",
        required=True,
        index=True,
    )

    staff_user_id = fields.Many2one(
        comodel_name="res.users",
        string="Assigned Staff",
        ondelete="restrict",
        index=True,
    )

    resource_id = fields.Many2one(
        comodel_name="pawly.service.resource",
        string="Room / Resource",
        ondelete="restrict",
        domain=[
            ("active", "=", True),
            ("resource_type", "=", "room"),
        ],
        index=True,
    )

    is_emergency = fields.Boolean(
        string="Emergency Walk-in",
        default=False,
    )

    state = fields.Selection(
        selection=[
            ("draft", "Draft"),
            ("confirmed", "Confirmed"),
            ("checked_in", "Checked In"),
            ("in_progress", "In Progress"),
            ("done", "Done"),
            ("cancelled", "Cancelled"),
        ],
        string="Status",
        required=True,
        default="draft",
        index=True,
        copy=False,
    )

    reason = fields.Text(string="Reason for Visit")
    internal_note = fields.Text(string="Internal Note")

    _appointment_reference_unique = models.Constraint(
        "UNIQUE(name)",
        "Appointment reference must be unique.",
    )

    # ---------------------------------------------------------
    # CREATE
    # ---------------------------------------------------------

    @api.model_create_multi
    def create(self, vals_list):
        sequence = self.env["ir.sequence"]

        prepared_vals_list = []

        for original_vals in vals_list:
            vals = dict(original_vals)

            # New appointments must always begin in draft.
            if vals.get("state", "draft") != "draft":
                raise ValidationError(
                    _("New appointments must be created in Draft status.")
                )

            if vals.get("name", "New") == "New":
                vals["name"] = (
                    sequence.next_by_code("pawly.appointment")
                    or "New"
                )

            prepared_vals_list.append(vals)

        return super().create(prepared_vals_list)

    # ---------------------------------------------------------
    # DURATION VALIDATION
    # ---------------------------------------------------------

    @api.constrains("start_at", "end_at", "service_type")
    def _check_appointment_duration(self):
        for appointment in self:
            if not appointment.start_at or not appointment.end_at:
                continue

            if appointment.end_at <= appointment.start_at:
                raise ValidationError(
                    _("Appointment end time must be after start time.")
                )

            expected_duration = (
                20
                if appointment.service_type == "consultation"
                else 60
            )

            actual_duration = (
                appointment.end_at - appointment.start_at
            ).total_seconds() / 60

            if actual_duration != expected_duration:
                raise ValidationError(
                    _("This appointment must be exactly %s minutes.")
                    % expected_duration
                )

    # ---------------------------------------------------------
    # CLINIC HOURS VALIDATION
    # ---------------------------------------------------------

    @api.constrains("start_at", "end_at")
    def _check_clinic_hours(self):
        clinic_tz = pytz.timezone(CLINIC_TIMEZONE)

        for appointment in self:
            if not appointment.start_at or not appointment.end_at:
                continue

            start_utc = pytz.UTC.localize(appointment.start_at)
            end_utc = pytz.UTC.localize(appointment.end_at)

            local_start = start_utc.astimezone(clinic_tz)
            local_end = end_utc.astimezone(clinic_tz)

            if local_start.date() != local_end.date():
                raise ValidationError(
                    _("An appointment cannot cross clinic-local dates.")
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
                        "Appointments must be between 9:00 AM and "
                        "8:00 PM Asia/Kolkata time."
                    )
                )

    # ---------------------------------------------------------
    # STAFF AND RESOURCE VALIDATION
    # ---------------------------------------------------------

    @api.constrains("state", "staff_user_id", "resource_id")
    def _check_staff_and_resource(self):
        for appointment in self:

            if appointment.state in BLOCKING_STATES:
                if not appointment.staff_user_id:
                    raise ValidationError(
                        _("An assigned staff member is required.")
                    )

                if not appointment.resource_id:
                    raise ValidationError(
                        _("A room/resource is required.")
                    )

            if appointment.resource_id:
                if not appointment.resource_id.active:
                    raise ValidationError(
                        _("The selected resource is inactive.")
                    )

                if appointment.resource_id.resource_type != "room":
                    raise ValidationError(
                        _("Appointments must use a room resource.")
                    )

    # ---------------------------------------------------------
    # EMERGENCY VALIDATION
    # ---------------------------------------------------------

    @api.constrains("is_emergency", "service_type")
    def _check_emergency_service(self):
        for appointment in self:
            if (
                appointment.is_emergency
                and appointment.service_type != "consultation"
            ):
                raise ValidationError(
                    _("Emergency walk-ins must be veterinary consultations.")
                )

    # ---------------------------------------------------------
    # OVERLAPPING APPOINTMENT VALIDATION
    # ---------------------------------------------------------

    @api.constrains(
        "start_at",
        "end_at",
        "staff_user_id",
        "resource_id",
        "state",
    )
    def _check_appointment_overlap(self):
        for appointment in self:

            if appointment.state not in BLOCKING_STATES:
                continue

            domain = [
                ("id", "!=", appointment.id),
                ("state", "in", BLOCKING_STATES),
                ("start_at", "<", appointment.end_at),
                ("end_at", ">", appointment.start_at),
            ]

            if appointment.staff_user_id:
                staff_domain = domain + [
                    (
                        "staff_user_id",
                        "=",
                        appointment.staff_user_id.id,
                    ),
                ]

                if self.search_count(staff_domain):
                    raise ValidationError(
                        _(
                            "This staff member already has an "
                            "overlapping appointment."
                        )
                    )

            if appointment.resource_id:
                resource_domain = domain + [
                    (
                        "resource_id",
                        "=",
                        appointment.resource_id.id,
                    ),
                ]

                if self.search_count(resource_domain):
                    raise ValidationError(
                        _(
                            "This room/resource is already booked "
                            "during this time."
                        )
                    )

    # ---------------------------------------------------------
    # WRITE AND STATUS TRANSITIONS
    # ---------------------------------------------------------

    def write(self, vals):

        scheduling_fields = {
            "pet_id",
            "service_type",
            "start_at",
            "end_at",
            "staff_user_id",
            "resource_id",
        }

        # Do not allow scheduling changes after check-in.
        if scheduling_fields.intersection(vals):
            for appointment in self:
                if appointment.state in (
                    "checked_in",
                    "in_progress",
                    "done",
                    "cancelled",
                ):
                    raise UserError(
                        _("This appointment can no longer be rescheduled.")
                    )

        # Allowed appointment status transitions.
        allowed_transitions = {
            "draft": {
                "confirmed",
                "cancelled",
                "checked_in",
            },
            "confirmed": {
                "checked_in",
                "cancelled",
            },
            "checked_in": {
                "in_progress",
                "cancelled",
            },
            "in_progress": {
                "done",
            },
            "done": set(),
            "cancelled": set(),
        }

        if "state" in vals:
            new_state = vals["state"]

            for appointment in self:

                if new_state == appointment.state:
                    continue

                allowed = allowed_transitions.get(
                    appointment.state,
                    set(),
                )

                if new_state not in allowed:
                    raise UserError(
                        _("This appointment status transition is not allowed.")
                    )

                # Direct draft-to-check-in is for emergency walk-ins only.
                if (
                    appointment.state == "draft"
                    and new_state == "checked_in"
                    and not appointment.is_emergency
                ):
                    raise UserError(
                        _(
                            "Only emergency walk-ins can be checked in "
                            "directly from Draft."
                        )
                    )

                # A checked-in appointment can only be cancelled
                # before its scheduled service start time.
                if (
                    appointment.state == "checked_in"
                    and new_state == "cancelled"
                ):
                    now = fields.Datetime.now()

                    if now >= appointment.start_at:
                        raise UserError(
                            _(
                                "A checked-in appointment cannot be "
                                "cancelled after its service has started."
                            )
                        )

        return super().write(vals)
