import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Any

class SchedulingRules:
    """Handles scheduling rules and constraints"""
    
    def __init__(self, rules_data=None):
        self.rules = self._load_default_rules()
        if rules_data:
            self.rules.update(rules_data)
        # Convert any old format rules to new format
        self._convert_old_rules_format()
    
    def _load_default_rules(self):
        """Load default scheduling rules"""
        return {
            'max_shifts_per_day': {'value': 1, 'enabled': True, 'description': 'Maximum shifts per person per day'},
            'max_hours_per_day': {'value': 9, 'enabled': True, 'description': 'Maximum hours per person per day'},
            'min_break_between_shifts': {'value': 8, 'enabled': True, 'description': 'Minimum hours between shifts'},
            'max_consecutive_days': {'value': 6, 'enabled': True, 'description': 'Maximum consecutive work days'},
            'min_hours_between_shifts': {'value': 1, 'enabled': True, 'description': 'Minimum gap between shifts (hours)'},
            'max_weekly_hours': {'value': 40, 'enabled': True, 'description': 'Maximum hours per person per week'},
            'min_staffing_per_shift': {'value': 1, 'enabled': True, 'description': 'Minimum people required per shift'},
            'overtime_threshold': {'value': 8, 'enabled': True, 'description': 'Daily overtime threshold (hours)'},
            'require_weekend_coverage': {'value': True, 'enabled': True, 'description': 'Require weekend shift coverage'},
            'allow_split_shifts': {'value': False, 'enabled': True, 'description': 'Allow split shifts in same day'},
            'max_opening_shifts_per_week': {'value': 3, 'enabled': True, 'description': 'Max opening shifts per person per week'},
            'max_closing_shifts_per_week': {'value': 3, 'enabled': True, 'description': 'Max closing shifts per person per week'},
            'enforce_availability_strict': {'value': True, 'enabled': True, 'description': 'Strict enforcement of availability times'},
            'allow_back_to_back_shifts': {'value': False, 'enabled': True, 'description': 'Allow consecutive shifts (clopen)'},
            'prefer_full_shifts': {'value': True, 'enabled': True, 'description': 'Prefer assigning full shifts over partial'},
            'balance_workload': {'value': True, 'enabled': True, 'description': 'Balance shifts evenly among team members'},
            'min_leadership_shifts_per_week': {'value': 1, 'enabled': True, 'description': 'Minimum leadership shifts per leader per week'}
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
    
    def _convert_old_rules_format(self):
        """Convert old format rules to new format"""
        for rule_name, rule_data in self.rules.items():
            if not isinstance(rule_data, dict) or 'enabled' not in rule_data:
                # This is old format, convert it
                self.rules[rule_name] = {
                    'value': rule_data,
                    'enabled': True,
                    'description': self._get_rule_description(rule_name)
                }
    
    def _get_rule_description(self, rule_name):
        """Get description for a rule"""
        descriptions = {
            'max_shifts_per_day': 'Maximum shifts per person per day',
            'max_hours_per_day': 'Maximum hours per person per day',
            'min_break_between_shifts': 'Minimum hours between shifts',
            'max_consecutive_days': 'Maximum consecutive work days',
            'min_hours_between_shifts': 'Minimum gap between shifts (hours)',
            'max_weekly_hours': 'Maximum hours per person per week',
            'min_staffing_per_shift': 'Minimum people required per shift',
            'overtime_threshold': 'Daily overtime threshold (hours)',
            'require_weekend_coverage': 'Require weekend shift coverage',
            'allow_split_shifts': 'Allow split shifts in same day',
            'max_opening_shifts_per_week': 'Max opening shifts per person per week',
            'max_closing_shifts_per_week': 'Max closing shifts per person per week',
            'enforce_availability_strict': 'Strict enforcement of availability times',
            'allow_back_to_back_shifts': 'Allow consecutive shifts (clopen)',
            'prefer_full_shifts': 'Prefer assigning full shifts over partial',
            'balance_workload': 'Balance shifts evenly among team members',
            'min_leadership_shifts_per_week': 'Minimum leadership shifts per leader per week'
        }
        return descriptions.get(rule_name, f"Rule: {rule_name}")
    
    def validate_assignment(self, person, shift, current_assignments, date):
        """Validate if a person can be assigned to a shift"""
        violations = []
        
        # Check max shifts per day
        max_shifts = self.get_rule_value('max_shifts_per_day')
        if max_shifts and self._count_daily_shifts(person, current_assignments, date) >= max_shifts:
            violations.append(f"Exceeds max shifts per day ({max_shifts})")
        
        # Check max hours per day
        max_hours = self.get_rule_value('max_hours_per_day')
        daily_hours = self._calculate_daily_hours(person, current_assignments, date, shift)
        if max_hours and daily_hours > max_hours:
            violations.append(f"Exceeds max hours per day ({max_hours})")
        
        # Check minimum break between shifts
        if self.is_rule_enabled('min_break_between_shifts') and self._has_insufficient_break(person, current_assignments, date, shift):
            min_break = self.get_rule_value('min_break_between_shifts')
            violations.append(f"Insufficient break between shifts (min {min_break} hours)")
        
        # Check overtime threshold
        overtime_threshold = self.get_rule_value('overtime_threshold')
        if overtime_threshold and daily_hours > overtime_threshold:
            violations.append(f"Would create overtime (>{overtime_threshold} hours)")
        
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
    
    def toggle_rule(self, rule_name, enabled=None):
        """Toggle a rule on/off or set its enabled state"""
        if rule_name in self.rules:
            # Convert old format to new format if needed
            if not isinstance(self.rules[rule_name], dict) or 'enabled' not in self.rules[rule_name]:
                old_value = self.rules[rule_name]
                self.rules[rule_name] = {
                    'value': old_value,
                    'enabled': True,
                    'description': f"Rule: {rule_name}"
                }
            
            if enabled is None:
                self.rules[rule_name]['enabled'] = not self.rules[rule_name]['enabled']
            else:
                self.rules[rule_name]['enabled'] = enabled
            return True
        return False
    
    def update_rule_value(self, rule_name, value):
        """Update a rule's value"""
        if rule_name in self.rules:
            # Convert old format to new format if needed
            if not isinstance(self.rules[rule_name], dict) or 'value' not in self.rules[rule_name]:
                self.rules[rule_name] = {
                    'value': value,
                    'enabled': True,
                    'description': f"Rule: {rule_name}"
                }
            else:
                self.rules[rule_name]['value'] = value
            return True
        return False
    
    def get_rule_value(self, rule_name):
        """Get a rule's value if it's enabled, otherwise return None"""
        if rule_name in self.rules:
            rule_data = self.rules[rule_name]
            # Handle both old and new rule formats
            if isinstance(rule_data, dict) and 'enabled' in rule_data:
                # New format
                if rule_data['enabled']:
                    return rule_data['value']
            else:
                # Old format - assume enabled
                return rule_data
        return None
    
    def is_rule_enabled(self, rule_name):
        """Check if a rule is enabled"""
        if rule_name in self.rules:
            rule_data = self.rules[rule_name]
            # Handle both old and new rule formats
            if isinstance(rule_data, dict) and 'enabled' in rule_data:
                # New format
                return rule_data['enabled']
            else:
                # Old format - assume enabled
                return True
        return False
    
    def add_custom_rule(self, rule_name, rule_value, rule_description, enabled=True):
        """Add a new custom rule"""
        if rule_name in self.rules:
            return False, "Rule already exists"
        
        # Validate rule name (no spaces, only alphanumeric and underscores)
        if not rule_name.replace('_', '').isalnum():
            return False, "Rule name can only contain letters, numbers, and underscores"
        
        # Add the new rule
        self.rules[rule_name] = {
            'value': rule_value,
            'enabled': enabled,
            'description': rule_description
        }
        
        return True, "Rule added successfully"
    
    def remove_custom_rule(self, rule_name):
        """Remove a custom rule (only if it's not a default rule)"""
        default_rules = self._load_default_rules().keys()
        
        if rule_name in default_rules:
            return False, "Cannot remove default rules"
        
        if rule_name not in self.rules:
            return False, "Rule does not exist"
        
        del self.rules[rule_name]
        return True, "Rule removed successfully"
    
    def get_custom_rules(self):
        """Get list of custom (non-default) rules"""
        default_rules = set(self._load_default_rules().keys())
        custom_rules = {}
        
        for rule_name, rule_data in self.rules.items():
            if rule_name not in default_rules:
                custom_rules[rule_name] = rule_data
        
        return custom_rules
    
    def get_rules_summary(self):
        """Get a summary of all rules with their status"""
        summary = {}
        for rule_name, rule_data in self.rules.items():
            # Handle both old and new rule formats
            if isinstance(rule_data, dict) and 'enabled' in rule_data:
                # New format
                summary[rule_name] = {
                    'enabled': rule_data['enabled'],
                    'value': rule_data['value'],
                    'description': rule_data['description']
                }
            else:
                # Old format - convert to new format
                summary[rule_name] = {
                    'enabled': True,
                    'value': rule_data,
                    'description': f"Rule: {rule_name}"
                }
        return summary
    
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
                            max_hours = self.get_rule_value('max_hours_per_day')
                            if max_hours and daily_hours > max_hours:
                                violations.append(f"{person} exceeds daily hours limit on {day_col}")
                    else:
                        consecutive_days = 0
                    
                    # Check consecutive days
                    max_consecutive = self.get_rule_value('max_consecutive_days')
                    if max_consecutive and consecutive_days > max_consecutive:
                        violations.append(f"{person} exceeds consecutive days limit")
            
            # Check weekly hours
            max_weekly = self.get_rule_value('max_weekly_hours')
            if max_weekly and weekly_hours > max_weekly:
                violations.append(f"{person} exceeds weekly hours limit ({weekly_hours} > {max_weekly})")
        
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