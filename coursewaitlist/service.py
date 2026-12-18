"""Single-offering enrollment and FIFO waitlist service.

All state transitions are protected by one lock. This is an in-memory
prototype: the lock is process-local and state is not durable.
"""
from collections import deque
from dataclasses import dataclass
from threading import RLock
from typing import Deque, Dict, Optional, Set


@dataclass(frozen=True)
class Result:
    status: str
    message: str
    learner_id: str
    promoted_learner_id: Optional[str] = None


@dataclass(frozen=True)
class WaitlistEntry:
    learner_id: str
    prerequisite_met: bool


class CourseWaitlist:
    def __init__(self, capacity: int):
        if not isinstance(capacity, int) or isinstance(capacity, bool) or capacity <= 0:
            raise ValueError("capacity must be a positive integer")
        self.capacity = capacity
        self._enrolled: Set[str] = set()
        self._waitlist: Deque[WaitlistEntry] = deque()
        self._waitlisted_ids: Set[str] = set()
        self._lock = RLock()

    def enroll(self, learner_id: str, prerequisite_met: bool) -> Result:
        if not isinstance(learner_id, str) or not learner_id.strip():
            return Result("invalid_request", "learner_id must be a non-empty string", str(learner_id))
        if not isinstance(prerequisite_met, bool):
            return Result("invalid_request", "prerequisite_met must be a boolean", learner_id)

        with self._lock:
            if learner_id in self._enrolled:
                return Result("already_enrolled", "learner is already enrolled", learner_id)
            if learner_id in self._waitlisted_ids:
                return Result("already_waitlisted", "learner is already on the waitlist", learner_id)
            if not prerequisite_met:
                return Result("prerequisite_not_met", "learner does not satisfy the prerequisite", learner_id)

            if len(self._enrolled) < self.capacity:
                self._enrolled.add(learner_id)
                self._assert_invariants()
                return Result("enrolled", "enrollment successful", learner_id)

            self._waitlist.append(WaitlistEntry(learner_id, prerequisite_met))
            self._waitlisted_ids.add(learner_id)
            self._assert_invariants()
            return Result("waitlisted", "course is full; learner added to waitlist", learner_id)

    def drop(self, learner_id: str) -> Result:
        if not isinstance(learner_id, str) or not learner_id.strip():
            return Result("invalid_request", "learner_id must be a non-empty string", str(learner_id))

        with self._lock:
            if learner_id not in self._enrolled:
                if learner_id in self._waitlisted_ids:
                    return Result("not_enrolled", "learner is waitlisted, not enrolled", learner_id)
                return Result("not_enrolled", "learner is not currently enrolled", learner_id)

            self._enrolled.remove(learner_id)
            promoted = self._promote_next_eligible()
            self._assert_invariants()
            if promoted:
                return Result("dropped_and_promoted", "learner dropped; next eligible learner promoted",
                              learner_id, promoted)
            return Result("dropped", "learner dropped; no eligible waitlisted learner available", learner_id)

    def snapshot(self) -> dict:
        """Return a stable copy suitable for display and tests."""
        with self._lock:
            return {
                "capacity": self.capacity,
                "enrolled": tuple(sorted(self._enrolled)),
                "waitlist": tuple(entry.learner_id for entry in self._waitlist),
                "available_seats": self.capacity - len(self._enrolled),
            }

    def _promote_next_eligible(self) -> Optional[str]:
        # Policy: ineligible entries are removed and skipped permanently.
        while self._waitlist:
            entry = self._waitlist.popleft()
            self._waitlisted_ids.remove(entry.learner_id)
            if entry.prerequisite_met:
                self._enrolled.add(entry.learner_id)
                return entry.learner_id
        return None

    def _assert_invariants(self) -> None:
        assert len(self._enrolled) <= self.capacity
        assert not (self._enrolled & self._waitlisted_ids)
        assert len(self._waitlist) == len(self._waitlisted_ids)
        assert len({entry.learner_id for entry in self._waitlist}) == len(self._waitlist)
        assert {entry.learner_id for entry in self._waitlist} == self._waitlisted_ids
