# Phase 2 Portal Thin Wiring Design

Date: 2026-03-29
Status: Drafted, pending user review before implementation
Scope: Student portal missing wiring, teacher portal backend wiring, and related portal-specific contract fixes

## Purpose

This document defines the Phase 2 thin wiring layer for student and teacher portals.

The goal is to connect existing frontend portal pages to real backend data without:

- refactoring the underlying module apps
- introducing new domain models
- changing ownership of existing finance, library, academics, e-learning, or timetable modules
- inventing new teacher workflows beyond thin adapters over current models

This design follows the approved approach:

- student portal gets student-scoped adapter endpoints
- teacher portal gets teacher-scoped adapter endpoints
- all wiring stays thin and reuses existing models and permission patterns

## Decision Summary

Chosen approach: thin portal adapter layer.

Why this approach was chosen:

- direct reuse of raw module endpoints would create permission mismatches
- the current student portal still depends on generic module routes for library and e-learning
- the teacher portal currently mixes generic APIs with static placeholder state
- the existing student and parent timetable endpoints return assessment history instead of timetable data, so a contract correction is required anyway

## Current-State Findings

## Student Portal

Current live coverage:

- dashboard
- academics grades
- report cards
- attendance summary
- attendance calendar
- assignments
- timetable
- invoices
- payments

Current gaps:

- `StudentPortalLibraryPage.tsx` uses generic `/library/...` routes
- `StudentPortalELearningPage.tsx` uses generic `/elearning/materials/`
- there is no dedicated student-scoped backend contract for library or e-learning
- current `student-portal/timetable/` returns assessment rows instead of timetable rows

Evidence:

- `sms_frontend/src/pages/studentPortal/StudentPortalLibraryPage.tsx`
- `sms_frontend/src/pages/studentPortal/StudentPortalELearningPage.tsx`
- `sms_backend/parent_portal/student_portal_urls.py`
- `sms_backend/parent_portal/student_portal_views.py`

## Teacher Portal

Current state:

- frontend pages exist for dashboard, classes, attendance, gradebook, resources, and timetable
- there is no dedicated backend namespace for teacher portal APIs
- dashboard pulls generic `/school/classes/` and `/communication/announcements/`
- classes page pulls generic `/school/classes/` and `/students/`
- attendance page posts directly to `/attendance/` with an unscoped class roster
- gradebook page has client-only save behavior
- resources page is fully local in-memory state
- timetable page calls `/timetable/` and falls back to sample data

Current risk:

- teacher pages are not reliably teacher-scoped
- some pages show placeholder behavior that looks live but is not
- frontend contracts are inconsistent across pages

Evidence:

- `sms_frontend/src/pages/teacherPortal/TeacherPortalDashboardPage.tsx`
- `sms_frontend/src/pages/teacherPortal/TeacherPortalClassesPage.tsx`
- `sms_frontend/src/pages/teacherPortal/TeacherPortalAttendancePage.tsx`
- `sms_frontend/src/pages/teacherPortal/TeacherPortalGradebookPage.tsx`
- `sms_frontend/src/pages/teacherPortal/TeacherPortalResourcesPage.tsx`
- `sms_frontend/src/pages/teacherPortal/TeacherPortalTimetablePage.tsx`

## Architecture Decision

## Student Portal Placement

Student portal wiring remains inside the existing `parent_portal` Django app.

Reason:

- the repo already uses `parent_portal.student_portal_urls` and `parent_portal.student_portal_views`
- this keeps the student portal consistent with the current code layout
- the needed work is additive and does not justify a new app

## Teacher Portal Placement

Teacher portal wiring will be added as a new thin namespace under the existing `parent_portal` app:

- `parent_portal/teacher_portal_urls.py`
- `parent_portal/teacher_portal_views.py`

The route mount will be added in `school/urls.py` as:

- `path('teacher-portal/', include('parent_portal.teacher_portal_urls'))`

Reason:

- it creates a clean API contract for the existing SPA teacher portal routes
- it avoids polluting `school/views.py` further
- it keeps all portal adapters in one place

## Permission Model

## Student Portal Permissions

Student portal views continue using:

- `permissions.IsAuthenticated`
- `HasModuleAccess`
- `module_key = "STUDENT_PORTAL"`

Portal adapters must not depend on raw `LIBRARY` or `ELEARNING` access for students.

Reason:

- students should access student portal features through the student portal permission boundary
- depending on raw module permissions would make the portal brittle and inconsistent

## Teacher Portal Permissions

