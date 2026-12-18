import threading
import unittest

from coursewaitlist.service import CourseWaitlist


class CourseWaitlistTests(unittest.TestCase):
    def test_enroll_with_available_capacity(self):
        service = CourseWaitlist(2)
        result = service.enroll("A", True)
        self.assertEqual(result.status, "enrolled")
        self.assertEqual(service.snapshot()["available_seats"], 1)

    def test_full_capacity_adds_eligible_learner_to_waitlist(self):
        service = CourseWaitlist(1)
        service.enroll("A", True)
        result = service.enroll("B", True)
        self.assertEqual(result.status, "waitlisted")
        self.assertEqual(service.snapshot()["waitlist"], ("B",))

    def test_duplicate_enrollment_does_not_create_duplicate(self):
        service = CourseWaitlist(1)
        service.enroll("A", True)
        service.enroll("B", True)
        result = service.enroll("B", True)
        self.assertEqual(result.status, "already_waitlisted")
        self.assertEqual(service.snapshot()["waitlist"], ("B",))
        self.assertEqual(service.enroll("A", True).status, "already_enrolled")

    def test_fifo_promotion(self):
        service = CourseWaitlist(1)
        service.enroll("A", True)
        service.enroll("B", True)
        service.enroll("C", True)
        result = service.drop("A")
        self.assertEqual(result.status, "dropped_and_promoted")
        self.assertEqual(result.promoted_learner_id, "B")
        self.assertEqual(service.snapshot()["enrolled"], ("B",))
        self.assertEqual(service.snapshot()["waitlist"], ("C",))

    def test_prerequisite_failure_never_enrolls_or_waitlists(self):
        service = CourseWaitlist(1)
        result = service.enroll("A", False)
        self.assertEqual(result.status, "prerequisite_not_met")
        self.assertEqual(service.snapshot()["enrolled"], ())
        self.assertEqual(service.snapshot()["waitlist"], ())

    def test_ineligible_front_entry_is_skipped_and_removed(self):
        service = CourseWaitlist(1)
        service.enroll("A", True)
        # The public API rejects ineligible requests, so this entry models
        # a prerequisite becoming invalid after waitlisting.
        service.enroll("B", True)
        service.enroll("C", True)
        with service._lock:
            service._waitlist[0] = type(service._waitlist[0])("B", False)
        result = service.drop("A")
        self.assertEqual(result.promoted_learner_id, "C")
        self.assertEqual(service.snapshot()["enrolled"], ("C",))
        self.assertEqual(service.snapshot()["waitlist"], ())

    def test_invalid_and_repeated_drops_do_not_change_state(self):
        service = CourseWaitlist(1)
        service.enroll("A", True)
        before = service.snapshot()
        self.assertEqual(service.drop("").status, "invalid_request")
        self.assertEqual(service.drop("missing").status, "not_enrolled")
        self.assertEqual(service.snapshot(), before)
        self.assertEqual(service.drop("A").status, "dropped")
        after_first_drop = service.snapshot()
        self.assertEqual(service.drop("A").status, "not_enrolled")
        self.assertEqual(service.snapshot(), after_first_drop)

    def test_drop_of_waitlisted_learner_does_not_mutate_queue(self):
        service = CourseWaitlist(1)
        service.enroll("A", True)
        service.enroll("B", True)
        before = service.snapshot()
        self.assertEqual(service.drop("B").status, "not_enrolled")
        self.assertEqual(service.snapshot(), before)

    def test_invalid_enrollment_inputs(self):
        service = CourseWaitlist(1)
        self.assertEqual(service.enroll(" ", True).status, "invalid_request")
        self.assertEqual(service.enroll("A", "yes").status, "invalid_request")
        with self.assertRaises(ValueError):
            CourseWaitlist(0)

    def test_concurrent_enrollments_never_exceed_capacity(self):
        capacity = 5
        service = CourseWaitlist(capacity)
        barrier = threading.Barrier(20)
        results = []
        result_lock = threading.Lock()

        def worker(i):
            barrier.wait()
            result = service.enroll(f"L{i}", True)
            with result_lock:
                results.append(result)

        threads = [threading.Thread(target=worker, args=(i,)) for i in range(20)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

        snapshot = service.snapshot()
        self.assertEqual(len(snapshot["enrolled"]), capacity)
        self.assertEqual(len(snapshot["waitlist"]), 20 - capacity)
        self.assertEqual(sum(r.status == "enrolled" for r in results), capacity)
        self.assertEqual(sum(r.status == "waitlisted" for r in results), 20 - capacity)
        self.assertEqual(snapshot["available_seats"], 0)


if __name__ == "__main__":
    unittest.main()
