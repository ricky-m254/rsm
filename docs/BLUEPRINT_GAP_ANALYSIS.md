# Blueprint Gap Analysis

Date created: 2026-03-29  
Target reference: RynatySchool SmartCampus Master System Blueprint v1.0  
Current reference: repository state on 2026-03-30

## Reading Rule

This document compares:

- the blueprint's target system
- the current implementation in this repository
- the practical gap between them

The blueprint remains the target-state authority.  
This document records what the current repo does and does not yet implement.

## Executive Summary

The current repository is best described as:

- a strong multi-tenant school ERP foundation
- with a real public-platform layer and many operational modules
- but not yet a full lifelong education ERP
- and not yet centered on a global lifelong learner identity

In short:

- Multi-tenant platform operations: `strong`
- Tenant school operations: `broad but uneven`
- Lifelong learner identity spine (ULID): `implemented in tenant student model`
- Cross-institution continuity by shared identity: `missing / incomplete`
- K-12 school workflows: `substantially present`
- College / university / postgraduate workflows: `mostly absent`
- Unified staff backbone: `bridge-first canonical hr spine implemented`
- API-level RBAC: `substantially improved, with targeted follow-up audit still needed`

## Foundational Architecture Alignment

| Blueprint Capability | Current Repo State | Alignment | Notes |
| --- | --- | --- | --- |
| Unique Learner ID (ULID) for life | `Student.ulid` now exists with staged migration/backfill and read-only API exposure | Medium | The learner identity spine now exists inside the tenant student model, but platform-level shared learner identity across institutions is still not implemented |
| Shared learner identity across institutions | Not implemented as a platform-level learner registry | Low | Repo uses multi-tenant school isolation, but learner identity is not yet global across tenants |
| Full lifecycle from pre-school to postgraduate | Current implementation is heavily K-12 / school oriented | Low | Some terminology could stretch upward later, but dedicated higher-ed workflows are not built out |
| Public-platform + tenant separation | Implemented | High | `clients` app handles public/platform layer; tenant routes are separated via `django-tenants` |
| Student as cross-module source of truth | Implemented inside current tenant model | Medium | Strong inside the school monolith, but not yet elevated to lifelong/global identity |
| One permanent staff identity | Bridge-first implementation in place | Medium | `hr.Employee` is now the canonical staff spine, with `staff_mgmt.StaffMember` retained as a bridged compatibility surface and legacy `school` staff kept out of new ownership growth |
| One department source of truth | Bridge-first implementation with HR physical cleanup in place | Medium-High | `hr.Department` now owns department truth and the HR-owned foreign keys have been physically moved to it; `school.Department` remains only as a compatibility shadow for Academics and older shared flows |
| One attendance source of truth for staff | Implemented for current write paths | Medium | `clockin` and `staff_mgmt` staff attendance now land in `hr.AttendanceRecord`; legacy `staff_mgmt` attendance rows remain only as bridged compatibility records |
| API-level RBAC | Mostly implemented for audited hotspots | Medium | `HasModuleAccess` and permission middleware exist, and the 2026-03-30 hardening pass closed the confirmed legacy admin, finance master-data, and RBAC catalog read gaps. Continue the broader endpoint-by-endpoint audit for any remaining long-tail exposures |

## Lifecycle Coverage

| Lifecycle Stage | Current Repo State | Alignment | Notes |
| --- | --- | --- | --- |
| Stage 0: birth / pre-school identity entry | Mostly absent | Low | No global learner-registration spine or early-childhood identity lifecycle is implemented |
| Stage 1: primary school | Largely present | Medium | Admissions, students, academics, finance, library, communication, health, portals all exist in school context |
| Stage 2: secondary school | Largely present | Medium | Boarding, transport, PTM, exams, clubs, and hostel workflows are present or partially present |
| Stage 3: college / TVET | Mostly absent as dedicated workflow | Low | No real program-credit-semester industrial-attachment lifecycle comparable to blueprint target |
| Stage 4: university | Mostly absent as dedicated workflow | Low | No unit registration, prerequisite engine, HELB flow, transcript engine, or degree workflow implemented as first-class paths |
| Stage 5: postgraduate | Absent | Low | No research management / viva / publication workflow present |
| Stage 6: alumni and lifelong record | Partially present | Medium-Low | Alumni module exists, but lifelong ULID continuity and employer verification are not yet implemented |

## Module Alignment Snapshot

