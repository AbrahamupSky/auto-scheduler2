import pandas as pd
import numpy as np
from datetime import datetime
import io

def validate_file_format(file, expected_columns):
    """Validate uploaded file format"""
    try:
        if file.name.endswith('.csv'):
            df = pd.read_csv(file)
        else:
            df = pd.read_excel(file)
        
        # Check if file has expected columns
        missing_columns = [col for col in expected_columns if col not in df.columns]
        
        if missing_columns:
            return False, f"Missing columns: {', '.join(missing_columns)}"
        
        return True, "File format is valid"
    
    except Exception as e:
        return False, f"Error reading file: {str(e)}"

def export_to_csv(schedule_df, include_stats=True):
    """Export schedule to CSV format"""
    output = io.StringIO()
    
    # Write schedule
    schedule_df.to_csv(output, index=True)
    
    if include_stats:
        output.write('\n\n--- Schedule Statistics ---\n')
        
        # Calculate statistics for start/end column format
        start_columns = [col for col in schedule_df.columns if col.endswith(' Start')]
        
        total_assignments = 0
        for col in start_columns:
            total_assignments += schedule_df[col].notna().sum()
        
        people_scheduled = 0
        for person in schedule_df.index:
            has_assignment = False
            for col in start_columns:
                if pd.notna(schedule_df.loc[person, col]) and schedule_df.loc[person, col] != "":
                    has_assignment = True
                    break
            if has_assignment:
                people_scheduled += 1
        
        days_covered = len(start_columns)
        
        output.write(f'Total Assignments: {total_assignments}\n')
        output.write(f'People Scheduled: {people_scheduled}\n')
        output.write(f'Days Covered: {days_covered}\n')
        
        if people_scheduled > 0:
            avg_shifts = total_assignments / len(schedule_df.index)
            output.write(f'Average Shifts per Person: {avg_shifts:.2f}\n')
    
    return output.getvalue()

def format_time_range(start_time, end_time):
    """Format time range for display"""
    return f"{start_time}-{end_time}"

def parse_time_string(time_str):
    """Parse various time string formats"""
    if not time_str or time_str.strip() == '':
        return None
    
    time_str = time_str.strip().lower()
    
    # Handle common formats
    if 'am' in time_str or 'pm' in time_str:
        # Parse 12-hour format
        return parse_12_hour_format(time_str)
    
    # Handle 24-hour format
    if ':' in time_str:
        return time_str
    
    return None

def parse_12_hour_format(time_str):
    """Parse 12-hour time format to 24-hour"""
    try:
        is_pm = 'pm' in time_str
        time_str = time_str.replace('am', '').replace('pm', '').strip()
        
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
    
    except:
        return None

def generate_sample_data():
    """Generate sample data for testing (only used for development)"""
    # This function would only be used during development
    # In production, real data would be uploaded by users
    pass

def validate_date_range(start_date, end_date):
    """Validate date range"""
    if start_date > end_date:
        return False, "Start date must be before end date"
    
    # Check if date range is reasonable (not too long)
    date_diff = (end_date - start_date).days
    if date_diff > 30:
        return False, "Date range should not exceed 30 days"
    
    return True, "Date range is valid"

def detect_scheduling_conflicts(schedule_df):
    """Detect potential scheduling conflicts"""
    conflicts = []
    
    for person in schedule_df.index:
        for day in schedule_df.columns:
            assignment = schedule_df.loc[person, day]
            
            if pd.notna(assignment) and ';' in assignment:
                # Person has multiple assignments on same day
                shifts = assignment.split(';')
                if len(shifts) > 1:
                    # Check for time overlaps (simplified)
                    conflicts.append(f"{person} has multiple shifts on {day}")
    
    return conflicts

def calculate_workload_balance(schedule_df):
    """Calculate workload balance across team members"""
    assignments_per_person = schedule_df.notna().sum(axis=1)
    
    if len(assignments_per_person) == 0:
        return 0
    
    # Calculate coefficient of variation
    mean_assignments = assignments_per_person.mean()
    std_assignments = assignments_per_person.std()
    
    if mean_assignments == 0:
        return 0
    
    balance_score = 1 - (std_assignments / mean_assignments)
    return max(0, balance_score)

def format_schedule_for_display(schedule_df):
    """Format schedule for better display"""
    formatted_df = schedule_df.copy()
    
    # Replace NaN values with empty strings
    formatted_df = formatted_df.fillna('')
    
    # Truncate long assignments for display
    for col in formatted_df.columns:
        formatted_df[col] = formatted_df[col].apply(
            lambda x: x[:50] + '...' if len(str(x)) > 50 else x
        )
    
    return formatted_df
