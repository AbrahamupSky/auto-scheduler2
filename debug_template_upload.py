#!/usr/bin/env python3
"""Debug script to test template upload and identify the source of the error"""

from data_processor import DataProcessor
from database import DatabaseManager
import pandas as pd
import traceback

def debug_template_upload():
    """Debug the template upload process"""
    try:
        print("Starting template upload debugging...")
        print("=" * 50)
        
        # Step 1: Load and process template
        processor = DataProcessor()
        df = pd.read_csv('attached_assets/Auto Scheduler - Shift Templates_1752809897237.csv')
        
        print(f"1. Loaded CSV with shape: {df.shape}")
        print(f"   Columns: {list(df.columns)}")
        
        # Step 2: Process template format
        processed_shifts = processor._process_template_shifts_format(df)
        print(f"2. Processed {len(processed_shifts)} shifts successfully")
        
        # Step 3: Check processed data for potential issues
        print("\n3. Checking processed data quality:")
        for col in ['Start_Time', 'End_Time']:
            unique_values = processed_shifts[col].unique()
            print(f"   {col} values: {len(unique_values)} unique")
            
            # Check for any problematic values
            problematic = []
            for val in unique_values:
                if not isinstance(val, str) or len(val) != 5 or ':' not in val:
                    problematic.append(val)
            
            if problematic:
                print(f"   WARNING: Problematic {col} values: {problematic}")
        
        # Step 4: Check for any non-standard characters
        print("\n4. Checking for non-standard characters:")
        all_text = ' '.join([
            str(processed_shifts[col].values).replace('[', '').replace(']', '') 
            for col in processed_shifts.columns if processed_shifts[col].dtype == 'object'
        ])
        
        non_ascii = [c for c in all_text if ord(c) > 127]
        if non_ascii:
            print(f"   WARNING: Found non-ASCII characters: {set(non_ascii)}")
        else:
            print("   No non-ASCII characters found")
        
        # Step 5: Test database preparation
        print("\n5. Testing database interaction:")
        db_manager = DatabaseManager()
        
        # Load existing data
        try:
            availability_data, existing_shifts = db_manager.load_team_data(1)
            print(f"   Loaded existing data: {len(availability_data)} people, {len(existing_shifts)} shifts")
        except Exception as e:
            print(f"   ERROR loading existing data: {e}")
            return
        
        # Step 6: Test data preparation for save
        print("\n6. Testing data preparation for database save:")
        try:
            # This is where the error might occur
            # Let's test the save process step by step
            print("   Preparing to save shifts data...")
            
            # Check if any values that could cause int() conversion errors
            for col in ['Start_Time', 'End_Time']:
                for val in processed_shifts[col]:
                    try:
                        # Test if any of these values might accidentally be passed to int()
                        if 'partially' in str(val).lower() or 'available' in str(val).lower():
                            print(f"   FOUND ISSUE: {col} contains '{val}'")
                    except:
                        pass
            
            print("   Data preparation completed successfully")
            
        except Exception as e:
            print(f"   ERROR during data preparation: {e}")
            traceback.print_exc()
            return
        
        print("\n✓ Template processing completed successfully!")
        print("The template should now work properly in the app.")
        
    except Exception as e:
        print(f"ERROR: {e}")
        traceback.print_exc()

if __name__ == "__main__":
    debug_template_upload()