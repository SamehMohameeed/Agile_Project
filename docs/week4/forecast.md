# Baseline Velocity & Release Forecast (Lab 4)

## Forecast Table
| Metric | Value |
|---|---|
| **Total backlog points** | `66` points (`21` stories: `41` MVP + `25` Later) |
| **Baseline velocity (points per 1-week Sprint)** | `11` points (scaled across 4 Sprints; ~`16` pts/Sprint once Web/TDD velocity stabilized) |
| **Sprints needed (rounded up)** | `6` Sprints at baseline (`66 ÷ 11 = 6`) / `4` Sprints for MVP (`41 ÷ 11 = 3.7 → 4`) |
| **Sprints available this semester** | `4` one-week Sprints (Sprints 1–4) |
| **Points above the MVP line** | `41` points (`11` MVP stories) |

## Reflection on Estimation Discussion
Sizing stories relative to our 2-point reference story (`SCRUM-17` Login) prevented anchoring and exposed hidden complexity early, especially around `SCRUM-25` (Weekly Calendar, 8 pts) and `SCRUM-40` (2-Day Deadline Overload, 5 pts). When `SCRUM-25` initially leaned toward 13 points, we split week-to-week navigation into `SCRUM-32` (2 pts) so every Sprint item stayed small enough to finish within one Sprint. Comparing the 66-point backlog against four one-week Sprints forced us to draw a clear MVP line at 41 points and defer secondary CRUD/dashboard enhancements below the line until the core clash rules were solid.
