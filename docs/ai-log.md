# AI Usage Log



## 

## Sprints Log



|Sprint|What We Used AI For|What We Reviewed \& Bugs We Caught|
|-|-|-|
|**Sprint 1 — Prototype \& Login**|Helped scaffold the SQLite tables (`users`, `courses`, `assignments`) and the first CustomTkinter login and weekly calendar screens.|Tested sign-up/login manually and noticed having all database and UI code in `sprint\\\_1.py` made it hard to maintain, so we separated the core logic into `desktop\\\_core/`.|
|**Sprint 2 — Clash Rules \& Tests**|Helped write starter `pytest` and `behave` test cases for same-day exam clashes and the 2-day deadline overload rule.|**Logic bug caught**: When 4 deadlines fell on the same day, the 2-day sliding check showed the overload warning twice for the exact same items. We fixed it to skip duplicate subsets.|
|**Sprint 3 — Study Plan \& Import**|Drafted helper functions for CSV/JSON schedule import and the daily study-plan generator.|**Feedback fix**: The first version scheduled exam study hours *on* the exam day itself. We changed it to schedule revision *before* the exam day first, and added clear errors for empty/bad CSV files.|
|**Sprint 4 — UI Redesign \& Fixes**|Helped update the CustomTkinter colors, login card, and dashboard layout.|**UI bugs caught**: **(1)** On the Login screen, the text under the illustration got cut off at the bottom on smaller screens—switched the card layout to `grid` so everything fits.|



