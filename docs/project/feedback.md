# User Feedback Record



We tested the Desktop app with **4 classmates** across Sprints 2–4. Each tester added courses, scheduled exams/assignments, checked clash warnings, and tried importing a schedule and generating a study plan.





|User|Sprint|Rating|What They Asked For|What We Changed|
|-|-|-|-|-|
|**U1**|Sprint 2|4 / 5|Wanted course codes (`SET312`, `CS301`) shown with course names, and no duplicate courses if typed in lowercase.|Added `code` + `name` fields and case-insensitive `"Course already exists"` check (`SCRUM-57`).|
|**U2**|Sprint 3|4 / 5|Noticed blank space above the calendar when no warnings existed, and wanted a faster way to jump to busy weeks.|Hide the empty alert bar when there are no warnings and added the **Jump to Clash Week** button.|
|**U3**|Sprint 3|5 / 5|Wanted to import/export a shared class CSV or JSON file without adding duplicate deadlines if re-imported.|Added CSV/JSON schedule import \& export with automatic duplicate skipping (`SCRUM-100`).|
|**U4**|Sprint 4|5 / 5|Pointed out that the study plan shouldn't schedule exam revision *on* the exam day itself if earlier days are free.|Updated `study\_plan.py` to schedule exam study hours *before* exam day first (`SCRUM-101`).|



