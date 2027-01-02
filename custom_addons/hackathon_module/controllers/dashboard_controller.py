from datetime import datetime, time, timedelta

import pytz

from odoo import fields, http
from odoo.exceptions import AccessError
from odoo.http import request


class PawlyDashboardController(http.Controller):
    def _appointment_data(self, appointment):
        return {
            "id": appointment.id,
            "name": appointment.name or "",
            "pet": {
                "id": appointment.pet_id.id,
                "name": appointment.pet_id.name or "",
            },
            "service_type": appointment.service_type,
            "start_at": fields.Datetime.to_string(appointment.start_at),
            "state": appointment.state,
        }

    def _grooming_data(self, grooming):
        return {
            "id": grooming.id,
            "name": grooming.name or "",
            "pet": {
                "id": grooming.pet_id.id,
                "name": grooming.pet_id.name or "",
            },
            "service_type": grooming.service_type,
            "state": grooming.state,
        }

    @http.route(
        "/api/pawly/dashboard/summary",
        type="jsonrpc",
        auth="user",
        methods=["POST"],
    )
    def get_dashboard_summary(self):
        try:
            user = request.env.user
            timezone = pytz.timezone(user.tz or "UTC")
            today = fields.Date.context_today(user)
            local_start = timezone.localize(
                datetime.combine(today, time.min)
            )
            local_end = timezone.localize(
                datetime.combine(today + timedelta(days=1), time.min)
            )
            start_at = fields.Datetime.to_string(
                local_start.astimezone(pytz.UTC).replace(tzinfo=None)
            )
            end_at = fields.Datetime.to_string(
                local_end.astimezone(pytz.UTC).replace(tzinfo=None)
            )
            now = fields.Datetime.to_string(fields.Datetime.now())

            customers = request.env["res.partner"]
            pets = request.env["pawly.pet"]
            appointments = request.env["pawly.appointment"]
            groomings = request.env["pawly.grooming"]

            today_domain = [
                ("start_at", ">=", start_at),
                ("start_at", "<", end_at),
                ("state", "!=", "cancelled"),
            ]
            upcoming_domain = [
                ("start_at", ">=", now),
                ("state", "not in", ["done", "cancelled"]),
            ]
            active_grooming_domain = [
                ("state", "not in", ["done", "cancelled"]),
            ]

            upcoming = appointments.search(
                upcoming_domain,
                order="start_at asc, id asc",
                limit=5,
            )
            recent_groomings = groomings.search(
                [],
                order="write_date desc, id desc",
                limit=5,
            )

            return {
                "success": True,
                "current_user": {
                    "id": user.id,
                    "name": user.name or user.login or "",
                },
                "summary": {
                    "total_customers": customers.search_count(
                        [
                            ("pawly_is_customer", "=", True),
                            ("active", "=", True),
                        ]
                    ),
                    "total_pets": pets.search_count(
                        [("active", "=", True)]
                    ),
                    "today_appointments": appointments.search_count(
                        today_domain
                    ),
                    "active_groomings": groomings.search_count(
                        active_grooming_domain
                    ),
                },
                "upcoming_appointments": [
                    self._appointment_data(appointment)
                    for appointment in upcoming
                ],
                "recent_groomings": [
                    self._grooming_data(grooming)
                    for grooming in recent_groomings
                ],
            }
        except AccessError:
            return {
                "success": False,
                "code": "access_denied",
                "message": "You are not allowed to read dashboard records.",
            }
