# Pawly — Changelog

Record all notable contract and integration changes here, with the newest changes first.

## 2027-01-02 — Consultation and Grooming Contract Alignment

- Enforced fixed 60-minute grooming duration and aligned grooming state keys/transitions with the approved workflow.
- Enforced consultation initial state and transition rules in the ORM model.
- Added consultation state transition coverage to the shared contract and QA plan.

## 2027-01-02 — Initial Pawly Contract

- Defined the MVP scope, staff roles, workflows, and assumptions based on the supplied PashuMitra problem statement.
- Added the database, API/UI contract, file ownership, and QA baseline.
- Repository inspection found only an empty Odoo module scaffold with a `base` dependency.
- No implementation or test results were claimed.

## 2027-01-02 — Named Ownership and Consistency Review

- Assigned team responsibilities to Aradhana, Bansari, Bilva, and Vedanshi.
- Aligned appointment/service-booking state keys and prescription line requirements across the contract, schema, API, UI, and test plan.
- Recorded the initial unresolved architecture decisions before the team approved the final architecture.

## 2027-01-02 — Approved Architecture and Scheduling Rules

- Approved Native Odoo Backend UI with Owl dashboard/interactive screens; removed separate SPA and custom API scope.
- Confirmed `pawly.*` models, single-company MVP, required Odoo Stock lots/expiry workflow, and required `pawly.dispense` history.
- Defined clinic hours, service durations, resource/kennel conflict checks, emergency walk-ins, senior-groomer assignment, and state-transition rules.
- Updated all seven documents and assigned disjoint file ownership on the four exact personal branches.
