#!/usr/bin/env python3
"""Debug why Greg L is not getting leadership shifts"""

import pandas as pd
from database import DatabaseManager
from scheduler import TeamScheduler
from data_processor import DataProcessor
from scheduling_rules import SchedulingRules
from datetime import datetime, timedelta

def debug_greg_scheduling():
    """Debug Greg's scheduling issues"""
    print("=== DEBUGGING GREG'S LEADERSHIP SHIFTS ===")
    
    # Load the data
    db = DatabaseManager()
    db.create_tables()
    
    # Load Greg's team data
    teams = db.get_teams()
    if not teams:
        print("No teams found in database")
        return
    
    # Use the first team (assuming it has Greg)
    team_id = teams[0]['id']
    team_name = teams[0]['name']
    print(f"Analyzing team: {team_name} (ID: {team_id})")
    
    # Load team data
    availability_df, shifts_df = db.load_team_data(team_id)
    
    if availability_df is None or shifts_df is None:
        print("No team data found")
        return
    
    # Find Greg in the data
    greg_data = availability_df[availability_df['Name'].str.contains('Greg', case=False, na=False)]
    if greg_data.empty:
        print("Greg not found in availability data")
        print("Available people:")
        print(availability_df['Name'].tolist())
        return
    
    greg_info = greg_data.iloc[0]
    print(f"\nFound Greg: {greg_info['Name']}")
    print(f"Position: {greg_info.get('Position', 'Not specified')}")
    print(f"Job: {greg_info.get('Job', 'Not specified')}")
    print(f"Monday availability: {greg_info.get('Monday', 'Not specified')}")
    
    # Check what leadership shifts exist
    print(f"\nShifts data:")
    leadership_shifts = shifts_df[shifts_df['Shift'].str.contains('Leadership', case=False, na=False) | 
                                  shifts_df['Job_Type'].str.contains('Leadership', case=False, na=False)]
    print(f"Leadership shifts found: {len(leadership_shifts)}")
    for _, shift in leadership_shifts.iterrows():
        print(f"  - {shift['Shift']} ({shift['Job_Type']}) on {shift['Day']} {shift['Start_Time']}-{shift['End_Time']}")
    
    # Load irregular events and create scheduler
    irregular_events = db.load_irregular_events(team_id)
    scheduler = TeamScheduler(availability_df, shifts_df, irregular_events)
    
    print(f"\nGreg's parsed capabilities:")
    if greg_info['Name'] in scheduler.job_capabilities:
        print(f"  Job capabilities: {scheduler.job_capabilities[greg_info['Name']]}")
    else:
        print("  No job capabilities found")
    
    print(f"\nGreg's position qualification:")
    if greg_info['Name'] in scheduler.position_qualifications:
        print(f"  Position: {scheduler.position_qualifications[greg_info['Name']]}")
    else:
        print("  No position qualification found")
    
    # Test if Greg is qualified for a sample leadership shift
    if not leadership_shifts.empty:
        sample_shift = leadership_shifts.iloc[0]
        print(f"\nTesting Greg's qualification for: {sample_shift['Shift']}")
        is_qualified = scheduler._check_position_qualification(greg_info['Name'], sample_shift)
        print(f"  Qualified: {is_qualified}")
        
        # Test availability for Monday
        monday_date = datetime(2024, 7, 22)  # Sample Monday
        available_people = scheduler._find_available_people(sample_shift, monday_date, {})
        print(f"\nPeople available for {sample_shift['Shift']} on Monday:")
        for person in available_people:
            print(f"  - {person}")
        
        greg_available = greg_info['Name'] in available_people
        print(f"\nGreg available for this shift: {greg_available}")
        
        if not greg_available:
            print("\nDEBUGGING WHY GREG IS NOT AVAILABLE:")
            
            # Check availability parsing
            if greg_info['Name'] in scheduler.parsed_availability:
                monday_avail = scheduler.parsed_availability[greg_info['Name']].get('Monday')
                print(f"  Greg's Monday availability parsed as: {monday_avail}")
                
                if monday_avail:
                    time_check = scheduler._is_available_for_shift_time(greg_info['Name'], sample_shift, monday_avail)
                    print(f"  Time availability check: {time_check}")
            else:
                print("  Greg's availability not parsed correctly")
            
            # Check job capability
            job_cap_check = False
            if greg_info['Name'] in scheduler.job_capabilities:
                job_caps = scheduler.job_capabilities[greg_info['Name']]
                job_cap_check = (sample_shift['Job_Type'] in job_caps or 'General' in job_caps)
                print(f"  Job capability check: {job_cap_check} (has {job_caps}, needs {sample_shift['Job_Type']})")
            
            # Check position qualification
            pos_check = scheduler._check_position_qualification(greg_info['Name'], sample_shift)
            print(f"  Position qualification check: {pos_check}")

if __name__ == "__main__":
    debug_greg_scheduling()