Teacher portal thin adapters will use teacher/admin role access plus teacher-scoped querysets.

Phase 2 rule:

- allow `TEACHER`, `ADMIN`, and `TENANT_SUPER_ADMIN`
- enforce teacher ownership or assignment scope on querysets

Phase 2 does not introduce a new `TEACHER_PORTAL` module key because:

- there is no current backend module key contract for it
- adding a new module key is a separate RBAC catalog change

This is acceptable for Phase 2 because the routes will still be API-restricted by role and scoped by teacher assignment.

## Student Portal API Contract

All routes below are mounted under `/api/student-portal/` because the frontend `apiClient` already prefixes `/api`.

## 1. GET `/student-portal/library/`

Purpose:

- replace direct frontend calls to generic library endpoints
- return only the student-facing library data needed by the portal page

Response contract:

```json
{
  "stats": {
    "available_resources": 0,
    "currently_borrowed": 0,
    "overdue": 0,
    "due_soon": 0
  },
  "resources": [
    {
      "id": 1,
      "title": "Book Title",
      "author": "Author Name",
      "isbn": "123",
      "category_name": "Fiction",
      "available_copies": 2,
      "total_copies": 4,
      "resource_type": "Book"
    }
  ],
  "borrowed": [
    {
      "id": 10,
      "resource_title": "Book Title",
      "borrow_date": "2026-03-20",
      "due_date": "2026-03-27",
      "return_date": null,
      "status": "ISSUED"
    }
  ]
}
```

Data source:

- `library.LibraryMember`
- `library.CirculationTransaction`
- `library.LibraryResource`

Scoping rule:

- resolve the logged-in student
- find that student's matching library member record
- return only that student's borrowings

## 2. GET `/student-portal/elearning/`

Purpose:

- replace direct student portal dependency on generic e-learning material routes
- return materials relevant to the student's active class

Response contract:

```json
{
  "materials": [
    {
      "id": 1,
      "title": "Fractions Revision",
      "subject": "Mathematics",
      "type": "PDF",
      "description": "Revision notes",
      "file_url": "/media/materials/file.pdf",
      "external_url": "",
      "created_at": "2026-03-01T10:00:00Z",
      "grade_level": "Grade 6"
    }
  ]
}
```

Data source:

- `elearning.CourseMaterial`
- `elearning.Course`
- active `Enrollment`

Scoping rule:

- if the student has an active enrollment, filter materials by `course.school_class`
- include teacher and subject context where available

Mapping rule:

- normalize `material_type` to the frontend's `type`
- map `link_url` to `external_url`
- expose grade/class label from course or class context

## 3. GET `/student-portal/timetable/`

Purpose:

- correct the existing wrong timetable contract
- return actual timetable entries for the student's class

Current bug being corrected:

- current implementation returns `AssessmentGrade` history, not timetable rows

Response contract:

```json
[
  {
    "id": 1,
    "day": "Monday",
    "start_time": "08:00:00",
    "end_time": "09:00:00",
    "subject_name": "Mathematics",
    "class_name": "Grade 6A",
    "room": "Room 3",
    "period_number": 1
  }
]
```

Data source:

- `timetable.TimetableSlot`
- active `Enrollment`

Scoping rule:

- use the student's active enrolled class
- return timetable slots for that class
- order by `day_of_week`, then `period_number`

## Teacher Portal API Contract

All routes below are mounted under `/api/teacher-portal/`.

The teacher portal is adapter-only in Phase 2.

It will reuse:

- `school.TeacherAssignment`
- `school.Assessment`
- `school.AssessmentGrade`
- `school.AttendanceRecord`
- `school.Enrollment`
- `elearning.Course`
- `elearning.CourseMaterial`
- `timetable.TimetableSlot`
- `communication.Announcement`

## 1. GET `/teacher-portal/dashboard/`

Purpose:

- provide a single backend-driven dashboard payload for the teacher portal home page

Response contract:

- teacher identity summary
- assigned classes
- announcement list
- basic counts for classes, announcements, pending attendance, and timetable items today

Scoping rule:

- classes are derived from active `TeacherAssignment`
- announcements remain school-wide, limited to a small recent list

## 2. GET `/teacher-portal/classes/`

Purpose:

- replace generic class and student fetches with teacher-scoped rosters

Response contract:

```json
{
  "classes": [
    {
      "id": 1,
      "name": "Grade 6A",
      "stream": "A",
      "student_count": 32
    }
  ],
  "rosters": {
    "1": [
      {
        "id": 14,
        "full_name": "Jane Doe",
        "admission_number": "ADM001"
      }
    ]
  }
}
```

