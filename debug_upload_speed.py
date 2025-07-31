#!/usr/bin/env python3
"""Debug upload speed issues"""

import time
import pandas as pd
from database import DatabaseManager

def time_operation(name, func):
    """Time an operation and print results"""
    start = time.time()
    result = func()
    end = time.time()
    print(f"{name}: {end - start:.2f} seconds")
    return result

def debug_upload_speed():
    """Test database operations to identify bottlenecks"""
    print("=== DATABASE SPEED DEBUGGING ===")
    
    # Load real data files
    availability_data = pd.read_csv('attached_assets/Leadership Auto Schedule - Availability Week of July 20  (2)_1752793941288.csv')
    
    # Create simple shifts data
    shifts_data = pd.DataFrame({
        'Shift': ['Prep', 'Leadership'], 
        'Day': ['Monday', 'Tuesday'],
        'Start_Time': ['9:00', '14:00'],
        'End_Time': ['17:00', '21:00'],
        'Job_Type': ['BOH', 'Leadership'],
        'Required_People': [1, 1]
    })
    
    print(f"Testing with {len(availability_data)} people and {len(shifts_data)} shifts")
    
    # Test database operations step by step
    db = DatabaseManager()
    
    def connect_test():
        db.create_tables()
        return True
    
    time_operation("1. Database connection", connect_test)
    
    def save_test():
        return db.save_team_data("Speed Test Team", availability_data, shifts_data)
    
    team_id = time_operation("2. Database save (MAIN TEST)", save_test)
    print(f"   Team ID: {team_id}")
    
    def load_test():
        return db.load_team_data(team_id)
    
    loaded_data = time_operation("3. Database load", load_test)
    
    print("\n=== ANALYSIS ===")
    print("Expected times:")
    print("- Database connection: <1 second")
    print("- Database save: <3 seconds for 29 people")
    print("- Database load: <1 second")
    print("\nIf save is >10 seconds, there's a performance issue.")

if __name__ == "__main__":
    debug_upload_speed()