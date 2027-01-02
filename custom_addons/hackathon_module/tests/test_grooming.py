from datetime import timedelta

from odoo import fields
from odoo.exceptions import UserError, ValidationError
from odoo.tests.common import TransactionCase


class TestPawlyGrooming(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()

        cls.partner = cls.env["res.partner"].create({
            "name": "Grooming Test Owner",
            "pawly_is_customer": True,
        })

        cls.pet = cls.env["pawly.pet"].create({
            "name": "Grooming Test Dog",
            "owner_id": cls.partner.id,
            "species": "dog",
        })

        cls.other_pet = cls.env["pawly.pet"].create({
            "name": "Other Test Dog",
            "owner_id": cls.partner.id,
            "species": "dog",
        })

        cls.groomer = cls.env.ref("base.user_admin")

        cls.room = cls.env["pawly.service.resource"].create({
            "name": "Grooming Test Room",
            "resource_type": "room",
            "active": True,
        })

        # 9:30 AM Asia/Kolkata, on a future date.
        cls.start_at = fields.Datetime.to_datetime(
            "2030-01-02 04:00:00"
        )

        cls.end_at = fields.Datetime.add(
            cls.start_at,
            minutes=60,
        )

    def _create_grooming(self, **extra_values):
        values = {
            "pet_id": self.pet.id,
            "service_type": "full_grooming",
            "start_at": self.start_at,
            "duration_minutes": 60,
        }
        values.update(extra_values)

        return self.env["pawly.grooming"].create(values)

    def _create_appointment(
        self,
        pet=None,
        service_type="grooming",
        start_at=None,
        end_at=None,
        state="draft",
    ):
        start_at = start_at or self.start_at

        if end_at is None:
            duration = 60 if service_type == "grooming" else 20
            end_at = fields.Datetime.add(
                start_at,
                minutes=duration,
            )

        appointment = self.env["pawly.appointment"].create({
            "pet_id": (pet or self.pet).id,
            "service_type": service_type,
            "start_at": start_at,
            "end_at": end_at,
            "staff_user_id": self.groomer.id,
            "resource_id": self.room.id,
        })

        if state != "draft":
            appointment.write({"state": state})

        return appointment

    # ---------------------------------------------------------
    # MODEL REGISTRATION
    # ---------------------------------------------------------

    def test_grooming_model_registered(self):
        self.assertIn("pawly.grooming", self.env)

        grooming = self.env["pawly.grooming"]

        self.assertIn("pet_id", grooming._fields)
        self.assertIn("appointment_id", grooming._fields)
        self.assertIn("groomer_user_id", grooming._fields)
        self.assertIn("duration_minutes", grooming._fields)
        self.assertIn("actual_start_at", grooming._fields)
        self.assertIn("actual_end_at", grooming._fields)

    # ---------------------------------------------------------
    # VALID GROOMING CREATION
    # ---------------------------------------------------------

    def test_valid_grooming_creation(self):
        grooming = self._create_grooming()

        self.assertTrue(grooming.id)
        self.assertTrue(grooming.name.startswith("GRM/"))
        self.assertEqual(grooming.pet_id, self.pet)
        self.assertEqual(grooming.state, "draft")
        self.assertEqual(grooming.duration_minutes, 60)
        self.assertEqual(grooming.end_at, self.end_at)

    # ---------------------------------------------------------
    # GROOMING WITHOUT APPOINTMENT
    # ---------------------------------------------------------

    def test_grooming_without_appointment(self):
        grooming = self._create_grooming()

        self.assertFalse(grooming.appointment_id)
        self.assertTrue(grooming.id)

    # ---------------------------------------------------------
    # INVALID APPOINTMENT TYPE
    # ---------------------------------------------------------

    def test_reject_consultation_appointment(self):
        appointment = self._create_appointment(
            service_type="consultation",
        )

        with self.assertRaises(ValidationError):
            self._create_grooming(
                appointment_id=appointment.id,
            )

    # ---------------------------------------------------------
    # DIFFERENT PET APPOINTMENT
    # ---------------------------------------------------------

    def test_reject_different_pet_appointment(self):
        appointment = self._create_appointment(
            pet=self.other_pet,
            service_type="grooming",
        )

        with self.assertRaises(ValidationError):
            self._create_grooming(
                appointment_id=appointment.id,
            )

    # ---------------------------------------------------------
    # LINKED APPOINTMENT SCHEDULE VALIDATION
    # ---------------------------------------------------------

    def test_reject_mismatched_appointment_schedule(self):
        appointment = self._create_appointment()

        different_start = fields.Datetime.add(
            self.start_at,
            minutes=30,
        )

        with self.assertRaises(ValidationError):
            self._create_grooming(
                appointment_id=appointment.id,
                start_at=different_start,
            )

    # ---------------------------------------------------------
    # DUPLICATE GROOMING APPOINTMENT LINK
    # ---------------------------------------------------------

    def test_appointment_can_only_be_linked_once(self):
        appointment = self._create_appointment()

        self._create_grooming(
            appointment_id=appointment.id,
        )

        with self.assertRaises(Exception):
            self._create_grooming(
                appointment_id=appointment.id,
            )

    # ---------------------------------------------------------
    # INVALID DURATION
    # ---------------------------------------------------------

    def test_reject_zero_duration(self):
        with self.assertRaises(ValidationError):
            self._create_grooming(
                duration_minutes=0,
            )

    # ---------------------------------------------------------
    # GROOMER REQUIRED WHEN CONFIRMED
    # ---------------------------------------------------------

    def test_groomer_required_when_confirmed(self):
        grooming = self._create_grooming()

        with self.assertRaises(ValidationError):
            grooming.write({
                "state": "confirmed",
            })

    # ---------------------------------------------------------
    # GROOMING OVERLAP
    # ---------------------------------------------------------

    def test_reject_overlapping_grooming(self):
        first = self._create_grooming(
            groomer_user_id=self.groomer.id,
        )

        first.write({"state": "confirmed"})

        second_start = fields.Datetime.add(
            self.start_at,
            minutes=30,
        )

        second = self._create_grooming(
            start_at=second_start,
            groomer_user_id=self.groomer.id,
        )

        with self.assertRaises(ValidationError):
            second.write({"state": "confirmed"})

    # ---------------------------------------------------------
    # APPOINTMENT OVERLAP
    # ---------------------------------------------------------

    def test_reject_existing_appointment_overlap(self):
        appointment_start = self.start_at
        appointment_end = fields.Datetime.add(
            appointment_start,
            minutes=20,
        )

        appointment = self._create_appointment(
            service_type="consultation",
            start_at=appointment_start,
            end_at=appointment_end,
            state="confirmed",
        )

        grooming = self._create_grooming(
            start_at=fields.Datetime.add(
                appointment_start,
                minutes=10,
            ),
            groomer_user_id=self.groomer.id,
        )

        with self.assertRaises(ValidationError):
            grooming.write({"state": "confirmed"})

    # ---------------------------------------------------------
    # APPOINTMENT LINK DOES NOT CONFLICT WITH ITSELF
    # ---------------------------------------------------------

    def test_linked_appointment_does_not_conflict_with_itself(self):
        appointment = self._create_appointment()

        grooming = self._create_grooming(
            appointment_id=appointment.id,
            groomer_user_id=self.groomer.id,
        )

        grooming.write({"state": "confirmed"})

        self.assertEqual(grooming.state, "confirmed")

    # ---------------------------------------------------------
    # STATUS TRANSITIONS
    # ---------------------------------------------------------

    def test_invalid_status_transition(self):
        grooming = self._create_grooming()

        with self.assertRaises(UserError):
            grooming.write({
                "state": "in_progress",
            })

    def test_valid_status_transition(self):
        grooming = self._create_grooming(
            groomer_user_id=self.groomer.id,
        )

        grooming.write({"state": "confirmed"})
        self.assertEqual(grooming.state, "confirmed")

        grooming.write({"state": "in_progress"})
        self.assertEqual(grooming.state, "in_progress")
        self.assertTrue(grooming.actual_start_at)

    # ---------------------------------------------------------
    # ACTUAL TIME VALIDATION
    # ---------------------------------------------------------

    def test_reject_actual_end_before_start(self):
        grooming = self._create_grooming()

        now = fields.Datetime.now()

        with self.assertRaises(ValidationError):
            grooming.write({
                "actual_start_at": now,
                "actual_end_at": now - timedelta(minutes=10),
            })

    # ---------------------------------------------------------
    # RESCHEDULING RESTRICTION
    # ---------------------------------------------------------

    def test_cannot_reschedule_in_progress_grooming(self):
        grooming = self._create_grooming(
            groomer_user_id=self.groomer.id,
        )

        grooming.write({"state": "confirmed"})
        grooming.write({"state": "in_progress"})

        with self.assertRaises(UserError):
            grooming.write({
                "start_at": fields.Datetime.add(
                    self.start_at,
                    minutes=30,
                ),
            })
