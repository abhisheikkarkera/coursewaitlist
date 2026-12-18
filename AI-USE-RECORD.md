# AI-assisted engineering use record

This record describes the AI assistance used to shape this assessment implementation. The candidate should review the code and be prepared to explain every decision before submission.

## Prompt 1 — requirement decomposition

**Prompt used (summary):** “Analyze the CourseWaitlist assessment. Identify the smallest service boundary, state invariants, prerequisite and waitlist assumptions, required outcomes, and focused test cases.”

**Relevant AI response summary:** Keep the implementation to one offering; model enrolled learners and a FIFO queue; reject prerequisite failures; prevent active duplicates; make drop plus promotion one atomic state transition; explicitly document what happens to an ineligible queue entry.

**Disposition:** Accepted the bounded service boundary, active-state duplicate rule, and need for explicit invariants. The waitlist policy was made explicit as “remove and skip ineligible entries permanently” rather than leaving the policy ambiguous.

**Informed:** `DESIGN.md`, `coursewaitlist/service.py`, and tests.

## Prompt 2 — implementation review

**Prompt used (summary):** “Review a small in-memory enrollment/waitlist service for overbooking, duplicate records, FIFO promotion, invalid drops, and concurrency hazards. Suggest focused tests.”

**Relevant AI response summary:** Capacity check and insertion must be in the same critical section; drop and promotion must be atomic; use a membership set alongside the FIFO queue; verify concurrent enrollment cannot exceed capacity.

**Disposition:** Accepted the single-lock critical section, queue-plus-set structure, and concurrency test. Kept the implementation dependency-free and did not add a database, frontend, or configurable policy engine because those are outside scope.

**Informed:** `coursewaitlist/service.py` and `tests/test\_service.py`.

## Prompt 3 — independent verification plan

**Prompt used (summary):** “Create a verification matrix covering available/full capacity, duplicates, FIFO, prerequisite failure, invalid/repeated drops, ineligible queue entries, and simultaneous enrollment.”

**Relevant AI response summary:** Use focused unit tests for each behavior and a barrier-based thread test to issue concurrent enrollment requests against a small capacity.

**Disposition:** Accepted and implemented. The ineligible-front test simulates a prerequisite becoming invalid after queue entry; ordinary API calls reject ineligible learners before they can enter the queue.

**Informed:** `tests/test\_service.py`.

## Verification evidence

Run from the project root:

```bash
python -m unittest discover -s tests -v
```

The test suite checks the business outcomes and snapshots before/after invalid operations. The concurrency test launches 20 threads against capacity 5 and asserts that exactly 5 are enrolled, 15 are waitlisted, and no seat over-allocation occurs.

The AI suggestions were treated as proposals, not proof. The implementation is verified by executable tests and internal state invariants (`\_assert\_invariants`) after mutations. Reviewers should also inspect the lock scope and run the test command locally.

## 

