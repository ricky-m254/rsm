# Staff Bridge-First Consolidation Design

Date: 2026-03-30
Phase: Phase 4 - Architecture Consolidation
Status: Approved in conversation, pending user review of written spec
Scope: Establish `hr` as the canonical staff, department, and staff-attendance backbone using bridge-first consolidation while keeping `staff_mgmt` operational during transition

## Why This Slice Matters

The current repo has three overlapping ownership layers for workforce data:

- `school` contains thin legacy `Staff` and `Department` models
- `hr` contains the richest employee and attendance model family
- `staff_mgmt` contains a parallel staff, department, assignment, and attendance system

This fragmentation creates duplicate writes, unclear reporting authority, and future extraction risk. The safest next architectural move is not a big-bang merge, but a bridge-first consolidation that makes one module authoritative while preserving current screens during transition.

## Decision Summary

Canonical ownership after this slice:

- Staff identity: `hr.Employee`
- Department ownership: `hr.Department`
- Staff attendance record: `hr.AttendanceRecord`
- Raw biometric/device telemetry: `clockin.ClockEvent` and related capture/import models

Compatibility surfaces during transition:

- `staff_mgmt.StaffMember`
- `staff_mgmt.StaffDepartment`
- `staff_mgmt.StaffAttendance`
- `school.Staff`
- `school.Department`

## Goals

- Make `hr` the single business source of truth for staff identity, departments, and staff attendance
- Preserve `staff_mgmt` UI workflows while ownership shifts underneath them
- Keep `clockin` as raw event capture plus canonical attendance updater, not a competing source of truth
- Stop new logic from deepening the legacy `school` workforce models
- Create a safe foundation for later monolith extraction

## Non-Goals

- Physically deleting `staff_mgmt` or `school` legacy models in this slice
- Rewriting every frontend route to `hr` immediately
- Implementing permanent dual-write synchronization
- Converting student attendance to `hr`
- Changing workforce auth roles or permissions in this slice

## Current-State Model Map

### Legacy school ownership

- `school.Staff`: thin staff identity
- `school.Department`: thin department record still referenced by `hr`

### HR ownership

- `hr.Employee`: richest structured staff identity model
- `hr.Department`: richer department model
- `hr.AttendanceRecord`: richer staff attendance model

### Staff management ownership

- `staff_mgmt.StaffMember`: parallel staff identity model
- `staff_mgmt.StaffDepartment`: parallel department model
- `staff_mgmt.StaffAttendance`: parallel staff attendance model
- related operational models: assignments, documents, appraisals, observations

### Clock-in ownership

- `clockin.PersonRegistry`: staff and student biometric identity mapping
- `clockin.ClockEvent`: raw event history
- `clockin` attendance service already writes staff punch updates into `hr.AttendanceRecord`

## Target Ownership Model

### Canonical business truth

- Create, update, and report staff identity from `hr.Employee`
- Create, update, and report department ownership from `hr.Department`
- Create, update, and report staff attendance from `hr.AttendanceRecord`

### Canonical telemetry truth

- Keep device and raw scan history in `clockin`
- Keep `clockin` responsible for translating raw events into canonical attendance writes

### Compatibility-only models

- `staff_mgmt` models remain available for UI continuity, but they no longer own long-term business truth
- `school.Staff` and `school.Department` become legacy compatibility records only and should not gain new business logic

## What "staff_mgmt still works, but no longer owns the business truth" Means

`staff_mgmt` remains a compatibility facade during transition.

Concretely:

- staff pages may still load under `staff_mgmt`
- serializers and views may still exist there
- users can keep using the current `staff_mgmt` workflows

But under the hood:

- new staff creation and updates should land in or route through `hr.Employee`
- new department creation and updates should land in or route through `hr.Department`
- new staff attendance writes should land in or route through `hr.AttendanceRecord`

Conflict rule:

- when bridged canonical `hr` data exists, `hr` wins
- legacy `staff_mgmt` rows are transitional compatibility records, not the final authority for reporting or future integrations

## Bridge Model

Introduce explicit bridge fields to connect legacy `staff_mgmt` rows to canonical `hr` rows.

### Staff identity bridge

Add a nullable bridge from `staff_mgmt.StaffMember` to `hr.Employee`.

Recommended shape:

- `StaffMember.hr_employee = models.OneToOneField("hr.Employee", null=True, blank=True, on_delete=models.SET_NULL, related_name="staff_mgmt_profile")`

Why one-to-one:

- each legacy staff member should map to at most one canonical employee
- it provides a clean long-term path for compatibility reads

### Department bridge

Add a nullable bridge from `staff_mgmt.StaffDepartment` to `hr.Department`.

Recommended shape:

- `StaffDepartment.hr_department = models.OneToOneField("hr.Department", null=True, blank=True, on_delete=models.SET_NULL, related_name="staff_mgmt_profile")`

### Attendance bridge

Add a nullable bridge from `staff_mgmt.StaffAttendance` to `hr.AttendanceRecord`.

Recommended shape:

- `StaffAttendance.hr_attendance = models.OneToOneField("hr.AttendanceRecord", null=True, blank=True, on_delete=models.SET_NULL, related_name="staff_mgmt_profile")`

This bridge supports transition, but the target state is to stop creating standalone business-truth attendance rows in `staff_mgmt`.

## Mapping Strategy

Backfill mappings conservatively and never auto-merge ambiguous rows.

### StaffMember -> Employee matching order

1. explicit existing relational hints if available
2. shared linked `auth.User`
3. exact work email match
4. exact unique identifier match when semantics clearly line up
5. only then fall back to tightly constrained name-plus-date heuristics if needed

