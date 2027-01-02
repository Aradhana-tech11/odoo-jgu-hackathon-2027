# Pawly — UI Design System

## Foundation

Use the Native Odoo Backend UI throughout; do not build a separate SPA. Use standard backend views for persistent records and Owl components for the dashboard and interactive screens.

The backend UI includes:

- List views
- Form views
- Kanban views where useful
- Search views
- Actions
- Menus

This approach preserves Odoo sessions, accessibility, and established interaction patterns. Owl components must use Odoo's supported asset and service patterns.

## Navigation

Create one **Pawly** application menu containing:

- Dashboard (P0, Owl)
- Pets
- Appointments
- Consultations
- Grooming & Boarding
- Prescriptions

Menu visibility must depend on the user's groups.

- Pharmacy staff: Prescription and dispensing views.
- Veterinarians: Clinical views.
- Receptionists: Pet and booking views.

## Screen Responsibilities

### Pets List / Form

- Owner, species, name, and microchip search.
- The form should prioritize owner and identification details.
- Profile notes should remain limited.
- Clinical records must be available through a separate tab/action with restricted access.

### Appointments List / Calendar / Form

- Date, pet, service, assigned staff, and state filters.
- Start/end time validation.
- Clearly visible appointment status.
- Appointment state keys: `draft`, `confirmed`, `checked_in`, `in_progress`, `done`, and `cancelled`.
- Enforce a 20-minute vet consultation and clinic hours of 9:00 AM–8:00 PM in the clinic timezone; end time must be at or before closing.
- Show availability from both appointment and service-booking records; prevent overlaps when either staff or room/resource is shared.
- Provide an emergency walk-in action that checks in immediately without an advance booking, while still requiring an available veterinarian and non-overlapping room/resource.

### Consultation Form

- Pet and appointment context.
- Symptoms.
- Diagnosis.
- Treatment notes.
- Follow-up information.
- Consultation state keys: `draft`, `in_progress`, `done`, and `cancelled`; offer only the documented forward transitions and cancellation before completion.
- Veterinarian-only access.

### Service Bookings

- Grooming/boarding type.
- Type-specific required fields.
- Check-in/check-out and completion state actions.
- Service-booking state keys: `draft`, `confirmed`, `checked_in`, `in_progress`, `done`, `checked_out`, and `cancelled`, with only service-type-appropriate states offered.
- Enforce a 60-minute grooming duration. Show kennel availability and species compatibility for boarding. Boarding check-in/check-out appointments must be within clinic hours; an overnight kennel stay may span closed hours.
- Prevent selecting a non-senior groomer for a pet marked anxious or reactive.

### Prescription

- Medicine lines and instructions.
- Dispensing status and history visible to the pharmacy group.
- Show product quantity, lot/batch, expiry, and available stock. Prevent selection of expired lots or quantities exceeding prescription remainder and available stock.
- Confirm dispensing through the Odoo Stock flow and show the resulting `pawly.dispense` history.

## Visual and Interaction Rules

- Use the Odoo theme and standard components.
- Build interactive dashboard widgets with Owl and register JS/XML/SCSS assets through the module manifest.
- Keep custom CSS limited and register it through manifest assets.
- Use consistent labels: Pet, Owner, Appointment, Consultation, Prescription, Boarding.
- Status badges must include text as well as color. Never communicate status through color alone.
- Required fields must be visually indicated and validated on the server.
- Lists should provide commonly used filters.
- Use meaningful default ordering, such as upcoming appointments first.
- Empty states should guide users toward the next useful action.
- Save operations must provide clear success/error feedback.
- Field-level errors should appear near the relevant fields.
- Sensitive consultation information must not appear in general lists, searches, or dashboards. Pharmacy prescription views may show only the medicine/dose/instructions and dispensing information needed to fulfill the prescription.
- Support keyboard navigation and native form labels.
- Lists and forms must remain usable on smaller viewports.

## Consistency

- Do not create duplicate buttons for the same action.
- States and labels must match the model and state contracts in `DATABASE_SCHEMA.md` and `API_CONTRACT.md`.
- Static demo screens without backend persistence must never be presented as completed features.

---
