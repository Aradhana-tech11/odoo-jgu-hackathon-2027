# Pawly — Shared Project Contract

**Business:** PashuMitra Pet Care, Ahmedabad  
**Platform:** Odoo 20, PostgreSQL, Odoo ORM  
**Status:** Approved MVP architecture baseline; the team should use this contract before implementation.

## Problem and Goal

The clinic's appointment, clinical history, grooming, boarding, and pharmacy information is scattered across WhatsApp conversations and paper records.

Pawly aims to organize these operations within a single Odoo application so that staff members can access a reliable pet record and track the status of services.

## Users and Roles

- **Clinic Administrator:** Configuration, staff access, all operational records, and reporting.
- **Receptionist:** Owner and pet records, appointment creation and modification, check-in, and service bookings.
- **Veterinarian:** Consultation, diagnosis, treatment notes, and prescription management.
- **Grooming Staff:** Grooming bookings and service progress/completion.
- **Boarding Staff:** Check-in/check-out, stay notes, and boarding status.
- **Pharmacy Staff:** Prescription dispensing status and available product information.
- **Pet Owner:** In the MVP, an owner is represented as a linked contact. A self-service portal is not included.

Each Odoo user must have an individual login identity with the appropriate groups assigned.

Access Control Lists (ACLs) and record rules must enforce minimum necessary access.

Consultation notes, diagnosis, and treatment history are accessible only to clinic administrators and veterinarians. Pharmacy staff may access only prescription and dispensing fields needed to fulfill prescriptions; receptionists may access only booking information.

## MVP Priorities

### P0 — Demo / First Delivery

1. Linked and searchable owner and pet records.
2. Appointment booking, status management, and pet/service association.
3. Consultation records containing consultation time, veterinarian, symptoms, diagnosis, notes, and follow-up information.
4. Grooming and boarding bookings/status management, including pet and date information.
5. Prescription management, Odoo Stock inventory integration, lot/batch and expiry tracking, and required dispensing history.
6. Native Odoo backend UI with Owl components for the dashboard and interactive screens.
7. Role-based access control, validation, and usable empty/error states.

### P1 — If Time Permits

- Reminder and notification integration.
- Additional dashboard metrics beyond the core Owl dashboard.
- Document management with attachments.
- Pet owner portal and online booking.

## Main Workflows

1. The receptionist searches for or creates an owner, adds a pet, and records the appointment time and service. Duplicate owner/pet records should be checked using names and available identification information.

2. The veterinarian opens an appointment and creates a consultation. Diagnosis and treatment notes are saved, and a prescription may optionally be linked.

3. Grooming staff update bookings through `draft` → `confirmed` → `checked_in` → `in_progress` → `done`, with cancellation permitted only before work starts. Boarding staff update bookings through `draft` → `confirmed` → `checked_in` → `checked_out`, with cancellation permitted only before check-in. Dates and status changes remain auditable.

4. Pharmacy staff view prescriptions and record whether they are dispensed, partially dispensed, or cancelled. Unauthorized users must not be able to modify clinical or prescription data.

## Proposed Business Rules

- Every pet must have one primary owner.
- Pet name and species are mandatory.
- Appointment start time is mandatory, and end time must be later than start time.
- Vet consultations and grooming service appointments must start no earlier than 9:00 AM and end no later than 8:00 PM in the clinic timezone. Vet consultations are 20 minutes; grooming bookings are 60 minutes. Boarding check-in/check-out appointments must be within clinic hours, while the kennel reservation may span overnight dates.
- A booking cannot be confirmed without the required staff, service, and room/resource selection.
- Prevent overlapping active bookings when either the assigned staff member or the room/resource is the same, across appointments and service bookings. Draft and cancelled bookings do not reserve a slot.
- Boarding requires a kennel for the entire stay. A kennel cannot be double-booked, and the pet species must be listed as compatible with that kennel.
- Emergency walk-ins may be created for immediate check-in during clinic hours and do not require an advance booking. They still require a veterinarian and available non-overlapping staff/resource assignment.
- Pets must be marked as anxious/reactive when applicable. Anxious/reactive dogs must be assigned to a senior groomer.
- A consultation must be associated with a pet and a veterinarian. Linking it to an appointment is optional to support emergency walk-ins.
- A prescription must contain at least one valid medicine/item. Dose and instructions are required.
- Prescription dispensing must use Odoo Stock operations, identify the dispensed product and lot/batch, reject expired lots, and record every dispensing event in `pawly.dispense`.
- Completed and cancelled records must be retained through state/audit history rather than deleted.
- Datetimes must use Odoo's timezone-aware datetime handling. The UI must display times in the user's timezone.

