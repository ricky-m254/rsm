# HR Department Foreign-Key Cleanup Design

Date: 2026-03-30
Phase: Phase 4 - Architecture Consolidation
Status: Approved in conversation, pending user review of written spec
Scope: Physically remove the remaining HR-owned `school.Department` foreign-key dependencies while keeping the Academics-side `school.Department` model and shared endpoint intact for now

## Why This Slice Matters

The previous bridge-first consolidation established `hr.Department` as the canonical department owner for staff operations, but four HR-owned models still point directly to `school.Department`:

- `hr.Position.department`
- `hr.Employee.department`
- `hr.WorkSchedule.department`
- `hr.JobPosting.department`

As long as those foreign keys still target `school.Department`, HR remains only partially consolidated. This slice finishes the physical ownership cleanup for the HR boundary without attempting to remove `school.Department` from the wider system.

## Decision Summary

Use staged field replacement rather than an in-place foreign-key retarget.

Recommended path:

1. add temporary nullable `department_hr` foreign keys pointing to `hr.Department`
2. backfill from existing `school.Department -> hr.Department` bridges
3. switch serializers, views, and filters to use the HR-owned field while preserving the external API field name `department`
4. remove the old `school.Department` foreign keys
5. rename `department_hr` back to `department`

This is the safest way to achieve a real physical cleanup without risking a one-shot data rewrite against mixed legacy rows.

## Goals

- Remove direct `school.Department` foreign-key ownership from HR-owned models
- Make `hr.Department` the physical and logical department target for the four HR-owned models in scope
- Preserve current HR API field names where practical
- Keep `hr.Department.school_department` as the compatibility bridge back to `school.Department`
- Isolate this cleanup to the HR boundary without changing the Academics/shared department surface in this slice

## Non-Goals

- Removing `school.Department` from the codebase
- Replacing the Academics-side department model or shared school department endpoint
- Reworking non-HR apps that still read or own `school.Department`
- Broad platform-wide department identity unification outside the HR boundary

## In-Scope Models

- `hr.Position`
- `hr.Employee`
- `hr.WorkSchedule`
- `hr.JobPosting`

## Out-Of-Scope Models

- `school.Department`
- Academics serializers and views that are explicitly backed by `school.Department`
- Non-HR modules that may still read `school.Department`

## Current-State Problem

Current canonical ownership after the previous slice:

- department truth: `hr.Department`
- compatibility shadow: `school.Department`

Current physical mismatch:

- several HR-owned models still point to `school.Department`
- HR serializers and filters therefore still partly depend on school department ids and names
- callers can still accidentally rely on school department ids in HR API interactions

This means the architecture is only partially consolidated even though the ownership decision has already been made.

## Target End State

After this slice:

- `hr.Position.department` points to `hr.Department`
- `hr.Employee.department` points to `hr.Department`
- `hr.WorkSchedule.department` points to `hr.Department`
- `hr.JobPosting.department` points to `hr.Department`
- `hr.Department.school_department` remains as the compatibility shadow link
- `school.Department` remains available for Academics and older shared flows, but it is no longer the direct foreign-key target for these HR-owned tables

## Approaches Considered

### Recommended: staged field replacement

Add temporary `department_hr` foreign keys, backfill them, switch code to read/write through the HR-owned field, remove the old foreign keys, then rename `department_hr` back to `department`.

Pros:

- safest migration sequence
- easy to verify between steps
- preserves external field names
- handles unmapped legacy school departments gracefully

Cons:

- more migrations
- temporary duplicate fields during transition

### Alternative: direct in-place retarget

Rewrite the existing `department` column ids and then alter the foreign-key target directly to `hr.Department`.

Pros:

- fewer temporary fields
- shorter migration history

Cons:

- higher risk if legacy rows are not fully mapped
- harder to inspect and recover from partial issues

### Rejected: permanent compatibility translation

Keep the schema as-is and rely on bridge logic forever.

Reason for rejection:

- does not complete the physical cleanup requested in this slice

## Temporary Field Plan

Add the following temporary nullable fields:

- `Position.department_hr -> hr.Department`
- `Employee.department_hr -> hr.Department`
- `WorkSchedule.department_hr -> hr.Department`
- `JobPosting.department_hr -> hr.Department`

Why `department_hr`:

- explicit during transition
- avoids field-name collision with the existing `department`
- easy to rename back to `department` after the old field is removed

## Backfill Rules

For each in-scope HR-owned row:

