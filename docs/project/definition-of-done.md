# Definition of Done (DoD)



###### A user story, bug fix, or technical task is only moved to **Done** on the Jira board when **all** criteria below are satisfied:



## 1\. Story-Level Definition of Done



* \[ ] **Acceptance Criteria Met**: Every **Given-When-Then** scenario written on the Jira story card behaves as specified in the CustomTkinter Desktop GUI.



* \[ ] **Clean Code \& SOLID Design**:

  * Domain logic lives in dedicated modules (`desktop/desktop\_core/`: `planner.py`, `clash\_policies.py`, `study\_plan.py`, `schedule\_io.py`, `database.py`) rather than inside UI event handlers.
  * Passes `python -m ruff check .` with **0 lint or formatting errors** (`E`, `F`, `I` rules, max 88 characters per line).



* \[ ] **Automated Unit \& Integration Tests (`pytest`)**:

  * Unit tests cover happy paths, boundary values and invalid inputs.
  * Overall statement coverage across core and web modules remains **>= 80%**.



* \[ ] **Executable BDD Scenarios (`behave`)**:

  * Core user-facing stories and clash rules have corresponding Gherkin scenarios in `features/\*.feature` passing via `python -m behave`.



* \[ ] **Peer Review \& Traceability**:

  * Code is committed on a descriptive branch/commit referencing the Jira story key, reviewed by at least one teammate, and every author can explain their code and tests individually.



* \[ ] **No Regressions in CI**:

  * GitHub Actions workflow (`.github/workflows/ci.yml`) is **green** on `main`.





## 2\. Sprint-Level Definition of Done



* \[ ] **Sprint Goal Achieved**: The Sprint increment delivers the agreed Sprint Goal end to end.
* \[ ] **Runs Cleanly from README**: Latest `main` branch installs and launches cleanly via `python desktop/sprint\_1.py` on a clean machine.
* \[ ] **User Feedback Collected**: Tested with target student users and feedback logged in [docs/project/feedback.md](feedback.md).
* \[ ] **Jira \& Retrospective Updated**: Story statuses, velocity/burndown metrics, [docs/project/sprint-retrospectives.md](sprint-retrospectives.md), and [docs/ai-log.md](../ai-log.md) are updated before closing the Sprint.

