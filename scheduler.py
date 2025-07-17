import pandas as pd
import numpy as np
from datetime import datetime, timedelta, time
from data_processor import DataProcessor
import itertools

class TeamScheduler:
    """Handles team scheduling logic and optimization"""
    
    def __init__(self, availability_data, shifts_data, irregular_events, scheduling_rules=None):
        self.availability_data = availability_data
        self.shifts_data = shifts_data
        self.irregular_events = irregular_events
        self.scheduling_rules = scheduling_rules
        self.processor = DataProcessor()
        
        # Parse availability data
        self.parsed_availability = self._parse_availability_data()
        
        # Get job capabilities
        self.job_capabilities = self.processor.get_job_capabilities(availability_data)
    
    def generate_schedule(self, start_date, end_date, optimization_priority, allow_overtime):
        """Generate optimized schedule for the given date range"""
        try:
            # Generate date range
            date_range = pd.date_range(start=start_date, end=end_date, freq='D')
            
            # Create column names with start and end times for each day
            columns = []
            for date in date_range:
                day_name = date.strftime('%A %m/%d')
                columns.extend([f"{day_name} Start", f"{day_name} End"])
            
            # Initialize schedule dataframe
            schedule = pd.DataFrame(
                index=self.availability_data['Name'].unique(),
                columns=columns
            )
            
            # Process each day
            for date in date_range:
                day_name = date.strftime('%A')
                date_str = date.strftime('%A %m/%d')
                start_col = f"{date_str} Start"
                end_col = f"{date_str} End"
                
                # Get shifts for this day
                day_shifts = self.shifts_data[self.shifts_data['Day'] == day_name]
                
                # Assign shifts for this day
                day_assignments = self._assign_shifts_for_day(
                    day_shifts, 
                    date, 
                    optimization_priority, 
                    allow_overtime
                )
                
                # Update schedule with start and end times
                for person, assignment in day_assignments.items():
                    if assignment:
                        # Parse the assignment to extract start and end times
                        start_time, end_time = self._parse_assignment_times(assignment)
                        print(f"DEBUG: Person {person}, Assignment: {assignment}")
                        print(f"DEBUG: Parsed start: {start_time}, end: {end_time}")
                        print(f"DEBUG: Setting {start_col} = {start_time}")
                        print(f"DEBUG: Setting {end_col} = {end_time}")
                        schedule.loc[person, start_col] = start_time
                        schedule.loc[person, end_col] = end_time
                        print(f"DEBUG: After assignment - Start: {schedule.loc[person, start_col]}, End: {schedule.loc[person, end_col]}")
                        print("---")
            
            # Debug: Print final schedule structure
            print("DEBUG: Final schedule structure:")
            print(f"Columns: {schedule.columns.tolist()}")
            print(f"Index: {schedule.index.tolist()}")
            
            # Check a few specific values
            for person in schedule.index[:3]:  # Check first 3 people
                for col in schedule.columns[:4]:  # Check first 4 columns
                    val = schedule.loc[person, col]
                    if pd.notna(val) and val != "":
                        print(f"DEBUG: schedule[{person}][{col}] = '{val}'")
            
            return schedule
            
        except Exception as e:
            raise Exception(f"Error generating schedule: {str(e)}")
    
    def _parse_availability_data(self):
        """Parse availability data into structured format"""
        parsed = {}
        
        for _, row in self.availability_data.iterrows():
            person = row['Name']
            parsed[person] = {}
            
            days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
            for day in days:
                if day in row:
                    availability = self.processor.parse_availability_time(row[day])
                    parsed[person][day] = availability
        
        return parsed
    
    def _assign_shifts_for_day(self, day_shifts, date, optimization_priority, allow_overtime):
        """Assign shifts for a specific day"""
        assignments = {}
        assigned_people = set()  # Track who has been assigned
        
        # Sort shifts by priority (start time, required people, etc.)
        day_shifts = day_shifts.sort_values('Start_Time')
        
        for _, shift in day_shifts.iterrows():
            # Find available people for this shift
            available_people = self._find_available_people(
                shift, 
                date, 
                assignments
            )
            
            # Remove people who already have assignments to spread workload
            if optimization_priority == "Balanced Workload":
                # Prefer people who haven't been assigned yet
                unassigned_people = [p for p in available_people if p not in assigned_people]
                if unassigned_people:
                    available_people = unassigned_people
            
            # Select best candidates based on optimization priority
            selected_people = self._select_best_candidates(
                available_people,
                shift,
                optimization_priority,
                allow_overtime
            )
            
            # Assign the shift
            shift_assignment = f"{shift['Shift']} ({shift['Start_Time']}-{shift['End_Time']})"
            
            for person in selected_people:
                if person in assignments:
                    assignments[person] += f"; {shift_assignment}"
                else:
                    assignments[person] = shift_assignment
                assigned_people.add(person)  # Mark person as assigned
        
        return assignments
    
    def _find_available_people(self, shift, date, current_assignments):
        """Find people available for a specific shift"""
        available_people = []
        day_name = date.strftime('%A')
        
        for person in self.availability_data['Name'].unique():
            # Check if person is available on this day
            if person in self.parsed_availability and day_name in self.parsed_availability[person]:
                availability = self.parsed_availability[person][day_name]
                
                if availability is None:
                    continue  # Person is not available
                
                # Check if person can do this job type
                if person in self.job_capabilities:
                    if shift['Job_Type'] in self.job_capabilities[person] or 'General' in self.job_capabilities[person]:
                        # Check for conflicts with irregular events
                        if not self._has_irregular_conflict(person, date, shift):
                            # Check for conflicts with current assignments
                            if not self._has_assignment_conflict(person, shift, current_assignments):
                                available_people.append(person)
        
        return available_people
    
    def _has_irregular_conflict(self, person, date, shift):
        """Check if person has irregular event conflict"""
        for event in self.irregular_events:
            if (event['person'] == person and 
                event['date'] == date.date()):
                # Simple conflict check - in real implementation, check time overlap
                return True
        
        return False
    
    def _has_assignment_conflict(self, person, shift, current_assignments):
        """Check if person already has a conflicting assignment"""
        if person not in current_assignments:
            return False
        
        # Simple conflict check - in real implementation, check time overlap
        current_shift = current_assignments[person]
        
        # Basic time conflict detection
        shift_start = self._parse_time_to_minutes(shift['Start_Time'])
        shift_end = self._parse_time_to_minutes(shift['End_Time'])
        
        # For now, assume no conflicts if different shifts
        return False
    
    def _select_best_candidates(self, available_people, shift, optimization_priority, allow_overtime):
        """Select best candidates for a shift based on optimization priority"""
        # Each shift only requires one person
        required_people = min(1, len(available_people))
        
        if required_people == 0:
            return []
        
        # Randomize the available people to avoid bias toward first person
        import random
        shuffled_people = available_people.copy()
        random.shuffle(shuffled_people)
        
        if optimization_priority == "Balanced Workload":
            # Select people with least current assignments
            people_workload = [(person, self._get_person_workload(person)) for person in shuffled_people]
            people_workload.sort(key=lambda x: x[1])
            selected = [person for person, _ in people_workload[:required_people]]
        
        elif optimization_priority == "Minimize Conflicts":
            # Select people with least conflicts
            selected = shuffled_people[:required_people]
        
        else:  # Maximize Coverage
            # Select people to maximize coverage
            selected = shuffled_people[:required_people]
        
        return selected
    
    def _get_person_workload(self, person):
        """Get current workload for a person (simplified)"""
        # This would typically count current assignments across all days
        # For now, return 0 since we're tracking assignments per day
        return 0
    
    def _parse_time_to_minutes(self, time_str):
        """Convert time string to minutes since midnight"""
        try:
            if isinstance(time_str, str):
                if ':' in time_str:
                    hour, minute = time_str.split(':')
                    return int(hour) * 60 + int(minute)
                else:
                    return int(time_str) * 60
            return 0
        except:
            return 0
    
    def validate_schedule(self, schedule):
        """Validate generated schedule for conflicts"""
        conflicts = []
        
        # Check for time conflicts
        for person in schedule.index:
            for day in schedule.columns:
                assignment = schedule.loc[person, day]
                if pd.notna(assignment):
                    # Parse multiple assignments
                    if ';' in assignment:
                        shifts = assignment.split(';')
                        # Check for overlapping times
                        for i in range(len(shifts)):
                            for j in range(i + 1, len(shifts)):
                                if self._shifts_overlap(shifts[i], shifts[j]):
                                    conflicts.append(f"{person} has overlapping shifts on {day}")
        
        return conflicts
    
    def _shifts_overlap(self, shift1, shift2):
        """Check if two shifts overlap in time"""
        # Simple overlap check - in real implementation, parse actual times
        return False
    
    def _parse_assignment_times(self, assignment):
        """Parse assignment string to extract start and end times"""
        if not assignment or pd.isna(assignment):
            return "", ""
        
        # Handle multiple assignments separated by semicolon
        assignments = assignment.split(';')
        first_assignment = assignments[0].strip()
        
        print(f"DEBUG: Parsing assignment: '{first_assignment}'")
        
        # Extract time from format like "FOH - Leadership (06:00-15:00)"
        if '(' in first_assignment and ')' in first_assignment:
            time_part = first_assignment.split('(')[1].split(')')[0]
            print(f"DEBUG: Time part found: '{time_part}'")
            
            if '-' in time_part:
                start_time, end_time = time_part.split('-')
                start_time = start_time.strip()
                end_time = end_time.strip()
                
                print(f"DEBUG: Raw times - start: '{start_time}', end: '{end_time}'")
                
                # Convert to preferred time format
                from config import TIME_FORMAT_12_HOUR
                if TIME_FORMAT_12_HOUR:
                    start_time_formatted = self._convert_to_12_hour(start_time)
                    end_time_formatted = self._convert_to_12_hour(end_time)
                else:
                    start_time_formatted = start_time
                    end_time_formatted = end_time
                
                print(f"DEBUG: Formatted times - start: '{start_time_formatted}', end: '{end_time_formatted}'")
                
                return start_time_formatted, end_time_formatted
        
        print(f"DEBUG: No time found in assignment")
        return "", ""
    
    def _convert_to_12_hour(self, time_24h):
        """Convert 24-hour format to 12-hour AM/PM format"""
        if not time_24h or ':' not in time_24h:
            return time_24h
        
        try:
            hour, minute = time_24h.split(':')
            hour = int(hour)
            minute = int(minute)
            
            if hour == 0:
                return f"12:{minute:02d} AM"
            elif hour < 12:
                return f"{hour}:{minute:02d} AM"
            elif hour == 12:
                return f"12:{minute:02d} PM"
            else:
                return f"{hour - 12}:{minute:02d} PM"
        except:
            return time_24h
    
    def get_schedule_statistics(self, schedule):
        """Generate statistics for the schedule"""
        # Count non-empty start times to get assignments
        start_columns = [col for col in schedule.columns if col.endswith(' Start')]
        
        total_assignments = 0
        for col in start_columns:
            total_assignments += schedule[col].notna().sum()
        
        people_scheduled = 0
        for person in schedule.index:
            has_assignment = False
            for col in start_columns:
                if pd.notna(schedule.loc[person, col]) and schedule.loc[person, col] != "":
                    has_assignment = True
                    break
            if has_assignment:
                people_scheduled += 1
        
        stats = {
            'total_assignments': total_assignments,
            'people_scheduled': people_scheduled,
            'days_covered': len(start_columns),
            'average_shifts_per_person': total_assignments / len(schedule.index) if len(schedule.index) > 0 else 0
        }
        
        return stats
