import os
import pandas as pd
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text, Boolean, ForeignKey, UniqueConstraint
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime, timedelta
import json
import hashlib
import secrets
import hmac

# Database configuration
DATABASE_URL = os.getenv('DATABASE_URL')
# Configure for Replit PostgreSQL environment  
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

class Session(Base):
    __tablename__ = "sessions"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash = Column(String, unique=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime)
    last_used_at = Column(DateTime, default=datetime.utcnow)
    revoked_at = Column(DateTime, nullable=True)
    user_agent = Column(String, nullable=True)
    ip_address = Column(String, nullable=True)
    
    # Relationships
    user = relationship("User")

class Team(Base):
    __tablename__ = "teams"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    employees = relationship("Employee", back_populates="team")
    schedules = relationship("Schedule", back_populates="team")
    shifts = relationship("Shift", back_populates="team")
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
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=False, index=True)
    name = Column(String)
    day_of_week = Column(String)
    start_time = Column(String)
    end_time = Column(String)
    job_type = Column(String, default="General")
    required_people = Column(Integer, default=1)
    active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    team = relationship("Team", back_populates="shifts")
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
    
    def save_team_data(self, team_name, availability_df, shifts_df, team_id=None, user_id=None):
        """Save team availability and shift data to database"""
        if user_id is None:
            raise ValueError("User ID is required for team data operations")
            
        session = self.get_session()
        try:
            # Create or get team
            if team_id:
                # Check user access to existing team
                user_team = session.query(UserTeam).filter(
                    (UserTeam.user_id == user_id) & (UserTeam.team_id == team_id)
                ).first()
                if not user_team:
                    raise ValueError(f"Access denied: User does not have permission to modify team {team_id}")
                
                # Updating existing team
                team = session.query(Team).filter(Team.id == team_id).first()
                if not team:
                    raise ValueError(f"Team with ID {team_id} not found")
                # Update team name if it changed
                team.name = team_name
            else:
                # Creating new team or finding by name
                team = session.query(Team).filter(Team.name == team_name).first()
                if team:
                    # Team exists - check user access
                    user_team = session.query(UserTeam).filter(
                        (UserTeam.user_id == user_id) & (UserTeam.team_id == team.id)
                    ).first()
                    if not user_team:
                        raise ValueError(f"Access denied: Team '{team_name}' exists but user does not have permission to modify it")
                else:
                    # Create new team and establish ownership
                    team = Team(name=team_name)
                    session.add(team)
                    session.flush()  # Get team ID
                    
                    # Create ownership for the user
                    user_team = UserTeam(user_id=user_id, team_id=team.id, role="Owner")
                    session.add(user_team)
                    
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
            
            # Save shifts - scoped to current team only
            session.query(Shift).filter(
                (Shift.team_id == team.id) & (Shift.active == True)
            ).update({Shift.active: False})
            
            for _, row in shifts_df.iterrows():
                shift = Shift(
                    team_id=team.id,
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
    
    def save_irregular_events(self, team_id, events_list, user_id=None):
        """Save irregular events to database"""
        if user_id is None:
            raise ValueError("User ID is required for team irregular events operations")
            
        session = self.get_session()
        try:
            # Check user access to team
            user_team = session.query(UserTeam).filter(
                (UserTeam.user_id == user_id) & (UserTeam.team_id == team_id)
            ).first()
            if not user_team:
                raise ValueError(f"Access denied: User does not have permission to modify team {team_id}")
            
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
    
    def load_team_data(self, team_id, user_id=None):
        """Load team availability and shifts data from database"""
        session = self.get_session()
        try:
            # Check user access to team if user_id provided
            if user_id is not None:
                user_team = session.query(UserTeam).filter(
                    (UserTeam.user_id == user_id) & (UserTeam.team_id == team_id)
                ).first()
                if not user_team:
                    return None, None  # User doesn't have access to this team
            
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
            
            # Get shifts data for this team only
            shifts = session.query(Shift).filter(
                (Shift.team_id == team_id) & (Shift.active == True)
            ).all()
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
    
    def load_irregular_events(self, team_id, user_id=None):
        """Load irregular events for a team"""
        session = self.get_session()
        try:
            # Check user access to team if user_id provided
            if user_id is not None:
                user_team = session.query(UserTeam).filter(
                    (UserTeam.user_id == user_id) & (UserTeam.team_id == team_id)
                ).first()
                if not user_team:
                    return []  # User doesn't have access to this team
            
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
    
    def load_schedule(self, schedule_id, user_id=None):
        """Load a saved schedule"""
        session = self.get_session()
        try:
            schedule = session.query(Schedule).filter(Schedule.id == schedule_id).first()
            if not schedule:
                return None
            
            # Check user access to the schedule's team if user_id provided
            if user_id is not None:
                user_team = session.query(UserTeam).filter(
                    (UserTeam.user_id == user_id) & (UserTeam.team_id == schedule.team_id)
                ).first()
                if not user_team:
                    return None  # User doesn't have access to this team's schedule
            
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
    
    def get_teams(self, user_id=None, include_orphaned=False):
        """Get teams accessible to a user"""
        session = self.get_session()
        try:
            if user_id is None:
                # Return all teams (for admin/system use)
                teams = session.query(Team).all()
            else:
                # Return only teams the user has access to
                teams = session.query(Team).join(UserTeam).filter(
                    UserTeam.user_id == user_id
                ).all()
                
                # Optionally include orphaned teams (teams with no owner)
                if include_orphaned:
                    orphaned_teams = session.query(Team).outerjoin(UserTeam).filter(
                        UserTeam.user_id == None
                    ).all()
                    # Add orphaned teams with a flag
                    for team in orphaned_teams:
                        teams.append(team)
            
            return [{'id': team.id, 'name': team.name} for team in teams]
        finally:
            session.close()
    
    def claim_orphaned_team(self, team_id, user_id):
        """Associate an orphaned team with a user"""
        session = self.get_session()
        try:
            # Check if team exists and has no owner
            team = session.query(Team).filter(Team.id == team_id).first()
            if not team:
                return {"success": False, "error": "Team not found"}
            
            # Check if team already has an owner
            existing_owner = session.query(UserTeam).filter(UserTeam.team_id == team_id).first()
            if existing_owner:
                return {"success": False, "error": "Team already has an owner"}
            
            # Create ownership for the user
            user_team = UserTeam(user_id=user_id, team_id=team_id, role="Owner")
            session.add(user_team)
            session.commit()
            
            return {"success": True, "message": f"Team '{team.name}' claimed successfully"}
        except Exception as e:
            session.rollback()
            return {"success": False, "error": str(e)}
        finally:
            session.close()
    
    def create_team(self, team_name, user_id):
        """Create a new team with proper authorization"""
        if user_id is None:
            raise ValueError("User ID is required for team creation")
            
        session = self.get_session()
        try:
            # Check if team already exists
            existing_team = session.query(Team).filter(Team.name == team_name).first()
            if existing_team:
                # Check if user already has access to this team
                user_team = session.query(UserTeam).filter(
                    (UserTeam.user_id == user_id) & (UserTeam.team_id == existing_team.id)
                ).first()
                if user_team:
                    return existing_team.id
                else:
                    raise ValueError(f"Team '{team_name}' already exists and you don't have access to it")
            
            # Create new team
            new_team = Team(name=team_name)
            session.add(new_team)
            session.flush()  # Get team ID
            
            # Create ownership record for the creator
            user_team = UserTeam(user_id=user_id, team_id=new_team.id, role="Owner")
            session.add(user_team)
            
            session.commit()
            return new_team.id
            
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()
    
    def delete_team(self, team_id, user_id):
        """Delete a team and all associated data with proper authorization"""
        if user_id is None:
            raise ValueError("User ID is required for team deletion")
            
        session = self.get_session()
        try:
            # Check if team exists
            team = session.query(Team).filter(Team.id == team_id).first()
            if not team:
                raise ValueError(f"Team with ID {team_id} not found")
            
            # Check if user has Owner/Admin role for this team
            user_team = session.query(UserTeam).filter(
                (UserTeam.user_id == user_id) & 
                (UserTeam.team_id == team_id) &
                (UserTeam.role.in_(["Owner", "Admin"]))
            ).first()
            
            if not user_team:
                raise ValueError("Access denied: Only team owners and admins can delete teams")
            
            # Delete all associated data in correct order (foreign key constraints)
            # Delete assignments first
            session.query(Assignment).filter(Assignment.employee_id.in_(
                session.query(Employee.id).filter(Employee.team_id == team_id)
            )).delete(synchronize_session=False)
            
            # Delete irregular events
            session.query(IrregularEvent).filter(IrregularEvent.employee_id.in_(
                session.query(Employee.id).filter(Employee.team_id == team_id)
            )).delete(synchronize_session=False)
            
            # Delete availability records
            session.query(Availability).filter(Availability.employee_id.in_(
                session.query(Employee.id).filter(Employee.team_id == team_id)
            )).delete(synchronize_session=False)
            
            # Delete shifts
            session.query(Shift).filter(Shift.team_id == team_id).delete()
            
            # Delete schedules
            session.query(Schedule).filter(Schedule.team_id == team_id).delete()
            
            # Delete employees
            session.query(Employee).filter(Employee.team_id == team_id).delete()
            
            # Delete user-team relationships
            session.query(UserTeam).filter(UserTeam.team_id == team_id).delete()
            
            # Finally delete the team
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

class AuthManager:
    """Handles user authentication and authorization"""
    
    def __init__(self):
        pass  # No persistent session - create per operation
    
    def signup(self, username, email, password):
        """Create a new user account"""
        session = SessionLocal()
        try:
            # Normalize inputs
            username = username.lower().strip()
            email = email.lower().strip()
            
            # Check if username or email already exists
            existing_user = session.query(User).filter(
                (User.username == username) | (User.email == email)
            ).first()
            
            if existing_user:
                # Generic error to prevent user enumeration
                return {"success": False, "error": "Account with this username or email already exists"}
            
            # Create new user
            new_user = User(username=username, email=email)
            new_user.set_password(password)
            
            session.add(new_user)
            session.flush()  # Get the ID
            session.commit()  # Persist to database
            
            # Verify creation
            print(f"User created successfully: {new_user.username} (ID: {new_user.id})")
            
            return {"success": True, "user_id": new_user.id, "message": "Account created successfully"}
            
        except Exception as e:
            session.rollback()
            # Log the actual error for debugging
            print(f"Signup error: {str(e)}")
            return {"success": False, "error": "Failed to create account. Please try again."}
        finally:
            session.close()
    
    def login(self, username_or_email, password):
        """Authenticate user login"""
        session = SessionLocal()
        try:
            # Normalize input
            username_or_email = username_or_email.lower().strip()
            
            # Find user by username or email
            user = session.query(User).filter(
                ((User.username == username_or_email) | (User.email == username_or_email)) &
                (User.is_active == True)
            ).first()
            
            if not user or not user.check_password(password):
                return {"success": False, "error": "Invalid username/email or password"}
            
            # Update last login
            user.last_login = datetime.utcnow()
            session.commit()
            
            # Create session token
            user_id = user.id
            username = user.username
            email = user.email
            session.close()  # Close current session before creating auth session
            
            # Create authentication session
            auth_manager = AuthManager()
            session_result = auth_manager.create_session(user_id)
            
            if session_result["success"]:
                return {
                    "success": True, 
                    "user_id": user_id,
                    "username": username,
                    "email": email,
                    "token": session_result["token"],
                    "expires_at": session_result["expires_at"],
                    "message": "Login successful"
                }
            else:
                return {"success": False, "error": "Login succeeded but session creation failed"}
            
        except Exception as e:
            session.rollback()
            return {"success": False, "error": "Login failed. Please try again."}
        finally:
            session.close()
    
    def create_session(self, user_id, user_agent=None, ip_address=None):
        """Create a new authentication session with token"""
        session = SessionLocal()
        try:
            # Generate secure random token
            token = secrets.token_urlsafe(32)  # 256-bit token
            token_hash = hashlib.sha256(token.encode()).hexdigest()
            
            # Set expiry (7 days from now)
            expires_at = datetime.utcnow() + timedelta(days=7)
            
            # Create session record
            new_session = Session(
                user_id=user_id,
                token_hash=token_hash,
                expires_at=expires_at,
                user_agent=user_agent,
                ip_address=ip_address
            )
            
            session.add(new_session)
            session.commit()
            
            return {"success": True, "token": token, "expires_at": expires_at}
            
        except Exception as e:
            session.rollback()
            return {"success": False, "error": "Failed to create session"}
        finally:
            session.close()
    
    def validate_session(self, token):
        """Validate session token and return user info"""
        session = SessionLocal()
        try:
            token_hash = hashlib.sha256(token.encode()).hexdigest()
            
            # Find active session
            user_session = session.query(Session, User).join(User).filter(
                (Session.token_hash == token_hash) &
                (Session.expires_at > datetime.utcnow()) &
                (Session.revoked_at == None) &
                (User.is_active == True)
            ).first()
            
            if not user_session:
                return {"success": False, "error": "Invalid or expired session"}
            
            session_obj, user = user_session
            
            # Update last used time
            session_obj.last_used_at = datetime.utcnow()
            session.commit()
            
            return {
                "success": True,
                "user_id": user.id,
                "username": user.username,
                "email": user.email,
                "session_id": session_obj.id
            }
            
        except Exception as e:
            return {"success": False, "error": "Session validation failed"}
        finally:
            session.close()
    
    def logout(self, token):
        """Revoke a specific session token"""
        session = SessionLocal()
        try:
            token_hash = hashlib.sha256(token.encode()).hexdigest()
            
            user_session = session.query(Session).filter(
                Session.token_hash == token_hash
            ).first()
            
            if user_session:
                user_session.revoked_at = datetime.utcnow()
                session.commit()
                return {"success": True, "message": "Logged out successfully"}
            else:
                return {"success": False, "error": "Session not found"}
                
        except Exception as e:
            session.rollback()
            return {"success": False, "error": "Logout failed"}
        finally:
            session.close()
    
    def logout_all(self, user_id):
        """Revoke all sessions for a user"""
        session = SessionLocal()
        try:
            session.query(Session).filter(
                (Session.user_id == user_id) &
                (Session.revoked_at == None)
            ).update({"revoked_at": datetime.utcnow()})
            
            session.commit()
            return {"success": True, "message": "All sessions logged out"}
            
        except Exception as e:
            session.rollback()
            return {"success": False, "error": "Failed to logout all sessions"}
        finally:
            session.close()
    
    def cleanup_expired_sessions(self):
        """Remove expired and revoked sessions"""
        session = SessionLocal()
        try:
            # Delete sessions that are expired or revoked more than 30 days ago
            cutoff_date = datetime.utcnow() - timedelta(days=30)
            
            session.query(Session).filter(
                (Session.expires_at < datetime.utcnow()) |
                (Session.revoked_at < cutoff_date)
            ).delete()
            
            session.commit()
            return {"success": True, "message": "Expired sessions cleaned up"}
            
        except Exception as e:
            session.rollback()
            return {"success": False, "error": "Failed to cleanup sessions"}
        finally:
            session.close()
    
    def get_user_teams(self, user_id):
        """Get all teams a user belongs to"""
        session = SessionLocal()
        try:
            user_teams = session.query(UserTeam, Team).join(Team).filter(
                UserTeam.user_id == user_id
            ).all()
            
            teams = []
            for user_team, team in user_teams:
                teams.append({
                    "id": team.id,
                    "name": team.name,
                    "role": user_team.role,
                    "created_at": team.created_at
                })
            
            return {"success": True, "teams": teams}
            
        except Exception as e:
            return {"success": False, "error": "Failed to get teams. Please try again."}
        finally:
            session.close()
    
    def create_team_for_user(self, user_id, team_name):
        """Create a new team and make the user an owner"""
        session = SessionLocal()
        try:
            # Normalize team name
            team_name = team_name.strip()
            
            # Check if team name already exists
            existing_team = session.query(Team).filter(Team.name == team_name).first()
            if existing_team:
                return {"success": False, "error": "Team name already exists"}
            
            # Create new team
            new_team = Team(name=team_name)
            session.add(new_team)
            session.flush()  # Get the team ID
            
            # Add user as owner
            user_team = UserTeam(user_id=user_id, team_id=new_team.id, role="Owner")
            session.add(user_team)
            
            session.commit()
            
            return {
                "success": True, 
                "team_id": new_team.id,
                "message": f"Team '{team_name}' created successfully"
            }
            
        except Exception as e:
            session.rollback()
            return {"success": False, "error": "Failed to create team. Please try again."}
        finally:
            session.close()
    
    def join_team(self, user_id, team_id, role="Member"):
        """Add user to an existing team"""
        session = SessionLocal()
        try:
            # Check if user is already in the team
            existing_membership = session.query(UserTeam).filter(
                (UserTeam.user_id == user_id) & (UserTeam.team_id == team_id)
            ).first()
            
            if existing_membership:
                return {"success": False, "error": "User is already a member of this team"}
            
            # Check if team exists
            team = session.query(Team).filter(Team.id == team_id).first()
            if not team:
                return {"success": False, "error": "Team not found"}
            
            # Add user to team
            user_team = UserTeam(user_id=user_id, team_id=team_id, role=role)
            session.add(user_team)
            session.commit()
            
            return {"success": True, "message": f"Successfully joined team '{team.name}'"}
            
        except Exception as e:
            session.rollback()
            return {"success": False, "error": "Failed to join team. Please try again."}
        finally:
            session.close()
    
    def can_access_team(self, user_id, team_id):
        """Check if user has access to a specific team"""
        session = SessionLocal()
        try:
            user_team = session.query(UserTeam).filter(
                (UserTeam.user_id == user_id) & (UserTeam.team_id == team_id)
            ).first()
            
            return user_team is not None
            
        except Exception:
            return False
        finally:
            session.close()
    
    def get_user_role_in_team(self, user_id, team_id):
        """Get user's role in a specific team"""
        session = SessionLocal()
        try:
            user_team = session.query(UserTeam).filter(
                (UserTeam.user_id == user_id) & (UserTeam.team_id == team_id)
            ).first()
            
            return user_team.role if user_team else None
            
        except Exception:
            return None
        finally:
            session.close()
    
    def is_team_owner(self, user_id, team_id):
        """Check if user is owner of a team"""
        role = self.get_user_role_in_team(user_id, team_id)
        return role == "Owner"
    
    def get_user_by_id(self, user_id):
        """Get user information by ID"""
        session = SessionLocal()
        try:
            user = session.query(User).filter(User.id == user_id).first()
            if user:
                return {
                    "success": True,
                    "user": {
                        "id": user.id,
                        "username": user.username,
                        "email": user.email,
                        "is_active": user.is_active,
                        "created_at": user.created_at,
                        "last_login": user.last_login
                    }
                }
            else:
                return {"success": False, "error": "User not found"}
                
        except Exception as e:
            return {"success": False, "error": "Failed to get user. Please try again."}
        finally:
            session.close()
    
    def close(self):
        """Close database session (no-op since no persistent session)"""
        pass

# Initialize database tables
Base.metadata.create_all(bind=engine)

# Initialize database and authentication
db_manager = DatabaseManager()
auth_manager = AuthManager()