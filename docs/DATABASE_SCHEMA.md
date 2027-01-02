# Pawly — Proposed Database Schema

Odoo ORM models will create and manage PostgreSQL tables.

The approved custom-model naming convention is `pawly.*`. The model technical names below are the canonical MVP names and must be used consistently in code and contracts.

The MVP is single-company. Keep standard Odoo audit fields and company ownership where required by Odoo, but do not implement multi-company isolation or multi-company workflows.

Retain Odoo's standard audit fields and behavior:

- `id`
- `create_uid`
- `create_date`
- `write_uid`
- `write_date`

## Entities

| Proposed Model | Main Fields | Relationships / Rules |
|---|---|---|
| `pawly.pet` | `name` (required), `owner_id` (required), `species`, `breed`, `date_of_birth`, `sex`, `microchip`, `is_anxious`, `is_reactive`, `notes`, `active` | Owner: Many2one to `res.partner`. Microchip is optional and must be unique when provided. Anxious/reactive flags drive senior-groomer assignment. |
| `pawly.appointment` | `name` (sequence), `pet_id`, `owner_id` (related/stored), `service_type`, `start_at`, `end_at`, `staff_user_id`, `resource_id`, `is_emergency`, `state`, `reason`, `internal_note` | Linked to a pet, assigned `res.users`, and a room/resource. Vet consultation duration is fixed at 20 minutes; grooming duration is fixed at 60 minutes. States and transitions are defined below. |
| `pawly.consultation` | `appointment_id`, `pet_id`, `vet_user_id`, `consulted_at`, `symptoms`, `diagnosis`, `treatment_notes`, `follow_up_at`, `state` | Appointment is optional to support walk-ins. Pet and veterinarian are required. Clinical access must be restricted. |
| `pawly.grooming` (implemented) | `name`, `pet_id`, `appointment_id`, `service_type`, `groomer_user_id`, `start_at`, `duration_minutes`, `end_at`, `grooming_notes`, `special_instructions`, `state`, `actual_start_at`, `actual_end_at` | Grooming duration is fixed at 60 minutes. Grooming state transitions are defined below. |
| `pawly.service.booking` (planned boarding model) | `pet_id`, `owner_id`, `start_at`, `end_at`, `assigned_user_id`, `resource_id`, `state`, `notes` | Boarding requires an assigned kennel for the entire stay. Boarding state transitions are defined below. This model is not present in the current addon. |
| `pawly.service.resource` | `name`, `resource_type` (room/kennel), `compatible_species`, `active` | Used to prevent double-booking the same room/resource or kennel. A kennel can only be assigned to pets of a compatible species. |
| `pawly.staff.profile` | `user_id`, `is_senior_groomer`, `active` | Qualification record for grooming assignment. Anxious or reactive dogs require a senior groomer. |
| `pawly.prescription` | `consultation_id`, `pet_id`, `vet_user_id`, `prescribed_at`, `instructions`, `state` | Consultation is required. States and transitions are defined below. |
| `pawly.prescription.line` | `prescription_id`, `product_id` (required `product.product`), `dose`, `frequency`, `duration`, `quantity`, `instructions` | Prescription and stockable medicine product are required. At least one valid line must exist; dose and instructions are required. |
| `pawly.dispense` (required P0) | `prescription_id`, `line_id`, `staff_user_id`, `dispensed_at`, `quantity`, `lot_id` (`stock.lot`), `stock_move_id`, `state`, `note` | Required immutable dispensing history linked to the Odoo Stock operation and lot/batch. Do not write inventory quantities directly. Reject expired lots and insufficient available quantity. |

## State Keys and Allowed Transitions

Transitions are forward-only except where cancellation is explicitly allowed. Completed states are terminal. Every transition is performed by an authorized role and recorded in the audit history.

