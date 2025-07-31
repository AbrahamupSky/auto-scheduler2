#!/usr/bin/env python3
"""Test small upload to identify the issue"""

import pandas as pd
from database import DatabaseManager
import time

# Test with just 3 people to see if the issue is data size
small_data = pd.DataFrame({
    'Job': ['FOH', 'BOH', 'Prep'],
    'Position': ['Director', 'Team Leader', 'Team Member'],
    'Name': ['Test Person 1', 'Test Person 2', 'Test Person 3'],
    'Monday': ['9am - 5pm', '10am - 6pm', '8am - 4pm'],
    'Tuesday': ['9am - 5pm', '10am - 6pm', '8am - 4pm'],
    'Wednesday': ['9am - 5pm', '10am - 6pm', '8am - 4pm'],
    'Thursday': ['9am - 5pm', '10am - 6pm', '8am - 4pm'],
    'Friday': ['9am - 5pm', '10am - 6pm', '8am - 4pm'],
    'Saturday': ['off', 'off', '8am - 2pm'],
    'Sunday': ['off', 'off', 'off']
})

shifts_data = pd.DataFrame({
    'Shift': ['Morning', 'Evening'],
    'Day': ['Monday', 'Tuesday'],
    'Start_Time': ['9:00', '17:00'],
    'End_Time': ['17:00', '21:00'],
    'Job_Type': ['General', 'General'],
    'Required_People': [1, 1]
})

print("Testing small upload (3 people)...")
start_time = time.time()

try:
    db = DatabaseManager()
    db.create_tables()
    
    team_id = db.save_team_data("Small Test Team", small_data, shifts_data)
    end_time = time.time()
    
    print(f"SUCCESS: Small upload took {end_time - start_time:.2f} seconds")
    print(f"Team ID: {team_id}")
    
    # Now test with actual data but fewer people
    print("\nTesting with 5 real people...")
    real_data = pd.read_csv('attached_assets/Leadership Auto Schedule - Availability Week of July 20  (2)_1752793941288.csv')
    small_real = real_data.head(5)  # Just first 5 people
    
    start_time = time.time()
    team_id2 = db.save_team_data("Small Real Test", small_real, shifts_data)
    end_time = time.time()
    
    print(f"SUCCESS: 5 real people took {end_time - start_time:.2f} seconds")
    print(f"Team ID: {team_id2}")
    
except Exception as e:
    print(f"ERROR: {str(e)}")
    print(f"Error type: {type(e).__name__}")
    
    # Print the exact data that's causing issues
    if hasattr(e, '__traceback__'):
        import traceback
        traceback.print_exc()