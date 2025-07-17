import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import io

class DataProcessor:
    """Handles processing of uploaded spreadsheet data"""
    
    def __init__(self):
        self.availability_columns = ['Name', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        self.shifts_columns = ['Shift', 'Day', 'Start_Time', 'End_Time', 'Job_Type', 'Required_People']
    
    def process_availability_file(self, file):
        """Process uploaded availability spreadsheet"""
        try:
            # Read file based on extension
            if file.name.endswith('.csv'):
                df = pd.read_csv(file)
            else:
                df = pd.read_excel(file)
            
            # Validate basic structure
            if df.empty:
                raise ValueError("File is empty")
            
            # Clean column names
            df.columns = df.columns.str.strip()
            
            # Check for required columns
            if 'Name' not in df.columns:
                raise ValueError("Missing required 'Name' column")
            
            # Ensure day columns exist
            days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
            for day in days:
                if day not in df.columns:
                    df[day] = ''  # Add empty column if missing
            
            # Clean and validate data
            df = self._clean_availability_data(df)
            
            return df
            
        except Exception as e:
            raise Exception(f"Error processing availability file: {str(e)}")
    
    def process_shifts_file(self, file):
        """Process uploaded shifts spreadsheet"""
        try:
            # Read file based on extension
            if file.name.endswith('.csv'):
                df = pd.read_csv(file)
            else:
                df = pd.read_excel(file)
            
            # Validate basic structure
            if df.empty:
                raise ValueError("File is empty")
            
            # Clean column names
            df.columns = df.columns.str.strip()
            
            # Check for required columns
            required_cols = ['Shift', 'Day', 'Start_Time', 'End_Time']
            missing_cols = [col for col in required_cols if col not in df.columns]
            
            if missing_cols:
                raise ValueError(f"Missing required columns: {', '.join(missing_cols)}")
            
            # Add default values for optional columns
            if 'Job_Type' not in df.columns:
                df['Job_Type'] = 'General'
            if 'Required_People' not in df.columns:
                df['Required_People'] = 1
            
            # Clean and validate data
            df = self._clean_shifts_data(df)
            
            return df
            
        except Exception as e:
            raise Exception(f"Error processing shifts file: {str(e)}")
    
    def _clean_availability_data(self, df):
        """Clean and validate availability data"""
        # Remove empty name rows
        df = df.dropna(subset=['Name'])
        
        # Clean name column
        df['Name'] = df['Name'].astype(str).str.strip()
        
        # Clean availability columns
        days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        for day in days:
            if day in df.columns:
                df[day] = df[day].fillna('')
                df[day] = df[day].astype(str).str.strip()
        
        # Remove duplicate names
        df = df.drop_duplicates(subset=['Name'])
        
        # Reset index
        df = df.reset_index(drop=True)
        
        return df
    
    def _clean_shifts_data(self, df):
        """Clean and validate shifts data"""
        # Remove empty shift rows
        df = df.dropna(subset=['Shift'])
        
        # Clean shift name
        df['Shift'] = df['Shift'].astype(str).str.strip()
        
        # Clean day column
        df['Day'] = df['Day'].astype(str).str.strip()
        
        # Validate day values
        valid_days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        df = df[df['Day'].isin(valid_days)]
        
        # Clean time columns
        df['Start_Time'] = df['Start_Time'].astype(str).str.strip()
        df['End_Time'] = df['End_Time'].astype(str).str.strip()
        
        # Clean job type
        df['Job_Type'] = df['Job_Type'].astype(str).str.strip()
        
        # Validate required people
        df['Required_People'] = pd.to_numeric(df['Required_People'], errors='coerce')
        df['Required_People'] = df['Required_People'].fillna(1).astype(int)
        
        # Reset index
        df = df.reset_index(drop=True)
        
        return df
    
    def get_job_capabilities(self, availability_df):
        """Extract job capabilities from availability data"""
        # This would typically be in a separate column or file
        # For now, we'll assume all people can do all jobs
        capabilities = {}
        
        for person in availability_df['Name'].unique():
            capabilities[person] = ['General']  # Default capability
        
        return capabilities
    
    def parse_availability_time(self, time_str):
        """Parse availability time string into structured format"""
        if not time_str or time_str.strip() == '':
            return None
        
        # Handle various time formats
        time_str = time_str.strip().lower()
        
        # Simple availability parsing
        if 'unavailable' in time_str or 'off' in time_str:
            return None
        
        if 'all day' in time_str or 'anytime' in time_str:
            return {'start': '00:00', 'end': '23:59'}
        
        # Try to parse time ranges like "9:00-17:00" or "9am-5pm"
        try:
            if '-' in time_str:
                start, end = time_str.split('-')
                start = start.strip()
                end = end.strip()
                
                # Convert to 24-hour format (simplified)
                start_time = self._parse_time(start)
                end_time = self._parse_time(end)
                
                return {'start': start_time, 'end': end_time}
        except:
            pass
        
        # Default to available all day if can't parse
        return {'start': '00:00', 'end': '23:59'}
    
    def _parse_time(self, time_str):
        """Parse individual time string"""
        time_str = time_str.strip().lower()
        
        # Handle AM/PM
        if 'am' in time_str or 'pm' in time_str:
            is_pm = 'pm' in time_str
            time_str = time_str.replace('am', '').replace('pm', '').strip()
            
            # Parse hour
            if ':' in time_str:
                hour, minute = time_str.split(':')
                hour = int(hour)
                minute = int(minute)
            else:
                hour = int(time_str)
                minute = 0
            
            # Convert to 24-hour format
            if is_pm and hour != 12:
                hour += 12
            elif not is_pm and hour == 12:
                hour = 0
            
            return f"{hour:02d}:{minute:02d}"
        
        # Handle 24-hour format
        if ':' in time_str:
            return time_str
        
        # Default
        return "00:00"