## Scope and Assumptions

- Repository inspection found only an empty module scaffold depending on `base`. No models, frontend, or APIs currently exist.
- The MVP is intended for internal Odoo backend users. No public or owner-facing API or portal is assumed.
- Currency, GST/invoicing, vaccine schedules, medicine catalog content, dosage units, and medical consent requirements have not been specified. These must not be hard-coded without confirmation.
- Appointment/service pricing and payment/POS functionality are not included in the MVP.
- Odoo Stock integration, lot/batch traceability, expiry tracking, and the `pawly.dispense` history model are required for P0. Inventory changes must use standard Odoo stock operations.
- The MVP is single-company. Do not add multi-company behavior unless a documented technical blocker requires it.
- The service catalog, room/resource and kennel inventory, kennel species-compatibility values, and senior-groomer qualification records still need operational data/configuration.
- The clinic timezone and the policy for emergency walk-ins outside clinic hours still require confirmation.

## Technical Standards

- Odoo ORM models, security rules, and access CSV/XML files are the preferred implementation approach.
- SQL should only be used when clearly necessary and safe.
- Use established Odoo patterns for views, actions, menus, and Owl components.
- The dashboard and interactive screens use Owl within the Native Odoo Backend UI. A separate SPA and custom HTTP JSON API are out of scope.
- Add the Odoo Stock dependency and configure lot tracking and expiry dates for pharmacy products.
- Server-side validation is authoritative. UI validation is supplementary.
- Do not write secrets or owner/pet data into logs.
- ACLs, record rules, authentication, CSRF handling, and input validation must follow Odoo conventions.
- Keep dependencies minimal.
- Every new data, security, and view asset must be registered in `__manifest__.py`.

## Unresolved Decisions

The following decisions must be resolved before implementation depends on them:

- **Clinic timezone:** Confirm the configured timezone used to interpret the approved 9:00 AM–8:00 PM clinic hours.
- **Emergency coverage:** Confirm whether emergency walk-ins are accepted outside clinic hours and what escalation/after-hours contact workflow applies.
- **Resource setup:** Define clinic room/resource records, kennel inventory, resource capacity, and species compatibility values before bookings are enabled.
- **Groomer qualification:** Define how a senior groomer is identified and who may change that qualification; define the pet's anxious/reactive flag ownership.
- **Inventory setup:** Confirm pharmacy warehouse, internal source/destination locations, operation type, lot assignment workflow, and whether FEFO is required. Verify Inventory and expiration-date features are available/enabled in the target Odoo 20 database; document a technical blocker if unavailable. Odoo expiration dates require lot/serial tracking and the expiry feature to be enabled.
- **Emergency contention:** Define queue/waiting behavior when an emergency walk-in arrives but no non-overlapping vet or room/resource is available.
- **Cancellation audit:** Define who may cancel confirmed bookings and whether a reason is mandatory. Cancellation after work starts is prohibited; a checked-in booking may be cancelled only before work starts.
- **User/group provisioning:** Confirm who creates staff users and assigns the application groups in the target Odoo database.
- **Operational catalogs:** Confirm service names, accepted species values, medicine product catalog, units of measure, dose formats, and grooming risk-flag review process. Expired lots are blocked at dispense in the MVP.
- **Other business scope:** Confirm any future GST/invoicing, pricing/payment, vaccine schedule, medical consent, reminders, or owner portal requirements; these remain outside the approved MVP until separately scoped.

## Acceptance Criteria

- The module installs successfully in a fresh database and its menus/views open correctly.
- CRUD and read access are verified according to user roles.
- Owner → Pet → Appointment → Consultation → Prescription and Grooming/Boarding workflows persist correctly.
- Invalid dates, missing required fields, and unauthorized operations return clear errors.
- Scheduling, resource compatibility, stock movement, lot/expiry, and state-transition rules are enforced server-side.
- Search, filtering, and empty states are available.
- Test evidence is documented. Tests must never be marked as passed without actually running them.

## Team Responsibilities

All team members must follow `FILE_OWNERSHIP.md`.

All three implementation developers must use the same approved contract, database schema, API contract, and UI design.

Aradhana — Integration & QA Lead — is responsible for maintaining the baseline and coordinating integration. Bansari (Frontend Developer A), Bilva (Frontend Developer B), and Vedanshi (Backend Developer) must use this same approved baseline. Exact branch and file assignments are in `FILE_OWNERSHIP.md`. Changes to shared files must go through review.

---
