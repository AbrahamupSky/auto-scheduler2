#!/usr/bin/env python3
"""Debug leadership shift distribution"""

import pandas as pd
from database import DatabaseManager
from scheduler import TeamScheduler
from datetime import datetime, timedelta

def debug_leadership_distribution():
    """Debug how leadership shifts are being distributed"""
    print("=== DEBUGGING LEADERSHIP SHIFT DISTRIBUTION ===")
    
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
    
    # Analyze all leaders
    print("=== ALL LEADERS IN THE TEAM ===")
    for person in scheduler.position_qualifications:
        position = scheduler.position_qualifications[person]
        if position in ['Director', 'Team Leader', 'TL'] or 'director' in position.lower() or 'team leader' in position.lower() or position.lower() == 'tl':
            job_caps = scheduler.job_capabilities.get(person, [])
            print(f"{person:15} | Position: {position:12} | Jobs: {', '.join(job_caps)}")
    
    # Check FOH leadership shift specifically
    foh_leadership_shifts = shifts_df[(shifts_df['Shift'].str.contains('FOH', case=False, na=False)) & 
                                      (shifts_df['Shift'].str.contains('Leadership', case=False, na=False))]
    
    if foh_leadership_shifts.empty:
        print("\nNo FOH Leadership shifts found")
        return
    
    # Test Monday FOH Leadership shift
    monday_foh = foh_leadership_shifts[foh_leadership_shifts['Day'] == 'Monday'].iloc[0]
    monday_date = datetime(2024, 7, 22)  # Sample Monday
    
    print(f"\n=== ANALYZING MONDAY FOH LEADERSHIP SHIFT ===")
    print(f"Shift: {monday_foh['Shift']} ({monday_foh['Start_Time']}-{monday_foh['End_Time']})")
    
    # Get all available people for this shift
    available_people = scheduler._find_available_people(monday_foh, monday_date, {})
    print(f"\nAll people available for this shift:")
    for person in available_people:
        position = scheduler.position_qualifications.get(person, 'Unknown')
        job_caps = scheduler.job_capabilities.get(person, [])
        print(f"  {person:15} | Position: {position:12} | Jobs: {', '.join(job_caps)}")
    
    # Test the selection algorithm with fairness
    selected = scheduler._select_best_candidates_with_fairness(available_people, monday_foh, 'balanced', True, set())
    print(f"\nSelected by algorithm (in order):")
    for i, person in enumerate(selected[:5]):  # Show top 5
        position = scheduler.position_qualifications.get(person, 'Unknown')
        print(f"  {i+1}. {person:15} | Position: {position}")
    
    # Check if Greg is in the selected list
    greg_index = next((i for i, p in enumerate(selected) if 'Greg' in p), None)
    if greg_index is not None:
        print(f"\nGreg L is ranked #{greg_index + 1} in selection order")
    else:
        print(f"\nGreg L is NOT in the selected candidates list")
    
    # Check the minimum leadership shifts rule
    print(f"\n=== CHECKING MINIMUM LEADERSHIP SHIFTS RULE ===")
    rules = scheduler.scheduling_rules
    if rules:
        min_leadership = rules.get_rule_value('min_leadership_shifts_per_week')
        print(f"Minimum leadership shifts rule: {min_leadership}")
        
        # Check if this rule is being enforced
        leadership_enforcement = getattr(rules, 'enabled', {}).get('min_leadership_shifts_per_week', True)
        print(f"Rule enabled: {leadership_enforcement}")
    
    # Generate a full week schedule to test the minimum leadership shifts rule
    print(f"\n=== GENERATING FULL WEEK SCHEDULE ===")
    start_date = datetime(2024, 7, 22)  # Monday
    end_date = datetime(2024, 7, 27)    # Saturday (6 days)
    schedule = scheduler.generate_schedule(start_date, end_date, 'balanced', True)
    
    print(f"Monday assignments:")
    monday_col = 'Monday 07/22'
    if monday_col in schedule.columns:
        for person in schedule.index:
            assignment = schedule.loc[person, monday_col]
            if not pd.isna(assignment) and str(assignment).strip():
                print(f"  {person:15} | {assignment}")
    
    # Count leadership assignments
    leadership_counts = {}
    for person in schedule.index:
        count = 0
        for col in schedule.columns:
            assignment = schedule.loc[person, col]
            if not pd.isna(assignment) and 'Leadership' in str(assignment):
                count += 1
        if count > 0:
            leadership_counts[person] = count
    
    print(f"\nLeadership shift counts:")
    for person, count in sorted(leadership_counts.items(), key=lambda x: x[1], reverse=True):
        position = scheduler.position_qualifications.get(person, 'Unknown')
        print(f"  {person:15} | {count} shifts | Position: {position}")
    
    # Check if Greg got any leadership shifts
    greg_leadership_count = leadership_counts.get('Greg L', 0)
    print(f"\nGreg L got {greg_leadership_count} leadership shifts")

if __name__ == "__main__":
    debug_leadership_distribution()