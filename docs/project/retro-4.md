# Sprint 4 Retrospective



* **Start:** Using the 1-click **Load Demo Schedule** button during demos and showing clear error messages for invalid login or registration inputs.



* **Stop:** Pushing big unreviewed commits directly without pull requests and automated CI checks.



* **Continue:** Reviewing each other's PRs on GitHub and keeping `ruff`, `pytest` (`>= 80%` coverage), and `behave` BDD tests green on `main`.





## Sprint 4 Action Items



|ID|Action Item|Owner|Result|Status|
|-|-|-|-|-|
|**RETRO-4.1**|Fix the Login hero text clipping (`grid` layout) and hide the empty `alert\\\_strip` space in `desktop/sprint\\\_1.py`, with UI checks in `tests/test\\\_apps.py`.|`SamehMohameeed`|Login fits cleanly and the calendar sits right under the header.|**Done**|
|**RETRO-4.2**|Run automated CI checks in `.github/workflows/ci.yml` (`ruff`, `pytest` coverage >= 80%, and `behave`).|`mhesham2006`|All lint, unit, and BDD checks pass automatically on PRs.|**Done**|
|**RETRO-4.3**|Wire the 1-click **Load Demo Schedule** button in the Desktop app to load sample courses, exams, and clashes quickly.|`00TheGhOster00`|Demo schedule loads sample courses, deadlines, and clash warnings in 1 click.|**Done**|



