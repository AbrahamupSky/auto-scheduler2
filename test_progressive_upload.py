#!/usr/bin/env python3
"""Test progressive upload sizes to find the breaking point"""

import pandas as pd
from database import DatabaseManager
import time

def test_upload_size(size, data):
    """Test upload with specific number of people"""
    try:
        test_data = data.head(size)
        shifts_data = pd.DataFrame({
            'Shift': ['Test Shift'],
            'Day': ['Monday'],
            'Start_Time': ['9:00'],
            'End_Time': ['17:00'],
            'Job_Type': ['General'],
            'Required_People': [1]
        })
        
        print(f"Testing {size} people...")
        start_time = time.time()
        
        db = DatabaseManager()
        team_id = db.save_team_data(f"Test Team {size}", test_data, shifts_data)
        
        end_time = time.time()
        print(f"✓ SUCCESS: {size} people took {end_time - start_time:.2f} seconds")
        return True
        
    except Exception as e:
        print(f"✗ FAILED at {size} people: {str(e)}")
        
        # Show the specific data that failed
        if size <= 5:
            print("Failed data:")
            print(test_data[['Name', 'Monday', 'Tuesday', 'Wednesday']].to_string())
        
        return False

# Load the real data
real_data = pd.read_csv('attached_assets/Leadership Auto Schedule - Availability Week of July 20  (2)_1752793941288.csv')
print(f"Total people in file: {len(real_data)}")

# Test different sizes
test_sizes = [5, 10, 15, 18, 20, 29]  # 18 is your target size

db = DatabaseManager()
db.create_tables()

for size in test_sizes:
    if size <= len(real_data):
        success = test_upload_size(size, real_data)
        if not success:
            print(f"\nBreaking point found at {size} people!")
            break
    time.sleep(1)  # Small delay between tests