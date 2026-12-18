# CourseWaitlist — bounded course registration slice

## Scope

This repository implements enrollment, dropping, and FIFO waitlist promotion for **one course offering**. It uses the assessment's permitted in-memory fallback. There is no frontend, database, authentication, payment flow, or course catalog.

## Requirements and assumptions

- Capacity is a positive integer fixed when the service is created.
- A learner must satisfy the prerequisite (`prerequisite_met=True`) to enroll or enter the waitlist.
- A learner may have at most one active state: enrolled or waitlisted.
- Duplicate requests are idempotently rejected with `already_enrolled` or `already_waitlisted`.
- **Waitlist eligibility policy:** eligibility is captured when the learner joins. If a queued learner is found ineligible when promotion is attempted (for example, an external prerequisite change), that learner is removed and skipped permanently; the next eligible learner is considered. If nobody eligible remains, the seat stays open.
- A drop applies only to an enrolled learner. Dropping a waitlisted or unknown learner returns `not_enrolled` and changes nothing.
- A learner who has dropped may submit a new enrollment request later.

## Setup and run

Requires Python 3.10+; no third-party packages are needed.

From the repository root:

```bash
python -m unittest discover -s tests -v
```

Run a small interactive example:

```bash
python - <<'PY'
from coursewaitlist.service import CourseWaitlist

offering = CourseWaitlist(capacity=2)
print(offering.enroll("learner-101", True))
print(offering.enroll("learner-102", True))
print(offering.enroll("learner-103", True))
print(offering.drop("learner-101"))
print(offering.snapshot())
PY
```

## Service/API design

`CourseWaitlist(capacity)` exposes:

- `enroll(learner_id, prerequisite_met) -> Result`
- `drop(learner_id) -> Result`
- `snapshot() -> dict` (read-only copy for diagnostics/tests)

`Result.status` is a stable machine-readable outcome; `Result.message` is a human-readable explanation. Enrollment outcomes: `enrolled`, `waitlisted`, `already_enrolled`, `already_waitlisted`, `prerequisite_not_met`, `invalid_request`. Drop outcomes: `dropped`, `dropped_and_promoted`, `not_enrolled`, `invalid_request`.

## State and invariants

- `enrolled`: set of learner IDs.
- `waitlist`: FIFO deque of entries containing learner ID and prerequisite snapshot.
- `waitlisted_ids`: companion set for constant-time duplicate detection.
- `len(enrolled) <= capacity`.
- Enrolled and waitlisted sets are disjoint.
- Each learner appears at most once in the waitlist.
- Available seats equal `capacity - len(enrolled)` and never become negative.
- All mutations and snapshots use the same re-entrant lock.

## Transaction/concurrency approach

Every enrollment and drop transition is performed under one process-local `RLock`. This serializes competing requests and makes the capacity check plus state mutation atomic within one process. The concurrency test launches 20 simultaneous requests against capacity 5 and verifies exactly 5 enrollments, 15 waitlist entries, and no overbooking.

This is deliberately not a distributed or durable transaction. A production multi-process service would need a database transaction/row lock or equivalent serialization around capacity allocation and queue promotion, plus durable unique constraints for active learner/offering membership.

## Limitations / follow-up risks

- State is lost when the process exits; no persistence or recovery.
- Locking is process-local and does not coordinate multiple workers/hosts.
- Prerequisite status is supplied by the caller rather than resolved from an authoritative student/course system. The waitlist stores the eligibility snapshot; production should re-check the authoritative prerequisite at promotion time.
- The prototype models one offering and does not include identity, authorization, audit history, deadlines, or cancellation policies.
- FIFO is based on the order in which requests acquire the lock, which is the service's accepted order under concurrency.

## AI-assisted engineering record

See [`AI-USE-RECORD.md`](AI-USE-RECORD.md) for prompts, decision review, and verification evidence.
