#!/usr/bin/env python3
"""Test the weekly fairness algorithm"""

import pandas as pd
from database import DatabaseManager
from scheduler import TeamScheduler
from datetime import datetime

def test_weekly_fairness():
    """Test if everyone gets at least one shift before anyone gets two"""
    print("=== TESTING WEEKLY FAIRNESS ALGORITHM ===")
    
    # Load data
    db = DatabaseManager()
    teams = db.get_teams()
    if not teams:
        print("No teams found")
        return
    
    team_id = teams[0]['id']
    availability_df, shifts_df = db.load_team_data(team_id)
    irregular_events = db.load_irregular_events(team_id)
    
    # Create scheduler
    scheduler = TeamScheduler(availability_df, shifts_df, irregular_events)
    
    # Generate a full week schedule
    start_date = datetime(2024, 7, 22)  # Monday
    end_date = datetime(2024, 7, 27)    # Saturday
    schedule = scheduler.generate_schedule(start_date, end_date, 'balanced', True)
    
    # Count how many shifts each person got
    shift_counts = {}
    total_shifts = 0
    
    for person in schedule.index:
        count = 0
        for col in schedule.columns:
            assignment = schedule.loc[person, col]
            if not pd.isna(assignment) and str(assignment).strip():
                # Count each assignment as one shift (even if combined with irregular events)
                count += 1
        shift_counts[person] = count
        total_shifts += count
    
    # Analyze distribution
    people_with_zero = [p for p, c in shift_counts.items() if c == 0]
    people_with_one = [p for p, c in shift_counts.items() if c == 1]
    people_with_multiple = [(p, c) for p, c in shift_counts.items() if c > 1]
    
    print(f"Total shifts assigned: {total_shifts}")
    print(f"Total people: {len(shift_counts)}")
    print(f"Average shifts per person: {total_shifts / len(shift_counts):.1f}")
    
    print(f"\nDistribution Analysis:")
    print(f"People with 0 shifts: {len(people_with_zero)}")
    if people_with_zero:
        print(f"  Names: {', '.join(people_with_zero)}")
    
    print(f"People with 1 shift: {len(people_with_one)}")
    print(f"People with 2+ shifts: {len(people_with_multiple)}")
    
    if people_with_multiple:
        print(f"  People with multiple shifts:")
        for person, count in sorted(people_with_multiple, key=lambda x: x[1], reverse=True):
            print(f"    {person}: {count} shifts")
    
    # Check specific people mentioned by user
    greg_count = shift_counts.get('Greg L', 0)
    braylon_count = shift_counts.get('Braylon', 0)
    
    print(f"\nSpecific People Check:")
    print(f"Greg L: {greg_count} shifts")
    print(f"Braylon: {braylon_count} shifts")
    
    # Check if fairness is working (ideally no one should have 0 if others have 2+)
    fairness_violations = []
    if people_with_zero and people_with_multiple:
        print(f"\n⚠️ FAIRNESS VIOLATIONS DETECTED:")
        print(f"  {len(people_with_zero)} people have 0 shifts while {len(people_with_multiple)} people have 2+ shifts")
        for zero_person in people_with_zero:
            for multi_person, multi_count in people_with_multiple:
                fairness_violations.append(f"{zero_person} (0) vs {multi_person} ({multi_count})")
        
        # Show some examples
        for violation in fairness_violations[:5]:
            print(f"    {violation}")
        if len(fairness_violations) > 5:
            print(f"    ... and {len(fairness_violations) - 5} more violations")
    else:
        print(f"\n✅ FAIRNESS CHECK PASSED: No one has 0 shifts while others have 2+")
    
    # Show detailed schedule for Greg and Braylon
    print(f"\n=== DETAILED SCHEDULE FOR KEY PEOPLE ===")
    key_people = ['Greg L', 'Braylon']
    for person in key_people:
        if person in schedule.index:
            print(f"\n{person}:")
            for col in schedule.columns:
                assignment = schedule.loc[person, col]
                if not pd.isna(assignment) and str(assignment).strip():
                    day = col.split()[0]  # Get day name
                    print(f"  {day}: {assignment}")
            if shift_counts.get(person, 0) == 0:
                print(f"  No shifts assigned")

if __name__ == "__main__":
    test_weekly_fairness()