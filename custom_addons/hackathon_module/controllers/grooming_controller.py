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


class PawlyGroomingController(http.Controller):
    _allowed_fields = {
        "pet_id",
        "appointment_id",
        "service_type",
        "groomer_user_id",
        "start_at",
        "duration_minutes",
        "grooming_notes",
        "special_instructions",
    }

    def _response(self, payload, status=200):
        return request.make_json_response(payload, status=status)

    def _error(self, message, status=400):
        return self._response({"success": False, "message": message}, status)

    def _execute(self, callback, *args, **kwargs):
        try:
            return callback(*args, **kwargs)
        except AccessDenied:
            return self._error("Authentication is required.", 401)
        except AccessError:
            return self._error(
                "You are not allowed to access grooming records.", 403
            )
        except MissingError:
            return self._error("Grooming record not found.", 404)
        except ValidationError as error:
            return self._error(str(error), 400)
        except UserError as error:
            return self._error(str(error), 409)
        except (ValueError, TypeError) as error:
            return self._error(str(error), 400)
        except Exception:
            return self._error(
                "The grooming request could not be completed.", 500
            )

    def _json_body(self, allowed_fields=None):
        try:
            data = request.get_json_data()
        except BadRequest:
            return None, self._error(
                "Request body must contain valid JSON.", 400
            )

        if not isinstance(data, dict):
            return None, self._error(
                "Request body must be a JSON object.", 400
            )

        allowed_fields = (
            self._allowed_fields if allowed_fields is None else allowed_fields
        )
        unknown_fields = set(data) - allowed_fields
        if unknown_fields:
            return None, self._error(
                "Unsupported grooming field(s): %s."
                % ", ".join(sorted(unknown_fields)),
                400,
            )

        return data, None

    def _parse_id(self, value, field_name):
        if isinstance(value, bool):
            raise ValueError("%s must be a positive integer." % field_name)
        try:
            result = int(value)
        except (TypeError, ValueError):
            raise ValueError("%s must be a positive integer." % field_name)
        if result <= 0 or str(result) != str(value).strip():
            raise ValueError("%s must be a positive integer." % field_name)
        return result

    def _parse_datetime(self, value, field_name):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(
                "%s must use YYYY-MM-DD HH:MM:SS format." % field_name
            )
        try:
            parsed = fields.Datetime.to_datetime(value)
        except (TypeError, ValueError):
            parsed = None
        if not parsed or fields.Datetime.to_string(parsed) != value:
            raise ValueError(
                "%s must use YYYY-MM-DD HH:MM:SS format." % field_name
            )
        return parsed

    def _selection_values(self, field_name):
        selection = request.env["pawly.grooming"]._fields[
            field_name
        ].selection
        return {value for value, _label in selection}

    def _validate_payload(self, data, partial=False):
        if not partial:
            missing = {"pet_id", "service_type", "start_at"} - set(data)
            if missing:
                raise ValueError(
                    "Required field(s): %s." % ", ".join(sorted(missing))
                )

        values = {}
        relations = (
            ("pet_id", "pawly.pet", "Pet"),
            ("appointment_id", "pawly.appointment", "Appointment"),
            ("groomer_user_id", "res.users", "Groomer"),
        )
        for field_name, model_name, label in relations:
            if field_name not in data:
                continue
            raw_id = data[field_name]
            if field_name != "pet_id" and raw_id in (None, False, ""):
                values[field_name] = False
                continue
            record_id = self._parse_id(raw_id, field_name)
            record = request.env[model_name].search(
                [("id", "=", record_id)], limit=1
            )
            if not record:
                raise ValueError("Selected %s does not exist." % label.lower())
            values[field_name] = record.id

        if "service_type" in data:
            service_type = data["service_type"]
            if service_type not in self._selection_values("service_type"):
                raise ValueError("Invalid grooming service_type.")
            values["service_type"] = service_type

        if "start_at" in data:
            values["start_at"] = self._parse_datetime(
                data["start_at"], "start_at"
            )

        if "duration_minutes" in data:
            raw_duration = data["duration_minutes"]
            if isinstance(raw_duration, bool):
                raise ValueError("duration_minutes must be an integer.")
            try:
                duration = int(raw_duration)
            except (TypeError, ValueError):
                raise ValueError("duration_minutes must be an integer.")
            if str(duration) != str(raw_duration).strip():
                raise ValueError("duration_minutes must be an integer.")
            values["duration_minutes"] = duration

        for field_name in ("grooming_notes", "special_instructions"):
            if field_name not in data:
                continue
            value = data[field_name]
            if value is None or value is False:
                values[field_name] = False
            elif not isinstance(value, str):
                raise ValueError("%s must be text." % field_name)
            else:
                values[field_name] = value.strip() or False

        return values, None

    def _grooming_data(self, grooming):
        return {
            "id": grooming.id,
            "name": grooming.name or "",
            "pet": {
                "id": grooming.pet_id.id,
                "name": grooming.pet_id.name or "",
            },
            "appointment": (
                {
                    "id": grooming.appointment_id.id,
                    "name": grooming.appointment_id.name,
                }
                if grooming.appointment_id
                else None
            ),
            "service_type": grooming.service_type,
            "groomer": (
                {
                    "id": grooming.groomer_user_id.id,
                    "name": grooming.groomer_user_id.name or "",
                }
                if grooming.groomer_user_id
                else None
            ),
            "start_at": (
                fields.Datetime.to_string(grooming.start_at)
                if grooming.start_at
                else None
            ),
            "duration_minutes": grooming.duration_minutes,
            "end_at": (
                fields.Datetime.to_string(grooming.end_at)
                if grooming.end_at
                else None
            ),
            "grooming_notes": grooming.grooming_notes or "",
            "special_instructions": grooming.special_instructions or "",
            "state": grooming.state,
            "actual_start_at": (
                fields.Datetime.to_string(grooming.actual_start_at)
                if grooming.actual_start_at
                else None
            ),
            "actual_end_at": (
                fields.Datetime.to_string(grooming.actual_end_at)
                if grooming.actual_end_at
                else None
            ),
        }

    def _list_groomings(
        self,
        search=None,
        pet_id=None,
        appointment_id=None,
        groomer_user_id=None,
        service_type=None,
        state=None,
        limit=None,
        offset=None,
    ):
        try:
            page_size = int(limit) if limit is not None else 50
            page_offset = int(offset) if offset is not None else 0
        except (TypeError, ValueError):
            raise ValueError("limit and offset must be integers.")
        if not 1 <= page_size <= 100:
            raise ValueError("limit must be between 1 and 100.")
        if page_offset < 0:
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
                    ("groomer_user_id.name", "ilike", search),
                ]

        for field_name, value in (
            ("pet_id", pet_id),
            ("appointment_id", appointment_id),
            ("groomer_user_id", groomer_user_id),
        ):
            if value not in (None, ""):
                domain.append(
                    (field_name, "=", self._parse_id(value, field_name))
                )

        if service_type not in (None, ""):
            if service_type not in self._selection_values("service_type"):
                raise ValueError("Invalid grooming service_type filter.")
            domain.append(("service_type", "=", service_type))

        if state not in (None, ""):
            if state not in self._selection_values("state"):
                raise ValueError("Invalid grooming state filter.")
            domain.append(("state", "=", state))

        model = request.env["pawly.grooming"]
        count = model.search_count(domain)
        records = model.search(
            domain,
            order="start_at desc, id desc",
            limit=page_size,
            offset=page_offset,
        )
        return self._response({
            "success": True,
            "count": count,
            "limit": page_size,
            "offset": page_offset,
            "groomings": [self._grooming_data(row) for row in records],
        })

    @http.route(
        "/api/pawly/groomings",
        type="http",
        auth="user",
        methods=["GET"],
    )
    def get_groomings(self, **kwargs):
        return self._execute(self._list_groomings, **kwargs)

    def _get_grooming(self, grooming_id):
        record = request.env["pawly.grooming"].search(
            [("id", "=", grooming_id)], limit=1
        )
        if not record:
            return self._error("Grooming record not found.", 404)
        return self._response({
            "success": True,
            "grooming": self._grooming_data(record),
        })

    @http.route(
        "/api/pawly/groomings/<int:grooming_id>",
        type="http",
        auth="user",
        methods=["GET"],
    )
    def get_grooming(self, grooming_id, **kwargs):
        return self._execute(self._get_grooming, grooming_id)

    def _create_grooming(self, data):
        values, error = self._validate_payload(data)
        if error:
            return error
        record = request.env["pawly.grooming"].create(values)
        return self._response({
            "success": True,
            "message": "Grooming booking created successfully.",
            "grooming": self._grooming_data(record),
        }, status=201)

    @http.route(
        "/api/pawly/groomings",
        type="http",
        auth="user",
        methods=["POST"],
        csrf=False,
    )
    def create_grooming(self, **kwargs):
        data, error = self._json_body()
        if error:
            return error
        return self._execute(self._create_grooming, data)

    def _update_grooming(self, grooming_id, data):
        record = request.env["pawly.grooming"].search(
            [("id", "=", grooming_id)], limit=1
        )
        if not record:
            return self._error("Grooming record not found.", 404)
        if not data:
            return self._error(
                "At least one grooming field is required.", 400
            )
        values, error = self._validate_payload(data, partial=True)
        if error:
            return error
        record.write(values)
        return self._response({
            "success": True,
            "message": "Grooming booking updated successfully.",
            "grooming": self._grooming_data(record),
        })

    @http.route(
        "/api/pawly/groomings/<int:grooming_id>",
        type="http",
        auth="user",
        methods=["PUT"],
        csrf=False,
    )
    def update_grooming(self, grooming_id, **kwargs):
        data, error = self._json_body()
        if error:
            return error
        return self._execute(self._update_grooming, grooming_id, data)

    def _change_grooming_state(self, grooming_id, data):
        if set(data) != {"state"}:
            return self._error(
                "Request body must contain only the state field.", 400
            )
        if data["state"] not in self._selection_values("state"):
            return self._error("Invalid grooming state.", 400)

        record = request.env["pawly.grooming"].search(
            [("id", "=", grooming_id)], limit=1
        )
        if not record:
            return self._error("Grooming record not found.", 404)
        record.write({"state": data["state"]})
        return self._response({
            "success": True,
            "message": "Grooming status updated successfully.",
            "grooming": self._grooming_data(record),
        })

    @http.route(
        "/api/pawly/groomings/<int:grooming_id>/state",
        type="http",
        auth="user",
        methods=["PUT"],
        csrf=False,
    )
    def change_grooming_state(self, grooming_id, **kwargs):
        data, error = self._json_body(allowed_fields={"state"})
        if error:
            return error
        return self._execute(
            self._change_grooming_state,
            grooming_id,
            data,
        )

    def _cancel_grooming(self, grooming_id):
        record = request.env["pawly.grooming"].search(
            [("id", "=", grooming_id)], limit=1
        )
        if not record:
            return self._error("Grooming record not found.", 404)
        if record.state == "cancelled":
            return self._error("Grooming booking is already cancelled.", 409)
        record.write({"state": "cancelled"})
        return self._response({
            "success": True,
            "message": "Grooming booking cancelled successfully.",
        })

    @http.route(
        "/api/pawly/groomings/<int:grooming_id>",
        type="http",
        auth="user",
        methods=["DELETE"],
        csrf=False,
    )
    def cancel_grooming(self, grooming_id, **kwargs):
        return self._execute(self._cancel_grooming, grooming_id)