Scoping rule:

- classes come only from the requesting teacher's active `TeacherAssignment` rows
- rosters come from active `Enrollment` rows for those class ids

## 3. GET `/teacher-portal/attendance/`

Purpose:

- return teacher-scoped class roster plus any already-recorded statuses for a selected date

Query params:

- `class_id`
- `date`

Response contract:

```json
{
  "class": {
    "id": 1,
    "name": "Grade 6A"
  },
  "date": "2026-03-29",
  "students": [
    {
      "student_id": 14,
      "full_name": "Jane Doe",
      "admission_number": "ADM001",
      "status": "Present",
      "notes": ""
    }
  ]
}
```

## 4. POST `/teacher-portal/attendance/`

Purpose:

- save attendance through a teacher-scoped batch contract instead of posting raw arrays to the generic attendance endpoint

Request contract:

```json
{
  "class_id": 1,
  "date": "2026-03-29",
  "records": [
    {
      "student_id": 14,
      "status": "Present",
      "notes": ""
    }
  ]
}
```

Behavior:

- verify teacher can access the selected class
- upsert attendance rows for that date
- keep status values aligned to the model choices:
  - `Present`
  - `Absent`
  - `Late`
  - `Excused`

Frontend note:

- the teacher attendance page currently uses `P`, `A`, `L`, `E`
- frontend must map those codes to the model values above before submission

## 5. GET `/teacher-portal/gradebook/`

Purpose:

- turn the gradebook page into a real backend-backed view without creating a new grading system

Query params:

- `class_id`
- `subject_id`
- optional `assessment_id`

Response contract:

- teacher-assigned classes
- teacher-assigned subjects for the selected class
- existing assessments for the selected class and subject
- selected class roster
- current grades for the chosen assessment

Phase 2 rule:

- gradebook works against existing assessments only
- Phase 2 does not create new assessments from the teacher portal

## 6. POST `/teacher-portal/gradebook/`

Purpose:

- save bulk grades for an existing assessment using current `AssessmentGrade` rules

Request contract:

```json
{
  "assessment": 55,
  "grades": [
    {
      "student": 14,
      "raw_score": 78,
      "remarks": ""
    }
  ]
}
```

Behavior:

- verify the teacher is assigned to the assessment's class
- reuse the existing grade percentage and band logic
- update or create `AssessmentGrade` rows

## 7. GET `/teacher-portal/resources/`

Purpose:

- replace local in-memory resource data with real course material data

Response contract:

- teacher-owned courses
- selected course materials

Phase 2 limitation:

- resources remain course-linked
- page will need a course selector
- no binary upload implementation in this phase
- supported create mode is metadata plus `file_url` or `link_url` only

## 8. POST `/teacher-portal/resources/`

Purpose:

- create a new `CourseMaterial` row against a teacher-owned course

Minimal Phase 2 request contract:

```json
{
  "course": 12,
  "title": "Revision Notes",
  "material_type": "PDF",
  "file_url": "/media/notes/revision.pdf",
  "link_url": "",
  "content": "",
  "sequence": 1
}
```

## 9. DELETE `/teacher-portal/resources/<id>/`

Purpose:

- remove a teacher-owned course material row

Behavior:

- teacher can only delete materials belonging to their own courses

## 10. GET `/teacher-portal/timetable/`

Purpose:

- replace direct generic timetable fetches and remove dependence on sample data

Response contract:

```json
[
  {
    "id": 1,
    "day": "Monday",
    "start_time": "08:00:00",
    "end_time": "09:00:00",
    "subject_name": "Mathematics",
    "class_name": "Grade 6A",
    "room": "Room 3",
    "period_number": 1
  }
]
```

Scoping rule:

- return only `TimetableSlot` rows assigned to the requesting teacher

## Required Frontend Changes

## Student Portal Frontend

Files:

- `sms_frontend/src/pages/studentPortal/StudentPortalLibraryPage.tsx`
- `sms_frontend/src/pages/studentPortal/StudentPortalELearningPage.tsx`

Changes:

- switch to `/student-portal/library/`
- switch to `/student-portal/elearning/`
- keep UI shape the same where possible

Additional contract fix:

- the existing timetable page should continue calling `/student-portal/timetable/`, but backend output will change to actual timetable data

## Teacher Portal Frontend

Files:

