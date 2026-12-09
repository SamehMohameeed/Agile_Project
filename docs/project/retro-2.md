# Sprint 2 Retrospective



* **Start:** Validating effort inputs as positive hours (`> 0`) and fixing duplicate warnings when checking 2-day deadline windows.



* **Stop:** Letting empty or random text values in the effort field break the weekly hours total.



* **Continue:** Writing clear `Given / When / Then` scenarios in `behave` to check edge cases (like 3 deadlines in 2 days being fine, while 4 shows a warning).



* **Concrete Action Item (carried into Sprint 3):** Keep core rules cleanly separated in `desktop/desktop\_core/`, enforce `--cov-fail-under=80` in CI, and build the CSV/JSON import, study-plan generator, and reminder features in the Desktop app.

