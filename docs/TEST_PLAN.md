# Pawly — QA and Testing Plan

## Testing Levels and Evidence

Every change must include relevant Odoo model/constraint tests and view/security smoke checks.

In the integration environment, run module installation/upgrade and complete workflows.

For every test run, record:

- Commit SHA
- Odoo version
- Database fixture
- Command executed
- Result
- Related issue IDs

Tests have not been executed yet. The repository currently contains only the base scaffold.

## Test Matrix

| ID | Area | Test | Expected Result |
|---|---|---|---|
| INS-01 | Installation | Install the module in a fresh database and load menus/actions/views | Installation succeeds without traceback |
| AUTH-01 | Login | Valid/invalid login and logout | Odoo session works correctly; protected access is denied after logout |
| ACL-01 | Roles | Open models/views and perform CRUD operations using each group | Only access permitted by the contract is allowed |
| PET-01 | Pet CRUD | Create/read/update/archive pets with owners and search records | Data persists and required validations work |
| PET-02 | Integrity | Missing owner/name, invalid date, duplicate microchip | Clear rejection or duplicate handling |
| APP-01 | Appointment | Create, confirm, check in, start, complete, and cancel using each allowed path; test cancellation before and after work starts | Only documented transition edges succeed; checked-in may cancel before work starts; emergency may transition `draft` → `checked_in`; terminal states cannot transition |
| APP-02 | Scheduling | Test 9:00 AM start and 8:00 PM end boundaries, fixed 20-minute vet duration, and fixed 60-minute grooming duration | Valid boundary/duration accepted; earlier starts, later ends, and altered fixed durations rejected |
| APP-03 | Resource Conflicts | Create overlapping confirmed bookings for same staff or room/resource; repeat with draft/cancelled booking | Active overlap rejected for same staff/resource; draft and cancelled bookings do not block |
| APP-04 | Emergency Walk-in | Check in emergency without prior booking; test unavailable vet/resource and after-hours | In-hours emergency may go `draft` → `checked_in`; it cannot bypass conflicts; after-hours follows approved policy |
| CLN-01 | Consultation | Save/read veterinarian consultation and follow-up | Linked to pet; receptionist cannot access restricted clinical information |
| CLN-02 | Consultation States | Create only in draft; test draft→in_progress/cancelled, in_progress→done/cancelled, and terminal-state writes through ORM and controller | Only documented transitions succeed through both API and ORM; terminal states reject further transitions |
| RX-01 | Prescription | Valid lines, missing dose/line, issue/cancel | Rules are enforced; unauthorized edits are blocked |
| RX-02 | Dispense | Partial/complete dispensing and repeated/invalid quantities | Prescription state and required dispense history are correct; stock changes only through the corresponding successful Odoo Stock operation |
| SRV-01 | Grooming | Check allowed state transitions, fixed 60-minute duration, cancellation after work starts, and rescheduling after check-in | Valid transitions persist; invalid duration/transitions, late cancellation, and post-check-in rescheduling are rejected |
| SRV-02 | Boarding | Check end after start, full-stay kennel reservation, kennel conflicts, and species compatibility | Invalid dates, kennel overlaps, and species incompatibility are rejected |
| SRV-04 | Overnight Boarding | Reserve a compatible kennel across dates outside clinic operating hours; schedule check-in/out inside hours | Overnight kennel occupancy is valid; boarding check-in/out outside clinic hours is rejected |
| SRV-03 | Groomer Qualification | Groom anxious/reactive dog with senior and non-senior staff | Senior groomer accepted; non-senior assignment rejected server-side |
| RX-03 | Prescription States | Attempt draft→issued/cancelled, issued→partial/dispensed/cancelled, partial→dispensed, and terminal transitions | Only documented prescription transitions succeed; cancellation after dispensing and reversal by deletion are rejected |
| STK-01 | Stock Integration | Dispense available product from a valid lot and verify Odoo stock operation | Product quantity decreases through standard stock movement; `pawly.dispense` captures product, lot, quantity, actor, time, and stock move |
| STK-02 | Lot/Expiry | Try missing lot, wrong-product lot, expired lot, insufficient stock, and over-dispense | Invalid dispense rejected without inventory change or completed history record |
| STK-03 | Atomicity | Force stock operation failure during dispense | No completed dispense history remains without a successful stock operation |
| UI-02 | Native UI/Owl | Load Odoo menus/views and Owl dashboard; test role visibility, empty state, errors, and keyboard navigation | Native backend UI works without a separate SPA; Owl components respect access and show usable feedback |
| DB-01 | Persistence | Reload linked records after saving and restarting | Relationships and values remain intact |
| UI-01 | UX | Empty list, validation error, server error, keyboard form usage | Clear feedback; no sensitive information is exposed |
| REG-01 | Regression | Execute all P0 workflows together | Existing workflows continue to work |

## Bug Log Template

| Bug ID | Feature | Reproduction Steps | Expected Result | Actual Result | Severity | Owner | Verification |
|---|---|---|---|---|---|---|---|
| — | — | — | — | — | — | — | — |

Severity definitions:

- **Blocker:** Installation failure, security issue, or data loss.
- **High:** Failure in a P0 workflow.
- **Medium:** Issue with an available workaround.
- **Low:** Cosmetic issue.

The verification field must contain pending/pass/fail and supporting test evidence.

## Exit Criteria

- Installation, ACLs, P0 CRUD, and every P0 workflow pass.
- Unauthorized and malformed requests do not cause unauthorized access or data leakage.
- All Blocker/High bugs are fixed or explicitly recorded as release-blocking.
- Test evidence corresponds to the latest integrated commit.

---
