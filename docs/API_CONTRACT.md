# Pawly — Native Odoo UI and Data Contract

## Interface Decision

Pawly uses the Native Odoo Backend UI. Standard Odoo views handle record CRUD, search, filters, and navigation. Owl components power the dashboard and interactive screens. A separate SPA and custom HTTP/JSON API are not part of the approved architecture.

Odoo's authenticated web client communicates with the server through its native RPC mechanism. This document defines model-level data and action contracts for those screens; it does not define external routes or a new transport envelope.

## Canonical Models

Use the proposed `pawly.*` model names in [DATABASE_SCHEMA.md](DATABASE_SCHEMA.md):

- `pawly.pet`
- `pawly.appointment`
- `pawly.consultation`
- `pawly.grooming`
- `pawly.service.booking` (planned boarding model)
- `pawly.service.resource`
- `pawly.staff.profile`
- `pawly.prescription`
- `pawly.prescription.line`
- `pawly.dispense`

Link owners to `res.partner`, staff to `res.users`, pharmacy products to `product.product`, lots to `stock.lot`, and inventory movements to standard Odoo Stock records.

## Screen-to-Model Contract

| Native screen/action | Model records | Required behavior |
|---|---|---|
| Pets | `pawly.pet`, `res.partner` | Search by pet name, species, microchip, and owner; preserve one primary owner; expose clinical data only to authorized groups. |
| Appointments | `pawly.appointment` | Use `start_at`, `end_at`, `service_type`, `staff_user_id`, `resource_id`, `is_emergency`, and `state`; enforce clinic hours, duration, availability, and transitions server-side. |
| Consultations | `pawly.consultation` | Require `pet_id` and `vet_user_id`; `appointment_id` is optional for emergency walk-ins. Restrict clinical fields to veterinarians and clinic administrators. |
| Grooming | `pawly.grooming`, `pawly.appointment` | Enforce 60-minute duration, clinic hours, staff/appointment conflict checks, and documented grooming state transitions. |
| Boarding (planned) | `pawly.service.booking`, `pawly.service.resource`, `pawly.staff.profile` | Enforce kennel compatibility and availability, resource/staff conflict checks, and senior-groomer assignment for anxious/reactive dogs. `pawly.service.booking` and `pawly.staff.profile` are not present in the current addon. |
| Prescriptions | `pawly.prescription`, `pawly.prescription.line` | Require a consultation and at least one medicine line with product, dose, quantity, and instructions. |
| Pharmacy dispensing | `pawly.dispense`, `stock.move`, `stock.move.line`, `stock.lot` | Record each completed dispense, lot/batch, quantity, responsible user, and stock movement. Never adjust inventory quantities directly. |

## State and Action Contract

The UI may offer only actions valid for the current state and user group. The server must enforce the same transition table in [DATABASE_SCHEMA.md](DATABASE_SCHEMA.md), regardless of UI visibility.

| Model | Allowed transition sequence |
|---|---|
| `pawly.appointment` | `draft` → `confirmed` → `checked_in` → `in_progress` → `done`; cancellation is allowed from `draft`, `confirmed`, or `checked_in` before work begins. An emergency walk-in may move `draft` → `checked_in`. |
| `pawly.consultation` | `draft` → `in_progress` → `done`; cancel from `draft` or `in_progress`. `done` and `cancelled` are terminal. New consultations start in `draft`. |
| Grooming `pawly.grooming` | `draft` → `confirmed` → `checked_in` → `in_progress` → `done`; cancel from `draft`/`confirmed`, or from `checked_in` only before work starts. |
| Boarding `pawly.service.booking` | `draft` → `confirmed` → `checked_in` → `checked_out`; cancel from `draft` or `confirmed` only. |
| `pawly.prescription` | `draft` → `issued` → `partially_dispensed` → `dispensed`, or `issued` → `dispensed` when fully dispensed at once. Cancel from `draft` or `issued` before dispensing. |
| `pawly.dispense` | Complete or cancel a dispense operation through an auditable Odoo Stock operation. Completed records cannot be deleted; reverse using a compensating stock operation. |

All state changes must include the actor and timestamp in Odoo audit history. A user must not bypass model validations by calling a model method through RPC.

## Shared Validation Contract

- Vet consultation and grooming appointments must start at or after 9:00 AM and end at or before 8:00 PM clinic-local time. Vet consultations are fixed at 20 minutes; grooming appointments are fixed at 60 minutes.
- Boarding check-in/check-out appointments must occur during clinic hours; the kennel reservation may span overnight dates.
- End time is later than start time. Across appointments and service bookings, confirmed/active bookings cannot overlap when either the assigned staff member or the room/resource is the same.
- Rescheduling a confirmed booking revalidates all constraints and is audited; bookings cannot be rescheduled after check-in.
- Boarding requires one compatible kennel for the full interval; a kennel cannot be double-booked.
- Emergency walk-ins can be checked in without an advance booking during clinic hours, subject to available non-overlapping staff/resource assignments.
- Anxious/reactive dogs require a staff profile marked as a senior groomer.
- Prescription lines require medicine product, dose, positive quantity, and instructions.
- Dispensing quantity must be positive and not exceed the undispensed prescription quantity or available stock. The selected lot must belong to the product, have sufficient stock, and not be expired.
- The stock operation and `pawly.dispense` history must commit together; a failed stock operation must not leave a completed dispense record.
- Server-side ORM constraints and access checks are authoritative; Owl/client validation is supplementary.

## Security and Error Behavior

Use authenticated Odoo sessions, ACLs, record rules, and role-appropriate model permissions. Do not add public routes or use `sudo()` to bypass the caller's access rights. Clinical fields are restricted to clinic administrators and veterinarians; dispensing actions are restricted to pharmacy staff and administrators.

Use Odoo's standard validation and access errors in the native UI. Show field-level validation feedback where possible, and do not expose tracebacks, secrets, or clinical data to unauthorized users.

## Compatibility

Changes to model names, fields, state keys, transition rules, or business validations must update `DATABASE_SCHEMA.md`, `UI_DESIGN_SYSTEM.md`, `TEST_PLAN.md`, and `CHANGELOG.md` in the same reviewed change. No public API versioning is required unless an external integration is separately approved.