| Record | Allowed transitions |
|---|---|
| Appointment | `draft` → `confirmed` or `cancelled`; `confirmed` → `checked_in` or `cancelled`; `checked_in` → `in_progress` or `cancelled` only before service starts; `in_progress` → `done`; `done` and `cancelled` are terminal. Emergency walk-in may transition `draft` → `checked_in` directly. |
| Consultation | `draft` → `in_progress` or `cancelled`; `in_progress` → `done` or `cancelled`; `done` and `cancelled` are terminal. New consultations must start in `draft`. |
| Grooming `pawly.grooming` | `draft` → `confirmed` or `cancelled`; `confirmed` → `checked_in` or `cancelled`; `checked_in` → `in_progress` or `cancelled` only before work starts; `in_progress` → `done`; `done` and `cancelled` are terminal. |
| Boarding booking | `draft` → `confirmed` or `cancelled`; `confirmed` → `checked_in` or `cancelled`; `checked_in` → `checked_out`; `checked_out` and `cancelled` are terminal. |
| Prescription | `draft` → `issued` or `cancelled`; `issued` → `partially_dispensed`, `dispensed`, or `cancelled` before any dispense; `partially_dispensed` → `dispensed`. `dispensed` and `cancelled` are terminal. |
| Dispense record | `draft` → `done` or `cancelled`; `done` and `cancelled` are terminal. A completed dispense is never deleted; reversal requires a compensating Odoo Stock operation and audit record. |

## Data Integrity and Design Decisions

- Reuse `res.partner` as the owner master. Do not create a duplicate owner model.
- Archive pets instead of deleting them.
- Appointment and consultation history must not be deleted through cascading deletion.
- `owner_id` on the pet is the canonical owner reference.
- Stored related owner fields on appointments/services may be used for searching and reporting. Their consistency must be maintained through the ORM.
- Keep the initial `species` selection limited to approved values and provide an "Other" option.
- Breed can initially be free text. A separate breed catalog can be considered later.
- Apply ACLs and record rules to personal and clinical information.
- Attachments must follow the access permissions of their parent records.
- Vet consultations and grooming appointments must start at or after 9:00 AM and end at or before 8:00 PM clinic-local time. Enforce fixed durations of 20 minutes for vet consultations and 60 minutes for grooming.
- Boarding check-in/check-out appointments must be within clinic hours; the kennel reservation itself may span overnight dates.
- Across `pawly.appointment`, `pawly.grooming`, and the planned boarding model `pawly.service.booking`, prevent overlapping active bookings when either the assigned staff member or the room/resource is the same. Draft and cancelled reservations do not block slots.
- Rescheduling a confirmed booking must re-run all availability, clinic-hour, duration, and compatibility validations and create an audit entry. Check-in and later states cannot be rescheduled.
- Prevent kennel double-bookings across the full boarding interval, and validate kennel species compatibility at confirmation and check-in.
- Require an active senior groomer for anxious/reactive dogs.
- Emergency walk-ins may be checked in without advance confirmation during clinic hours but do not bypass staff/resource overlap checks.
- Use Odoo Stock operations for all dispensing. Track pharmacy products by lot/batch and expiration date; select a valid non-expired lot and preserve the stock move reference in `pawly.dispense`.
- Keep quantity, date, transition, and stock constraints on the server side. Never adjust `stock.quant` directly.

## Odoo Implementation Notes

- Models: `custom_addons/hackathon_module/models/`
- ACLs: `security/ir.model.access.csv`
- Record rules and groups: XML files under `security/`
- Views: `views/`
- In the manifest load order, groups/rules/ACLs must be loaded before dependent views.
- Add `stock` as a required dependency; enable Odoo's Lots & Serial Numbers and Expiration Dates features for applicable pharmacy products.
- Use Owl assets registered through `__manifest__.py` for the dashboard and interactive screens; keep forms/list views in native backend views.

Selection keys must use stable machine values. Translated labels should be displayed in the UI.

Useful indexes and searchable fields should be determined based on actual data volume and query requirements. Odoo's expiration-date feature applies to products tracked by lots or serial numbers; the expiry setting must be enabled for the pharmacy workflow. [Odoo 20 expiration-date documentation](https://www.odoo.com/documentation/20.0/applications/inventory_and_mrp/inventory/product_management/product_tracking/expiration_dates.html).

---
