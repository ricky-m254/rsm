# Student ULID Design

Date: 2026-03-30
Phase: Phase 4 - Architecture Consolidation
Status: Approved for slice 1 implementation after user review
Scope: Add `Student.ulid` with backfill and read-only API exposure while keeping `admission_number`, numeric primary keys, and current login flows unchanged

## Why This Slice Comes First

The current repo uses tenant-local `Student.id` and school-specific `admission_number` as the main learner identifiers. That works for day-to-day school operations, but it does not provide the blueprint's lifelong learner identity spine.

This slice adds that spine without breaking existing flows. It is intentionally additive so that later Phase 4 work can unify staff, departments, attendance, and monolith boundaries on top of a stable identity model instead of changing contracts and storage at the same time.

## Goals

- Introduce a globally unique, opaque learner identity on `Student`
- Backfill existing student rows safely
- Expose the new identity read-only in existing API responses
- Preserve current `admission_number` behavior, URLs, filters, reports, and logins
- Create a clean migration path for future cross-tenant and alumni continuity work

## Non-Goals

- Replacing `admission_number`
- Replacing integer primary keys
- Switching login usernames from `admission_number` to ULID
- Re-keying foreign keys away from `Student.id`
- Implementing cross-tenant learner merge logic
- Unifying staff, department, or attendance models in this slice

## Chosen Approach

Add `ulid` directly to `school.Student` as a durable identity field.

Why this approach:

- Lowest regression risk: existing relationships and contracts stay intact
- Strong long-term base: every student gets a stable opaque identity now
- Easy future expansion: later services can resolve learners by ULID without rewriting current school workflows first
- Avoids introducing a second identity table before the domain boundaries are ready

## Data Model

Add a new field to `Student`:

- `ulid = models.CharField(max_length=26, unique=True, null=False, db_index=True, editable=False)`

Design notes:

- ULID stays string-based because that is the portable contract format we will expose externally.
- Length `26` matches canonical Crockford Base32 ULID text format.
- `editable=False` helps keep it server-owned.
- `db_index=True` is explicit even though uniqueness also creates an index, because this field is intended to become a primary external lookup key later.

## ULID Generation Strategy

Use a repo-local ULID generator rather than adding a new dependency in this slice.

Implementation requirements:

- 48-bit timestamp component in milliseconds
- 80-bit randomness component from `secrets.token_bytes`
- Crockford Base32 uppercase output
- Fixed-length 26-character string

Why local generation now:

- Keeps this first slice self-contained
- Avoids dependency risk during an identity migration
- Makes testing straightforward

Future note:

- If the system later standardizes on a shared identifier library for multiple bounded contexts, the generator can be swapped behind a small utility boundary without changing stored values

## Migration Plan

Use a three-step migration sequence to avoid table-wide unsafe constraints before data exists.

### Migration A: Add Field

- Add nullable `Student.ulid`
- Do not enforce uniqueness or non-null yet

### Migration B: Backfill Data

- Run a data migration that assigns a ULID to every student where `ulid` is null
- Generate values row-by-row and retry on rare collision
- Keep the migration idempotent so reruns only touch null rows

Tenant note:

- `Student` is a tenant app model, so the migration must be safe when applied across tenant schemas
- The backfill logic must use the historical `Student` model from `apps.get_model` rather than importing runtime models directly

### Migration C: Enforce Constraints

- Alter `Student.ulid` to `null=False`
- Add `unique=True`
- Keep it indexed

## Runtime Behavior

### New Student Creation

- New students automatically receive a ULID at creation time
- ULID generation happens server-side, not from request payloads

### Existing Student Behavior

- `admission_number` remains the human and operational identifier
- Current login usernames stay unchanged
- Existing `student_id` query parameters and internal joins stay unchanged

## API Contract Changes

Expose `ulid` as read-only in response payloads that already expose student identity.

Initial response surfaces:

- `StudentSerializer`
- finance student reference serializer
- other serializer or thin response shapes already returning both `id` and `admission_number` where the change is low-risk and directly useful

Rules:

- Do not require clients to send `ulid`
- Do not accept client writes to `ulid`
- Do not replace existing `id` fields in this slice
- Do not replace `admission_number` in this slice

Contract intent:

- External consumers can begin storing ULID now
- Existing consumers remain fully compatible

## Backward Compatibility

This slice is intentionally additive.

Guaranteed unchanged:

- student creation payloads
- admission number generation modes
- student portal login by admission number username
- parent portal child resolution logic
- finance relations keyed by `student_id`
- report exports keyed by existing IDs and admission numbers

## Testing Strategy

Add focused tests only for this slice.

Required coverage:

- new student records receive a ULID automatically
- backfill migration fills null ULIDs for historical students
- backfill leaves already-populated ULIDs unchanged
- serializer responses include `ulid`
- serializer writes do not allow client override of `ulid`
- existing admission-number creation flows still pass unchanged

Recommended smoke checks:

- list and retrieve student endpoints return `ulid`
- finance student reference payload exposes `ulid` alongside existing fields
- parent/student login paths remain unchanged

## Risks And Mitigations

### Risk: accidental contract breakage

Mitigation:

- additive response fields only
- no request contract change
- no login flow change

### Risk: migration collision or partial backfill

Mitigation:

- generate with timestamp + cryptographic randomness
- backfill only null rows
- retry on collision before save
- enforce uniqueness only after data migration

### Risk: future confusion between admission number and ULID

Mitigation:

- document clear semantics:
  - `admission_number`: operational, human-facing, school-local
  - `ulid`: opaque, durable learner identity spine

## Phase 4 Boundary After This Slice

Once `Student.ulid` exists and is exposed safely, the next Phase 4 work should proceed in this order:

1. Design a canonical staff identity model across `school`, `hr`, and `staff_mgmt`
2. Design department ownership consolidation across the same modules
3. Design attendance unification with explicit student-versus-staff boundaries
4. Use those stable model boundaries to extract responsibilities out of the `school` monolith

This ordering matters because model unification and monolith extraction are safer once identity semantics are explicit.

## Acceptance Criteria

- every `Student` row has a non-null unique ULID
- new students automatically receive ULIDs
- student APIs expose ULID read-only
- no existing admission-number or login flow changes
- focused tests cover generation, backfill, serializer exposure, and compatibility
