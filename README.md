# Project 10: Deadline & Exam Planner (`v1.0`)

[![CI Pipeline](https://github.com/SamehMohameeed/Agile_Project/actions/workflows/ci.yml/badge.svg)](https://github.com/SamehMohameeed/Agile_Project/actions/workflows/ci.yml)

An Agile **Python + CustomTkinter Desktop** application backed by **SQLite**, **SOLID domain policies**, **TDD (`pytest` >= 80% coverage)**, **BDD (`behave` Gherkin)**, and **GitHub Actions CI**, built to prevent university assignments and exams from piling up without warning.

---

## Project Structure

```text
├── README.md                  # Overview, CI badge & quick start
├── CHARTER.md                 # Team WIP policy & collaboration charter
├── pyproject.toml             # Pytest & Ruff config
├── requirements-dev.txt       # Desktop + test, lint & BDD tools
├── desktop/                   # CustomTkinter Desktop Application
│   ├── requirements.txt
│   ├── sprint_1.py            # Main CustomTkinter GUI entrypoint
│   ├── assets/                # Custom editorial illustrations
│   └── desktop_core/          # SOLID domain, clash policies, study plan & DB
│       ├── planner.py
│       ├── clash_policies.py
│       ├── study_plan.py
│       ├── schedule_io.py
│       └── database.py
├── docs/                      # Agile process, lab deliverables & AI log
│   ├── ai-log.md
│   ├── week3/
│   ├── week4/
│   ├── lab6/
│   └── project/               # vision, DoD, reviews, retros, feedback, DORA
├── features/                  # BDD Gherkin suite (20 scenarios)
│   ├── environment.py
│   ├── scrum57_add_course.feature
│   ├── planner_and_clashes.feature
│   └── steps/planner_steps.py
├── tests/                     # Automated pytest suite (41 tests, >= 80% coverage)
│   ├── test_domain_and_clashes.py
│   ├── test_stretch_and_database.py
│   └── test_apps.py
└── .github/workflows/
    └── ci.yml                 # CI: Ruff + Pytest >= 80% + Behave
```

---

## Download (`v1.0` Windows App)
Download `Deadline_Exam_Planner.exe` directly from the [v1.0 Release](https://github.com/SamehMohameeed/Agile_Project/releases/tag/v1.0) to run without installing Python.

---

## Quick Start (Clean Machine)
```powershell
# 1. Create & activate virtual environment
python -m venv .venv
.venv\Scripts\activate

# 2. Install Desktop & test dependencies
pip install -r requirements-dev.txt

# 3. Run the CustomTkinter Desktop App
python desktop/sprint_1.py

# 4. Run Quality Gates locally
python -m ruff check .
python -m pytest --cov=desktop/desktop_core --cov-report=term-missing --cov-fail-under=80
python -m behave
```
