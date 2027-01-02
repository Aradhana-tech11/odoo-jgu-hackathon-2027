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


class PawlyPetController(http.Controller):
    _allowed_fields = {
        "name",
        "owner_id",
        "species",
        "breed",
        "date_of_birth",
        "sex",
        "microchip",
        "is_anxious",
        "is_reactive",
        "notes",
    }

    def _response(self, payload, status=200):
        return request.make_json_response(payload, status=status)

    def _error(self, message, status=400):
        return self._response(
            {"success": False, "message": message}, status
        )

    def _execute(self, callback, *args, **kwargs):
        try:
            return callback(*args, **kwargs)
        except AccessDenied:
            return self._error("Authentication is required.", 401)
        except AccessError:
            return self._error(
                "You are not allowed to access pet records.", 403
            )
        except MissingError:
            return self._error("Pet not found.", 404)
        except (ValidationError, UserError, ValueError, TypeError) as error:
            return self._error(str(error), 400)
        except Exception:
            return self._error(
                "The pet request could not be completed.", 500
            )

    def _json_body(self):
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

        unknown_fields = set(data) - self._allowed_fields
        if unknown_fields:
            return None, self._error(
                "Unsupported pet field(s): %s."
                % ", ".join(sorted(unknown_fields)),
                400,
            )

        return data, None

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

    def _parse_date(self, value):
        if value in (None, False, ""):
            return False

        if not isinstance(value, str):
            raise ValueError(
                "date_of_birth must use YYYY-MM-DD format."
            )

        try:
            parsed = fields.Date.to_date(value)
        except (TypeError, ValueError):
            parsed = None

        if not parsed or parsed.isoformat() != value:
            raise ValueError(
                "date_of_birth must use YYYY-MM-DD format."
            )

        return parsed

    def _selection_values(self, field_name):
        selection = request.env["pawly.pet"]._fields[
            field_name
        ].selection
        return {value for value, _label in selection}

    def _validate_payload(self, data, partial=False, pet_id=None):
        if not partial:
            missing_fields = {
                "name", "owner_id", "species"
            } - set(data)

            if missing_fields:
                raise ValueError(
                    "Required field(s): %s."
                    % ", ".join(sorted(missing_fields))
                )

        values = {}

        if "name" in data:
            name = data["name"]
            if not isinstance(name, str) or not name.strip():
                raise ValueError(
                    "Pet name is required and cannot be empty."
                )
            values["name"] = name.strip()

        if "owner_id" in data:
            owner_id = self._parse_positive_id(
                data["owner_id"], "owner_id"
            )
            owner = request.env["res.partner"].search(
                [
                    ("id", "=", owner_id),
                    ("pawly_is_customer", "=", True),
                ],
                limit=1,
            )

            if not owner:
                raise ValueError(
                    "Owner must be a registered Pawly customer."
                )

            values["owner_id"] = owner.id

        if "species" in data:
            species = data["species"]
            allowed_species = self._selection_values("species")

            if (
                not isinstance(species, str)
                or species not in allowed_species
            ):
                raise ValueError(
                    "species must be one of: %s."
                    % ", ".join(sorted(allowed_species))
                )

            values["species"] = species

        if "sex" in data:
            sex = data["sex"]
            allowed_sexes = self._selection_values("sex")

            if (
                not isinstance(sex, str)
                or sex not in allowed_sexes
            ):
                raise ValueError(
                    "sex must be one of: %s."
                    % ", ".join(sorted(allowed_sexes))
                )

            values["sex"] = sex

        for field_name in ("breed", "microchip", "notes"):
            if field_name not in data:
                continue

            value = data[field_name]

            if value is None or value is False:
                values[field_name] = False
            elif not isinstance(value, str):
                raise ValueError(
                    "%s must be text." % field_name
                )
            else:
                values[field_name] = value.strip() or False

        if "date_of_birth" in data:
            values["date_of_birth"] = self._parse_date(
                data["date_of_birth"]
            )

        for field_name in ("is_anxious", "is_reactive"):
            if field_name in data:
                values[field_name] = self._parse_bool(
                    data[field_name], field_name
                )

        microchip = values.get("microchip")

        if microchip:
            duplicate_domain = [
                ("microchip", "=", microchip)
            ]

            if pet_id:
                duplicate_domain.append(("id", "!=", pet_id))

            duplicate = request.env["pawly.pet"].with_context(
                active_test=False
            ).search(duplicate_domain, limit=1)

            if duplicate:
                return None, self._error(
                    "This microchip number is already registered.",
                    409,
                )

        return values, None

    def _pet_data(self, pet, include_notes=True):
        values = {
            "id": pet.id,
            "name": pet.name or "",
            "owner": {
                "id": pet.owner_id.id,
                "name": pet.owner_id.name or "",
            },
            "species": pet.species,
            "breed": pet.breed or "",
            "date_of_birth": (
                fields.Date.to_string(pet.date_of_birth)
                if pet.date_of_birth else None
            ),
            "sex": pet.sex or "unknown",
            "microchip": pet.microchip or "",
            "is_anxious": pet.is_anxious,
            "is_reactive": pet.is_reactive,
            "active": pet.active,
        }

        if include_notes:
            values["notes"] = pet.notes or ""

        return values

    def _parse_limit_offset(self, limit, offset):
        try:
            parsed_limit = int(limit) if limit is not None else 50
            parsed_offset = int(offset) if offset is not None else 0
        except (TypeError, ValueError):
            raise ValueError(
                "limit and offset must be integers."
            )

        if parsed_limit < 1 or parsed_limit > 100:
            raise ValueError(
                "limit must be between 1 and 100."
            )

        if parsed_offset < 0:
            raise ValueError(
                "offset cannot be negative."
            )

        return parsed_limit, parsed_offset

    def _list_pets(
        self,
        search=None,
        owner_id=None,
        species=None,
        active="true",
        is_anxious=None,
        is_reactive=None,
        limit=None,
        offset=None,
    ):
        parsed_limit, parsed_offset = self._parse_limit_offset(
            limit, offset
        )

        domain = []

        if search:
            if not isinstance(search, str):
                return self._error("search must be text.", 400)

            search = search.strip()

            if search:
                domain += [
                    "|", "|", "|",
                    ("name", "ilike", search),
                    ("breed", "ilike", search),
                    ("microchip", "ilike", search),
                    ("owner_id.name", "ilike", search),
                ]

        if owner_id not in (None, ""):
            domain.append(
                (
                    "owner_id",
                    "=",
                    self._parse_positive_id(
                        owner_id, "owner_id"
                    ),
                )
            )

        if species not in (None, ""):
            allowed_species = self._selection_values("species")

            if (
                not isinstance(species, str)
                or species not in allowed_species
            ):
                raise ValueError("Invalid species filter.")

            domain.append(("species", "=", species))

        active_filter = None

        if active is not None:
            if isinstance(active, bool):
                active_filter = active
            elif (
                isinstance(active, str)
                and active.strip().lower() == "all"
            ):
                active_filter = None
            else:
                active_filter = self._parse_bool(
                    active, "active"
                )

        if active_filter is not None:
            domain.append(("active", "=", active_filter))

        for field_name, value in (
            ("is_anxious", is_anxious),
            ("is_reactive", is_reactive),
        ):
            if value is not None:
                domain.append(
                    (
                        field_name,
                        "=",
                        self._parse_bool(value, field_name),
                    )
                )

        pets_model = request.env["pawly.pet"].with_context(
            active_test=False
        )

        count = pets_model.search_count(domain)

        pets = pets_model.search(
            domain,
            order="name asc, id asc",
            limit=parsed_limit,
            offset=parsed_offset,
        )

        return self._response({
            "success": True,
            "count": count,
            "limit": parsed_limit,
            "offset": parsed_offset,
            "pets": [
                self._pet_data(pet, include_notes=False)
                for pet in pets
            ],
        })

    @http.route(
        "/api/pawly/pets",
        type="http",
        auth="user",
        methods=["GET"],
    )
    def get_pets(
        self,
        search=None,
        owner_id=None,
        species=None,
        active="true",
        is_anxious=None,
        is_reactive=None,
        limit=None,
        offset=None,
        **kwargs,
    ):
        return self._execute(
            self._list_pets,
            search=search,
            owner_id=owner_id,
            species=species,
            active=active,
            is_anxious=is_anxious,
            is_reactive=is_reactive,
            limit=limit,
            offset=offset,
        )

    def _get_pet(self, pet_id):
        pet = request.env["pawly.pet"].with_context(
            active_test=False
        ).search(
            [
                ("id", "=", pet_id),
                ("active", "=", True),
            ],
            limit=1,
        )

        if not pet:
            return self._error("Pet not found.", 404)

        return self._response({
            "success": True,
            "pet": self._pet_data(pet),
        })

    @http.route(
        "/api/pawly/pets/<int:pet_id>",
        type="http",
        auth="user",
        methods=["GET"],
    )
    def get_pet(self, pet_id, **kwargs):
        return self._execute(self._get_pet, pet_id)

    def _create_pet(self, data):
        values, error = self._validate_payload(data)

        if error:
            return error

        pet = request.env["pawly.pet"].create(values)

        return self._response({
            "success": True,
            "message": "Pet created successfully.",
            "pet": self._pet_data(pet),
        }, status=201)

    @http.route(
        "/api/pawly/pets",
        type="http",
        auth="user",
        methods=["POST"],
        csrf=False,
    )
    def create_pet(self, **kwargs):
        data, error = self._json_body()

        if error:
            return error

        return self._execute(self._create_pet, data)

    def _update_pet(self, pet_id, data):
        pet = request.env["pawly.pet"].with_context(
            active_test=False
        ).search(
            [("id", "=", pet_id)],
            limit=1,
        )

        if not pet:
            return self._error("Pet not found.", 404)

        if not pet.active:
            return self._error(
                "Archived pets cannot be updated.", 400
            )

        if not data:
            return self._error(
                "At least one pet field is required.", 400
            )

        values, error = self._validate_payload(
            data,
            partial=True,
            pet_id=pet.id,
        )

        if error:
            return error

        pet.write(values)

        return self._response({
            "success": True,
            "message": "Pet updated successfully.",
            "pet": self._pet_data(pet),
        })

    @http.route(
        "/api/pawly/pets/<int:pet_id>",
        type="http",
        auth="user",
        methods=["PUT"],
        csrf=False,
    )
    def update_pet(self, pet_id, **kwargs):
        data, error = self._json_body()

        if error:
            return error

        return self._execute(
            self._update_pet, pet_id, data
        )

    def _archive_pet(self, pet_id):
        pet = request.env["pawly.pet"].with_context(
            active_test=False
        ).search(
            [("id", "=", pet_id)],
            limit=1,
        )

        if not pet:
            return self._error("Pet not found.", 404)

        if not pet.active:
            return self._error(
                "Pet is already archived.", 400
            )

        pet.write({"active": False})

        return self._response({
            "success": True,
            "message": "Pet archived successfully.",
        })

    @http.route(
        "/api/pawly/pets/<int:pet_id>",
        type="http",
        auth="user",
        methods=["DELETE"],
        csrf=False,
    )
    def archive_pet(self, pet_id, **kwargs):
        return self._execute(
            self._archive_pet, pet_id
        )