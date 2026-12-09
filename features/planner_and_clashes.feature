Feature: Clash detection, weekly effort, dashboard, and stretch planner tools
  As a student
  I want clash warnings, weekly effort summaries, an academic dashboard, and study/reminder tools
  So that I can plan revision early and avoid deadline overload

  Background:
    Given a logged-in student
    And courses "SET312", "CS301", "CS305", and "CS310" exist

  Scenario: Warn when two exams fall on the same day
    Given an "Exam" titled "Algorithms Midterm" for "CS301" due on "2026-12-10" taking "6h"
    When the student schedules an "Exam" titled "Databases Midterm" for "CS305" due on "2026-12-10" taking "5h"
    Then 1 clash warning of kind "exam_same_day" is raised

  Scenario: Allow one exam and one assignment on the same day
    Given an "Exam" titled "Algorithms Midterm" for "CS301" due on "2026-12-10" taking "6h"
    When the student schedules an "Assignment" titled "Sprint Backlog" for "SET312" due on "2026-12-10" taking "3h"
    Then no clash warnings are raised

  Scenario: Allow two exams on consecutive days
    Given an "Exam" titled "Algorithms Midterm" for "CS301" due on "2026-12-10" taking "6h"
    When the student schedules an "Exam" titled "Databases Midterm" for "CS305" due on "2026-12-11" taking "5h"
    Then no clash warnings are raised

  Scenario: Warn when more than three deadlines fall within a 2-day window
    Given 2 assignments exist on "2026-12-10"
    And 1 assignments exist on "2026-12-11"
    When 1 more assignments are scheduled on "2026-12-11"
    Then 1 clash warning of kind "two_day_overload" is raised

  Scenario Outline: Check 2-day window deadline limits
    Given <day1> assignments exist on "2026-12-10"
    When <day2> more assignments are scheduled on "2026-12-11"
    Then the clash state is "<state>"

    Examples:
      | day1 | day2 | state    |
      | 1    | 1    | no_clash |
      | 2    | 1    | no_clash |
      | 2    | 2    | clash    |
      | 3    | 2    | clash    |

  Scenario: Calculate this week's total estimated effort
    Given an "Exam" titled "Algorithms Midterm" for "CS301" due on "2026-12-08" taking "6.5h"
    And an "Assignment" titled "Sprint Demo" for "SET312" due on "2026-12-11" taking "4h"
    And an "Assignment" titled "Next Week Lab" for "CS305" due on "2026-12-17" taking "5h"
    When the student checks weekly effort from "2026-12-07" to "2026-12-13"
    Then the weekly total estimated effort is 10.5 hours
    And the workload evaluation is "Realistic plan"

  Scenario: Import a shared class schedule and skip duplicates on re-import
    When the student imports a shared CSV schedule with 2 items
    Then 2 items are added and 0 items are skipped
    When the student imports the same shared CSV schedule again
    Then 0 items are added and 2 items are skipped

  Scenario: Generate a balanced study plan within daily capacity
    Given an "Exam" titled "Algorithms Midterm" for "CS301" due on "2026-12-11" taking "6h"
    And an "Assignment" titled "Sprint Report" for "SET312" due on "2026-12-12" taking "3h"
    When the student generates a study plan from "2026-12-08" with daily capacity 3 hours
    Then all 9 hours are scheduled within the daily limit of 3 hours

  Scenario: Detect overdue, due-today, and upcoming deadline reminders
    Given an "Assignment" titled "Late Lab" for "CS310" due on "2026-12-06" taking "2h"
    And an "Exam" titled "Today Quiz" for "CS305" due on "2026-12-08" taking "2h"
    And an "Assignment" titled "Soon Essay" for "SET312" due on "2026-12-10" taking "3h"
    And an "Assignment" titled "Future Project" for "CS301" due on "2026-12-24" taking "8h"
    When the student checks reminders on "2026-12-08" with a 3-day lead time
    Then there are 1 overdue, 1 due today, and 1 upcoming alerts

  Scenario: View Academic Dashboard and calculate remaining workload (SCRUM-30 & SCRUM-78)
    Given an "Exam" titled "Algorithms Midterm" for "CS301" due on "2026-12-09" taking "6h"
    And an "Assignment" titled "Sprint Backlog" for "SET312" due on "2026-12-11" taking "4h"
    When the student marks "Sprint Backlog" as completed and opens the Academic Dashboard on "2026-12-08"
    Then the dashboard shows 4 courses, 10 hours weekly workload, and 6 hours remaining workload

  Scenario: Edit and drop a registered course (SCRUM-94 & SCRUM-66)
    When the student edits course "SET312" to code "SET313" named "Advanced Agile Engineering"
    Then "SET313" appears in the student's registered courses
    When the student drops course "CS310"
    Then the student has 3 registered courses
