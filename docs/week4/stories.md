# Top 6 Backlog Stories & Acceptance Criteria (Lab 4)

Copied from the team Jira backlog (`Deadline & Exam Planner`).

---

## 1. `SCRUM-14` — Register Account (3 pts)
**Story:** As a student, I want to register an account so that I can manage my own Courses, Assignments, and Exams.

- **Scenario: Successful registration**
  - **Given** I am on the registration form
  - **When** I enter a valid full name, an unregistered email, and a matching password (at least 6 characters)
  - **Then** my account is created and I am signed in to the planner workspace
- **Scenario: Duplicate or invalid email refused**
  - **Given** an account already exists for `"student@edu.eg"` (or the email format is invalid)
  - **When** I submit the registration form
  - **Then** registration is refused with a clear error message and no duplicate account is created

## 2. `SCRUM-17` — Login (2 pts)
**Story:** As a registered student, I want to log in so that I can access my saved academic data.

- **Scenario: Valid login**
  - **Given** I have a registered account `"student@edu.eg"`
  - **When** I submit my registered email and correct password
  - **Then** I am authenticated and redirected to my weekly calendar
- **Scenario: Incorrect credentials refused**
  - **Given** I am on the login form
  - **When** I enter an unregistered email or wrong password
  - **Then** I see `"Email or password is incorrect."` and remain on the login screen

## 3. `SCRUM-57` — Add a Course (5 pts)
**Story:** As a student, I want to add a Course so that I can organize its Assignments and Exams under the correct subject.

- **Scenario: Successfully add a new course**
  - **Given** a logged-in student
  - **When** the student adds the course `"SET312"` named `"Agile Software Engineering"`
  - **Then** `"SET312"` appears in the student's registered courses
- **Scenario: Refuse adding a duplicate course**
  - **Given** the student already has the course `"SET312"` named `"Agile Software Engineering"`
  - **When** the student adds `"set312"` again
  - **Then** the action is refused with `"Course already exists"`

## 4. `SCRUM-19` — Add an Assignment (3 pts)
**Story:** As a student, I want to add an Assignment to one of my Courses so that I can track its deadline and expected effort.

- **Scenario: Add a valid assignment**
  - **Given** I am logged in and have registered course `"SET312"`
  - **When** I add an Assignment titled `"Sprint Backlog"` due `"2026-12-10"` with effort `"3h"`
  - **Then** the assignment is saved and shown in my list and weekly calendar
- **Scenario: Reject invalid date or effort**
  - **Given** I am adding an Assignment
  - **When** I enter an invalid date format or non-positive effort (`0` or `"abc"`)
  - **Then** the item is not saved and a validation error explains the required format

## 5. `SCRUM-20` — Add Exam (3 pts)
**Story:** As a student, I want to add an Exam to one of my Courses and specify its type so that I can organize my assessments.

- **Scenario: Schedule an exam**
  - **Given** I am logged in and have registered course `"CS301"`
  - **When** I schedule an Exam titled `"Algorithms Midterm"` on `"2026-12-10"` with effort `"6h"`
  - **Then** the exam is saved with type `"Exam"` and highlighted distinctly on the calendar
- **Scenario: Reject missing title**
  - **Given** I am on the Add Exam form
  - **When** I submit with a blank title
  - **Then** an error `"Enter a title for the assignment or exam."` is shown and nothing is saved

## 6. `SCRUM-39` — Detect Same-Day Exam Clashes (3 pts)
**Story:** As a student, I want the application to detect when I have multiple Exams on the same date so that I am aware of potentially overloaded Exam days.

- **Scenario: Two exams on the same day trigger a warning**
  - **Given** `"Algorithms Midterm"` (Exam) is scheduled on `"2026-12-10"`
  - **When** I schedule `"Databases Midterm"` (Exam) on `"2026-12-10"`
  - **Then** a same-day exam clash warning is raised and that day is highlighted on the calendar
- **Scenario: One exam and one assignment on the same day do not clash**
  - **Given** `"Algorithms Midterm"` (Exam) is scheduled on `"2026-12-10"`
  - **When** I schedule an Assignment `"Sprint Backlog"` on `"2026-12-10"`
  - **Then** no same-day exam clash warning is raised
