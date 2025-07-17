import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Any

class SchedulingRules:
    """Handles scheduling rules and constraints"""
    
    def __init__(self, rules_data=None):
        self.rules = self._load_default_rules()
        if rules_data:
            self.rules.update(rules_data)
    
    def _load_default_rules(self):
        """Load default scheduling rules"""
        return {
            'max_shifts_per_day': 1,
            'max_hours_per_day': 9,
            'min_break_between_shifts': 8,  # hours
            'max_consecutive_days': 6,
            'min_hours_between_shifts': 1,  # minimum gap between shifts
            'max_weekly_hours': 40,
            'min_staffing_per_shift': 1,
            'overtime_threshold': 8,  # hours per day
            'require_weekend_coverage': True,
            'allow_split_shifts': False,
            'max_opening_shifts_per_week': 3,
            'max_closing_shifts_per_week': 3
        }
    
    def load_rules_from_file(self, file_content):
        """Load rules from uploaded file"""
        try:
            # Parse CSV or Excel file
            if isinstance(file_content, str):
                lines = file_content.strip().split('\n')
                rules_data = {}
                for line in lines[1:]:  # Skip header
                    if ',' in line:
                        rule_name, value = line.split(',', 1)
                        rules_data[rule_name.strip()] = self._parse_rule_value(value.strip())
            else:
                # Handle DataFrame
                rules_data = {}
                for _, row in file_content.iterrows():
                    rule_name = row['Rule']
                    value = row['Value']
                    rules_data[rule_name] = self._parse_rule_value(value)
            
            self.rules.update(rules_data)
            return True
            
        except Exception as e:
            raise Exception(f"Error loading rules: {str(e)}")
    
    def _parse_rule_value(self, value):
        """Parse rule value to appropriate type"""
        if isinstance(value, str):
            value = value.lower()
            if value in ['true', 'yes', '1']:
                return True
            elif value in ['false', 'no', '0']:
                return False
            else:
                try:
                    return int(value)
                except ValueError:
                    try:
                        return float(value)
                    except ValueError:
                        return value
        return value
    
    def validate_assignment(self, person, shift, current_assignments, date):
        """Validate if a person can be assigned to a shift"""
        violations = []
        
        # Check max shifts per day
        if self._count_daily_shifts(person, current_assignments, date) >= self.rules['max_shifts_per_day']:
            violations.append(f"Exceeds max shifts per day ({self.rules['max_shifts_per_day']})")
        
        # Check max hours per day
        daily_hours = self._calculate_daily_hours(person, current_assignments, date, shift)
        if daily_hours > self.rules['max_hours_per_day']:
            violations.append(f"Exceeds max hours per day ({self.rules['max_hours_per_day']})")
        
        # Check minimum break between shifts
        if self._has_insufficient_break(person, current_assignments, date, shift):
            violations.append(f"Insufficient break between shifts (min {self.rules['min_break_between_shifts']} hours)")
        
        # Check overtime threshold
        if daily_hours > self.rules['overtime_threshold']:
            violations.append(f"Would create overtime (>{self.rules['overtime_threshold']} hours)")
        
        return violations
    
    def _count_daily_shifts(self, person, assignments, date):
        """Count how many shifts a person has on a given date"""
        count = 0
        day_name = date.strftime('%A')
        
        for assignment_date, daily_assignments in assignments.items():
            if assignment_date.date() == date.date():
                if person in daily_assignments:
                    # Count semicolon-separated shifts
                    count += len(daily_assignments[person].split(';'))
                break
        
        return count
    
    def _calculate_daily_hours(self, person, assignments, date, new_shift):
        """Calculate total hours for a person on a given date including new shift"""
        total_minutes = 0
        
        # Add existing assignments
        for assignment_date, daily_assignments in assignments.items():
            if assignment_date.date() == date.date():
                if person in daily_assignments:
                    shifts = daily_assignments[person].split(';')
                    for shift_str in shifts:
                        total_minutes += self._parse_shift_duration(shift_str)
                break
        
        # Add new shift
        new_shift_minutes = self._calculate_shift_duration(new_shift)
        total_minutes += new_shift_minutes
        
        return total_minutes / 60  # Convert to hours
    
    def _parse_shift_duration(self, shift_str):
        """Parse shift string to get duration in minutes"""
        if '(' in shift_str and ')' in shift_str:
            time_part = shift_str.split('(')[1].split(')')[0]
            if '-' in time_part:
                start_time, end_time = time_part.split('-')
                return self._time_diff_minutes(start_time.strip(), end_time.strip())
        return 0
    
    def _calculate_shift_duration(self, shift):
        """Calculate shift duration in minutes"""
        return self._time_diff_minutes(shift['Start_Time'], shift['End_Time'])
    
    def _time_diff_minutes(self, start_time, end_time):
        """Calculate difference between two times in minutes"""
        try:
            start_hour, start_min = start_time.split(':')
            end_hour, end_min = end_time.split(':')
            
            start_minutes = int(start_hour) * 60 + int(start_min)
            end_minutes = int(end_hour) * 60 + int(end_min)
            
            # Handle overnight shifts
            if end_minutes < start_minutes:
                end_minutes += 24 * 60
            
            return end_minutes - start_minutes
        except:
            return 0
    
    def _has_insufficient_break(self, person, assignments, date, new_shift):
        """Check if there's insufficient break between shifts"""
        # This is a simplified check - in reality, you'd check adjacent shifts
        # and ensure minimum break time between them
        return False
    
    def get_rules_template(self):
        """Get template for rules file"""
        return {
            'Rule': [
                'max_shifts_per_day',
                'max_hours_per_day',
                'min_break_between_shifts',
                'max_consecutive_days',
                'max_weekly_hours',
                'overtime_threshold',
                'require_weekend_coverage',
                'allow_split_shifts'
            ],
            'Value': [
                1,
                9,
                8,
                6,
                40,
                8,
                'True',
                'False'
            ],
            'Description': [
                'Maximum number of shifts per person per day',
                'Maximum hours per person per day',
                'Minimum hours between shifts',
                'Maximum consecutive working days',
                'Maximum hours per person per week',
                'Daily hours threshold for overtime',
                'Require at least one person on weekend shifts',
                'Allow split shifts (multiple shifts with gaps)'
            ]
        }
    
    def get_current_rules(self):
        """Get current rules as a formatted dictionary"""
        return self.rules
    
    def apply_rules_to_schedule(self, schedule, shifts_data):
        """Apply rules to validate entire schedule"""
        violations = []
        
        # Check each person's schedule
        for person in schedule.index:
            weekly_hours = 0
            consecutive_days = 0
            
            # Check each day
            for col in schedule.columns:
                if col.endswith(' Start'):
                    day_col = col.replace(' Start', '')
                    if pd.notna(schedule.loc[person, col]):
                        # Person is scheduled this day
                        consecutive_days += 1
                        
                        # Calculate daily hours
                        start_col = f"{day_col} Start"
                        end_col = f"{day_col} End"
                        
                        if pd.notna(schedule.loc[person, start_col]) and pd.notna(schedule.loc[person, end_col]):
                            daily_hours = self._calculate_hours_from_schedule(
                                schedule.loc[person, start_col],
                                schedule.loc[person, end_col]
                            )
                            weekly_hours += daily_hours
                            
                            # Check daily limits
                            if daily_hours > self.rules['max_hours_per_day']:
                                violations.append(f"{person} exceeds daily hours limit on {day_col}")
                    else:
                        consecutive_days = 0
                    
                    # Check consecutive days
                    if consecutive_days > self.rules['max_consecutive_days']:
                        violations.append(f"{person} exceeds consecutive days limit")
            
            # Check weekly hours
            if weekly_hours > self.rules['max_weekly_hours']:
                violations.append(f"{person} exceeds weekly hours limit ({weekly_hours} > {self.rules['max_weekly_hours']})")
        
        return violations
    
    def _calculate_hours_from_schedule(self, start_time, end_time):
        """Calculate hours from schedule time strings"""
        try:
            # Handle AM/PM format
            start_24h = self._convert_to_24h(start_time)
            end_24h = self._convert_to_24h(end_time)
            
            return self._time_diff_minutes(start_24h, end_24h) / 60
        except:
            return 0
    
    def _convert_to_24h(self, time_str):
        """Convert AM/PM time to 24-hour format"""
        if not time_str or pd.isna(time_str):
            return "00:00"
        
        time_str = str(time_str).strip()
        
        # If already 24-hour format
        if ':' in time_str and ('AM' not in time_str.upper() and 'PM' not in time_str.upper()):
            return time_str
        
        # Handle AM/PM format
        if 'AM' in time_str.upper():
            time_part = time_str.upper().replace('AM', '').strip()
            if ':' in time_part:
                hour, minute = time_part.split(':')
                hour = int(hour)
                if hour == 12:
                    hour = 0
                return f"{hour:02d}:{minute}"
            else:
                hour = int(time_part)
                if hour == 12:
                    hour = 0
                return f"{hour:02d}:00"
        
        elif 'PM' in time_str.upper():
            time_part = time_str.upper().replace('PM', '').strip()
            if ':' in time_part:
                hour, minute = time_part.split(':')
                hour = int(hour)
                if hour != 12:
                    hour += 12
                return f"{hour:02d}:{minute}"
            else:
                hour = int(time_part)
                if hour != 12:
                    hour += 12
                return f"{hour:02d}:00"
        
        return time_str