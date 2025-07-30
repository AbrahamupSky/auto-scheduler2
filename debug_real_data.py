#!/usr/bin/env python3
"""Debug the real data scheduling issue"""

import pandas as pd
from scheduler import TeamScheduler
from scheduling_rules import SchedulingRules
from datetime import datetime, timedelta

# Load your actual data
from data_processor import DataProcessor

processor = DataProcessor()
availability_data = pd.read_csv('attached_assets/Leadership Auto Schedule - Availability Week of July 20  (2)_1752793941288.csv')
shifts_raw = pd.read_csv('attached_assets/Leadership Auto Schedule - Leadership only shifts_1752793941289.csv')

# Process the shifts data to convert from template format
shifts_data = processor.process_shifts_data(shifts_raw)

print("=== DEBUGGING REAL DATA SCHEDULING ===")
print(f"People: {len(availability_data)}")
print(f"Available days: {list(availability_data.columns[3:])}")
print()

# Show some key people and their availability
key_people = ['AB ', 'Kelly L', 'Erick S', 'Marian', 'Greg L', 'Hayden']
for person in key_people:
    if person in availability_data['Name'].values:
        row = availability_data[availability_data['Name'] == person].iloc[0]
        print(f"{person:8}: Monday={row['Monday']}, Tuesday={row['Tuesday']}")

print()
print("=== SHIFTS AVAILABLE ===")
print(shifts_data)
print()

# Initialize scheduler and test
rules = SchedulingRules()
scheduler = TeamScheduler(availability_data, shifts_data, [], rules)

# Test with just Monday-Tuesday
start_date = datetime(2024, 7, 22)  # Monday  
end_date = start_date + timedelta(days=1)   # Tuesday

print("=== GENERATING SCHEDULE ===")
schedule = scheduler.generate_schedule(start_date, end_date, "Balanced Workload", False)

print("=== SCHEDULE RESULTS ===")
# Count assignments per person
assignment_counts = {}
for person in availability_data['Name']:
    count = 0
    assignments = []
    for col in schedule.columns:
        assignment = schedule.loc[person, col] if person in schedule.index else None
        if pd.notna(assignment) and str(assignment).strip():
            count += 1
            assignments.append(f"{col}: {assignment}")
    assignment_counts[person] = count
    if count > 0:
        print(f"{person:12}: {count} shifts - {'; '.join(assignments)}")
    else:
        print(f"{person:12}: {count} shifts")

print()
print("=== SUMMARY ===")
people_with_shifts = sum(1 for count in assignment_counts.values() if count > 0)
people_without_shifts = sum(1 for count in assignment_counts.values() if count == 0) 
total_people = len(assignment_counts)

print(f"People with shifts: {people_with_shifts}/{total_people}")
print(f"People without shifts: {people_without_shifts}/{total_people}")

if people_without_shifts > 0:
    print("\nPeople who got NO shifts:")
    for person, count in assignment_counts.items():
        if count == 0:
            print(f"  - {person}")

# Show the distribution
values = list(assignment_counts.values())
print(f"\nDistribution: min={min(values)}, max={max(values)}, avg={sum(values)/len(values):.1f}")

if __name__ == "__main__":
    pass