# Master Debug Register

Date created: 2026-03-29  
Scope: Current repository truth for debugging and implementation tracking  
Authority: Use this document for current-state defects and gaps. Use the product blueprint for target-state intent.

## Purpose

This register exists to stop drift, duplicate fixes, and assumption-driven debugging.

Every item must be tagged as one of:

- `CONFIRMED_BUG`: directly verified in code
- `CONFIRMED_GAP`: required by the blueprint but missing or fragmented in code
- `CONFLICT`: duplicate ownership or overlapping models
- `BLUEPRINT_DRIFT`: blueprint statement does not match the current repo
- `BACKLOG_VERIFY`: important blueprint item not yet fully verified in code/runtime

## Status Legend

- `OPEN`: not fixed
- `PARTIAL`: partly implemented but not aligned to target design
- `CLARIFIED`: reviewed and documented, but not an active defect in the current repo
- `FIXED`: code change applied and file-level verification completed; full runtime smoke test may still be pending

## Recently Fixed Items

| ID | Priority | Type | Status | Area | Fix Summary | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| DBG-001 | Phase 1 | `CONFIRMED_BUG` | `FIXED` | Library frontend | Changed broken relative `library/...` API requests to absolute `/library/...` requests across the 4 affected pages. | `sms_frontend/src/pages/library/LibraryDashboardPage.tsx:61-62,296`, `LibraryCirculationPage.tsx:62,77,94`, `LibraryMembersPage.tsx:56`, `LibraryCatalogPage.tsx:182,187,214,218,364-365` |
| DBG-002 | Phase 1 | `CONFIRMED_BUG` | `FIXED` | E-Learning frontend | Changed broken relative `elearning/...` API requests to absolute `/elearning/...` requests across the affected pages. | `sms_frontend/src/pages/elearning/ELearningCoursesPage.tsx:55`, `ELearningDashboardPage.tsx:86-87`, `ELearningMaterialsPage.tsx:287`, `ELearningQuizzesPage.tsx:112,306,326,340,349,631`, `ELearningVirtualSessionsPage.tsx:175-176,193` |
| DBG-003 | Phase 1 | `CONFIRMED_BUG` | `FIXED` | Communication / Alerts | Changed announcement API requests from relative `communication/announcements/` to absolute `/communication/announcements/`. | `sms_frontend/src/pages/communication/AlertsCenterPage.tsx:91,167` |
| DBG-004 | Phase 1 | `CONFIRMED_BUG` | `FIXED` | Visitor Management frontend | Changed the wrong frontend API prefix from `/visitor-mgmt/...` to `/visitors/...` so it matches the backend route mount. | `sms_frontend/src/pages/visitor_mgmt/VisitorDashboardPage.tsx:48`, `VisitorMgmtAuthorizedPickupsPage.tsx:49,84,87,103`, `VisitorMgmtPickupLogsPage.tsx:51,53,81,97`, `VisitorMgmtVisitorsPage.tsx:56,75,91,105` |
| DBG-012 | Phase 1 | `CONFIRMED_BUG` | `FIXED` | Transport security hardening | Guarded `POST /transport/seed/` so sample seeding is blocked outside `DEBUG` and the `demo_school` tenant. | `sms_backend/transport/views.py:122-126` |
| DBG-013 | Phase 1 | `CONFIRMED_BUG` | `FIXED` | API-level RBAC hardening | Added server-side module access enforcement to previously exposed `STORE`, `DISPENSARY`, and selected `FINANCE` endpoints that were only protected by `IsAuthenticated`. | Store enforcement now lives in `sms_backend/domains/inventory/presentation/views.py`; dispensary and finance enforcement remain in `sms_backend/school/views.py`. |
| DBG-014 | Phase 2 | `CONFIRMED_BUG` | `FIXED` | Student Portal timetable contract | Replaced the incorrect student timetable payload based on `AssessmentGrade` history with real `TimetableSlot` rows filtered by the student's active class. | `sms_backend/parent_portal/student_portal_views.py:285-320`, frontend contract consumer: `sms_frontend/src/pages/studentPortal/StudentPortalTimetablePage.tsx:24` |
| DBG-005 | Phase 2 | `CONFIRMED_GAP` | `FIXED` | Student Portal | Added dedicated student-scoped `/student-portal/library/` and `/student-portal/elearning/` adapter endpoints and retargeted the student portal pages to those contracts. | Backend: `sms_backend/parent_portal/student_portal_views.py:320-438`, `sms_backend/parent_portal/student_portal_urls.py:24-25`. Frontend: `sms_frontend/src/pages/studentPortal/StudentPortalLibraryPage.tsx:63`, `sms_frontend/src/pages/studentPortal/StudentPortalELearningPage.tsx:43` |
| DBG-006 | Phase 2 | `CONFIRMED_GAP` | `FIXED` | Teacher Portal | Added the dedicated `/teacher-portal/` backend namespace with dashboard, classes, attendance, gradebook, resources, and timetable endpoints, including real attendance and grade persistence, then rewired all teacher portal pages to those APIs. | Backend: `sms_backend/parent_portal/teacher_portal_views.py:242-682`, `sms_backend/parent_portal/teacher_portal_urls.py:15-21`, `sms_backend/school/urls.py:276`. Frontend: `TeacherPortalDashboardPage.tsx:54`, `TeacherPortalClassesPage.tsx:25`, `TeacherPortalAttendancePage.tsx:61,111`, `TeacherPortalGradebookPage.tsx:66,124`, `TeacherPortalResourcesPage.tsx:57,91,117`, `TeacherPortalTimetablePage.tsx:37` |
| DBG-008 | Phase 2 | `CONFIRMED_GAP` | `FIXED` | Auth / roles | Expanded the canonical role catalog to include `SECURITY` and `COOK` as plain staff roles, normalized the backend `Role` choices to match the already-seeded `LIBRARIAN` and `NURSE` roles, and aligned the seed/UI catalogs without adding automatic module grants. | Backend: `sms_backend/school/models.py`, migration `sms_backend/school/migrations/0052_expand_core_role_catalog.py`, seed commands `sms_backend/school/management/commands/seed_roles.py`, `seed_demo.py`, `seed_kenya_school.py`, regression coverage in `sms_backend/school/test_phase3_core_business.py`. Frontend: `sms_frontend/src/pages/settings/SettingsUsersPage.tsx`, `SettingsRolesPage.tsx`, `sms_frontend/src/pages/LoginPage.tsx`, `sms_frontend/src/components/AppShell.tsx`. Verification: `cmd /c npm run typecheck` passed on 2026-03-30; local Django DB-backed tests remain blocked until PostgreSQL is available on `localhost:5432`. |
| DBG-017 | Phase 3 | `CONFIRMED_BUG` | `FIXED` | Auth / RBAC legacy admin APIs | Locked the legacy `/users/...` administration surface behind admin-only API permissions so non-admin tenant users can no longer enumerate roles, mutate role-module mappings, bulk upsert submodule permissions, or create/manage tenant users. | `sms_backend/school/views.py` admin guards on `RoleListView`, `RoleModuleAccessView`, `SubmodulePermissionView`, `UserManagementListCreateView`, `UserManagementDetailView`, `StudentSearchForUserCreateView`, `StudentsByClassForUserCreateView`, `BulkCreateStudentUsersView`; verification: `sms_backend/school/test_phase3_core_business.py` |
| DBG-018 | Phase 3 | `CONFIRMED_BUG` | `FIXED` | Finance API-level RBAC | Added accountant-plus-module enforcement to vote heads, vote-head allocations, and cashbook entry endpoints so finance master data is no longer exposed to arbitrary authenticated users. | `sms_backend/school/views.py` on `VoteHeadViewSet`, `VoteHeadPaymentAllocationViewSet`, `CashbookEntryViewSet`; verification: `sms_backend/school/test_phase3_core_business.py` |
| DBG-019 | Phase 3 | `CONFIRMED_BUG` | `FIXED` | RBAC information disclosure | Restricted RBAC permission catalog and role-map reads to school-admin roles so non-admin authenticated users can no longer inspect the full permission and role-permission catalog. | `sms_backend/school/rbac_views.py` on `RbacPermissionListView` and `RbacRoleListView`; verification: `sms_backend/school/test_phase3_core_business.py` |
| DBG-016 | Phase 3 | `CONFIRMED_GAP` | `FIXED` | Finance arrears carry-forward | Batch invoice generation now injects positive `BalanceCarryForward` records into the destination term invoice, creates a dedicated arrears fee structure when needed, supports carry-forward-only invoices, and journals carry-forward amounts through a clearing account instead of fee revenue. | `sms_backend/school/services.py` carry-forward helpers, `create_invoice()`, and `generate_invoices_from_assignments()`; verification: `sms_backend/school/test_phase3_core_business.py` |
| DBG-007 | Phase 4 | `CONFIRMED_GAP` | `FIXED` | Core student identity | Added additive `Student.ulid` support with staged migrations, tenant-safe backfill, self-healing server-side generation for new or legacy rows, and read-only API exposure while preserving `admission_number`, numeric keys, and current login flows. | `sms_backend/school/models.py`, `sms_backend/school/identity.py`, migrations `0049`-`0051`, serializers in `sms_backend/school/serializers.py`, and focused coverage in `sms_backend/school/test_phase4_ulid.py`; runtime Django test remains blocked locally until PostgreSQL is available on `localhost:5432`. |
| DBG-009 | Phase 4 | `CONFLICT` | `FIXED` | Staff identity | Established `hr.Employee` as the canonical staff spine with additive bridge fields from `staff_mgmt.StaffMember`, conservative backfill/canonicalization, and write-through sync so new or updated staff records route to HR while `staff_mgmt` stays operational as a compatibility facade. | `sms_backend/hr/models.py`, `sms_backend/staff_mgmt/models.py`, `sms_backend/staff_mgmt/bridge.py`, `sms_backend/staff_mgmt/views.py`, migrations `sms_backend/hr/migrations/0008_department_school_bridge_and_employee_field_relaxation.py` and `sms_backend/staff_mgmt/migrations/0002_staff_bridge_fields.py`-`0003_backfill_staff_hr_bridges.py`, verification in `sms_backend/staff_mgmt/test_phase4_bridge_consolidation.py`. |
| DBG-010 | Phase 4 | `CONFLICT` | `FIXED` | Department ownership | Moved canonical department ownership to `hr.Department`, added an explicit compatibility shadow to `school.Department`, and rerouted both HR and staff-management department writes through the HR-owned model so legacy department tables no longer own the business truth. | `sms_backend/hr/models.py`, `sms_backend/hr/serializers.py`, `sms_backend/hr/views.py`, `sms_backend/staff_mgmt/bridge.py`, `sms_backend/staff_mgmt/views.py`, verification in `sms_backend/staff_mgmt/test_phase4_bridge_consolidation.py`. |
| DBG-011 | Phase 4 | `CONFLICT` | `FIXED` | Attendance ownership | Staff attendance now writes through `hr.AttendanceRecord` from both `clockin` and `staff_mgmt`, with local `staff_mgmt.StaffAttendance` rows reduced to bridged compatibility records and a reconciliation endpoint for unmapped legacy rows. | `sms_backend/staff_mgmt/models.py`, `sms_backend/staff_mgmt/bridge.py`, `sms_backend/staff_mgmt/serializers.py`, `sms_backend/staff_mgmt/views.py`, verification in `sms_backend/staff_mgmt/test_phase4_bridge_consolidation.py`. |
| DBG-020 | Phase 4 | `CONFIRMED_GAP` | `FIXED` | HR department foreign keys | Physically removed the remaining HR-owned `school.Department` foreign-key targets from `Position`, `Employee`, `WorkSchedule`, and `JobPosting` using staged replacement migrations, while preserving `hr.Department.school_department` as the compatibility shadow for Academics and older shared flows. | `sms_backend/hr/models.py`, `sms_backend/hr/views.py`, migrations `sms_backend/hr/migrations/0009_add_hr_department_replacement_fields.py`-`0011_finalize_hr_department_fk_cleanup.py`, focused verification in `sms_backend/hr/test_phase4_department_fk_cleanup.py`, and bridge compatibility update in `sms_backend/staff_mgmt/bridge.py`. |
| DBG-021 | Phase 4 | `CONFIRMED_GAP` | `FIXED` | Store / inventory extraction | Extracted the live `/store/...` API surface out of `school` presentation logic into `domains.inventory` application, infrastructure, and presentation layers while preserving the existing routes. The extraction also added compatibility for legacy store pages by accepting both `items` and `order_items` create payloads plus both `status`/`POST` and `action`/`PATCH` review flows. | `sms_backend/domains/inventory/application/services.py`, `sms_backend/domains/inventory/infrastructure/django_store_repository.py`, `sms_backend/domains/inventory/presentation/serializers.py`, `sms_backend/domains/inventory/presentation/views.py`, rewiring in `sms_backend/school/urls.py`, `sms_backend/school/views.py`, `sms_backend/school/serializers.py`, verification in `sms_backend/domains/tests/test_inventory_store_services.py`. |
| DBG-015 | Phase 2 | `CONFIRMED_BUG` | `FIXED` | Frontend typecheck health | Cleared the strict frontend TypeScript backlog by fixing the teacher portal parse issue, hardening shared component typings, replacing invalid `divideColor` style usage, removing the broken `date-fns` dependency path from the finance pages, and cleaning the remaining unused strict-mode violations across the affected frontend pages. | Verification: running `cmd /c npm run typecheck` in `sms_frontend` on `2026-03-30` now passes cleanly. Representative touched files: `sms_frontend/src/pages/teacherPortal/TeacherPortalDashboardPage.tsx`, `sms_frontend/src/components/PageHero.tsx`, `sms_frontend/src/components/ConfirmDialog.tsx`, `sms_frontend/src/pages/finance/FinanceExpensesPage.tsx`, `sms_frontend/src/pages/finance/FinanceSummaryPage.tsx`. |