1. if the old `department` is null, leave `department_hr` null
2. if the referenced `school.Department` already has `hr_department_profile`, use that mapped `hr.Department`
3. if no mapped `hr.Department` exists, create one from the school department:
   - `name` from `school.Department.name`
   - `code` from a deterministic compatibility-safe generator
   - `description` from `school.Department.description`
   - `is_active` from `school.Department.is_active`
   - `head` mapped where possible from the school department head into an HR employee
   - `school_department` set back to the source `school.Department`
4. set the new `department_hr` foreign key
5. preserve one-to-one compatibility rather than trying to merge multiple school departments into one in this slice

## Compatibility Rules

### API field naming

External HR APIs should continue exposing the field name `department`.

During transition:

- serializer input should write to `department_hr`
- serializer output should expose the same field name `department`
- view filters should interpret `department` query params as `hr.Department` ids, not `school.Department` ids

### Contract consequence

The field name can remain stable, but the meaning changes:

- before cleanup: HR API `department` values corresponded to `school.Department.id`
- after cleanup: HR API `department` values correspond to `hr.Department.id`

This contract change is important enough that all relevant serializers, viewsets, and filters must move together in one implementation slice.

## Code-Touch Plan

### `hr.models`

- add temporary `department_hr` fields on the four in-scope models
- later remove old `department` fields
- rename `department_hr` back to `department`

### `hr.serializers`

Update the serializers that expose or accept department references:

- `PositionSerializer`
- `EmployeeSerializer`
- `WorkScheduleSerializer`
- `JobPostingSerializer`
- serializer helpers that derive `department_name`

### `hr.views`

Update view logic that filters, reads, or writes those department fields:

- `EmployeeViewSet`
- `PositionViewSet`
- `WorkScheduleViewSet`
- `JobPostingViewSet`
- employment summary logic
- department-based analytics and report queries

### Migrations

Required sequence:

1. add `department_hr` fields
2. backfill `department_hr`
3. switch code to use the HR-owned fields
4. remove legacy `department` foreign keys to `school.Department`
5. rename `department_hr` to `department`

### Tests

Add focused regression coverage for:

- backfill creates or links `hr.Department`
- serializer reads and writes use HR department ids
- department-based filters use `hr.Department`
- employee, position, work schedule, and job posting create/update flows continue to work
- HR analytics/report endpoints still group and count correctly by department

## Migration Safety Rules

- keep all temporary fields nullable until the backfill is complete
- never fail the backfill just because a school department lacks an existing HR mapping
- create missing canonical `hr.Department` rows when necessary
- keep `hr.Department.school_department` after cleanup as the compatibility anchor
- do not remove the Academics-side `school.Department` model in this slice
- do not split the contract change across separate runtime releases inside this repo work; serializers, filters, and writes should move together

## Risks And Mitigations

### Risk: old school department ids are still used by external HR API callers

Mitigation:

- keep the API field name stable
- explicitly retarget serializer validation and filters to `hr.Department`
- add focused regression tests around department-based HR routes

### Risk: unmapped school departments break the data migration

Mitigation:

- create compatibility `hr.Department` rows during backfill
- link those rows back to the original `school.Department`

### Risk: reporting or analytics still group on the old field

Mitigation:

- include all department-based report and analytics queries in the same slice
- run focused compile and test verification on those endpoints

### Risk: cleanup leaks into Academics ownership

Mitigation:

- keep the slice restricted to the four HR-owned foreign keys
- leave Academics and the shared school department surface unchanged

## Success Criteria

- repo search no longer finds `school.Department` as the foreign-key target for the four in-scope HR-owned models
- HR serializers resolve department ids and names through `hr.Department`
- HR department-based filters operate on `hr.Department` ids
- existing data remains accessible after backfill
- `hr.Department.school_department` remains available as the compatibility bridge
- the Academics-side `school.Department` surface remains intact and unaffected by this slice

## Verification Plan

Minimum verification:

- `py_compile` on changed HR files and migrations
- focused Django test file for this cleanup slice
- targeted assertions for create, update, filter, and analytics behavior

Expected environment caveat:

- runtime Django tests remain blocked unless PostgreSQL is available on `localhost:5432`

## Follow-Up After This Slice

Once these four HR-owned foreign keys are physically moved:

1. reassess whether any remaining HR runtime logic still depends on school department ids
2. shrink the compatibility role of `school.Department` further
3. plan a later Academics/shared department consolidation only as its own scoped slice