If multiple candidates exist:

- leave the row unmapped
- surface it in a reconciliation report

### StaffDepartment -> Department matching order

1. exact code match
2. exact normalized name match
3. parent-aware code/name match when hierarchy is present

If ambiguous:

- leave unmapped

### StaffAttendance -> AttendanceRecord matching order

1. mapped `StaffMember.hr_employee`
2. exact date match
3. matching clock-in/clock-out/status when available

If ambiguous:

- leave unmapped

## Write Routing Plan

Shift writes one area at a time to reduce risk.

### Step 1: Attendance first

Why first:

- `clockin` already targets `hr.AttendanceRecord`
- attendance duplication is the clearest current drift point

Target behavior:

- `staff_mgmt` attendance actions create or update `hr.AttendanceRecord`
- `StaffAttendance` is only updated if needed as a compatibility shell during transition, and that shell must point back to the canonical `hr` row

### Step 2: Department ownership second

Target behavior:

- `staff_mgmt` department create/update flows create or update canonical `hr.Department`
- creation of new `school.Department` records stops
- any compatibility department rows in `staff_mgmt` bridge to the canonical `hr` department

### Step 3: Staff identity third

Target behavior:

- `staff_mgmt` staff create/update flows create or update canonical `hr.Employee`
- `StaffMember` becomes a compatibility profile around that canonical employee record

This ordering keeps the most operationally sensitive drift problem under control first.

## Read Routing Plan

Reads should gradually prefer bridged canonical data.

### staff_mgmt reads

- if bridge exists, use canonical `hr` data for core identity, department, and attendance fields
- if no bridge exists yet, fall back to legacy local fields

### reporting and analytics

- new or updated reports should source staff identity and attendance from `hr`
- `staff_mgmt` reports should migrate to canonical `hr` reads as bridges become available

### clockin

- remain unchanged in role
- continue reading `PersonRegistry`
- continue writing canonical staff attendance to `hr.AttendanceRecord`

## Legacy Model Treatment

### school.Staff

- compatibility-only
- no new business logic
- no new canonical integrations

### school.Department

- compatibility-only
- stop using it as the future hub for HR relationships
- begin moving surviving `hr` foreign keys toward `hr.Department` in later migration passes

This slice does not require immediate deletion, but it does require freezing new ownership growth.

## Migration Sequence

### Migration A: Add bridges

- add nullable staff, department, and attendance bridge fields in `staff_mgmt`

### Migration B: Backfill bridges

- backfill mappings using the conservative match order above
- log or report ambiguous/unmapped rows

### Migration C: Read preference update

- update serializers and views to prefer canonical bridged `hr` data

### Migration D: Write routing update

- reroute `staff_mgmt` attendance writes to `hr`
- reroute `staff_mgmt` department writes to `hr`
- reroute `staff_mgmt` staff writes to `hr`

### Migration E: Legacy freeze

- stop extending `school.Staff` and `school.Department` ownership
- document legacy-only status in code and tracker docs

## Reconciliation and Admin Visibility

Add a small reconciliation surface or admin report for transition safety.

Minimum useful outputs:

- unmapped `StaffMember` rows
- unmapped `StaffDepartment` rows
- unmapped `StaffAttendance` rows
- duplicate candidate mappings
- legacy attendance rows with no canonical `hr` record

Purpose:

- manual cleanup queue
- implementation confidence during rollout
- prevents silent incorrect merges

## Testing Strategy

Focus on bridge integrity and write-routing behavior.

Required coverage:

- bridge backfill links unambiguous staff rows to `hr.Employee`
- bridge backfill links unambiguous department rows to `hr.Department`
- ambiguous rows remain unmapped
- `staff_mgmt` attendance write actions create or update canonical `hr.AttendanceRecord`
- `clockin` continues updating `hr.AttendanceRecord`
- `staff_mgmt` read endpoints prefer bridged canonical `hr` values when available
- existing `staff_mgmt` screens still return usable payloads during transition

Recommended coverage:

- reconciliation view/report exposes unmapped records
- department creation in `staff_mgmt` no longer mirrors into `school.Department`
- staff creation in `staff_mgmt` creates or links `hr.Employee`

## Risks And Mitigations

### Risk: incorrect auto-merge between staff records

Mitigation:

- conservative match rules
- no auto-merge on ambiguity
- reconciliation report for unresolved rows

### Risk: hidden dual-write drift

Mitigation:

- canonical `hr` ownership defined explicitly
- write routing changed area by area
- avoid permanent dual-write as a target state

### Risk: staff_mgmt UI regressions during transition

Mitigation:

- keep compatibility models and endpoints in place initially
- switch reads to prefer bridged canonical records before removing anything

### Risk: continued legacy dependence on school.Department

Mitigation:

- treat `school.Department` as compatibility-only
- prevent new ownership growth there
- plan later foreign key migration from `hr` references that still point to `school.Department`

## Success Criteria

- `hr.Employee` is the canonical staff identity source
- `hr.Department` is the canonical department source
- `hr.AttendanceRecord` is the canonical staff attendance source
- `clockin` remains raw telemetry plus canonical attendance updater
- `staff_mgmt` remains operational, but reads and writes prefer canonical `hr` ownership
- ambiguous legacy mappings are visible for cleanup rather than silently merged

## Next Phase 4 Follow-Up

After this slice stabilizes:

1. complete remaining `school.Department` dependency removal from `hr`
2. reduce `staff_mgmt` compatibility writes further
3. plan physical retirement of parallel legacy models where safe
4. use the new stable ownership boundaries to drive larger monolith extraction work
