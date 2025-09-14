import os
import pandas as pd
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text, Boolean, ForeignKey, UniqueConstraint
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
import json
import hashlib
import secrets
import hmac

# Database configuration
DATABASE_URL = os.getenv('DATABASE_URL')
# Add SSL configuration for PostgreSQL connection
engine = create_engine(DATABASE_URL, connect_args={"sslmode": "require"})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Database Models
class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    email = Column(String, unique=True, index=True)
    password_hash = Column(String)
    salt = Column(String)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_login = Column(DateTime, nullable=True)
    
    # Relationships
    user_teams = relationship("UserTeam", back_populates="user", passive_deletes=True)
    
    def set_password(self, password):
        """Hash and set password with salt"""
        self.salt = secrets.token_hex(32)
        self.password_hash = hashlib.pbkdf2_hmac('sha256', 
                                               password.encode('utf-8'), 
                                               self.salt.encode('utf-8'), 
                                               100000).hex()
    
    def check_password(self, password):
        """Verify password against hash using constant-time comparison"""
        if not self.salt or not self.password_hash:
            return False
        computed_hash = hashlib.pbkdf2_hmac('sha256',
                                          password.encode('utf-8'),
                                          self.salt.encode('utf-8'),
                                          100000).hex()
        return hmac.compare_digest(self.password_hash, computed_hash)

