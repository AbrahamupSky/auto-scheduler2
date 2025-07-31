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
        
        # Get job capabilities and position qualifications
        self.job_capabilities = self.processor.get_job_capabilities(availability_data)
        self.position_qualifications = self.processor.get_position_qualifications(availability_data)
    
    def generate_schedule(self, start_date, end_date, optimization_priority, allow_overtime):
        """Generate optimized schedule for the given date range"""
        try:
            # Reset weekly assignments counter for fair distribution
            self._weekly_assignments = {}
            
            # Generate date range
            date_range = pd.date_range(start=start_date, end=end_date, freq='D')
            
            # Create column names for each day
            columns = []
            for date in date_range:
                day_name = date.strftime('%A %m/%d')
                columns.append(day_name)
            
            # Get all people (from availability data + irregular events)
            all_people = set(self.availability_data['Name'].unique())
            
            # Add people from irregular events who might not be in availability data
            for event in self.irregular_events:
                all_people.add(event['person'])
            
            # Initialize schedule dataframe
            schedule = pd.DataFrame(
                index=sorted(list(all_people)),
                columns=columns
            )
            
            # Process each day
            for date in date_range:
                day_name = date.strftime('%A')
                date_str = date.strftime('%A %m/%d')
                day_col = date_str
                
                # First, add irregular events for this day (these ignore normal rules)
                irregular_assignments = self._get_irregular_events_for_day(date)
                for person, event_info in irregular_assignments.items():
                    # Use descriptive event name with time
                    event_display = f"{event_info['event_name']} ({event_info['start_time']}-{event_info['end_time']})"
                    if person in schedule.index:
                        schedule.loc[person, day_col] = event_display
                
                # Get shifts for this day
                day_shifts = self.shifts_data[self.shifts_data['Day'] == day_name]
                
                # Assign shifts for this day (irregular events are treated as exceptions)
                day_assignments = self._assign_shifts_for_day(
                    day_shifts, 
                    date, 
                    optimization_priority, 
                    allow_overtime,
                    irregular_assignments  # Pass irregular events as exceptions
                )
                
                # Update schedule with regular shifts
                for person, assignment in day_assignments.items():
                    if assignment:
                        # If person has an irregular event, add regular shift to the same cell
                        if person in irregular_assignments:
                            # Combine event and shift in same column
                            event_info = irregular_assignments[person]
                            event_display = f"{event_info['event_name']} ({event_info['start_time']}-{event_info['end_time']})"
                            combined_display = f"{event_display}; {assignment}"
                            schedule.loc[person, day_col] = combined_display
                        else:
                            # Just show the regular shift assignment
                            schedule.loc[person, day_col] = assignment
            
            # Enforce minimum leadership shifts per week for leaders
            if self.scheduling_rules and self.scheduling_rules.is_rule_enabled('min_leadership_shifts_per_week'):
                schedule = self._enforce_minimum_leadership_shifts(schedule, date_range)
            
            return schedule
            
        except Exception as e:
            raise Exception(f"Error generating schedule: {str(e)}")
    
    def _enforce_minimum_leadership_shifts(self, schedule, date_range):
        """Ensure each leader gets minimum required leadership shifts per week"""
        try:
            min_leadership_shifts = self.scheduling_rules.get_rule_value('min_leadership_shifts_per_week')
            if not min_leadership_shifts:
                return schedule
            
            # Find all leaders (Directors and Team Leaders)
            leaders = []
            for person in schedule.index:
                position = self.position_qualifications.get(person, '')
                if position in ['Director', 'Team Leader']:
                    leaders.append(person)
            
            # Count current leadership shifts for each leader
            for leader in leaders:
                leadership_count = 0
                
                # Count leadership shifts in current schedule
                for date in date_range:
                    date_str = date.strftime('%A %m/%d')
                    day_col = date_str
                    
                    if day_col in schedule.columns and not pd.isna(schedule.loc[leader, day_col]):
                        assignment = str(schedule.loc[leader, day_col])
                        # Check if this assignment includes a leadership shift
                        if 'Leadership' in assignment:
                            leadership_count += 1
                
                # If leader doesn't have enough leadership shifts, try to assign more
                if leadership_count < min_leadership_shifts:
                    needed_shifts = min_leadership_shifts - leadership_count
                    schedule = self._assign_additional_leadership_shifts(schedule, leader, needed_shifts, date_range)
            
            return schedule
            
        except Exception as e:
            print(f"Warning: Error enforcing minimum leadership shifts: {e}")
            return schedule
    
    def _assign_additional_leadership_shifts(self, schedule, leader, needed_shifts, date_range):
        """Try to assign additional leadership shifts to a leader"""
        try:
            assigned_count = 0
            
            for date in date_range:
                if assigned_count >= needed_shifts:
                    break
                    
                day_name = date.strftime('%A')
                date_str = date.strftime('%A %m/%d')
                day_col = date_str
                
                # Skip if leader already has an assignment this day (respecting max shifts per day)
                current_assignment = schedule.loc[leader, day_col] if day_col in schedule.columns else None
                if (not pd.isna(current_assignment) and str(current_assignment).strip()):
                    # Check if this assignment already includes a leadership shift
                    if 'Leadership' in str(current_assignment):
                        continue  # Leader already has a leadership shift this day
                    else:
                        # Check if max shifts per day allows multiple shifts
                        max_shifts = self.scheduling_rules.get_rule_value('max_shifts_per_day') if self.scheduling_rules else 1
                        if max_shifts <= 1:
                            continue  # Don't assign multiple shifts
                
                # Find available leadership shifts for this day
                day_shifts = self.shifts_data[self.shifts_data['Day'] == day_name]
                leadership_shifts = day_shifts[
                    (day_shifts['Shift'].str.contains('Leadership', na=False)) |
                    (day_shifts['Job_Type'].str.contains('Leadership', na=False))
                ]
                
                for _, shift in leadership_shifts.iterrows():
                    # Check if leader is available for this shift
                    if self._is_leader_available_for_shift(leader, shift, date, schedule):
                        # Check if this shift is not already assigned to someone else
                        if not self._is_shift_already_assigned(shift, date, schedule):
                            # Assign the shift
                            shift_description = f"{shift['Shift']} ({shift['Start_Time']}-{shift['End_Time']})"
                            schedule.loc[leader, day_col] = shift_description
                            assigned_count += 1
                            break
            
            return schedule
            
        except Exception as e:
            print(f"Warning: Error assigning additional leadership shifts: {e}")
            return schedule
    
    def _is_leader_available_for_shift(self, leader, shift, date, schedule):
        """Check if leader is available for the shift"""
        try:
            day_name = date.strftime('%A')
            
            # Check availability window
            if leader in self.parsed_availability and day_name in self.parsed_availability[leader]:
                availability = self.parsed_availability[leader][day_name]
                if availability is None:
                    return False
                return self._is_available_for_shift_time(leader, shift, availability)
            
            return False
        except:
            return False
    
    def _is_shift_already_assigned(self, shift, date, schedule):
        """Check if this specific shift is already assigned to someone"""
        try:
            date_str = date.strftime('%A %m/%d')
            day_col = date_str
            shift_description = f"{shift['Shift']} ({shift['Start_Time']}-{shift['End_Time']})"
            
            if day_col in schedule.columns:
                for person in schedule.index:
                    assignment = schedule.loc[person, day_col]
                    if not pd.isna(assignment) and str(assignment).strip():
                        # Check if this exact shift is already assigned
                        if shift_description in str(assignment):
                            return True
            
            return False
        except:
            return False
    
    def _parse_availability_data(self):
        """Parse availability data into structured format"""
        parsed = {}
        
        for _, row in self.availability_data.iterrows():
            person = row['Name']
            parsed[person] = {}
            
            days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
            for day in days:
                if day in row:
                    day_value = row[day]
                    # Handle NaN values from database
                    if pd.isna(day_value) or day_value is None:
                        availability = None
                    else:
                        availability = self.processor.parse_availability_time(day_value)
                    parsed[person][day] = availability
        
        return parsed
    
    def _assign_shifts_for_day(self, day_shifts, date, optimization_priority, allow_overtime, irregular_assignments=None):
        """Assign shifts for a specific day"""
        assignments = {}
        assigned_people = set()  # Track who has been assigned
        assigned_people_by_job = {}  # Track assignments by job type to prevent duplicates
        
        # People with rule-following irregular events that create time conflicts are considered "pre-assigned" for workload balancing
        if irregular_assignments:
            for person in irregular_assignments.keys():
                # Check if this person has a rule-following event (which creates real conflicts)
                for event in self.irregular_events:
                    if (event['person'] == person and 
                        event['date'] == date.date() and
                        not event.get('ignore_scheduling_rules', True)):  # Only rule-following events affect workload
                        assigned_people.add(person)
                        break
        
        # Sort shifts by priority (start time, required people, etc.)
        day_shifts = day_shifts.sort_values('Start_Time')
        
        for _, shift in day_shifts.iterrows():
            job_type = shift.get('Job_Type', 'General')
            
            # Find available people for this shift
            available_people = self._find_available_people(
                shift, 
                date, 
                assignments,
                irregular_assignments
            )
            
            # Always prioritize people who haven't been assigned yet to ensure fair distribution
            unassigned_people = [p for p in available_people if p not in assigned_people]
            if unassigned_people:
                available_people = unassigned_people
            
            # For prep shifts, prioritize prep-only workers and prevent multiple prep shifts to others
            if job_type == 'Prep':
                # Identify prep-only workers (those who only have Prep in their job capabilities)
                prep_only_workers = []
                multi_job_workers = []
                
                for person in available_people:
                    if person in self.job_capabilities:
                        jobs = self.job_capabilities[person]
                        # Check if this person only works prep
                        if len(jobs) == 1 and ('Prep' in jobs or 'prep' in [j.lower() for j in jobs]):
                            prep_only_workers.append(person)
                        else:
                            multi_job_workers.append(person)
                
                # Prioritize prep-only workers first
                if prep_only_workers:
                    available_people = prep_only_workers
                else:
                    # If no prep-only workers available, use multi-job workers but limit to one prep shift each
                    if job_type in assigned_people_by_job:
                        available_people = [p for p in multi_job_workers if p not in assigned_people_by_job[job_type]]
                    else:
                        available_people = multi_job_workers
            
            # Select best candidates with weekly fairness priority
            selected_people = self._select_best_candidates_with_weekly_fairness(
                available_people,
                shift,
                optimization_priority,
                allow_overtime,
                assigned_people,  # Pass current day assignments  
                date  # Pass current date for weekly tracking
            )
            
            # Create descriptive shift assignment with job type and position info
            shift_description = self._create_shift_description(shift)
            # Convert times to AM/PM format
            start_time_ampm = self._convert_to_ampm(shift['Start_Time'])
            end_time_ampm = self._convert_to_ampm(shift['End_Time'])
            shift_assignment = f"{shift_description} ({start_time_ampm}-{end_time_ampm})"
            
            # Only assign to the FIRST available person (one person per shift)
            if selected_people:
                person = selected_people[0]  # Take the first (best) candidate
                
                # Check if person already has an assignment (respect max shifts per day rule)
                if person in assignments:
                    # Skip this person if they already have a shift and max_shifts_per_day is 1
                    max_shifts = self.scheduling_rules.get_rule_value('max_shifts_per_day') if self.scheduling_rules else 1
                    if max_shifts <= 1:
                        # Try the next person in the list
                        for next_person in selected_people[1:]:
                            if next_person not in assignments:
                                person = next_person
                                break
                        else:
                            # All selected people already have assignments, skip this shift
                            continue
                    else:
                        assignments[person] += f"; {shift_assignment}"
                        assigned_people.add(person)
                        continue
                
                # Assign the shift
                assignments[person] = shift_assignment
                assigned_people.add(person)  # Mark person as assigned
                
                # Track weekly assignments for fairness
                if not hasattr(self, '_weekly_assignments'):
                    self._weekly_assignments = {}
                self._weekly_assignments[person] = self._weekly_assignments.get(person, 0) + 1
                
                # Track assignment by job type to prevent duplicates
                if job_type not in assigned_people_by_job:
                    assigned_people_by_job[job_type] = set()
                assigned_people_by_job[job_type].add(person)
        
        return assignments
    
    def _create_shift_description(self, shift):
        """Create a descriptive name for the shift"""
        job_type = shift.get('Job_Type', 'General')
        shift_name = shift.get('Shift', 'Shift')
        
        # Create meaningful descriptions based on job type
        # For prep, truck, and other job types, use simple names unless explicitly leadership
        if job_type == 'Prep':
            # Only call it "Prep Leadership" if it's explicitly a leadership-only shift
            if 'Leadership' in shift_name and 'Team Member' not in shift_name:
                return "Prep Leadership"
            else:
                return "Prep"
        elif job_type == 'Truck':
            # Only call it "Truck Leadership" if it's explicitly a leadership-only shift  
            if 'Leadership' in shift_name and 'Team Member' not in shift_name:
                return "Truck Leadership"
            else:
                return "Truck"
        elif job_type == 'FOH':
            # FOH shifts are typically leadership positions
            return "FOH Leadership"
        elif job_type == 'BOH':
            # BOH shifts are typically leadership positions
            return "BOH Leadership"
        else:
            # For other job types, use the job type name
            return job_type
    
    def _find_available_people(self, shift, date, current_assignments, irregular_assignments=None):
        """Find people available for a specific shift"""
        available_people = []
        day_name = date.strftime('%A')
        
        for person in self.availability_data['Name'].unique():
            # Don't automatically skip people with irregular events - they can still work regular shifts
            # We'll check for time conflicts and rule exceptions more carefully below
            
            # Check if person is available on this day
            if person in self.parsed_availability and day_name in self.parsed_availability[person]:
                availability = self.parsed_availability[person][day_name]
                
                if availability is None:
                    continue  # Person is not available
                
                # Check if shift times fall within person's available time window
                if not self._is_available_for_shift_time(person, shift, availability):
                    continue  # Person is not available during shift hours
                
                # Check if person can do this job type
                if person in self.job_capabilities:
                    if shift['Job_Type'] in self.job_capabilities[person] or 'General' in self.job_capabilities[person]:
                        # Check position qualification for Leadership shifts
                        if self._check_position_qualification(person, shift):
                            # Check for conflicts with irregular events (time-based and rule-based)
                            if not self._has_irregular_conflict(person, date, shift):
                                # Check for conflicts with current assignments
                                if not self._has_assignment_conflict(person, shift, current_assignments):
                                    available_people.append(person)
        
        return available_people
    
    def _is_available_for_shift_time(self, person, shift, availability):
        """Check if person's availability window covers the entire shift time"""
        if availability is None:
            return False
        
        # Convert shift times to minutes for comparison
        shift_start = self._parse_time_to_minutes(shift['Start_Time'])
        shift_end = self._parse_time_to_minutes(shift['End_Time'])
        
        # Convert availability times to minutes
        avail_start = self._parse_time_to_minutes(availability['start'])
        avail_end = self._parse_time_to_minutes(availability['end'])
        
        # Check if entire shift falls within availability window
        return shift_start >= avail_start and shift_end <= avail_end
    
    def _check_position_qualification(self, person, shift):
        """Check if person has the required position qualification for the shift"""
        # Check if this is a Leadership shift (check both shift name and job type)
        shift_name = shift.get('Shift', '')
        job_type = shift.get('Job_Type', '')
        
        if 'Leadership' in shift_name or 'Leadership' in job_type:
            # Only Directors and Team Leaders can work leadership shifts
            position = self.position_qualifications.get(person, '').strip()
            
            # Accept various formats: Director, Team Leader, TL (abbreviated)
            qualified = (position in ['Director', 'Team Leader', 'TL'] or 
                        'director' in position.lower() or 
                        'team leader' in position.lower() or
                        position.lower() == 'tl')
            
            return qualified
        
        # For non-leadership shifts, all positions are qualified
        return True
    
    def _get_irregular_events_for_day(self, date):
        """Get irregular events for a specific day"""
        irregular_assignments = {}
        
        for event in self.irregular_events:
            # Handle both date and datetime objects
            event_date = event['date']
            if hasattr(event_date, 'date'):
                event_date = event_date.date()
            
            if event_date == date.date():
                person = event['person']
                
                # Create descriptive event name
                event_description = self._create_event_description(event)
                
                irregular_assignments[person] = {
                    'start_time': event['start_time'].strftime('%I:%M %p'),
                    'end_time': event['end_time'].strftime('%I:%M %p'),
                    'event_type': event['type'],
                    'description': event.get('description', ''),
                    'event_name': event_description
                }
        
        return irregular_assignments
    
    def _create_event_description(self, event):
        """Create a descriptive name for irregular events"""
        event_type = event.get('type', 'Event')
        description = event.get('description', '').strip()
        
        # Use description if available, otherwise use event type
        if description:
            return description
        else:
            return event_type
    
    def _has_irregular_conflict(self, person, date, shift):
        """Check if person has irregular event conflict"""
        for event in self.irregular_events:
            # Handle both date and datetime objects
            event_date = event['date']
            if hasattr(event_date, 'date'):
                event_date = event_date.date()
            
            if (event['person'] == person and 
                event_date == date.date()):
                
                # If the event ignores scheduling rules, check for time conflicts only
                if event.get('ignore_scheduling_rules', True):
                    # Convert both times to minutes for comparison
                    shift_start = self._parse_time_to_minutes(shift['Start_Time'])
                    shift_end = self._parse_time_to_minutes(shift['End_Time'])
                    
                    event_start = self._time_to_minutes(event['start_time'])
                    event_end = self._time_to_minutes(event['end_time'])
                    
                    # Check for time overlap - if they overlap, it's a conflict
                    if not (shift_end <= event_start or shift_start >= event_end):
                        return True  # Times overlap - can't work both
                
                # If the event follows rules, check for actual time conflicts
                else:
                    # Check if shift time overlaps with event time
                    shift_start = self._parse_time_to_minutes(shift['Start_Time'])
                    shift_end = self._parse_time_to_minutes(shift['End_Time'])
                    
                    event_start = self._time_to_minutes(event['start_time'])
                    event_end = self._time_to_minutes(event['end_time'])
                    
                    # Check for time overlap
                    if not (shift_end <= event_start or shift_start >= event_end):
                        return True  # Times overlap
        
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
    
    def _select_best_candidates_with_weekly_fairness(self, available_people, shift, optimization_priority, allow_overtime, assigned_people, current_date):
        """Select best candidates ensuring weekly fairness - everyone gets at least one shift before anyone gets two"""
        if not available_people:
            return []
        
        import random
        
        # Initialize weekly tracking if not exists
        if not hasattr(self, '_weekly_assignments'):
            self._weekly_assignments = {}
        
        # Count how many shifts each person has gotten this week
        people_with_zero_shifts = []
        people_with_shifts = []
        
        for person in available_people:
            shift_count = self._weekly_assignments.get(person, 0)
            if shift_count == 0:
                people_with_zero_shifts.append(person)
            else:
                people_with_shifts.append((person, shift_count))
        
        # ALWAYS prioritize people with zero shifts first
        if people_with_zero_shifts:
            candidates = people_with_zero_shifts.copy()
            random.shuffle(candidates)  # Random order among those with zero shifts
            return candidates
        else:
            # If everyone has at least one shift, prioritize those with fewer shifts
            people_with_shifts.sort(key=lambda x: x[1])  # Sort by shift count
            candidates = [person for person, count in people_with_shifts]
            return candidates
    
    def _select_best_candidates_with_fairness(self, available_people, shift, optimization_priority, allow_overtime, assigned_people):
        """Select best candidates ensuring fair distribution across all workers (daily)"""
        if not available_people:
            return []
        
        import random
        
        # ALWAYS prioritize people who haven't been assigned yet
        unassigned_people = [p for p in available_people if p not in assigned_people]
        
        if unassigned_people:
            # If there are unassigned people, give them priority
            candidates = unassigned_people.copy()
            random.shuffle(candidates)  # Random order among unassigned for fairness
            return candidates
        else:
            # If everyone has been assigned, use the original logic but shuffle for fairness
            candidates = available_people.copy()
            random.shuffle(candidates)
            return candidates
    
    def _select_best_candidates(self, available_people, shift, optimization_priority, allow_overtime):
        """Select best candidates for a shift based on optimization priority"""
        # Each shift only requires one person
        required_people = min(1, len(available_people))
        
        if required_people == 0:
            return []
        
        # Use a balanced approach that considers availability constraints but isn't too aggressive
        import random
        
        if optimization_priority == "Balanced Workload":
            # Prioritize people with very constrained availability
            selected = self._select_with_constraint_priority(available_people, shift, required_people)
        
        elif optimization_priority == "Minimize Conflicts":
            # Prioritize people with very constrained availability
            selected = self._select_with_constraint_priority(available_people, shift, required_people)
        
        else:  # Maximize Coverage
            # Simple random selection to ensure fair distribution
            shuffled_people = available_people.copy()
            random.shuffle(shuffled_people)
            selected = shuffled_people[:required_people]
        
        return selected
    
    def _gentle_availability_priority(self, available_people, shift):
        """Apply gentle priority based on availability constraints without being too aggressive"""
        import random
        
        # Classify people by availability flexibility for this specific shift
        very_limited = []  # Can only work this shift or very few shifts
        limited = []       # Has some constraints but multiple options
        flexible = []      # Broad availability
        
        for person in available_people:
            # Calculate how constrained this person is
            avg_hours = self._calculate_average_daily_hours(person)
            shift_options = self._count_shift_options_for_person(person)
            
            # Very limited: less than 13 hours AND fewer than 8 possible shifts
            if avg_hours < 13 and shift_options < 8:
                very_limited.append(person)
            # Limited: less than 15 hours OR fewer than 12 possible shifts
            elif avg_hours < 15 or shift_options < 12:
                limited.append(person)
            else:
                flexible.append(person)
        
        # Randomize within each group
        random.shuffle(very_limited)
        random.shuffle(limited)
        random.shuffle(flexible)
        
        # Strong priority for very limited, then limited, then flexible
        # 80% chance very limited goes first, 90% chance limited beats flexible
        if very_limited and random.random() < 0.8:
            if limited and random.random() < 0.9:
                return very_limited + limited + flexible
            else:
                return very_limited + flexible + limited
        elif limited and random.random() < 0.7:
            return limited + very_limited + flexible
        else:
            return flexible + very_limited + limited
    
    def _calculate_average_daily_hours(self, person):
        """Calculate average daily availability hours for a person"""
        if person not in self.parsed_availability:
            return 24  # Assume broad availability if unknown
        
        person_availability = self.parsed_availability[person]
        total_hours = 0
        days_with_availability = 0
        
        for day_name, availability in person_availability.items():
            if availability and 'start' in availability and 'end' in availability:
                try:
                    start_hour = int(availability['start'].split(':')[0])
                    end_hour = int(availability['end'].split(':')[0])
                    daily_hours = end_hour - start_hour
                    if daily_hours < 0:
                        daily_hours += 24  # Handle overnight shifts
                    total_hours += daily_hours
                    days_with_availability += 1
                except:
                    continue
        
        if days_with_availability == 0:
            return 24  # Assume broad availability if can't parse
        
        return total_hours / days_with_availability
    
    def _count_shift_options_for_person(self, person):
        """Count how many total shifts this person could theoretically work"""
        if person not in self.parsed_availability:
            return 0
        
        total_options = 0
        person_availability = self.parsed_availability[person]
        
        # Check each day's shifts
        for day_name, availability in person_availability.items():
            if availability is None:
                continue
                
            # Get shifts for this day
            day_shifts = self.shifts_data[self.shifts_data['Day'] == day_name]
            
            for _, shift in day_shifts.iterrows():
                # Check all criteria: job, position, time
                if (person in self.job_capabilities and 
                    (shift['Job_Type'] in self.job_capabilities[person] or 'General' in self.job_capabilities[person]) and
                    self._check_position_qualification(person, shift) and
                    self._is_available_for_shift_time(person, shift, availability)):
                    total_options += 1
        
        return total_options
    
    def _select_with_constraint_priority(self, available_people, shift, required_people):
        """Select people ensuring fair distribution with slight preference for constrained workers"""
        if not available_people or required_people == 0:
            return []
        
        import random
        
        # Simple approach: separate by constraint level and give constrained workers slight preference
        constrained_people = []
        flexible_people = []
        
        for person in available_people:
            avg_hours = self._calculate_average_daily_hours(person)
            # People with less than 14 hours per day are considered constrained
            if avg_hours < 14:
                constrained_people.append(person)
            else:
                flexible_people.append(person)
        
        # Randomize both groups
        random.shuffle(constrained_people)
        random.shuffle(flexible_people)
        
        # Give constrained people slight preference: 65% chance to pick constrained first
        if constrained_people and random.random() < 0.65:
            # Constrained person gets preference, but include flexible people too
            return constrained_people + flexible_people
        else:
            # Sometimes flexible people go first to ensure fairness
            return flexible_people + constrained_people

    def _get_person_workload(self, person):
        """Get current workload for a person (simplified)"""
        # This would typically count current assignments across all days
        # For now, return 0 since we're tracking assignments per day
        return 0
    
    def _time_to_minutes(self, time_obj):
        """Convert time object to minutes since midnight"""
        if hasattr(time_obj, 'hour') and hasattr(time_obj, 'minute'):
            return time_obj.hour * 60 + time_obj.minute
        return 0
    
    def _convert_to_ampm(self, time_str):
        """Convert time string to AM/PM format"""
        try:
            if isinstance(time_str, str):
                # Handle various time formats
                if ':' in time_str:
                    # Handle 24-hour format
                    parts = time_str.split(':')
                    hour = int(parts[0])
                    minute = int(parts[1])
                    
                    # Convert to 12-hour format
                    if hour == 0:
                        return f"12:{minute:02d} AM"
                    elif hour < 12:
                        return f"{hour}:{minute:02d} AM"
                    elif hour == 12:
                        return f"12:{minute:02d} PM"
                    else:
                        return f"{hour-12}:{minute:02d} PM"
                else:
                    # Handle hour only
                    hour = int(time_str)
                    if hour == 0:
                        return "12:00 AM"
                    elif hour < 12:
                        return f"{hour}:00 AM"
                    elif hour == 12:
                        return "12:00 PM"
                    else:
                        return f"{hour-12}:00 PM"
            
            return str(time_str)  # Return as-is if can't parse
        except:
            return str(time_str)
    
    def _parse_time_to_minutes(self, time_str):
        """Convert time string to minutes since midnight"""
        try:
            if not isinstance(time_str, str):
                return 0
                
            time_str = time_str.strip().upper()
            
            # Handle AM/PM format (e.g., "9:00 AM", "5:00 PM")
            if 'AM' in time_str or 'PM' in time_str:
                is_pm = 'PM' in time_str
                time_part = time_str.replace('AM', '').replace('PM', '').strip()
                
                if ':' in time_part:
                    hour_str, minute_str = time_part.split(':', 1)
                    hour = int(hour_str)
                    minute = int(minute_str)
                else:
                    hour = int(time_part)
                    minute = 0
                
                # Convert to 24-hour format
                if is_pm and hour != 12:
                    hour += 12
                elif not is_pm and hour == 12:
                    hour = 0
                    
                return hour * 60 + minute
            
            # Handle 24-hour format (e.g., "09:00", "17:00")
            elif ':' in time_str:
                hour, minute = time_str.split(':', 1)
                return int(hour) * 60 + int(minute)
            else:
                # Just hour number
                return int(time_str) * 60
                
        except Exception as e:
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
        
        # Extract time from format like "FOH - Leadership (06:00-15:00)"
        if '(' in first_assignment and ')' in first_assignment:
            time_part = first_assignment.split('(')[1].split(')')[0]
            
            if '-' in time_part:
                start_time, end_time = time_part.split('-')
                start_time = start_time.strip()
                end_time = end_time.strip()
                
                # Convert to preferred time format
                from config import TIME_FORMAT_12_HOUR
                if TIME_FORMAT_12_HOUR:
                    start_time_formatted = self._convert_to_12_hour(start_time)
                    end_time_formatted = self._convert_to_12_hour(end_time)
                else:
                    start_time_formatted = start_time
                    end_time_formatted = end_time
                
                return start_time_formatted, end_time_formatted
        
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
