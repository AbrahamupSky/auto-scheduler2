#!/usr/bin/env python3
"""Debug why some people get zero shifts"""

import pandas as pd
from database import DatabaseManager
from scheduler import TeamScheduler
from datetime import datetime

def debug_zero_shifts():
    """Debug why certain people get zero shifts"""
    print("=== DEBUGGING PEOPLE WITH ZERO SHIFTS ===")
    
    # Load data
    db = DatabaseManager()
    teams = db.get_teams()
    team_id = teams[0]['id']
    availability_df, shifts_df = db.load_team_data(team_id)
    irregular_events = db.load_irregular_events(team_id)
    
    # Create scheduler
    scheduler = TeamScheduler(availability_df, shifts_df, irregular_events)
    
    # People who got zero shifts from previous test
    zero_shift_people = ['Christopher', 'Claudia', 'Corbin', 'Jakin', 'Katherine', 'Noah', 'Pepe', 'Regine', 'Robert C', 'Saharai']
    
    print(f"Analyzing {len(zero_shift_people)} people who got zero shifts...")
    
    for person in zero_shift_people[:3]:  # Check first 3 to save time
        print(f"\n=== ANALYZING {person} ===")
        
        # Check if person exists in availability data
        person_data = availability_df[availability_df['Name'] == person]
        if person_data.empty:
            print(f"❌ {person} not found in availability data")
            continue
        
        person_info = person_data.iloc[0]
        print(f"Position: {person_info.get('Position', 'Not specified')}")
        print(f"Job: {person_info.get('Job', 'Not specified')}")
        
        # Check job capabilities
        if person in scheduler.job_capabilities:
            print(f"Job capabilities: {scheduler.job_capabilities[person]}")
        else:
            print("❌ No job capabilities found")
        
        # Check position qualifications
        if person in scheduler.position_qualifications:
            print(f"Position qualification: {scheduler.position_qualifications[person]}")
        else:
            print("❌ No position qualification found")
        
        # Check availability for each day
        print(f"Availability:")
        days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']
        available_days = 0
        for day in days:
            day_avail = person_info.get(day, 'Not specified')
            if pd.isna(day_avail) or str(day_avail).strip() in ['', 'off', 'unavailable', 'nan']:
                print(f"  {day}: Not available")
            else:
                print(f"  {day}: {day_avail}")
                available_days += 1
        
        print(f"Available {available_days} out of {len(days)} days")
        
        if available_days == 0:
            print(f"❌ {person} has no available days - that's why they got 0 shifts")
            continue
        
        # Test against a sample Monday shift
        monday_shifts = shifts_df[shifts_df['Day'] == 'Monday']
        if not monday_shifts.empty:
            sample_shift = monday_shifts.iloc[0]
            print(f"\nTesting against sample Monday shift: {sample_shift['Shift']} ({sample_shift['Job_Type']})")
            
            # Check if available for this specific shift
            monday_date = datetime(2024, 7, 22)
            available_people = scheduler._find_available_people(sample_shift, monday_date, {})
            
            if person in available_people:
                print(f"✅ {person} IS available for this shift")
                
                # Check why they might not be selected
                position_qualified = scheduler._check_position_qualification(person, sample_shift)
                print(f"Position qualified: {position_qualified}")
                
                # Check job capability
                job_qualified = False
                if person in scheduler.job_capabilities:
                    person_jobs = scheduler.job_capabilities[person]
                    shift_job = sample_shift['Job_Type']
                    job_qualified = (shift_job in person_jobs or 'General' in person_jobs)
                    print(f"Job qualified: {job_qualified} (has {person_jobs}, needs {shift_job})")
                
                if position_qualified and job_qualified:
                    print(f"🤔 {person} should be getting shifts but isn't - potential algorithm issue")
                else:
                    print(f"❌ {person} not qualified: position={position_qualified}, job={job_qualified}")
            else:
                print(f"❌ {person} NOT available for this shift")
                
                # Debug why not available
                if person in scheduler.parsed_availability:
                    monday_avail = scheduler.parsed_availability[person].get('Monday')
                    print(f"Parsed Monday availability: {monday_avail}")
                    
                    if monday_avail:
                        time_check = scheduler._is_available_for_shift_time(person, sample_shift, monday_avail)
                        print(f"Time check result: {time_check}")

if __name__ == "__main__":
    debug_zero_shifts()