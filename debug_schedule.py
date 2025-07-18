#!/usr/bin/env python3

import pandas as pd
from datetime import datetime, timedelta
from database import DatabaseManager
from scheduler import TeamScheduler

# Debug script to test schedule generation
def test_schedule_generation():
    print("=== Testing Schedule Generation ===")
    
    # Initialize database
    db_manager = DatabaseManager()
    
    # Get data for team 1
    team_id = 1
    
    try:
        # Load data
        availability_data, shifts_data = db_manager.load_team_data(team_id)
        irregular_events = db_manager.load_irregular_events(team_id)
        
        print(f"Availability data: {len(availability_data) if availability_data is not None else 0} rows")
        print(f"Shifts data: {len(shifts_data) if shifts_data is not None else 0} rows")
        print(f"Irregular events: {len(irregular_events) if irregular_events is not None else 0} events")
        
        if irregular_events:
            print("\nIrregular events:")
            for event in irregular_events:
                print(f"  - {event['person']}: {event['type']} on {event['date']}")
                print(f"    Times: {event['start_time']} to {event['end_time']}")
                print(f"    Description: {event.get('description', 'N/A')}")
                print(f"    Ignore rules: {event.get('ignore_scheduling_rules', 'N/A')}")
        
        if availability_data is not None and shifts_data is not None:
            # Test scheduler
            scheduler = TeamScheduler(availability_data, shifts_data, irregular_events or [])
            
            # Test date range
            start_date = datetime.now().date()
            end_date = start_date + timedelta(days=6)
            
            print(f"\nGenerating schedule from {start_date} to {end_date}")
            
            schedule = scheduler.generate_schedule(start_date, end_date, "Balanced Workload", False)
            
            print(f"Generated schedule shape: {schedule.shape}")
            print(f"Schedule columns: {list(schedule.columns)}")
            
            # Show first few rows
            print("\nFirst 5 rows of schedule:")
            print(schedule.head())
            
            # Check for irregular events in schedule
            print("\nChecking for irregular events in schedule:")
            wednesday_col = 'Wednesday 07/23 Start'
            if wednesday_col in schedule.columns:
                print(f"Checking {wednesday_col}:")
                non_null_values = schedule[wednesday_col].dropna()
                print(f"  Non-null values: {len(non_null_values)}")
                for person, value in non_null_values.items():
                    if value and str(value).strip():
                        print(f"    {person}: {value}")
                        if 'Meeting' in str(value):
                            print(f"      ^ This is a meeting event!")
            
            # Also check all columns for any events
            print("\nAll non-null entries in schedule:")
            for col in schedule.columns:
                if 'Start' in col:
                    non_null_values = schedule[col].dropna()
                    if len(non_null_values) > 0:
                        print(f"  {col}: {len(non_null_values)} entries")
            
        else:
            print("Missing required data")
            
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_schedule_generation()