| Module | Current State | Alignment | Gap Summary |
| --- | --- | --- | --- |
| Students | Broadly implemented | Medium-High | Core student operations now include additive `Student.ulid` identity support, but cross-tenant learner continuity and platform-level learner registry logic are still missing |
| Admissions | Strong in school context | Medium-High | Pipeline is present, but still school-centered rather than lifelong-institutional |
| Finance | Operationally strong | Medium-High | Payment allocation logic is guarded in the finance service, and the 2026-03-30 Phase 3 pass now injects positive carry-forward records into next-term invoices while keeping carry-forward journaled outside current-term fee revenue |
| Academics | Strong for school context | Medium | Rich school workflow, but not yet generalized for higher-ed grading/credit models |
| HR | Canonical for staff backbone | Medium-High | `hr.Employee`, `hr.Department`, and `hr.AttendanceRecord` now own the core staff business truth, and the remaining HR-owned `school.Department` foreign keys have been physically cleaned up |
| Staff Management | Compatibility facade over HR | Medium | The module remains operational, but its staff, department, and attendance writes are now bridged into canonical HR records instead of competing with them |
| Communication | Present | Medium | Alerts Center path bug has been fixed; module remains operational but still needs broader feature expansion |
| Library | Present | Medium | Backend exists and the key frontend path bug has been fixed; next work is finance/clearance integration rather than basic wiring |
| Timetable | Present | Medium-High | Good operational school timetable base; advanced clash and substitution logic still not confirmed |
| Transport | Present | Medium | Real module exists; production hardening is still needed around seed exposure |
| Clock-In / Biometric | Present | High | Strong device/event layer, and staff attendance writes now converge on `hr.AttendanceRecord` alongside bridged `staff_mgmt` writes |
| Visitor Management | Present | Medium | Frontend/backend route prefix mismatch has been fixed; richer operational flows remain future work |
| Examinations | Present | Medium | School exam flows exist; higher-ed and external exam workflows remain future work |
| Alumni | Present | Medium-Low | Core module exists, but lifecycle auto-transition and credential verification are still missing |
| Hostel | Present | Medium | Operational base exists; some flows still incomplete per blueprint |
| PTM | Present | Medium | Core meeting flow exists; richer comms/notes/video follow-up remain future work |
| Sports & Clubs | Present | Medium-Low | Core module exists, but membership and fixtures need expansion |
| Cafeteria | Present | Medium-Low | Real operational base exists; wallet top-up and payment integration still needed |
| E-Learning | Present | Medium | Frontend route bug has been fixed; next gaps are deeper student-facing workflow and richer content capabilities |
| Curriculum | Present | Medium-Low | Real module exists; deeper progression/completion logic still needed |
| Maintenance | Present | Medium-Low | Core flows exist; deeper asset-linked maintenance is still future work |
| Analytics | Present | Medium | Frontend already calls backend analytics; more predictive and comparative analytics remain future work |
| Assets | Present | Medium | Module depth is decent; more automation and procurement linkage remain future work |
| Store / Procurement | Service/presentation extracted; physical models still in `school` | Medium-Low | `/store/...` now runs through `domains.inventory` with stable legacy routes and compatibility shims, while physical model/table migration and richer reporting remain open |
| Dispensary | Present inside monolith | Medium-Low | Dashboard exists, but medical source-of-truth consolidation remains open |
| Reporting / Audit | Minimal compared to blueprint target | Low | Reporting exists in scattered module endpoints rather than a centralized reporting engine |
| Parent Portal | Strongest portal currently | Medium-High | Real backend exists across multiple areas; still missing some target-state polish |
| Student Portal | Live across current school workflows | Medium | Many core pages are wired, the timetable contract was corrected on 2026-03-29, and dedicated student-scoped library and e-learning contracts were added on 2026-03-30 |
| Teacher Portal | Thin but real | Medium-Low | A dedicated backend API surface with dashboard, classes, attendance, gradebook, resources, and timetable endpoints was added on 2026-03-30 using a thin adapter design |

## Current Repo Strengths Worth Preserving

- Public schema and tenant schema separation is real and important.
- Platform admin area is significantly more mature than a typical school SMS.
- The frontend module surface is already broad, which gives a good shell for phased completion.
- Parent portal and several school operations modules already have meaningful backend support.
- The codebase already contains early domain-layer work (`domains/...`) that can guide cleaner extraction later.

## Current Repo Structural Risks

- The tenant runtime still depends heavily on the `school` monolith.
- Several newer modules are true standalone apps, while others are wrappers over school-layer logic, which creates mixed ownership.
- Duplicate model families in staff, HR, attendance, and departments will increase defects until unified.
- The blueprint and the repo have already drifted on a few facts, so debugging must be evidence-first from now on.

## Confirmed Blueprint Drift

