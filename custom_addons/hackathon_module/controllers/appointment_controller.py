from odoo import fields, http
from odoo.exceptions import (
    AccessDenied,
    AccessError,
    MissingError,
    UserError,
    ValidationError,
)
from odoo.http import request
from werkzeug.exceptions import BadRequest


class PawlyAppointmentController(http.Controller):

    _allowed_fields = {
        "pet_id",
        "service_type",
        "start_at",
        "end_at",
        "staff_user_id",
        "resource_id",
        "is_emergency",
        "reason",
        "internal_note",
    }

    def _response(self, payload, status=200):
        return request.make_json_response(payload, status=status)

    def _error(self, message, status=400):
        return self._response(
            {"success": False, "message": message},
            status,
        )

    def _execute(self, callback, *args, **kwargs):
        try:
            return callback(*args, **kwargs)
        except AccessDenied:
            return self._error("Authentication is required.", 401)
        except AccessError:
            return self._error(
                "You are not allowed to access appointment records.",
                403,
            )
        except MissingError:
            return self._error("Appointment not found.", 404)
        except (ValidationError, UserError, ValueError, TypeError) as error:
            return self._error(str(error), 400)
        except Exception:
            return self._error(
                "The appointment request could not be completed.",
                500,
            )

    # ---------------------------------------------------------
    # JSON BODY
    # ---------------------------------------------------------

    def _json_body(self, allowed_fields=None):
        try:
            data = request.get_json_data()
        except BadRequest:
            return None, self._error(
                "Request body must contain valid JSON.",
                400,
            )

        if not isinstance(data, dict):
            return None, self._error(
                "Request body must be a JSON object.",
                400,
            )

        allowed_fields = (
            self._allowed_fields
            if allowed_fields is None
            else allowed_fields
        )
        unknown_fields = set(data) - allowed_fields

        if unknown_fields:
            return None, self._error(
                "Unsupported appointment field(s): %s."
                % ", ".join(sorted(unknown_fields)),
                400,
            )

        return data, None

    # ---------------------------------------------------------
    # VALIDATION HELPERS
    # ---------------------------------------------------------

    def _parse_positive_id(self, value, field_name):
        if isinstance(value, bool):
            raise ValueError(
                "%s must be a positive integer." % field_name
            )

        try:
            record_id = int(value)
        except (TypeError, ValueError):
            raise ValueError(
                "%s must be a positive integer." % field_name
            )

        if record_id <= 0 or str(record_id) != str(value).strip():
            raise ValueError(
                "%s must be a positive integer." % field_name
            )

        return record_id

    def _parse_bool(self, value, field_name):
        if isinstance(value, bool):
            return value

        if isinstance(value, str):
            normalized = value.strip().lower()

            if normalized in {"true", "1"}:
                return True

            if normalized in {"false", "0"}:
                return False

        raise ValueError(
            "%s must be true or false." % field_name
        )

    def _parse_datetime(self, value, field_name):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(
                "%s must use YYYY-MM-DD HH:MM:SS format."
                % field_name
            )

        try:
            parsed = fields.Datetime.to_datetime(value)
        except (TypeError, ValueError):
            parsed = None

        if not parsed or fields.Datetime.to_string(parsed) != value:
            raise ValueError(
                "%s must use YYYY-MM-DD HH:MM:SS format."
                % field_name
            )

        return parsed

    def _selection_values(self, field_name):
        selection = request.env["pawly.appointment"]._fields[
            field_name
        ].selection

        return {value for value, _label in selection}

    # ---------------------------------------------------------
    # PAYLOAD VALIDATION
    # ---------------------------------------------------------

    def _validate_payload(self, data, partial=False):

        if not partial:
            required_fields = {
                "pet_id",
                "service_type",
                "start_at",
                "end_at",
            }

            missing_fields = required_fields - set(data)

            if missing_fields:
                raise ValueError(
                    "Required field(s): %s."
                    % ", ".join(sorted(missing_fields))
                )

        values = {}

        if "pet_id" in data:
            pet_id = self._parse_positive_id(
                data["pet_id"], "pet_id"
            )

            pet = request.env["pawly.pet"].search(
                [
                    ("id", "=", pet_id),
                    ("active", "=", True),
                ],
                limit=1,
            )

            if not pet:
                raise ValueError(
                    "Selected pet does not exist or is archived."
                )

            values["pet_id"] = pet.id

        if "service_type" in data:
            service_type = data["service_type"]

            if service_type not in {"consultation", "grooming"}:
                raise ValueError(
                    "service_type must be consultation or grooming."
                )

            values["service_type"] = service_type

        for field_name in ("start_at", "end_at"):
            if field_name in data:
                values[field_name] = self._parse_datetime(
                    data[field_name],
                    field_name,
                )

        if "staff_user_id" in data:
            staff_id = data["staff_user_id"]

            if staff_id in (None, False, ""):
                values["staff_user_id"] = False
            else:
                staff_id = self._parse_positive_id(
                    staff_id, "staff_user_id"
                )

                staff = request.env["res.users"].search(
                    [("id", "=", staff_id)],
                    limit=1,
                )

                if not staff:
                    raise ValueError(
                        "Selected staff member does not exist."
                    )

                values["staff_user_id"] = staff.id

        if "resource_id" in data:
            resource_id = data["resource_id"]

            if resource_id in (None, False, ""):
                values["resource_id"] = False
            else:
                resource_id = self._parse_positive_id(
                    resource_id, "resource_id"
                )

                resource = request.env[
                    "pawly.service.resource"
                ].search(
                    [
                        ("id", "=", resource_id),
                        ("active", "=", True),
                        ("resource_type", "=", "room"),
                    ],
                    limit=1,
                )

                if not resource:
                    raise ValueError(
                        "Selected active room resource does not exist."
                    )

                values["resource_id"] = resource.id

        if "is_emergency" in data:
            values["is_emergency"] = self._parse_bool(
                data["is_emergency"],
                "is_emergency",
            )

        for field_name in ("reason", "internal_note"):
            if field_name in data:
                value = data[field_name]

                if value in (None, False):
                    values[field_name] = False
                elif not isinstance(value, str):
                    raise ValueError(
                        "%s must be text." % field_name
                    )
                else:
                    values[field_name] = value.strip() or False

        return values, None

    # ---------------------------------------------------------
    # RESPONSE DATA
    # ---------------------------------------------------------

    def _appointment_data(self, appointment):

        return {
            "id": appointment.id,
            "name": appointment.name,
            "pet": {
                "id": appointment.pet_id.id,
                "name": appointment.pet_id.name or "",
            },
            "owner": {
                "id": appointment.owner_id.id,
                "name": appointment.owner_id.name or "",
            },
            "service_type": appointment.service_type,
            "start_at": (
                fields.Datetime.to_string(appointment.start_at)
                if appointment.start_at else None
            ),
            "end_at": (
                fields.Datetime.to_string(appointment.end_at)
                if appointment.end_at else None
            ),
            "staff": (
                {
                    "id": appointment.staff_user_id.id,
                    "name": appointment.staff_user_id.name,
                }
                if appointment.staff_user_id else None
            ),
            "resource": (
                {
                    "id": appointment.resource_id.id,
                    "name": appointment.resource_id.name,
                    "resource_type": appointment.resource_id.resource_type,
                }
                if appointment.resource_id else None
            ),
            "is_emergency": appointment.is_emergency,
            "state": appointment.state,
            "reason": appointment.reason or "",
            "internal_note": appointment.internal_note or "",
        }

    # ---------------------------------------------------------
    # GET APPOINTMENT LIST
    # ---------------------------------------------------------

    def _list_appointments(
        self,
        search=None,
        pet_id=None,
        service_type=None,
        state=None,
        staff_user_id=None,
        limit=None,
        offset=None,
    ):

        try:
            parsed_limit = int(limit) if limit is not None else 50
            parsed_offset = int(offset) if offset is not None else 0
        except (TypeError, ValueError):
            raise ValueError("limit and offset must be integers.")

        if parsed_limit < 1 or parsed_limit > 100:
            raise ValueError("limit must be between 1 and 100.")

        if parsed_offset < 0:
            raise ValueError("offset cannot be negative.")

        domain = []

        if search:
            if not isinstance(search, str):
                raise ValueError("search must be text.")

            search = search.strip()

            if search:
                domain += [
                    "|", "|",
                    ("name", "ilike", search),
                    ("pet_id.name", "ilike", search),
                    ("owner_id.name", "ilike", search),
                ]

        if pet_id not in (None, ""):
            domain.append(
                (
                    "pet_id",
                    "=",
                    self._parse_positive_id(pet_id, "pet_id"),
                )
            )

        if service_type not in (None, ""):
            if service_type not in {"consultation", "grooming"}:
                raise ValueError("Invalid service_type filter.")

            domain.append(("service_type", "=", service_type))

        if state not in (None, ""):
            if state not in self._selection_values("state"):
                raise ValueError("Invalid appointment state filter.")

            domain.append(("state", "=", state))

        if staff_user_id not in (None, ""):
            domain.append(
                (
                    "staff_user_id",
                    "=",
                    self._parse_positive_id(
                        staff_user_id,
                        "staff_user_id",
                    ),
                )
            )

        appointments_model = request.env["pawly.appointment"]

        count = appointments_model.search_count(domain)

        appointments = appointments_model.search(
            domain,
            order="start_at desc, id desc",
            limit=parsed_limit,
            offset=parsed_offset,
        )

        return self._response({
            "success": True,
            "count": count,
            "limit": parsed_limit,
            "offset": parsed_offset,
            "appointments": [
                self._appointment_data(appointment)
                for appointment in appointments
            ],
        })

    @http.route(
        "/api/pawly/appointments",
        type="http",
        auth="user",
        methods=["GET"],
    )
    def get_appointments(
        self,
        search=None,
        pet_id=None,
        service_type=None,
        state=None,
        staff_user_id=None,
        limit=None,
        offset=None,
        **kwargs,
    ):
        return self._execute(
            self._list_appointments,
            search=search,
            pet_id=pet_id,
            service_type=service_type,
            state=state,
            staff_user_id=staff_user_id,
            limit=limit,
            offset=offset,
        )

    # ---------------------------------------------------------
    # GET APPOINTMENT DETAIL
    # ---------------------------------------------------------

    def _get_appointment(self, appointment_id):

        appointment = request.env["pawly.appointment"].search(
            [("id", "=", appointment_id)],
            limit=1,
        )

        if not appointment:
            return self._error("Appointment not found.", 404)

        return self._response({
            "success": True,
            "appointment": self._appointment_data(appointment),
        })

    @http.route(
        "/api/pawly/appointments/<int:appointment_id>",
        type="http",
        auth="user",
        methods=["GET"],
    )
    def get_appointment(self, appointment_id, **kwargs):
        return self._execute(
            self._get_appointment,
            appointment_id,
        )

    # ---------------------------------------------------------
    # CREATE APPOINTMENT
    # ---------------------------------------------------------

    def _create_appointment(self, data):

        values, error = self._validate_payload(data)

        if error:
            return error

        appointment = request.env["pawly.appointment"].create(values)

        return self._response({
            "success": True,
            "message": "Appointment created successfully.",
            "appointment": self._appointment_data(appointment),
        }, status=201)

    @http.route(
        "/api/pawly/appointments",
        type="http",
        auth="user",
        methods=["POST"],
        csrf=False,
    )
    def create_appointment(self, **kwargs):

        data, error = self._json_body()

        if error:
            return error

        return self._execute(
            self._create_appointment,
            data,
        )

    # ---------------------------------------------------------
    # UPDATE / RESCHEDULE APPOINTMENT
    # ---------------------------------------------------------

    def _update_appointment(self, appointment_id, data):

        appointment = request.env["pawly.appointment"].search(
            [("id", "=", appointment_id)],
            limit=1,
        )

        if not appointment:
            return self._error("Appointment not found.", 404)

        if not data:
            return self._error(
                "At least one appointment field is required.",
                400,
            )

        values, error = self._validate_payload(
            data,
            partial=True,
        )

        if error:
            return error

        appointment.write(values)

        return self._response({
            "success": True,
            "message": "Appointment updated successfully.",
            "appointment": self._appointment_data(appointment),
        })

    @http.route(
        "/api/pawly/appointments/<int:appointment_id>",
        type="http",
        auth="user",
        methods=["PUT"],
        csrf=False,
    )
    def update_appointment(self, appointment_id, **kwargs):

        data, error = self._json_body()

        if error:
            return error

        return self._execute(
            self._update_appointment,
            appointment_id,
            data,
        )

    # ---------------------------------------------------------
    # CHANGE APPOINTMENT STATUS
    # ---------------------------------------------------------

    def _change_state(self, appointment_id, data):

        if set(data) != {"state"}:
            return self._error(
                "Request body must contain only the state field.",
                400,
            )

        new_state = data["state"]

        allowed_states = self._selection_values("state")

        if new_state not in allowed_states:
            return self._error(
                "Invalid appointment state.",
                400,
            )

        appointment = request.env["pawly.appointment"].search(
            [("id", "=", appointment_id)],
            limit=1,
        )

        if not appointment:
            return self._error("Appointment not found.", 404)

        appointment.write({"state": new_state})

        return self._response({
            "success": True,
            "message": "Appointment status updated successfully.",
            "appointment": self._appointment_data(appointment),
        })

    @http.route(
        "/api/pawly/appointment-state/<int:appointment_id>",
        type="http",
        auth="user",
        methods=["PUT"],
        csrf=False,
    )
    def change_appointment_state(self, appointment_id, **kwargs):

        data, error = self._json_body(allowed_fields={"state"})

        if error:
            return error

        return self._execute(
            self._change_state,
            appointment_id,
            data,
        )

    # ---------------------------------------------------------
    # CANCEL APPOINTMENT
    # ---------------------------------------------------------

    def _cancel_appointment(self, appointment_id):

        appointment = request.env["pawly.appointment"].search(
            [("id", "=", appointment_id)],
            limit=1,
        )

        if not appointment:
            return self._error("Appointment not found.", 404)

        if appointment.state == "cancelled":
            return self._error(
                "Appointment is already cancelled.",
                400,
            )

        appointment.write({"state": "cancelled"})

        return self._response({
            "success": True,
            "message": "Appointment cancelled successfully.",
        })

    @http.route(
        "/api/pawly/appointments/<int:appointment_id>",
        type="http",
        auth="user",
        methods=["DELETE"],
        csrf=False,
    )
    def cancel_appointment(self, appointment_id, **kwargs):

        return self._execute(
            self._cancel_appointment,
            appointment_id,
        )