## Confirmed Open Items

None currently. Remaining work is tracked in the verification backlog below.

## Blueprint Drift / Clarifications

These items should not be re-opened as bugs unless runtime evidence contradicts the current code.

| ID | Type | Status | Blueprint Statement | Current Repo Truth | Evidence |
| --- | --- | --- | --- | --- | --- |
| CLR-001 | `BLUEPRINT_DRIFT` | `CLARIFIED` | `/store/dashboard/` endpoint missing | Route exists in the current backend | `sms_backend/school/urls.py`, `sms_backend/domains/inventory/presentation/views.py` |
| CLR-002 | `BLUEPRINT_DRIFT` | `CLARIFIED` | `/dispensary/dashboard/` endpoint missing | Route exists in the current backend | `sms_backend/school/urls.py`, `sms_backend/school/views.py` |
| CLR-003 | `BLUEPRINT_DRIFT` | `CLARIFIED` | `FinanceDispensaryPage.tsx` is routed under `maintenance` | Current finance route is `dispensary`; `maintenance` is in the assets module section | `sms_frontend/src/App.tsx:85,578,709` |
| CLR-004 | `BLUEPRINT_DRIFT` | `CLARIFIED` | Visitor frontend pages make no API calls | They do make API calls; the confirmed issue is wrong API prefix, not missing integration | `sms_frontend/src/pages/visitor_mgmt/*.tsx` |
| CLR-005 | `BLUEPRINT_DRIFT` | `CLARIFIED` | Analytics frontend pages make zero API calls | Analytics pages already call live backend endpoints | `AnalyticsDashboardPage.tsx:66`, `AnalyticsEnrollmentPage.tsx:15`, `AnalyticsAttendancePage.tsx:15`, `AnalyticsAtRiskPage.tsx:18` |
| CLR-006 | `BLUEPRINT_DRIFT` | `CLARIFIED` | Entire student portal is a static shell | Portal is live across dashboard, grades, attendance, assignments, timetable, invoices, payments, library, and e-learning through dedicated student-scoped endpoints. | Frontend calls in `sms_frontend/src/pages/studentPortal/*.tsx`; backend routes in `sms_backend/parent_portal/student_portal_urls.py:16-26` |

