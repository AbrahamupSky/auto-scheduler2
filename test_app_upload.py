#!/usr/bin/env python3
"""Test the app's upload process specifically"""

import streamlit as st
import pandas as pd
from data_processor import DataProcessor
from database import DatabaseManager
import time
import io

def test_app_upload():
    """Simulate the app's upload process"""
    print("=== TESTING APP UPLOAD PROCESS ===")
    
    # Load the file as the app would
    print("1. Loading file...")
    start = time.time()
    with open('attached_assets/Leadership Auto Schedule - Availability Week of July 20  (2)_1752793941288.csv', 'rb') as f:
        file_content = f.read()
    
    # Create a file-like object as Streamlit would
    file_obj = io.BytesIO(file_content)
    file_obj.name = 'test.csv'
    print(f"   File loaded: {time.time() - start:.2f} seconds")
    
    # Process through DataProcessor as app does
    print("2. Processing through DataProcessor...")
    start = time.time()
    processor = DataProcessor()
    availability_data = processor.process_availability_file(file_obj)
    print(f"   DataProcessor: {time.time() - start:.2f} seconds")
    print(f"   Processed {len(availability_data)} people")
    
    # Create shifts data
    shifts_data = pd.DataFrame({
        'Shift': ['Test'],
        'Day': ['Monday'],
        'Start_Time': ['9:00'],
        'End_Time': ['17:00'],
        'Job_Type': ['General'],
        'Required_People': [1]
    })
    
    # Save to database as app does
    print("3. Saving to database...")
    start = time.time()
    db = DatabaseManager()
    team_id = db.save_team_data("App Test Team", availability_data, shifts_data)
    print(f"   Database save: {time.time() - start:.2f} seconds")
    print(f"   Team ID: {team_id}")
    
    print("\n=== TOTAL APP SIMULATION ===")
    print("This mimics exactly what the Streamlit app does.")
    print("If this works fast, the issue is in the app interface.")

if __name__ == "__main__":
    test_app_upload()