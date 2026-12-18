# Design specification — CourseWaitlist

## Service boundary

A single in-memory `CourseWaitlist` instance represents one course offering. It owns capacity, active enrollments, and the ordered waitlist. Callers provide a learner identifier and prerequisite result. No other registration-platform capabilities are included.

## Data/API design

- `CourseWaitlist(capacity: int)`: constructs the offering; rejects non-positive capacity.
- `enroll(learner_id: str, prerequisite_met: bool) -> Result`: validates input, checks active state, applies prerequisite rule, then enrolls or queues.
- `drop(learner_id: str) -> Result`: removes an active enrollment and promotes the next eligible queue entry, if any.
- `snapshot() -> dict`: returns copied state for diagnostics and tests.
- `Result`: immutable status/message/learner ID and optional promoted learner ID.
- Waitlist entries contain learner ID and prerequisite eligibility snapshot.

## Business assumptions

1. Prerequisite eligibility is a required boolean supplied by the caller.
2. A learner who fails the prerequisite is neither enrolled nor waitlisted.
3. A learner can have only one active record for this offering.
4. A duplicate enrollment while enrolled or waitlisted does not mutate state.
5. When a seat opens, the service scans from the head. An ineligible entry is removed and skipped permanently; the first eligible entry is promoted. This policy avoids blocking the queue indefinitely.
6. A drop is valid only for a currently enrolled learner. A waitlisted learner cannot use the drop operation.

## Invariants

- Enrollment count never exceeds capacity.
- A learner cannot be both enrolled and waitlisted.
- No duplicate learner IDs exist in the waitlist.
- Every waitlist ID corresponds to exactly one queue entry.
- Capacity and state changes occur atomically under the same lock.

## Concurrency and persistence

A single `RLock` serializes all mutations and snapshots. The critical section includes duplicate detection, capacity check, state change, and promotion. This is adequate for the required single-process in-memory prototype. It is not a substitute for database transactions in a multi-process deployment. A durable implementation should use a transaction and enforce a unique active `(offering_id, learner_id)` key; capacity allocation and promotion must share the transaction/locking boundary.

## Tradeoffs

- A set provides fast membership checks; a deque preserves FIFO order.
- A companion waitlisted-ID set avoids linear duplicate checks.
- Eligibility is stored with each queue entry so the promotion policy is explicit and testable. In production, eligibility should be revalidated against the source of truth at promotion time.
- The prototype favors a small, auditable service over a configurable policy engine.
