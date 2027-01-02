# Pawly — File Ownership and Collaboration

## Named Owners and Branches

| Owner | Branch | Responsibility | Exclusive writable paths |
|---|---|---|---|
| Aradhana — Integration & QA Lead | `aradhana-testing` | Integration review, acceptance QA, documentation contract and release coordination | `docs/**` |
| Bansari — Frontend Developer A | `bansari-frontend` | Native Odoo navigation, dashboard and reusable dashboard Owl components | `custom_addons/hackathon_module/views/pawly_menu.xml`, `custom_addons/hackathon_module/views/pawly_dashboard.xml`, `custom_addons/hackathon_module/static/src/dashboard/**` |
| Bilva — Frontend Developer B | `bilva-frontend` | Native Odoo operational screens, forms, searches and interactive Owl components | `custom_addons/hackathon_module/views/pawly_operations.xml`, `custom_addons/hackathon_module/static/src/operations/**` |
| Vedanshi — Backend Developer | `vedanshi-backend` | ORM models, business rules, security, stock integration, manifest and model tests | `custom_addons/hackathon_module/models/**`, `custom_addons/hackathon_module/security/**`, `custom_addons/hackathon_module/data/**`, `custom_addons/hackathon_module/tests/**`, `custom_addons/hackathon_module/controllers/**`, `custom_addons/hackathon_module/__init__.py`, `custom_addons/hackathon_module/__manifest__.py` |

The paths above are disjoint. Bansari owns dashboard/menu XML only; Bilva owns operational view XML only. Vedanshi alone edits `__manifest__.py` and registers the assets/views delivered by Bansari and Bilva. No separate SPA or custom HTTP/JSON API is owned or planned.

## Shared Collaboration Rules

- `main` is the integrated branch. Each member works on the exact personal branch listed above and submits changes for review before integration.
- Every developer commits small, purpose-specific changes to their own branch. Do not commit or push on another member's branch.
- Do not edit files outside the exclusive writable paths without coordination with that path's owner. If a cross-owner change is required, the current owner makes the edit after reviewing the proposal.
- Do not create duplicate XML IDs, models, menus, fields, state keys, or business rules across owned files.
- Owl components and their assets must use the Native Odoo Backend UI and the shared model/state contract.
- Preserve other members' working changes during merges; never resolve conflicts blindly using "ours" or "theirs".
- Verify Git output/state before reporting branch, commit, push, or merge success.
- Every approved schema, UI, state, security, or stock-workflow change must update the corresponding documents in `docs/` and `CHANGELOG.md` in the same reviewed change.
