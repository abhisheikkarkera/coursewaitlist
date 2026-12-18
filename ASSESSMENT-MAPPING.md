# Acceptance-criteria mapping

|Assessment criterion|Implementation / evidence|
|-|-|
|1. Enroll with capacity and prerequisite|`CourseWaitlist.enroll`; `test\_enroll\_with\_available\_capacity`; `test\_prerequisite\_failure\_never\_enrolls\_or\_waitlists`|
|2. Full course queues eligible learner once|`enroll`; `test\_full\_capacity\_adds\_eligible\_learner\_to\_waitlist`; `test\_duplicate\_enrollment\_does\_not\_create\_duplicate`|
|3. Drop promotes earliest eligible learner|`drop` and `\_promote\_next\_eligible`; `test\_fifo\_promotion`|
|4. Ineligible learner not enrolled/promoted; policy consistent|Prerequisite check and skip/remove promotion policy; `test\_ineligible\_front\_entry\_is\_skipped\_and\_removed`|
|5. Invalid requests and duplicate drops are safe|Validation and no-op drop behavior; `test\_invalid\_and\_repeated\_drops\_do\_not\_change\_state`; `test\_drop\_of\_waitlisted\_learner\_does\_not\_mutate\_queue`|
|6. Focused tests and concurrency|`tests/test\_service.py`; `test\_concurrent\_enrollments\_never\_exceed\_capacity`|
|7. AI activity and verification record|`AI-USE-RECORD.md`; executable unit tests and invariant checks|



