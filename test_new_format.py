#!/usr/bin/env python3
"""Test script to verify the new template format processing"""

from data_processor import DataProcessor
import pandas as pd

def test_new_template_format():
    """Test the new template format processing"""
    processor = DataProcessor()
    
    # Load the new template file
    df = pd.read_csv('attached_assets/Auto Scheduler - Shift Templates_1752809897237.csv')
    
    print("Testing new template format:")
    print("=" * 50)
    
    # Test format detection
    is_template = processor._is_template_format(df)
    print(f"Format detected as template: {is_template}")
    
    if is_template:
        # Process the template
        processed_shifts = processor._process_template_shifts_format(df)
        
        print(f"Total shifts processed: {len(processed_shifts)}")
        print("\nShift breakdown by job type:")
        job_counts = processed_shifts['Job_Type'].value_counts()
        for job_type, count in job_counts.items():
            print(f"  {job_type}: {count} shifts")
        
        print("\nSample prep shifts:")
        prep_shifts = processed_shifts[processed_shifts['Job_Type'] == 'Prep'].head(10)
        for _, shift in prep_shifts.iterrows():
            print(f"  {shift['Day']} {shift['Start_Time']}-{shift['End_Time']} ({shift['Position']})")
        
        print("\nSample FOH shifts:")
        foh_shifts = processed_shifts[processed_shifts['Job_Type'] == 'FOH'].head(5)
        for _, shift in foh_shifts.iterrows():
            print(f"  {shift['Day']} {shift['Start_Time']}-{shift['End_Time']} ({shift['Position']})")
        
        print("\nSample BOH shifts:")
        boh_shifts = processed_shifts[processed_shifts['Job_Type'] == 'BOH'].head(5)
        for _, shift in boh_shifts.iterrows():
            print(f"  {shift['Day']} {shift['Start_Time']}-{shift['End_Time']} ({shift['Position']})")
        
        # Test if file can be used with the process_shifts_file method
        print("\nTesting with process_shifts_file method:")
        try:
            # Simulate file object
            class MockFile:
                def __init__(self, path):
                    self.name = path
                    self.path = path
            
            mock_file = MockFile('attached_assets/Auto Scheduler - Shift Templates_1752809897237.csv')
            processed_via_method = processor.process_shifts_file(mock_file)
            print(f"Successfully processed via process_shifts_file: {len(processed_via_method)} shifts")
            print("✓ New template format is ready for use in the app!")
        except Exception as e:
            print(f"Error processing via method: {e}")
    
    else:
        print("Template format not detected!")

if __name__ == "__main__":
    test_new_template_format()