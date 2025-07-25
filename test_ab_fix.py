#!/usr/bin/env python3
"""Test if AB fix works"""

import pandas as pd
from data_processor import DataProcessor
from scheduler import TeamScheduler
from scheduling_rules import SchedulingRules
from datetime import datetime, timedelta

# Create test data focused on AB's situation
availability_data = pd.DataFrame({
    'Job': ['Truck, BOH', 'FOH', 'FOH'],
    'Position': ['Team Leader', 'Team Leader', 'Team Leader'],
    'Name': ['AB ', 'Kelly L', 'Erick S'],
    'Monday': ['5am-5pm', '6am-3pm', '5am-3pm'],
    'Tuesday': ['5am-5pm', '6am-4pm', '5am-3pm']
})

# BOH shifts that AB should be able to work
shifts_data = pd.DataFrame({
    'Day': ['Monday'] * 3 + ['Tuesday'] * 3,
    'Shift': ['BOH Leadership 1', 'BOH Leadership 2', 'BOH Leadership 3'] * 2,
    'Job_Type': ['BOH'] * 6,
    'Start_Time': ['5:30', '13:30', '14:00'] * 2,  # 5:30am, 1:30pm, 2:00pm
    'End_Time': ['14:15', '21:00', '22:45'] * 2    # 2:15pm, 9:00pm, 10:45pm
})

print("=== TESTING AB FIX ===")
print("AB availability: Monday 5am-5pm, Tuesday 5am-5pm")
print("BOH shifts available:")
print("- 5:30am-2:15pm (fits entirely within AB's availability)")
print("- 1:30pm-9:00pm (starts at 1:30pm, ends 4 hours after AB's 5pm end)")
print("- 2:00pm-10:45pm (starts at 2:00pm, ends 5.75 hours after AB's 5pm end)")
print()

# Initialize scheduler
rules = SchedulingRules()
scheduler = TeamScheduler(availability_data, shifts_data, [], rules)

# Check what scheduler sees for AB
if 'AB ' in scheduler.parsed_availability:
    print(f"AB's parsed availability: {scheduler.parsed_availability['AB ']}")
else:
    print("AB not found in parsed availability!")

if 'AB ' in scheduler.job_capabilities:
    print(f"AB's job capabilities: {scheduler.job_capabilities['AB ']}")
else:
    print("AB not found in job capabilities!")

print()

# Test availability for each shift
for _, shift in shifts_data[shifts_data['Day'] == 'Monday'].iterrows():
    availability = scheduler.parsed_availability.get('AB ', {}).get('Monday')
    if availability:
        can_work = scheduler._is_available_for_shift_time('AB ', shift, availability)
        print(f"Can AB work {shift['Start_Time']}-{shift['End_Time']} shift? {can_work}")
    else:
        print("No Monday availability found for AB")

print()

# Generate a test schedule
start_date = datetime(2024, 7, 22)  # Monday
end_date = start_date + timedelta(days=1)  # Tuesday

schedule = scheduler.generate_schedule(start_date, end_date, "Balanced Workload", False)

print("=== SCHEDULE RESULTS ===")
ab_assignments = []
for col in schedule.columns:
    assignment = schedule.loc['AB ', col]
    if pd.notna(assignment) and str(assignment).strip():
        ab_assignments.append(f"{col}: {assignment}")

if ab_assignments:
    print(f"AB got {len(ab_assignments)} assignments:")
    for assignment in ab_assignments:
        print(f"  {assignment}")
else:
    print("❌ AB still got no assignments")

print()
print("Full schedule:")
print(schedule)