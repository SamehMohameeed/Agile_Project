# DORA Metrics — Project 10 (Deadline & Exam Planner)

Recorded at the end of Sprint 2 and updated through Sprint 4 (`v1.0`) for [Agile_Project](https://github.com/SamehMohameeed/Agile_Project).

- **CI Pipeline:** [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml)

| Metric | Question | Team Measurement (Sprint 1–4) |
|---|---|---|
| **Deployment frequency** | How often do we deliver a working release? | Once per Sprint increment (`v0.1` in Sprint 2, `v0.2` in Sprint 3, `v1.0` in Sprint 4 — ~1 release/week) |
| **Lead time for changes** | Commit to verified passing build: how long? | ~2 minutes (GitHub Actions Ruff lint + pytest >= 80% coverage + behave BDD) |
| **Change failure rate** | What % of releases needed a fix or rollback? | 0% on tagged releases (enforced by CI 80% coverage gate & branch protection; 1 layout bug caught before release) |
| **Time to restore** | When a build/release broke, how long to recover? | < 3 minutes via PR revert / re-tagging previous passing commit |