class UserTeam(Base):
    __tablename__ = "user_teams"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    team_id = Column(Integer, ForeignKey("teams.id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(String, default="Member")  # Owner, Admin, Member
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Ensure each user can only belong to a team once
    __table_args__ = (UniqueConstraint('user_id', 'team_id', name='unique_user_team'),)
    
    # Relationships
    user = relationship("User", back_populates="user_teams")
    team = relationship("Team", back_populates="user_teams")

class Team(Base):
    __tablename__ = "teams"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    employees = relationship("Employee", back_populates="team")
    schedules = relationship("Schedule", back_populates="team")
    user_teams = relationship("UserTeam", back_populates="team", passive_deletes=True)

class Employee(Base):
    __tablename__ = "employees"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    team_id = Column(Integer, ForeignKey("teams.id"))
    job_capabilities = Column(Text)  # JSON string of capabilities
    position = Column(String, default="Team Member")  # Position like Director, Team Leader, etc.
    active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    team = relationship("Team", back_populates="employees")
    availability = relationship("Availability", back_populates="employee")
    assignments = relationship("Assignment", back_populates="employee")

class Availability(Base):
    __tablename__ = "availability"
    
    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"))
    day_of_week = Column(String)  # Monday, Tuesday, etc.
    start_time = Column(String)
    end_time = Column(String)
    is_available = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    employee = relationship("Employee", back_populates="availability")

class Shift(Base):
    __tablename__ = "shifts"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    day_of_week = Column(String)
    start_time = Column(String)
    end_time = Column(String)
    job_type = Column(String, default="General")
    required_people = Column(Integer, default=1)
    active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    assignments = relationship("Assignment", back_populates="shift")

class Schedule(Base):
    __tablename__ = "schedules"
    
    id = Column(Integer, primary_key=True, index=True)
    team_id = Column(Integer, ForeignKey("teams.id"))
    name = Column(String)
    start_date = Column(DateTime)
    end_date = Column(DateTime)
    optimization_priority = Column(String)
    allow_overtime = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    team = relationship("Team", back_populates="schedules")
    assignments = relationship("Assignment", back_populates="schedule")

class Assignment(Base):
    __tablename__ = "assignments"
    
    id = Column(Integer, primary_key=True, index=True)
    schedule_id = Column(Integer, ForeignKey("schedules.id"))
    employee_id = Column(Integer, ForeignKey("employees.id"))
    shift_id = Column(Integer, ForeignKey("shifts.id"))
    assignment_date = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    schedule = relationship("Schedule", back_populates="assignments")
    employee = relationship("Employee", back_populates="assignments")
    shift = relationship("Shift", back_populates="assignments")

class IrregularEvent(Base):
    __tablename__ = "irregular_events"
    
    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"))
    event_type = Column(String)
    event_date = Column(DateTime)
    start_time = Column(String)
    end_time = Column(String)
    description = Column(Text)
    group_identifier = Column(String)
    ignore_scheduling_rules = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    employee = relationship("Employee")

# Database operations class
class DatabaseManager:
    def __init__(self):
        self.engine = engine
        self.SessionLocal = SessionLocal
        
    def create_tables(self):
        """Create all database tables"""
        Base.metadata.create_all(bind=self.engine)
    
    def get_session(self):
        """Get database session"""
        return self.SessionLocal()
    
    def save_team_data(self, team_name, availability_df, shifts_df, team_id=None):
        """Save team availability and shift data to database"""
        session = self.get_session()
        try:
            # Create or get team
            if team_id:
                # Updating existing team
                team = session.query(Team).filter(Team.id == team_id).first()
                if not team:
                    raise ValueError(f"Team with ID {team_id} not found")
                # Update team name if it changed
                team.name = team_name
            else:
                # Creating new team or finding by name
                team = session.query(Team).filter(Team.name == team_name).first()
                if not team:
                    team = Team(name=team_name)
                    session.add(team)
                    session.commit()
            
            # Clear all existing data for this team to avoid duplicates
            session.query(Availability).filter(
                Availability.employee_id.in_(
                    session.query(Employee.id).filter(Employee.team_id == team.id)
                )
            ).delete(synchronize_session=False)
            
            # Get current employee names from the uploaded file
            uploaded_employee_names = set(availability_df['Name'].tolist())
            
            # Deactivate employees who are no longer in the uploaded file
            employees_to_deactivate = session.query(Employee).filter(
                Employee.team_id == team.id,
                ~Employee.name.in_(uploaded_employee_names)
            ).all()
            
            for employee in employees_to_deactivate:
                employee.active = False
            
            # Batch process employees and availability
            employees_to_add = []
            availability_to_add = []
            
            for _, row in availability_df.iterrows():
                employee = session.query(Employee).filter(
                    Employee.name == row['Name'], 
                    Employee.team_id == team.id
                ).first()
                
                if not employee:
                    # Extract job capabilities from the Job column
                    job_info = row.get('Job', 'General')
                    if job_info and str(job_info).strip():
                        job_caps = [job.strip() for job in str(job_info).split(',')]
                    else:
                        job_caps = ["General"]
                    
                    employee = Employee(
                        name=row['Name'],
                        team_id=team.id,
                        job_capabilities=json.dumps(job_caps),
                        position=row.get('Position', 'Team Member')
                    )
                    employees_to_add.append(employee)
                    session.add(employee)
                else:
                    # Update existing employee with job and position info
                    job_info = row.get('Job', 'General')
                    if job_info and str(job_info).strip():
                        job_caps = [job.strip() for job in str(job_info).split(',')]
                    else:
                        job_caps = ["General"]
                    
                    employee.job_capabilities = json.dumps(job_caps)
                    employee.position = row.get('Position', 'Team Member')
                    # Reactivate employee if they were previously deactivated
                    employee.active = True
            
            # Flush to get employee IDs for new employees
            session.flush()
            
            # Process availability for all employees
            for _, row in availability_df.iterrows():
                employee = session.query(Employee).filter(
                    Employee.name == row['Name'], 
                    Employee.team_id == team.id
                ).first()
                
                if employee:
                    # Save new availability
                    days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
                    for day in days:
                        if day in row and row[day]:
                            availability_str = str(row[day]).strip()
                            if availability_str and availability_str.lower() not in ['off', 'unavailable', 'nan']:
                                # Parse time range
                                start_time, end_time = self._parse_availability_time(availability_str)
                                
                                availability = Availability(
                                    employee_id=employee.id,
                                    day_of_week=day,
                                    start_time=start_time,
                                    end_time=end_time,
                                    is_available=True
                                )
                                availability_to_add.append(availability)
                                session.add(availability)
            
            # Save shifts
            session.query(Shift).filter(Shift.active == True).update({Shift.active: False})
            
            for _, row in shifts_df.iterrows():
                shift = Shift(
                    name=row['Shift'],
                    day_of_week=row['Day'],
                    start_time=str(row['Start_Time']),
                    end_time=str(row['End_Time']),
                    job_type=row.get('Job_Type', 'General'),
                    required_people=1
                )
                session.add(shift)
            
            session.commit()
            return team.id
            
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()
    
    def save_irregular_events(self, team_id, events_list):
        """Save irregular events to database"""
        session = self.get_session()
        try:
            for event in events_list:
                # Find employee
                employee = session.query(Employee).filter(
                    Employee.name == event['person'],
                    Employee.team_id == team_id
                ).first()
                
                if employee:
                    # Check if event already exists
                    existing_event = session.query(IrregularEvent).filter(
                        IrregularEvent.employee_id == employee.id,
                        IrregularEvent.event_date == event['date'],
                        IrregularEvent.start_time == str(event['start_time']),
                        IrregularEvent.end_time == str(event['end_time'])
                    ).first()
                    
                    if not existing_event:
                        irregular_event = IrregularEvent(
                            employee_id=employee.id,
                            event_type=event['type'],
                            event_date=event['date'],
                            start_time=str(event['start_time']),
                            end_time=str(event['end_time']),
                            description=event.get('description', ''),
                            group_identifier=event.get('group_identifier', ''),
                            ignore_scheduling_rules=event.get('ignore_scheduling_rules', True)
                        )
                        session.add(irregular_event)
            
            session.commit()
            
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()
    
    def save_schedule(self, team_id, schedule_df, schedule_name, start_date, end_date, optimization_priority, allow_overtime):
        """Save generated schedule to database"""
        session = self.get_session()
        try:
            # Create schedule record
            schedule = Schedule(
                team_id=team_id,
                name=schedule_name,
                start_date=start_date,
                end_date=end_date,
                optimization_priority=optimization_priority,
                allow_overtime=allow_overtime
            )
            session.add(schedule)
            session.commit()
            
            # Save assignments
            date_range = pd.date_range(start=start_date, end=end_date, freq='D')
            
            for person in schedule_df.index:
                employee = session.query(Employee).filter(
                    Employee.name == person,
                    Employee.team_id == team_id
                ).first()
                
                if employee:
                    for i, date in enumerate(date_range):
                        col_name = date.strftime('%A %m/%d')
                        if col_name in schedule_df.columns:
                            assignment_str = schedule_df.loc[person, col_name]
                            
                            if pd.notna(assignment_str) and assignment_str:
                                # Parse multiple assignments
                                assignments = assignment_str.split(';')
                                for assign in assignments:
                                    assign = assign.strip()
                                    if assign:
                                        # Find matching shift
                                        shift_name = assign.split('(')[0].strip()
                                        shift = session.query(Shift).filter(
                                            Shift.name == shift_name,
                                            Shift.day_of_week == date.strftime('%A')
                                        ).first()
                                        
                                        if shift:
                                            assignment = Assignment(
                                                schedule_id=schedule.id,
                                                employee_id=employee.id,
                                                shift_id=shift.id,
                                                assignment_date=date
                                            )
                                            session.add(assignment)
            
            session.commit()
            return schedule.id
            
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()
    
    def get_saved_schedules(self, team_id):
        """Get all saved schedules for a team"""
        session = self.get_session()
        try:
            schedules = session.query(Schedule).filter(
                Schedule.team_id == team_id
            ).order_by(Schedule.created_at.desc()).all()
            
            schedule_list = []
            for schedule in schedules:
                schedule_list.append({
                    'id': schedule.id,
                    'name': schedule.name,
                    'start_date': schedule.start_date,
                    'end_date': schedule.end_date,
                    'created_at': schedule.created_at,
                    'optimization_priority': schedule.optimization_priority
                })
            
            return schedule_list
            
        finally:
            session.close()
    
    def load_team_data(self, team_id):
        """Load team availability and shifts data from database"""
        session = self.get_session()
        try:
            # Get team
            team = session.query(Team).filter(Team.id == team_id).first()
            if not team:
                return None, None
            
            # Get employees and their availability
            employees = session.query(Employee).filter(
                Employee.team_id == team_id,
                Employee.active == True
            ).all()
            
            if not employees:
                return None, None
            
            # Build availability DataFrame
            availability_data = []
            for employee in employees:
                row = {'Name': employee.name}
                
                # Get availability for each day
                availability_records = session.query(Availability).filter(
                    Availability.employee_id == employee.id
                ).all()
                
                for avail in availability_records:
                    if avail.is_available:
                        row[avail.day_of_week] = f"{avail.start_time}-{avail.end_time}"
                    else:
                        row[avail.day_of_week] = None
                
                # Add job and position info from database
                try:
                    job_caps = json.loads(employee.job_capabilities) if employee.job_capabilities else []
                    row['Job'] = ', '.join(job_caps) if job_caps else 'General'
                    row['Position'] = employee.position if employee.position else 'Team Member'
                except:
                    row['Job'] = 'General'
                    row['Position'] = 'Team Member'
                
                availability_data.append(row)
            
            availability_df = pd.DataFrame(availability_data)
            
            # Get shifts data
            shifts = session.query(Shift).filter(Shift.active == True).all()
            shifts_data = []
            for shift in shifts:
                shifts_data.append({
                    'Shift': shift.name,
                    'Day': shift.day_of_week,
                    'Start_Time': shift.start_time,
                    'End_Time': shift.end_time,
                    'Job_Type': shift.job_type
                })
            
            shifts_df = pd.DataFrame(shifts_data)
            
            return availability_df, shifts_df
            
        except Exception as e:
            return None, None
        finally:
            session.close()
    
    def load_irregular_events(self, team_id):
        """Load irregular events for a team"""
        session = self.get_session()
        try:
            # Get all irregular events for the team
            events = session.query(IrregularEvent).join(Employee).filter(
                Employee.team_id == team_id
            ).all()
            
            events_list = []
            for event in events:
                try:
                    # Handle different time formats
                    if ':' in event.start_time and len(event.start_time.split(':')) == 2:
                        start_time = datetime.strptime(event.start_time, '%H:%M').time()
                        end_time = datetime.strptime(event.end_time, '%H:%M').time()
                    else:
                        start_time = datetime.strptime(event.start_time, '%H:%M:%S').time()
                        end_time = datetime.strptime(event.end_time, '%H:%M:%S').time()
                    
                    events_list.append({
                        'id': f"{event.employee.name}_{event.event_date.strftime('%Y%m%d')}_{event.start_time}_{event.end_time}",
                        'type': event.event_type,
                        'person': event.employee.name,
                        'date': event.event_date,
                        'start_time': start_time,
                        'end_time': end_time,
                        'description': event.description or '',
                        'group_type': 'Individual Person' if not event.group_identifier or 'Individual:' in event.group_identifier else 'Group Selection',
                        'group_identifier': event.group_identifier or f"Individual: {event.employee.name}",
                        'ignore_scheduling_rules': event.ignore_scheduling_rules
                    })
                except Exception as time_error:
                    continue
            
            return events_list
            
        except Exception as e:
            return []
        finally:
            session.close()
    
    def delete_irregular_event(self, team_id, event_person, event_date, start_time, end_time):
        """Delete a specific irregular event"""
        session = self.get_session()
        try:
            # Find the employee
            employee = session.query(Employee).filter(
                Employee.name == event_person,
                Employee.team_id == team_id
            ).first()
            
            if not employee:
                return False
            
            # Convert times to string format for comparison
            start_time_str = str(start_time)
            end_time_str = str(end_time)
            
            # Find and delete the specific event
            event_to_delete = session.query(IrregularEvent).filter(
                IrregularEvent.employee_id == employee.id,
                IrregularEvent.event_date == event_date,
                IrregularEvent.start_time == start_time_str,
                IrregularEvent.end_time == end_time_str
            ).first()
            
            if event_to_delete:
                session.delete(event_to_delete)
                session.commit()
                return True
            
            return False
            
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()
    
    def delete_past_irregular_events(self, team_id):
        """Delete all irregular events that are in the past"""
        session = self.get_session()
        try:
            from datetime import date
            today = date.today()
            
            # Get all past events for the team
            past_events = session.query(IrregularEvent).join(Employee).filter(
                Employee.team_id == team_id,
                IrregularEvent.event_date < today
            ).all()
            
            deleted_count = len(past_events)
            
            # Delete all past events
            for event in past_events:
                session.delete(event)
            
            session.commit()
            return deleted_count
            
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()
    
    def delete_irregular_events_by_group(self, team_id, group_identifier, event_type, event_date, start_time, end_time):
        """Delete all irregular events that belong to the same group"""
        session = self.get_session()
        try:
            # Convert times to string format for comparison
            start_time_str = str(start_time)
            end_time_str = str(end_time)
            
            # Find all events in the group
            events_to_delete = session.query(IrregularEvent).join(Employee).filter(
                Employee.team_id == team_id,
                IrregularEvent.group_identifier == group_identifier,
                IrregularEvent.event_type == event_type,
                IrregularEvent.event_date == event_date,
                IrregularEvent.start_time == start_time_str,
                IrregularEvent.end_time == end_time_str
            ).all()
            
            deleted_count = len(events_to_delete)
            
            # Delete all events in the group
            for event in events_to_delete:
                session.delete(event)
            
            session.commit()
            return deleted_count
            
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()
    
    def load_schedule(self, schedule_id):
        """Load a saved schedule"""
        session = self.get_session()
        try:
            schedule = session.query(Schedule).filter(Schedule.id == schedule_id).first()
            if not schedule:
                return None
            
            assignments = session.query(Assignment).filter(
                Assignment.schedule_id == schedule_id
            ).all()
            
            # Convert to DataFrame format
            date_range = pd.date_range(start=schedule.start_date, end=schedule.end_date, freq='D')
            employees = session.query(Employee).filter(Employee.team_id == schedule.team_id).all()
            
            schedule_df = pd.DataFrame(
                index=[emp.name for emp in employees],
                columns=[date.strftime('%A %m/%d') for date in date_range]
            )
            
            for assignment in assignments:
                employee_name = assignment.employee.name
                date_str = assignment.assignment_date.strftime('%A %m/%d')
                shift_info = f"{assignment.shift.name} ({assignment.shift.start_time}-{assignment.shift.end_time})"
                
                if pd.isna(schedule_df.loc[employee_name, date_str]):
                    schedule_df.loc[employee_name, date_str] = shift_info
                else:
                    schedule_df.loc[employee_name, date_str] += f"; {shift_info}"
            
            return schedule_df
            
        finally:
            session.close()
    
    def get_teams(self):
        """Get all teams"""
        session = self.get_session()
        try:
            teams = session.query(Team).all()
            return [{'id': team.id, 'name': team.name} for team in teams]
        finally:
            session.close()
    
    def create_team(self, team_name):
        """Create a new team"""
        session = self.get_session()
        try:
            # Check if team already exists
            existing_team = session.query(Team).filter(Team.name == team_name).first()
            if existing_team:
                return existing_team.id
            
            # Create new team
            new_team = Team(name=team_name)
            session.add(new_team)
            session.commit()
            return new_team.id
            
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()
    
    def delete_team(self, team_id):
        """Delete a team and all associated data"""
        session = self.get_session()
        try:
            team = session.query(Team).filter(Team.id == team_id).first()
            if not team:
                return False
            
            # Delete all associated data
            session.query(Assignment).filter(Assignment.employee_id.in_(
                session.query(Employee.id).filter(Employee.team_id == team_id)
            )).delete(synchronize_session=False)
            
            session.query(IrregularEvent).filter(IrregularEvent.employee_id.in_(
                session.query(Employee.id).filter(Employee.team_id == team_id)
            )).delete(synchronize_session=False)
            
            session.query(Availability).filter(Availability.employee_id.in_(
                session.query(Employee.id).filter(Employee.team_id == team_id)
            )).delete(synchronize_session=False)
            
            session.query(Schedule).filter(Schedule.team_id == team_id).delete()
            session.query(Employee).filter(Employee.team_id == team_id).delete()
            session.query(Team).filter(Team.id == team_id).delete()
            
            session.commit()
            return True
            
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()
    
    def _parse_availability_time(self, time_str):
        """Parse availability time string"""
        time_str = time_str.lower().strip()
        
        if 'all day' in time_str or 'anytime' in time_str:
            return '00:00', '23:59'
        
        if '-' in time_str:
            parts = time_str.split('-')
            if len(parts) == 2:
                start = self._normalize_time(parts[0].strip())
                end = self._normalize_time(parts[1].strip())
                return start, end
        
        return '00:00', '23:59'
    
    def _normalize_time(self, time_str):
        """Normalize time string to 24-hour format"""
        time_str = time_str.lower().strip()
        
        # Handle malformed entries with extra letters like "11aam", "215pm"
        if 'am' in time_str or 'pm' in time_str:
            is_pm = 'pm' in time_str
            
            # Clean up malformed entries
            time_str = time_str.replace('aam', 'am').replace('ppm', 'pm')  # Fix double letters
            time_str = time_str.replace('am', '').replace('pm', '').strip()
            
            # Handle entries like "215" that should be "2:15"
            if len(time_str) >= 3 and ':' not in time_str and time_str.isdigit():
                if len(time_str) == 3:  # Like "215" -> "2:15"
                    time_str = time_str[0] + ':' + time_str[1:]
                elif len(time_str) == 4:  # Like "1215" -> "12:15"
                    time_str = time_str[:2] + ':' + time_str[2:]
            
            try:
                if ':' in time_str:
                    hour, minute = time_str.split(':')
                    hour = int(hour)
                    minute = int(minute)
                else:
                    hour = int(time_str)
                    minute = 0
                
                # Validate ranges
                if hour < 0 or hour > 12 or minute < 0 or minute >= 60:
                    return '00:00'  # Default for invalid times
                
                if is_pm and hour != 12:
                    hour += 12
                elif not is_pm and hour == 12:
                    hour = 0
                
                return f"{hour:02d}:{minute:02d}"
                
            except (ValueError, IndexError):
                # Return default time for unparseable entries
                return '00:00'
        
        # Handle 24-hour format or just numbers
        try:
            if ':' in time_str:
                return time_str
            else:
                hour = int(time_str)
                if 0 <= hour <= 23:
                    return f"{hour:02d}:00"
                else:
                    return '00:00'
        except ValueError:
            return '00:00'

# Initialize database
db_manager = DatabaseManager()