These are the most important places where the blueprint should not be used as a literal statement of current repo behavior:

1. `Store dashboard` is already implemented in the current backend.
2. `Dispensary dashboard` is already implemented in the current backend.
3. `Visitor frontend` is not placeholder-only; it is wired, but to the wrong API prefix.
4. `Analytics frontend` already makes live backend requests.
5. `Student portal` is not entirely static; it already has backend support for dashboard, academics, attendance, assignments, timetable, invoices, and payments.
6. `Finance dispensary route bug` described in the blueprint does not match the current `App.tsx` route map.

## What This Means For Our Debugging Process

For every future task:

1. Use the blueprint to decide the target design.
2. Use the debug register to decide the current defect or gap.
3. Verify the exact file and route before changing anything.
4. Do not assume a blueprint issue is still open until the repo confirms it.

## Recommended Working Order

### Phase 1: Current launch blockers

- Completed on 2026-03-29: Library frontend route bug.
- Completed on 2026-03-29: E-Learning frontend route bug.
- Completed on 2026-03-29: Communication Alerts frontend route bug.
- Completed on 2026-03-29: Visitor Management frontend prefix bug.
- Completed on 2026-03-29: Transport `seed/` endpoint hardening for non-debug / non-demo environments.
- Completed on 2026-03-29: API-level module hardening for `STORE`, `DISPENSARY`, and selected `FINANCE` endpoints that previously allowed any authenticated tenant user.
- Verified in code on 2026-03-30: finance payment allocation guards against cross-student allocation, over-allocation beyond unallocated payment amount, and overpayment beyond invoice balance in `FinanceService.allocate_payment()`. Full runtime smoke is still pending in a dependency-ready environment.
- Completed on 2026-03-30: arrears carry-forward is now injected into next-term invoices from positive `BalanceCarryForward` records, including carry-forward-only invoice generation and clearing-account journal treatment to avoid recognizing the amount as new fee revenue.
- Preserve current platform/tenant routing and avoid unnecessary refactors while stabilizing the current surface.

### Phase 2: Structural alignment

- Completed on 2026-03-30: additive `Student.ulid` rollout with staged migration, backfill strategy, and read-only API exposure while preserving current admission-number and login behavior.
- Completed on 2026-03-30: bridge-first staff consolidation. `hr.Employee`, `hr.Department`, and `hr.AttendanceRecord` now form the canonical staff backbone, with `staff_mgmt` retained as a bridged compatibility facade and a `school.Department` shadow kept only for transitional foreign-key compatibility.
- Completed on 2026-03-30: physical cleanup of the remaining HR-owned `school.Department` foreign keys. `Position`, `Employee`, `WorkSchedule`, and `JobPosting` now target `hr.Department` directly, with staged backfill preserving compatibility through `hr.Department.school_department`.
- Completed on 2026-03-29: Student portal timetable contract correction. The existing `/student-portal/timetable/` endpoint now returns `TimetableSlot` data for the student's active class instead of assessment history.
- Completed on 2026-03-30: Dedicated student portal library/e-learning contracts. The portal now has `/student-portal/library/` and `/student-portal/elearning/` adapter endpoints with frontend pages wired to those routes.
- Completed on 2026-03-30: Dedicated teacher portal API surface with real write paths. The repo now has `/teacher-portal/` backend endpoints for dashboard, classes, attendance, gradebook, resources, and timetable, with the teacher portal frontend rewired to those APIs.
- Completed on 2026-03-30: core role catalog normalization. `school.Role` now explicitly includes `SECURITY` and `COOK` as narrow staff roles, and the seed/frontend role catalogs were aligned without adding automatic module grants.
- Completed on 2026-03-30: first store/inventory monolith-extraction slice. The existing `/store/...` API surface now lives under `domains.inventory` application/infrastructure/presentation layers, while `school_store*` models and tables remain in place until a later physical migration step. The extraction also added payload compatibility for older store request/review frontend flows.
- Completed on 2026-03-30: repo-wide frontend typecheck cleanup. `cmd /c npm run typecheck` in `sms_frontend` now passes cleanly after the teacher-portal parse fix, shared typing cleanup, finance date-helper cleanup, and broad strict-mode dead-code removal.
- Completed on 2026-03-30: closed the confirmed legacy `/users/...` admin-management exposure, finance vote-head/cashbook master-data exposure, and RBAC catalog read exposure with targeted API-level permission hardening and regression tests.

### Phase 3: Blueprint expansion

- Higher-ed lifecycle support
- Cross-tenant learner continuity by ULID
- Credential verification
- National-scale lifelong education record
