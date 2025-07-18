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
            
            # Check for Job and Position columns for qualification checking
            if 'Job' not in df.columns:
                df['Job'] = ''  # Add empty job column if missing
            if 'Position' not in df.columns:
                df['Position'] = ''  # Add empty position column if missing
            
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
            
            # Check if this is the new format (Job, Position, days as columns)
            if 'Job' in df.columns and 'Position' in df.columns:
                return self._process_new_shifts_format(df)
            
            # Check if this is the template format (shift names in first column, days as columns)
            if self._is_template_format(df):
                return self._process_template_shifts_format(df)
            
            # Check for required columns in old format
            required_cols = ['Shift', 'Day', 'Start_Time', 'End_Time']
            missing_cols = [col for col in required_cols if col not in df.columns]
            
            if missing_cols:
                raise ValueError(f"Missing required columns: {', '.join(missing_cols)}")
            
            # Add default values for optional columns
            if 'Job_Type' not in df.columns:
                df['Job_Type'] = 'General'
            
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
        
        # Reset index
        df = df.reset_index(drop=True)
        
        return df
    
    def _is_template_format(self, df):
        """Check if this is the template format (shift names in first column, days as columns)"""
        # Check if first column contains shift types and other columns are days
        if df.empty:
            return False
        
        # Check if we have day columns
        days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        day_columns = [col for col in df.columns if col in days]
        
        if len(day_columns) == 0:
            return False
        
        # Check if first column contains shift-like names
        first_col = df.columns[0]
        first_col_values = df[first_col].dropna().astype(str).str.strip()
        
        # Look for common shift types
        shift_keywords = ['prep', 'boh', 'foh', 'truck', 'general', 'shift', 'leader']
        has_shift_keywords = any(
            any(keyword in str(val).lower() for keyword in shift_keywords)
            for val in first_col_values
        )
        
        return has_shift_keywords and len(day_columns) >= 3
    
    def _process_template_shifts_format(self, df):
        """Process template format shifts (shift names in first column, days as columns)"""
        processed_shifts = []
        
        # Get the first column name (shift type column)
        shift_col = df.columns[0]
        
        # Get day columns
        days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        day_columns = [col for col in df.columns if col in days]
        
        for _, row in df.iterrows():
            shift_name = str(row[shift_col]).strip()
            
            # Skip empty rows
            if not shift_name or shift_name == 'nan':
                continue
            
            # Parse shift name to extract job type and position
            job_type, position = self._parse_shift_name(shift_name)
            
            # Process each day
            for day in day_columns:
                time_range = row.get(day, '')
                
                # Skip empty time ranges (blank cells)
                if pd.isna(time_range) or not str(time_range).strip() or str(time_range).strip() == '' or str(time_range).strip().lower() == 'nan':
                    continue
                
                time_range = str(time_range).strip()
                
                # Parse time range
                start_time, end_time = self._parse_time_range(time_range)
                
                if start_time and end_time:
                    processed_shifts.append({
                        'Shift': f"{job_type} - {position}",
                        'Job_Type': job_type,
                        'Position': position,
                        'Day': day,
                        'Start_Time': start_time,
                        'End_Time': end_time
                    })
        
        # Convert to DataFrame
        result_df = pd.DataFrame(processed_shifts)
        
        if result_df.empty:
            raise ValueError("No valid shifts found in template format")
        
        return result_df
    
    def _parse_shift_name(self, shift_name):
        """Parse shift name to extract job type and position"""
        shift_name = shift_name.lower().strip()
        
        # Determine job type
        if 'prep' in shift_name:
            job_type = 'Prep'
        elif 'boh' in shift_name:
            job_type = 'BOH'
        elif 'foh' in shift_name:
            job_type = 'FOH'
        elif 'truck' in shift_name:
            job_type = 'Truck'
        else:
            job_type = 'General'
        
        # Determine position
        if 'shift leader' in shift_name or 'leader' in shift_name:
            position = 'Leadership'
        elif 'general' in shift_name:
            position = 'Anyone'
        else:
            # For basic prep, truck, etc.
            position = 'Anyone'
        
        return job_type, position
    
    def _parse_time_range(self, time_range):
        """Parse time range string like '5:30 AM - 7:00 AM'"""
        try:
            # Clean up the time range string
            time_range = str(time_range).strip()
            
            # Skip empty or invalid entries
            if not time_range or time_range.lower() == 'nan' or time_range == '':
                return None, None
            
            # Check for time range pattern
            if ' - ' in time_range:
                start_str, end_str = time_range.split(' - ', 1)
                start_time = self._parse_time_to_24h(start_str.strip())
                end_time = self._parse_time_to_24h(end_str.strip())
                return start_time, end_time
            else:
                # If no dash found, not a valid time range
                return None, None
        except Exception as e:
            # Log the problematic value for debugging
            print(f"Error parsing time range '{time_range}': {e}")
            return None, None
    
    def _parse_time_to_24h(self, time_str):
        """Convert time string to 24-hour format"""
        try:
            time_str = str(time_str).strip().upper()
            
            # Skip empty or invalid values
            if not time_str or time_str == 'NAN' or time_str == 'NONE':
                return None
            
            # Handle AM/PM
            if time_str.endswith('AM'):
                time_str = time_str[:-2].strip()
                is_pm = False
            elif time_str.endswith('PM'):
                time_str = time_str[:-2].strip()
                is_pm = True
            else:
                # If no AM/PM specified, skip this entry
                return None
            
            # Clean up any extra characters
            time_str = ''.join(c for c in time_str if c.isdigit() or c == ':')
            
            # Parse hour and minute
            if ':' in time_str:
                hour_str, minute_str = time_str.split(':')
                hour = int(hour_str)
                minute = int(minute_str)
            else:
                hour = int(time_str)
                minute = 0
            
            # Validate hour and minute ranges
            if hour < 1 or hour > 12 or minute < 0 or minute > 59:
                return None
            
            # Convert to 24-hour format
            if is_pm and hour != 12:
                hour += 12
            elif not is_pm and hour == 12:
                hour = 0
            
            return f"{hour:02d}:{minute:02d}"
        except (ValueError, TypeError) as e:
            # Log the problematic value for debugging
            print(f"Error parsing time '{time_str}': {e}")
            return None
    
    def get_job_capabilities(self, availability_df):
        """Extract job capabilities from availability data"""
        capabilities = {}
        
        for _, row in availability_df.iterrows():
            name = row['Name']
            job_info = row.get('Job', '')
            
            # Parse job capabilities from job column
            if job_info:
                # Handle comma-separated jobs like "FOH, BOH"
                jobs = [job.strip() for job in str(job_info).split(',')]
                capabilities[name] = jobs
            else:
                capabilities[name] = ['General']  # Default capability
        
        return capabilities
    
    def get_position_qualifications(self, availability_df):
        """Extract position qualifications from availability data"""
        qualifications = {}
        
        for _, row in availability_df.iterrows():
            name = row['Name']
            position = row.get('Position', '')
            # Convert to string and strip, handling NaN and None values
            position = str(position).strip() if position is not None and str(position) != 'nan' else ''
            qualifications[name] = position
        
        return qualifications
    
    def check_leadership_qualification(self, person_name, availability_df):
        """Check if a person is qualified for leadership shifts"""
        for _, row in availability_df.iterrows():
            if row['Name'] == person_name:
                position = row.get('Position', '')
                # Convert to string and strip, handling NaN and None values
                position = str(position).strip() if position is not None and str(position) != 'nan' else ''
                # Only Directors and Team Leaders can work leadership shifts
                return position in ['Director', 'Team Leader']
        return False
    
    def parse_availability_time(self, time_str):
        """Parse availability time string into structured format"""
        if not time_str or pd.isna(time_str):
            return None
        
        # Convert to string and handle NaN values
        time_str = str(time_str).strip()
        if time_str == '' or time_str == 'nan':
            return None
        
        # Handle various time formats
        time_str = time_str.lower()
        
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
        """Parse individual time string with error handling"""
        # Handle NaN and None values
        if pd.isna(time_str) or time_str is None:
            return "00:00"
        
        time_str = str(time_str).strip().lower()
        
        # Handle malformed entries like '11a' by fixing them
        if time_str.endswith('a') and not time_str.endswith('am'):
            time_str = time_str[:-1] + 'am'
        
        # Handle AM/PM
        if 'am' in time_str or 'pm' in time_str:
            is_pm = 'pm' in time_str
            time_str = time_str.replace('am', '').replace('pm', '').strip()
            
            try:
                # Parse hour
                if ':' in time_str:
                    hour, minute = time_str.split(':')
                    hour = int(hour)
                    minute = int(minute)
                else:
                    # Handle malformed numbers
                    import re
                    digits = re.findall(r'\d+', time_str)
                    if digits:
                        hour = int(digits[0])
                        minute = 0
                    else:
                        hour = 0
                        minute = 0
                
                # Convert to 24-hour format
                if is_pm and hour != 12:
                    hour += 12
                elif not is_pm and hour == 12:
                    hour = 0
                
                return f"{hour:02d}:{minute:02d}"
            except (ValueError, IndexError):
                return "00:00"
        
        # Handle 24-hour format
        if ':' in time_str:
            return time_str
        
        # Default
        return "00:00"
    
    def _process_new_shifts_format(self, df):
        """Process the new shifts format with days as columns"""
        # Create list to store converted shifts
        converted_shifts = []
        
        # Days of the week columns
        days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        
        for _, row in df.iterrows():
            job = row['Job']
            position = row['Position']
            
            # Create shift name combining job and position
            shift_name = f"{job} - {position}"
            
            # Process each day
            for day in days:
                if day in df.columns:
                    time_range = str(row[day]).strip()
                    
                    # Skip empty cells
                    if time_range and time_range.lower() not in ['nan', 'none', '']:
                        # Parse time range
                        start_time, end_time = self._parse_time_range(time_range)
                        
                        if start_time and end_time:
                            converted_shifts.append({
                                'Shift': shift_name,
                                'Day': day,
                                'Start_Time': start_time,
                                'End_Time': end_time,
                                'Job_Type': job
                            })
        
        # Convert to DataFrame
        result_df = pd.DataFrame(converted_shifts)
        
        if result_df.empty:
            raise ValueError("No valid shifts found in the file")
        
        return result_df
    
    def _parse_time_range(self, time_range):
        """Parse time range like '6am - 3pm' or '5:30am - 2:15pm'"""
        if not time_range or time_range.strip() == '':
            return None, None
        
        time_range = time_range.strip()
        
        # Split on ' - ' or '-'
        if ' - ' in time_range:
            parts = time_range.split(' - ')
        elif '-' in time_range:
            parts = time_range.split('-')
        else:
            return None, None
        
        if len(parts) != 2:
            return None, None
        
        start_str = parts[0].strip()
        end_str = parts[1].strip()
        
        # Convert to 24-hour format
        start_time = self._convert_to_24_hour(start_str)
        end_time = self._convert_to_24_hour(end_str)
        
        return start_time, end_time
    
    def _convert_to_24_hour(self, time_str):
        """Convert time string to 24-hour format with error handling"""
        if not time_str or not time_str.strip():
            return "00:00"
        
        time_str = time_str.lower().strip()
        
        # Handle am/pm
        is_pm = 'pm' in time_str
        is_am = 'am' in time_str
        
        # Remove am/pm
        time_str = time_str.replace('am', '').replace('pm', '').strip()
        
        # Handle malformed entries like '11a' or '215' by attempting to fix them
        if time_str and not time_str.isdigit() and ':' not in time_str:
            # Try to extract digits only for simple cases
            import re
            digits = re.findall(r'\d+', time_str)
            if digits:
                time_str = digits[0]
        
        try:
            # Parse hour and minute
            if ':' in time_str:
                parts = time_str.split(':')
                hour = int(parts[0])
                minute_str = parts[1]
                
                # Handle malformed minutes like '215pm' -> should be '2:15pm'
                if len(minute_str) > 2:
                    minute_str = minute_str[:2]
                    
                minute = int(minute_str)
            else:
                hour = int(time_str)
                minute = 0
            
            # Handle hour > 23 (like 215 -> 2:15)
            if hour > 23:
                hour_str = str(hour)
                if len(hour_str) == 3:  # Like 215
                    hour = int(hour_str[0])
                    minute = int(hour_str[1:])
                elif len(hour_str) == 4:  # Like 1045
                    hour = int(hour_str[:2])
                    minute = int(hour_str[2:])
                else:
                    hour = hour % 24  # Fallback
            
            # Validate minute
            if minute > 59:
                minute = 59
            
            # Convert to 24-hour format
            if is_pm and hour != 12:
                hour += 12
            elif is_am and hour == 12:
                hour = 0
            
            return f"{hour:02d}:{minute:02d}"
            
        except (ValueError, IndexError):
            # If parsing fails completely, return a default time
            return "00:00"