- `sms_frontend/src/pages/teacherPortal/TeacherPortalDashboardPage.tsx`
- `sms_frontend/src/pages/teacherPortal/TeacherPortalClassesPage.tsx`
- `sms_frontend/src/pages/teacherPortal/TeacherPortalAttendancePage.tsx`
- `sms_frontend/src/pages/teacherPortal/TeacherPortalGradebookPage.tsx`
- `sms_frontend/src/pages/teacherPortal/TeacherPortalResourcesPage.tsx`
- `sms_frontend/src/pages/teacherPortal/TeacherPortalTimetablePage.tsx`

Changes:

- retarget each page to `/teacher-portal/...`
- remove static sample fallback where real backend data exists
- align the attendance status mapping
- replace client-only grade "save" behavior with a real bulk save request
- replace local resource state with backend-driven course material state

## Files In Scope

Backend:

- `sms_backend/parent_portal/student_portal_urls.py`
- `sms_backend/parent_portal/student_portal_views.py`
- `sms_backend/parent_portal/teacher_portal_urls.py`
- `sms_backend/parent_portal/teacher_portal_views.py`
- `sms_backend/school/urls.py`

Frontend:

- student portal library and e-learning pages
- all six teacher portal pages

Documentation:

- `docs/MASTER_DEBUG_REGISTER.md`
- `docs/BLUEPRINT_GAP_ANALYSIS.md`

## Files Explicitly Out of Scope

- ULID implementation
- finance arrears carry-forward
- new teacher business workflows
- assessment creation flows from teacher portal
- file upload storage pipeline changes
- HR and staff model consolidation
- module catalog refactor for a new `TEACHER_PORTAL` key

## Error Handling Rules

- if student resolution fails, student portal endpoints return empty but valid student-facing payloads
- if teacher has no assigned classes, teacher portal endpoints return empty collections, not server errors
- if a teacher requests a class they are not assigned to, return `403`
- if required query params are missing for teacher attendance or gradebook, return `400`
- if referenced assessment, class, course, or material does not exist, return `404`

## Testing Strategy

## Backend

- student portal library view returns only the current student's borrowing data
- student portal e-learning view returns only class-relevant materials
- student portal timetable returns `TimetableSlot` data, not assessment data
- teacher portal classes endpoint returns only assigned classes and rosters
- teacher portal attendance blocks access to unassigned classes
- teacher portal attendance save performs idempotent upsert behavior
- teacher portal gradebook save persists bulk grades for existing assessments
- teacher portal resources only exposes and mutates teacher-owned course materials
- teacher portal timetable returns only teacher-owned timetable slots

## Frontend

- student portal library page renders live resource and borrowing data
- student portal e-learning page renders live materials
- teacher dashboard renders live assigned class counts and announcements
- teacher attendance loads a real roster and saves successfully
- teacher gradebook reads and writes real grades
- teacher resources page reads, creates, and deletes real rows
- teacher timetable renders real schedule data without sample fallback

## Implementation Order

1. Correct the existing student portal timetable contract.
2. Add student portal library and e-learning endpoints.
3. Retarget the two student portal pages.
4. Add teacher portal backend namespace and read-only endpoints first.
5. Retarget teacher dashboard, classes, and timetable pages.
6. Add teacher attendance read/write adapter.
7. Add teacher gradebook read/write adapter.
8. Add teacher resources read/create/delete adapter.
9. Retarget the remaining teacher portal pages.
10. Update docs and close or narrow the related debug register items.

## Risks and Mitigations

- Risk: teacher portal routes expose more data than intended.
  - Mitigation: all class, grade, attendance, and resource queries must be derived from `TeacherAssignment` or teacher-owned course rows.

- Risk: frontend contracts drift from current page expectations.
  - Mitigation: adapt backend payloads to current page shapes where practical, and only change frontend where the current page is static or wrong.

- Risk: timetable fixes break existing student portal rendering.
  - Mitigation: treat timetable correction as a known contract change and retest that page explicitly.

- Risk: resource upload expectations exceed current backend storage support.
  - Mitigation: Phase 2 supports metadata plus URL-backed material records only; full file handling remains a later enhancement.

## Success Criteria

- student portal library page no longer calls generic library endpoints
- student portal e-learning page no longer calls generic e-learning endpoints
- student portal timetable returns real timetable data
- teacher portal no longer depends on generic unscoped student/class fetches
- teacher gradebook saves real grades
- teacher resources page stops using in-memory placeholder data
- teacher timetable stops depending on sample data
- Phase 2 remains a wiring pass, not a module refactor

