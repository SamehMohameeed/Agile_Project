# Sprint 2 Review



* **Goal:** Support exams with study hours and show automatic warnings when exams or deadlines clash.



* **Delivered Stories:** `SCRUM-71` (View Courses), `SCRUM-20` (Add Exam), `SCRUM-39` (Same-Day Exam Clash), `SCRUM-40` (Deadline Overload), `SCRUM-56` (View Clash Warnings), `SCRUM-73` (Weekly Workload).



* **Weekly Check-ins (logged by SM `O-Khalill`):**

  * **Check-in 1:** Moved core rules out of the UI into `desktop/desktop\\\_core/` (`planner.py`, `clash\\\_policies.py`) so they are easy to test.
  * **Check-in 2:** Fixed a bug where 4 deadlines on the same day triggered duplicate 2-day overload warnings.
  * **Check-in 3:** Added `pytest` unit tests and `behave` Given-When-Then scenarios for courses and clash rules.



* **PO Outcome:** Accepted by PO (`Sameh`). All 4 MVP epics work end to end; ready to complete CRUD and test with in Sprint 3.