## Verification Backlog

These are important items from the blueprint that still need code-level or runtime verification before being logged as confirmed defects.

| ID | Priority | Type | Area | Verification Needed |
| --- | --- | --- | --- | --- |
| VRF-001 | Phase 1 | `BACKLOG_VERIFY` | Finance allocation | Verify payment auto-allocation always lands on the correct student invoice in live behavior, not just model structure. |
| VRF-002 | Phase 1 | `BACKLOG_VERIFY` | Finance carry-forward | Code-level implementation is now in place under `DBG-016`; run a live PostgreSQL-backed smoke test to confirm carry-forward invoices, clearing-account journal lines, and parent/student-facing invoice visibility behave correctly end to end. |
| VRF-004 | Phase 2 | `BACKLOG_VERIFY` | Store reports analytics | Allocation plus request/review contract coverage is now in place; verify whether the still-static `StoreReportsPage.tsx` should remain demo-only or gain a real backend analytics contract. |
| VRF-005 | Phase 2 | `BACKLOG_VERIFY` | API-level RBAC | Continue endpoint-by-endpoint audit beyond the newly confirmed gaps in `DBG-017`, `DBG-018`, and `DBG-019` to ensure every remaining sensitive API enforces role and module access server-side, not just in the SPA. |
| VRF-006 | Phase 2 | `BACKLOG_VERIFY` | Parent online payments | Confirm whether the existing finance pay endpoint is production-ready for parent-portal UI integration or still a placeholder contract. |

## Working Rule

From this point forward:

- Do not fix from memory.
- Do not fix from the blueprint alone.
- Before each code change, first locate the matching issue ID here.
- If the issue is not here, add it here first with evidence.
