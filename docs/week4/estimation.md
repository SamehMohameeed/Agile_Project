# INVEST Check & Planning Poker Record (Lab 4)

## B2. INVEST Check
| Story ID | Title | I | N | V | E | S | T | Fix Needed |
|---|---|---|---|---|---|---|---|---|
| `SCRUM-14` | Register Account | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | None |
| `SCRUM-17` | Login | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | None |
| `SCRUM-57` | Add a Course | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | Added `code` + duplicate check |
| `SCRUM-71` | View Registered Courses | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | None |
| `SCRUM-19` | Add an Assignment | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | Enforce positive numeric effort |
| `SCRUM-20` | Add Exam | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | None |
| `SCRUM-25` | View Calendar | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | Split week navigation into `SCRUM-32` |
| `SCRUM-39` | Detect Same-Day Exam Clashes | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | None |
| `SCRUM-40` | Detect Deadline Overload | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | Clarified 2-day sliding window (>3) |
| `SCRUM-56` | View Clash Warnings | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | None |
| `SCRUM-73` | Calculate Weekly Workload | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | None |
| `SCRUM-30` | View Academic Dashboard | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | Deferred below MVP line |

## C3. Planning Poker Record (Reference Story: `SCRUM-17` Login = 2 pts)
| Story | Round 1 Votes | Round 2 Votes | Final | Key Discussion Point |
|---|---|---|---|---|
| `SCRUM-14` Register Account | 2, 3, 3, 5 | 3, 3, 3, 3 | **3** | Unique email check & input validation |
| `SCRUM-17` Login | 2, 2, 2, 2 | — | **2** | Chosen as 2-point reference story |
| `SCRUM-57` Add a Course | 3, 5, 5, 8 | 5, 5, 5, 5 | **5** | Case-insensitive duplicate code rule |
| `SCRUM-19` Add an Assignment | 2, 3, 5, 3 | 3, 3, 3, 3 | **3** | Date + effort parsing validation |
| `SCRUM-20` Add Exam | 3, 3, 5, 3 | — | **3** | Shares validation path with assignments |
| `SCRUM-25` View Calendar | 5, 8, 8, 13 | 8, 8, 8, 8 | **8** | 7-day grid + split navigation into `SCRUM-32` (2 pts) |
| `SCRUM-39` Detect Same-Day Exam Clashes | 2, 3, 5, 3 | — | **3** | Pure domain rule, ideal for TDD |
| `SCRUM-40` Detect Deadline Overload | 3, 5, 8, 5 | 5, 5, 5, 5 | **5** | 2-day sliding window & subset deduplication |
| `SCRUM-56` View Clash Warnings | 2, 3, 3, 5 | 3, 3, 3, 3 | **3** | Banner + inline day highlighting |
| `SCRUM-73` Calculate Weekly Workload | 2, 3, 3, 3 | — | **3** | Sum active hours & evaluate workload label |
