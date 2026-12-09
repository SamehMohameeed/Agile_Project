# Sprint Retrospectives

## 

## Sprints 1–3 Summary



|Sprint|What Went Well|Main Problem|What We Changed Next|
|-|-|-|-|
|**Sprint 1**|Built a working prototype quickly (Login, SQLite database, courses, and weekly calendar).|All UI and database code lived in one big file with no automated tests.|Started adding `pytest` and `behave` tests and splitting logic out of the UI.|
|**Sprint 2**|Added both clash rules (same-day exams and >3 deadlines in 2 days) plus weekly effort totals.|Bad effort values (like empty text) broke weekly totals, and clash checks had duplicate warnings.|Added input validation (`hours > 0`) and fixed duplicate 2-day clash warnings.|
|**Sprint 3**|Finished CSV/JSON import, the study-plan generator, reminders, and got feedback from classmates.|Core rules were still tied too closely to the UI and needed better test coverage.|Moved core logic into `desktop/desktop\\\_core/` and turned on coverage checks in CI.|





## Sprint 4 Retrospective (Final Release)



### What Went Well



* **Clean Split Between UI and Logic**: Keeping `desktop/desktop\\\_core/` separate from `desktop/sprint\\\_1.py` made clash rules, effort checks, and study plans much easier to test and explain.
* **Clear Acceptance Tests**: Writing `Given / When / Then` scenarios in `behave` helped verify edge cases (like 3 deadlines in 2 days being fine, while 4 shows a warning).
* **Useful Feedback from Testers**: Student testing directly improved how courses are shown (`Code — Name`) and made the study plan schedule exam revision *before* exam day.

### What Could Be Improved



* **UI Layout Glitches**: On smaller windows, the login page description text got clipped at the bottom, and an empty alert box left blank space above the calendar.
* **Slow Manual Demo Setup**: Typing sample courses and deadlines one by one wasted too much time during practice demos.
* **CI Runner Differences**: GUI tests that open Tkinter windows don't run on headless Linux CI servers without a screen, so CI had to focus on the core logic tests.

### 

### Sprint 4 Action Items

|ID|Action Item|Owner|Result|Status|
|-|-|-|-|-|
|**RETRO-4.1**|Fix the login `grid` layout and hide the empty alert bar when there are no warnings.|Dev|Login fits cleanly and the calendar sits right under the header.|**Done**|
|**RETRO-4.2**|Keep GitHub Actions CI running `ruff`, `pytest`, and `behave` automatically on every PR.|CI/CD|Pipeline runs automatically and checks code style + tests.|**Done**|
|**RETRO-4.3**|Use the **Load Demo Schedule** button so we can show courses and clash warnings in one click during the presentation.|PO|Instant demo data loads in one click without typing manually.|**Done**|



