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


class PawlyConsultationController(http.Controller):
    _allowed_fields = {
        "appointment_id",
        "pet_id",
        "vet_user_id",
        "consulted_at",
        "symptoms",
        "diagnosis",
        "treatment_notes",
        "follow_up_at",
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
                "You are not allowed to access consultation records.", 403
            )
        except MissingError:
            return self._error("Consultation not found.", 404)
        except ValidationError as error:
            return self._error(str(error), 400)
        except UserError as error:
            return self._error(str(error), 409)
        except (ValueError, TypeError) as error:
            return self._error(str(error), 400)
        except Exception:
            return self._error(
                "The consultation request could not be completed.", 500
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
                "Unsupported consultation field(s): %s."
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
        selection = request.env["pawly.consultation"]._fields[
            field_name
        ].selection
        return {value for value, _label in selection}

    def _validate_payload(self, data, partial=False):
        if not partial:
            missing = {"pet_id", "vet_user_id"} - set(data)
            if missing:
                raise ValueError(
                    "Required field(s): %s." % ", ".join(sorted(missing))
                )

        values = {}
        relations = (
            ("pet_id", "pawly.pet", "Pet"),
            ("appointment_id", "pawly.appointment", "Appointment"),
            ("vet_user_id", "res.users", "Veterinarian"),
        )
        for field_name, model_name, label in relations:
            if field_name not in data:
                continue
            raw_id = data[field_name]
            if field_name == "appointment_id" and raw_id in (None, False, ""):
                values[field_name] = False
                continue
            record_id = self._parse_id(raw_id, field_name)
            record = request.env[model_name].search(
                [("id", "=", record_id)], limit=1
            )
            if not record:
                raise ValueError("Selected %s does not exist." % label.lower())
            values[field_name] = record.id

        for field_name in ("consulted_at", "follow_up_at"):
            if field_name not in data:
                continue
            raw_value = data[field_name]
            values[field_name] = (
                False
                if raw_value in (None, False, "")
                else self._parse_datetime(raw_value, field_name)
            )

        for field_name in ("symptoms", "diagnosis", "treatment_notes"):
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

    def _consultation_data(self, consultation):
        return {
            "id": consultation.id,
            "appointment": (
                {
                    "id": consultation.appointment_id.id,
                    "name": consultation.appointment_id.name,
                }
                if consultation.appointment_id
                else None
            ),
            "pet": {
                "id": consultation.pet_id.id,
                "name": consultation.pet_id.name or "",
            },
            "veterinarian": {
                "id": consultation.vet_user_id.id,
                "name": consultation.vet_user_id.name or "",
            },
            "consulted_at": (
                fields.Datetime.to_string(consultation.consulted_at)
                if consultation.consulted_at
                else None
            ),
            "symptoms": consultation.symptoms or "",
            "diagnosis": consultation.diagnosis or "",
            "treatment_notes": consultation.treatment_notes or "",
            "follow_up_at": (
                fields.Datetime.to_string(consultation.follow_up_at)
                if consultation.follow_up_at
                else None
            ),
            "state": consultation.state,
        }

    def _list_consultations(
        self,
        search=None,
        pet_id=None,
        appointment_id=None,
        vet_user_id=None,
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
                    ("pet_id.name", "ilike", search),
                    ("vet_user_id.name", "ilike", search),
                    ("diagnosis", "ilike", search),
                ]

        for field_name, value in (
            ("pet_id", pet_id),
            ("appointment_id", appointment_id),
            ("vet_user_id", vet_user_id),
        ):
            if value not in (None, ""):
                domain.append(
                    (field_name, "=", self._parse_id(value, field_name))
                )

        if state not in (None, ""):
            if state not in self._selection_values("state"):
                raise ValueError("Invalid consultation state filter.")
            domain.append(("state", "=", state))

        model = request.env["pawly.consultation"]
        count = model.search_count(domain)
        records = model.search(
            domain,
            order="consulted_at desc, id desc",
            limit=page_size,
            offset=page_offset,
        )
        return self._response({
            "success": True,
            "count": count,
            "limit": page_size,
            "offset": page_offset,
            "consultations": [self._consultation_data(row) for row in records],
        })

    @http.route(
        "/api/pawly/consultations",
        type="http",
        auth="user",
        methods=["GET"],
    )
    def get_consultations(self, **kwargs):
        return self._execute(self._list_consultations, **kwargs)

    def _get_consultation(self, consultation_id):
        record = request.env["pawly.consultation"].search(
            [("id", "=", consultation_id)], limit=1
        )
        if not record:
            return self._error("Consultation not found.", 404)
        return self._response({
            "success": True,
            "consultation": self._consultation_data(record),
        })

    @http.route(
        "/api/pawly/consultations/<int:consultation_id>",
        type="http",
        auth="user",
        methods=["GET"],
    )
    def get_consultation(self, consultation_id, **kwargs):
        return self._execute(self._get_consultation, consultation_id)

    def _create_consultation(self, data):
        values, error = self._validate_payload(data)
        if error:
            return error
        record = request.env["pawly.consultation"].create(values)
        return self._response({
            "success": True,
            "message": "Consultation created successfully.",
            "consultation": self._consultation_data(record),
        }, status=201)

    @http.route(
        "/api/pawly/consultations",
        type="http",
        auth="user",
        methods=["POST"],
        csrf=False,
    )
    def create_consultation(self, **kwargs):
        data, error = self._json_body()
        if error:
            return error
        return self._execute(self._create_consultation, data)

    def _update_consultation(self, consultation_id, data):
        record = request.env["pawly.consultation"].search(
            [("id", "=", consultation_id)], limit=1
        )
        if not record:
            return self._error("Consultation not found.", 404)
        if not data:
            return self._error(
                "At least one consultation field is required.", 400
            )
        values, error = self._validate_payload(data, partial=True)
        if error:
            return error
        record.write(values)
        return self._response({
            "success": True,
            "message": "Consultation updated successfully.",
            "consultation": self._consultation_data(record),
        })

    @http.route(
        "/api/pawly/consultations/<int:consultation_id>",
        type="http",
        auth="user",
        methods=["PUT"],
        csrf=False,
    )
    def update_consultation(self, consultation_id, **kwargs):
        data, error = self._json_body()
        if error:
            return error
        return self._execute(self._update_consultation, consultation_id, data)

    def _change_consultation_state(self, consultation_id, data):
        if set(data) != {"state"}:
            return self._error(
                "Request body must contain only the state field.", 400
            )
        if data["state"] not in self._selection_values("state"):
            return self._error("Invalid consultation state.", 400)

        record = request.env["pawly.consultation"].search(
            [("id", "=", consultation_id)], limit=1
        )
        if not record:
            return self._error("Consultation not found.", 404)
        record.write({"state": data["state"]})
        return self._response({
            "success": True,
            "message": "Consultation status updated successfully.",
            "consultation": self._consultation_data(record),
        })

    @http.route(
        "/api/pawly/consultations/<int:consultation_id>/state",
        type="http",
        auth="user",
        methods=["PUT"],
        csrf=False,
    )
    def change_consultation_state(self, consultation_id, **kwargs):
        data, error = self._json_body(allowed_fields={"state"})
        if error:
            return error
        return self._execute(
            self._change_consultation_state,
            consultation_id,
            data,
        )

    def _cancel_consultation(self, consultation_id):
        record = request.env["pawly.consultation"].search(
            [("id", "=", consultation_id)], limit=1
        )
        if not record:
            return self._error("Consultation not found.", 404)
        if record.state == "cancelled":
            return self._error("Consultation is already cancelled.", 409)
        if record.state == "done":
            return self._error(
                "Completed consultations cannot be cancelled or deleted.", 409
            )
        record.write({"state": "cancelled"})
        return self._response({
            "success": True,
            "message": "Consultation cancelled successfully.",
        })

    @http.route(
        "/api/pawly/consultations/<int:consultation_id>",
        type="http",
        auth="user",
        methods=["DELETE"],
        csrf=False,
    )
    def cancel_consultation(self, consultation_id, **kwargs):
        return self._execute(self._cancel_consultation, consultation_id)
