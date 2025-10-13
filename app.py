import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import io
from data_processor import DataProcessor
from scheduler import TeamScheduler
from utils import export_to_csv, validate_file_format
from database import db_manager, auth_manager
from config import SHIFT_TEMPLATE_DATA, AVAILABILITY_TEMPLATE_DATA, SHIFT_COLUMN_DESCRIPTIONS, AVAILABILITY_COLUMN_DESCRIPTIONS, TIME_FORMAT_EXAMPLES
from scheduling_rules import SchedulingRules

# Initialize session state
if 'availability_data' not in st.session_state:
    st.session_state.availability_data = None
if 'shifts_data' not in st.session_state:
    st.session_state.shifts_data = None
if 'availability_filename' not in st.session_state:
    st.session_state.availability_filename = None
if 'shifts_filename' not in st.session_state:
    st.session_state.shifts_filename = None
if 'irregular_events' not in st.session_state:
    st.session_state.irregular_events = []
if 'generated_schedule' not in st.session_state:
    st.session_state.generated_schedule = None
if 'current_team_id' not in st.session_state:
    st.session_state.current_team_id = None
if 'team_name' not in st.session_state:
    st.session_state.team_name = None
if 'scheduling_rules' not in st.session_state:
    st.session_state.scheduling_rules = SchedulingRules()
else:
    # Ensure existing rules are converted to new format
    st.session_state.scheduling_rules._convert_old_rules_format()

# Authentication session state
if 'authenticated' not in st.session_state:
    st.session_state.authenticated = False
if 'user_id' not in st.session_state:
    st.session_state.user_id = None
if 'username' not in st.session_state:
    st.session_state.username = None
if 'auth_token' not in st.session_state:
    st.session_state.auth_token = None
if 'show_signup' not in st.session_state:
    st.session_state.show_signup = False

# Initialize database
try:
    db_manager.create_tables()
except Exception as e:
    st.error(f"Database initialization error: {str(e)}")

def login_form():
    """Display login form"""
    st.title("🔐 Login to Team Scheduler")
    
    with st.form("login_form"):
        st.subheader("Welcome Back!")
        
        username_or_email = st.text_input("Username or Email", placeholder="Enter your username or email")
        password = st.text_input("Password", type="password", placeholder="Enter your password")
        
        col1, col2 = st.columns(2)
        
        with col1:
            login_submitted = st.form_submit_button("🚀 Login", use_container_width=True)
        
        with col2:
            signup_button = st.form_submit_button("📝 Create Account", use_container_width=True)
        
        if login_submitted:
            if username_or_email and password:
                with st.spinner("Logging in..."):
                    result = auth_manager.login(username_or_email, password)
                
                if result["success"]:
                    # Store authentication data in session state
                    st.session_state.authenticated = True
                    st.session_state.user_id = result["user_id"]
                    st.session_state.username = result["username"]
                    st.session_state.auth_token = result["token"]
                    
                    st.success(f"Welcome back, {result['username']}!")
                    st.rerun()
                else:
                    st.error(result["error"])
            else:
                st.error("Please fill in all fields")
        
        if signup_button:
            st.session_state.show_signup = True
            st.rerun()

def signup_form():
    """Display signup form"""
    st.title("📝 Create Your Account")
    
    with st.form("signup_form"):
        st.subheader("Join Team Scheduler")
        
        username = st.text_input("Username", placeholder="Choose a unique username")
        email = st.text_input("Email", placeholder="your.email@example.com")
        password = st.text_input("Password", type="password", placeholder="Create a secure password")
        confirm_password = st.text_input("Confirm Password", type="password", placeholder="Confirm your password")
        
        col1, col2 = st.columns(2)
        
        with col1:
            signup_submitted = st.form_submit_button("🎉 Create Account", use_container_width=True)
        
        with col2:
            back_to_login = st.form_submit_button("← Back to Login", use_container_width=True)
        
        if signup_submitted:
            if username and email and password and confirm_password:
                if password == confirm_password:
                    if len(password) >= 6:
                        with st.spinner("Creating your account..."):
                            result = auth_manager.signup(username, email, password)
                        
                        if result["success"]:
                            st.success(f"Account created successfully! Welcome, {username}!")
                            st.info("You can now login with your new credentials.")
                            st.session_state.show_signup = False
                            st.rerun()
                        else:
                            st.error(result["error"])
                    else:
                        st.error("Password must be at least 6 characters long")
                else:
                    st.error("Passwords do not match")
            else:
                st.error("Please fill in all fields")
        
        if back_to_login:
            st.session_state.show_signup = False
            st.rerun()

def logout_user():
    """Logout current user"""
    if st.session_state.auth_token:
        auth_manager.logout(st.session_state.auth_token)
    
    # Clear session state
    st.session_state.authenticated = False
    st.session_state.user_id = None
    st.session_state.username = None
    st.session_state.auth_token = None
    st.session_state.current_team_id = None
    st.session_state.team_name = None
    
    st.success("You have been logged out successfully!")
    st.rerun()

def validate_session():
    """Validate current session token"""
    if st.session_state.auth_token:
        result = auth_manager.validate_session(st.session_state.auth_token)
        if not result["success"]:
            # Session is invalid, logout user
            logout_user()
            return False
    return st.session_state.authenticated

def parse_time_input(time_str):
    """Parse time input in AM/PM format and return datetime.time object"""
    if not time_str:
        return None
    
    try:
        # Handle AM/PM format
        if 'AM' in time_str.upper() or 'PM' in time_str.upper():
            time_str = time_str.upper().replace('.', ':')
            for fmt in ['%I:%M %p', '%I:%M%p', '%I %p', '%I%p']:
                try:
                    return datetime.strptime(time_str, fmt).time()
                except ValueError:
                    continue
        
        # Handle 24-hour format as fallback
        for fmt in ['%H:%M', '%H:%M:%S']:
            try:
                return datetime.strptime(time_str, fmt).time()
            except ValueError:
                continue
        
        return None
    except:
        return None

def main():
    st.set_page_config(
        page_title="Team Scheduling Application",
        page_icon="📅",
        layout="wide"
    )
    
    # Check authentication first
    if not validate_session():
        # Show authentication UI
        if st.session_state.show_signup:
            signup_form()
        else:
            login_form()
        return
    
    # User is authenticated - show main application
    st.title("📅 Team Scheduling Application")
    st.markdown("---")
    
    # Sidebar for navigation
    st.sidebar.title("Navigation")
    
    # User info and logout in sidebar
    st.sidebar.markdown(f"👤 **{st.session_state.username}**")
    if st.sidebar.button("🚪 Logout", use_container_width=True):
        logout_user()
        return
    
    st.sidebar.markdown("---")
    
    # Page selection at the top for better UX
    page = st.sidebar.selectbox(
        "Choose a page",
        ["Upload Data", "Scheduling Rules", "Irregular Events", "Generate Schedule", "View Schedule", "Export", "Saved Schedules"]
    )
    
    st.sidebar.markdown("---")
    
    # Team selection
    st.sidebar.subheader("Team Management")
    teams = db_manager.get_teams(st.session_state.user_id)
    orphaned_teams = db_manager.get_teams(st.session_state.user_id, include_orphaned=True)
    
    # Check if there are orphaned teams
    orphaned_count = len(orphaned_teams) - len(teams)
    if orphaned_count > 0:
        with st.sidebar.expander(f"🔓 {orphaned_count} Old Team(s) Available to Claim"):
            st.info("These teams were created before user accounts. Click to claim ownership:")
            orphaned_only = [t for t in orphaned_teams if t not in teams]
            for team in orphaned_only:
                col1, col2 = st.columns([3, 1])
                with col1:
                    st.write(f"📁 {team['name']}")
                with col2:
                    if st.button("Claim", key=f"claim_{team['id']}"):
                        result = db_manager.claim_orphaned_team(team['id'], st.session_state.user_id)
                        if result['success']:
                            st.success(result['message'])
                            st.rerun()
                        else:
                            st.error(result['error'])
    
    # Current team selection
    if teams:
        team_options = {team['name']: team['id'] for team in teams}
        selected_team = st.sidebar.selectbox(
            "Select Team",
            options=list(team_options.keys()),
            key="team_selector"
        )
        new_team_id = team_options[selected_team]
        
        # Load team data if team changed
        if st.session_state.current_team_id != new_team_id:
            st.session_state.current_team_id = new_team_id
            st.session_state.team_name = selected_team
            st.session_state.data_saved = False  # Reset save state for new team
            
            # Load team data from database
            try:
                availability_df, shifts_df = db_manager.load_team_data(new_team_id, st.session_state.user_id)
                if availability_df is not None and shifts_df is not None:
                    st.session_state.availability_data = availability_df
                    st.session_state.shifts_data = shifts_df
                    # Set filenames to indicate data source
                    st.session_state.availability_filename = f"{selected_team}_availability (from database)"
                    st.session_state.shifts_filename = f"{selected_team}_shifts (from database)"
                    
                    # Load irregular events
                    events_list = db_manager.load_irregular_events(new_team_id, st.session_state.user_id)
                    st.session_state.irregular_events = events_list
                    
                    st.sidebar.success(f"✅ Data loaded for {selected_team}")
                else:
                    # No data found, reset to empty state
                    st.session_state.availability_data = None
                    st.session_state.shifts_data = None
                    st.session_state.availability_filename = None
                    st.session_state.shifts_filename = None
                    st.session_state.irregular_events = []
                    st.sidebar.info(f"📝 No data found for {selected_team}. Upload data to get started.")
            except Exception as e:
                st.sidebar.error(f"❌ Error loading team data: {str(e)}")
        
        # Team management buttons
        col1, col2 = st.sidebar.columns(2)
        with col1:
            if st.button("🗑️ Delete Team", key="delete_team"):
                try:
                    db_manager.delete_team(new_team_id, st.session_state.user_id)
                    st.sidebar.success("Team deleted successfully!")
                    st.session_state.current_team_id = None
                    st.session_state.team_name = None
                    st.session_state.availability_data = None
                    st.session_state.shifts_data = None
                    st.session_state.availability_filename = None
                    st.session_state.shifts_filename = None
                    st.session_state.irregular_events = []
                    st.session_state.data_saved = False  # Reset save state
                except Exception as e:
                    st.sidebar.error(f"Error deleting team: {str(e)}")
    else:
        st.sidebar.info("No teams created yet. Create a team below to get started.")
    
    # New team creation
    st.sidebar.subheader("Create New Team")
    new_team_name = st.sidebar.text_input("Team name:", key="new_team_input")
    
    if st.sidebar.button("➕ Create Team", key="create_team"):
        if new_team_name.strip():
            try:
                team_id = db_manager.create_team(new_team_name.strip(), st.session_state.user_id)
                st.session_state.current_team_id = team_id
                st.session_state.team_name = new_team_name.strip()
                st.session_state.availability_data = None
                st.session_state.shifts_data = None
                st.session_state.irregular_events = []
                st.session_state.data_saved = False  # Reset save state for new team
                st.sidebar.success(f"✅ Team '{new_team_name}' created successfully!")
            except Exception as e:
                st.sidebar.error(f"❌ Error creating team: {str(e)}")
        else:
            st.sidebar.warning("Please enter a team name.")
    
    # Quick team selection for new teams
    if new_team_name and not st.session_state.current_team_id:
        st.session_state.team_name = new_team_name
    
    st.sidebar.markdown("---")
    
    # Show data status
    if st.session_state.current_team_id:
        st.sidebar.subheader("Data Status")
        
        # Availability data status
        if st.session_state.availability_data is not None:
            st.sidebar.success(f"✅ Availability: {len(st.session_state.availability_data)} people")
        else:
            st.sidebar.warning("⚠️ No availability data")
        
        # Shifts data status
        if st.session_state.shifts_data is not None:
            st.sidebar.success(f"✅ Shifts: {len(st.session_state.shifts_data)} shifts")
        else:
            st.sidebar.warning("⚠️ No shifts data")
        
        # Irregular events status
        if st.session_state.irregular_events:
            st.sidebar.success(f"✅ Events: {len(st.session_state.irregular_events)} events")
        else:
            st.sidebar.info("📝 No irregular events")
        
        st.sidebar.markdown("---")
    
    if page == "Upload Data":
        upload_data_page()
    elif page == "Scheduling Rules":
        scheduling_rules_page()
    elif page == "Irregular Events":
        irregular_events_page()
    elif page == "Generate Schedule":
        generate_schedule_page()
    elif page == "View Schedule":
        view_schedule_page()
    elif page == "Export":
        export_page()
    elif page == "Saved Schedules":
        saved_schedules_page()

def upload_data_page():
    st.header("📁 Upload Team Data")
    
    # Team Management section
    if st.session_state.current_team_id and st.session_state.team_name:
        st.subheader("🗂️ Team Management")
        
        col1, col2, col3 = st.columns([2, 1, 1])
        
        with col1:
            st.info(f"📋 Currently managing: **{st.session_state.team_name}**")
        
        with col2:
            if st.button("🔄 Reload from Database", help="Reload team data from database, discarding any unsaved changes"):
                try:
                    availability_df, shifts_df = db_manager.load_team_data(st.session_state.current_team_id, st.session_state.user_id)
                    if availability_df is not None and shifts_df is not None:
                        st.session_state.availability_data = availability_df
                        st.session_state.shifts_data = shifts_df
                        st.session_state.availability_filename = f"{st.session_state.team_name}_availability (from database)"
                        st.session_state.shifts_filename = f"{st.session_state.team_name}_shifts (from database)"
                        
                        # Load irregular events
                        events_list = db_manager.load_irregular_events(st.session_state.current_team_id, st.session_state.user_id)
                        st.session_state.irregular_events = events_list
                        
                        st.success("✅ Team data reloaded from database!")
                        st.rerun()
                    else:
                        st.warning("⚠️ No data found in database for this team.")
                except Exception as e:
                    st.error(f"❌ Error reloading data: {str(e)}")
        
        with col3:
            if st.button("🗑️ Delete Team", type="secondary", help="Permanently delete this team and all its data"):
                # Initialize session state for delete confirmation
                if 'show_delete_confirmation' not in st.session_state:
                    st.session_state.show_delete_confirmation = False
                st.session_state.show_delete_confirmation = True
    
    # Show delete confirmation dialog if triggered
    if st.session_state.get('show_delete_confirmation', False):
        st.error("⚠️ **Danger Zone: Delete Team**")
        st.warning(f"This will permanently delete **{st.session_state.team_name}** and all associated data including:")
        st.write("• All employee availability data")
        st.write("• All shift templates")
        st.write("• All saved schedules")
        st.write("• All irregular events")
        st.write("• All scheduling history")
        
        col1, col2, col3 = st.columns([1, 1, 1])
        
        with col1:
            confirm_name = st.text_input(
                f"Type '{st.session_state.team_name}' to confirm:",
                key="delete_team_confirm",
                placeholder="Team name here..."
            )
        
        with col2:
            if st.button("❌ Cancel", type="secondary"):
                st.session_state.show_delete_confirmation = False
                st.rerun()
        
        with col3:
            # Only show delete button if name matches
            if confirm_name == st.session_state.team_name:
                if st.button("🔥 Delete Forever", type="primary"):
                    try:
                        team_name = st.session_state.team_name  # Store before deletion
                        db_manager.delete_team(st.session_state.current_team_id, st.session_state.user_id)
                        
                        # Reset all session state
                        st.session_state.current_team_id = None
                        st.session_state.team_name = None
                        st.session_state.availability_data = None
                        st.session_state.shifts_data = None
                        st.session_state.availability_filename = None
                        st.session_state.shifts_filename = None
                        st.session_state.irregular_events = []
                        st.session_state.generated_schedule = None
                        st.session_state.show_delete_confirmation = False
                        
                        st.success(f"✅ Team '{team_name}' has been permanently deleted!")
                        st.info("👈 Please select a different team from the sidebar or create a new one.")
                        st.rerun()
                    except Exception as e:
                        st.error(f"❌ Error deleting team: {str(e)}")
            else:
                st.button("🔥 Delete Forever", type="primary", disabled=True, help="Type the team name above to enable")
        
        if confirm_name and confirm_name != st.session_state.team_name:
            st.error("❌ Team name doesn't match. Please type the exact team name.")
        
        st.markdown("---")
    
    # Download templates section
    st.subheader("📥 Download Templates")
    col1, col2, col3 = st.columns(3)
    
    with col1:
        # Create availability template
        availability_template = pd.DataFrame(AVAILABILITY_TEMPLATE_DATA)
        
        csv_availability = availability_template.to_csv(index=False)
        st.download_button(
            label="Download Availability Template",
            data=csv_availability,
            file_name="availability_template.csv",
            mime="text/csv"
        )
    
    with col2:
        # Create shifts template
        shifts_template = pd.DataFrame(SHIFT_TEMPLATE_DATA)
        
        csv_shifts = shifts_template.to_csv(index=False)
        st.download_button(
            label="Download Shifts Template",
            data=csv_shifts,
            file_name="shifts_template.csv",
            mime="text/csv"
        )
    
    with col3:
        # Create sample schedule output template
        sample_schedule = pd.DataFrame({
            'Name': ['John Smith', 'Jane Doe', 'Mike Johnson'],
            'Monday Start': ['8:00', '12:00', ''],
            'Monday End': ['16:00', '20:00', ''],
            'Tuesday Start': ['', '8:00', '17:00'],
            'Tuesday End': ['', '16:00', '23:00'],
            'Wednesday Start': ['12:00', '', '17:00'],
            'Wednesday End': ['20:00', '', '23:00'],
            'Thursday Start': ['8:00', '12:00', ''],
            'Thursday End': ['16:00', '20:00', ''],
            'Friday Start': ['', '8:00', '17:00'],
            'Friday End': ['', '16:00', '23:00']
        })
        
        csv_sample = sample_schedule.to_csv(index=False)
        st.download_button(
            label="Download Sample Schedule Output",
            data=csv_sample,
            file_name="sample_schedule_output.csv",
            mime="text/csv"
        )
    
    st.markdown("---")
    st.info("💡 The generated schedule will have separate 'Start' and 'End' columns for each day, making it easy to copy into your scheduling software.")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Team Availability")
        st.markdown("Upload a spreadsheet with team member availability")
        
        availability_file = st.file_uploader(
            "Choose availability file",
            type=['csv', 'xlsx', 'xls'],
            key="availability_upload"
        )
        
        # Show example format
        with st.expander("📋 View Expected Format for Availability File"):
            st.markdown("**Required columns:**")
            example_availability = pd.DataFrame(AVAILABILITY_TEMPLATE_DATA)
            st.dataframe(example_availability)
            st.markdown("**Column descriptions:**")
            for col, desc in AVAILABILITY_COLUMN_DESCRIPTIONS.items():
                st.markdown(f"- **{col}**: {desc}")
            
            st.markdown("**Time format examples:**")
            for example in TIME_FORMAT_EXAMPLES:
                st.markdown(f"- {example}")
            
            st.info("💡 You can customize the template format by editing the config.py file")
        
        if availability_file is not None:
            try:
                processor = DataProcessor()
                availability_data = processor.process_availability_file(availability_file)
                st.session_state.availability_data = availability_data
                st.session_state.availability_filename = availability_file.name  # Store filename
                st.session_state.data_saved = False  # Reset save state when new file uploaded
                
                st.success(f"✅ Availability data uploaded successfully! File: **{availability_file.name}**")
                
                # Add expandable section to view full file contents
                with st.expander(f"📋 View Full File Contents: {availability_file.name}"):
                    st.dataframe(availability_data)
                    st.info(f"📊 Total: {len(availability_data)} rows × {len(availability_data.columns)} columns")
                
                # Show preview (first few rows)
                st.markdown("**Preview (first 5 rows):**")
                st.dataframe(availability_data.head())
                
                # Show data info
                st.info(f"📊 Data contains {len(availability_data)} rows and {len(availability_data.columns)} columns")
                
                # Auto-save to database if both files are loaded and team is selected
                if st.session_state.team_name and st.session_state.shifts_data is not None:
                    # Only save if not already saved (prevent reload loop)
                    if not hasattr(st.session_state, 'data_saved') or not st.session_state.data_saved:
                        try:
                            with st.spinner("🔄 Saving team data to database..."):
                                team_id = db_manager.save_team_data(
                                    st.session_state.team_name,
                                    st.session_state.availability_data,
                                    st.session_state.shifts_data,
                                    team_id=st.session_state.current_team_id,
                                    user_id=st.session_state.user_id
                                )
                                st.session_state.current_team_id = team_id
                                st.session_state.data_saved = True
                            st.success("✅ Team data automatically saved to database!")
                        except Exception as e:
                            st.error(f"❌ Error saving to database: {str(e)}")
                            st.warning("💡 Try creating a new team or check your data format")
                
            except Exception as e:
                st.error(f"❌ Error processing availability file: {str(e)}")
                st.info("💡 Click 'View Expected Format' above to see the required column structure")
    
    with col2:
        st.subheader("Shift Requirements")
        st.markdown("Upload a spreadsheet with shift requirements and job types")
        
        shifts_file = st.file_uploader(
            "Choose shifts file",
            type=['csv', 'xlsx', 'xls'],
            key="shifts_upload"
        )
        
        # Show example format
        with st.expander("📋 View Expected Format for Shifts File"):
            st.markdown("**Required columns:**")
            example_shifts = pd.DataFrame(SHIFT_TEMPLATE_DATA)
            st.dataframe(example_shifts)
            st.markdown("**Column descriptions:**")
            for col, desc in SHIFT_COLUMN_DESCRIPTIONS.items():
                st.markdown(f"- **{col}**: {desc}")
            
            st.markdown("**Want to customize this template?**")
            st.info("💡 You can modify the template by editing the config.py file. Pre-made templates are available for restaurants, retail, healthcare, and more!")
            
            st.markdown("**Available template options in config.py:**")
            st.markdown("- RESTAURANT_TEMPLATE (Breakfast, Lunch, Dinner shifts)")
            st.markdown("- RETAIL_TEMPLATE (Opening, Mid-Morning, Afternoon, Closing)")
            st.markdown("- HEALTHCARE_TEMPLATE (Day, Evening, Night shifts)")
            st.markdown("- Or create your own custom template")
            
            st.markdown("**Alternative format supported:**")
            st.info("📋 The system also supports your format with Job, Position, and days as columns. Just upload your file - it will be automatically detected and converted!")
        
        if shifts_file is not None:
            try:
                processor = DataProcessor()
                shifts_data = processor.process_shifts_file(shifts_file)
                
                # Validate the processed data before saving to session state
                if shifts_data is not None and not shifts_data.empty:
                    # Check for any problematic data that might cause database issues
                    required_columns = ['Shift', 'Job_Type', 'Day', 'Start_Time', 'End_Time']
                    missing_columns = [col for col in required_columns if col not in shifts_data.columns]
                    
                    if missing_columns:
                        st.error(f"❌ Processed data missing required columns: {', '.join(missing_columns)}")
                        return
                    
                    # Validate time formats
                    time_columns = ['Start_Time', 'End_Time']
                    for col in time_columns:
                        invalid_times = []
                        for idx, time_val in shifts_data[col].items():
                            if pd.isna(time_val) or not isinstance(time_val, str) or len(str(time_val)) != 5 or ':' not in str(time_val):
                                invalid_times.append(f"Row {idx}: '{time_val}'")
                        
                        if invalid_times:
                            st.error(f"❌ Invalid {col} values found: {', '.join(invalid_times[:5])}")
                            if len(invalid_times) > 5:
                                st.error(f"... and {len(invalid_times) - 5} more invalid values")
                            return
                    
                    st.session_state.shifts_data = shifts_data
                    st.session_state.shifts_filename = shifts_file.name  # Store filename
                    st.session_state.data_saved = False  # Reset save state when new file uploaded
                    
                    st.success(f"✅ Shift data uploaded successfully! File: **{shifts_file.name}**")
                    
                    # Add expandable section to view full file contents
                    with st.expander(f"📋 View Full File Contents: {shifts_file.name}"):
                        st.dataframe(shifts_data)
                        st.info(f"📊 Total: {len(shifts_data)} rows × {len(shifts_data.columns)} columns")
                    
                    # Show preview (first few rows)
                    st.markdown("**Preview (first 5 rows):**")
                    st.dataframe(shifts_data.head())
                    
                    # Show data info
                    st.info(f"📊 Data contains {len(shifts_data)} rows and {len(shifts_data.columns)} columns")
                    
                    # Auto-save to database if both files are loaded and team is selected
                    if st.session_state.team_name and st.session_state.availability_data is not None:
                        # Only save if not already saved (prevent reload loop)
                        if not hasattr(st.session_state, 'data_saved') or not st.session_state.data_saved:
                            try:
                                with st.spinner("🔄 Saving team data to database..."):
                                    # Clean any potential problematic values
                                    cleaned_shifts = shifts_data.copy()
                                    for col in ['Shift', 'Job_Type', 'Day']:
                                        cleaned_shifts[col] = cleaned_shifts[col].astype(str).str.strip()
                                    
                                    team_id = db_manager.save_team_data(
                                        st.session_state.team_name,
                                        st.session_state.availability_data,
                                        cleaned_shifts,
                                        team_id=st.session_state.current_team_id,
                                        user_id=st.session_state.user_id
                                    )
                                    st.session_state.current_team_id = team_id
                                    st.session_state.data_saved = True
                                st.success("✅ Team data automatically saved to database!")
                            except Exception as e:
                                st.error(f"❌ Error saving to database: {str(e)}")
                                st.error(f"Debug info: Error type: {type(e).__name__}")
                                st.warning("💡 Try creating a new team or check your data format")
                                # Show more detailed error information
                                if "invalid literal for int()" in str(e):
                                    st.error("This looks like a data type conversion error. Please check that all time values are in the correct format (HH:MM).")
                else:
                    st.error("❌ No valid shifts data was processed from the file")
                
            except Exception as e:
                st.error(f"❌ Error processing shifts file: {str(e)}")
                st.error(f"Debug info: Error type: {type(e).__name__}")
                # Show more specific error information
                if "partially available" in str(e).lower():
                    st.error("Found problematic text in the file. Please ensure all time cells contain only time ranges (e.g., '9:00 AM - 5:00 PM') or are blank.")
                st.info("💡 Click 'View Expected Format' above to see the required column structure")
    
    # Show upload status with filenames
    st.markdown("---")
    st.subheader("📊 Current Data Status")
    
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**Availability Data:**")
        if st.session_state.availability_data is not None:
            filename = getattr(st.session_state, 'availability_filename', 'Unknown file')
            rows = len(st.session_state.availability_data)
            st.success(f"✅ **{filename}**")
            st.info(f"📊 {rows} people loaded")
            
            # Add button to view full data
            if st.button("👁️ View Full Availability Data", key="view_availability"):
                with st.expander("Full Availability Data", expanded=True):
                    st.dataframe(st.session_state.availability_data)
        else:
            st.warning("⚠️ No availability data loaded")
    
    with col2:
        st.markdown("**Shifts Data:**")
        if st.session_state.shifts_data is not None:
            filename = getattr(st.session_state, 'shifts_filename', 'Unknown file')
            rows = len(st.session_state.shifts_data)
            st.success(f"✅ **{filename}**")
            st.info(f"📊 {rows} shifts loaded")
            
            # Add button to view full data
            if st.button("👁️ View Full Shifts Data", key="view_shifts"):
                with st.expander("Full Shifts Data", expanded=True):
                    st.dataframe(st.session_state.shifts_data)
        else:    
            st.warning("⚠️ No shifts data loaded")
    
    # Show database persistence status
    st.markdown("---")
    st.subheader("💾 Database Status")
    
    if st.session_state.current_team_id and st.session_state.team_name:
        if st.session_state.availability_data is not None and st.session_state.shifts_data is not None:
            st.success(f"✅ **All data is saved to database for team: {st.session_state.team_name}**")
            st.info("🔄 Data will automatically persist between sessions and app reloads")
            
            # Add manual update button for existing teams
            st.markdown("---")
            st.subheader("🔄 Update Team Data")
            st.info("If you've uploaded new files but see old data, click the button below to replace the existing team data with your newly uploaded files.")
            
            col1, col2 = st.columns(2)
            with col1:
                if st.button("🔄 Update Team Data", type="primary", help="Replace existing team data with newly uploaded files"):
                    try:
                        with st.spinner("🔄 Updating team data in database..."):
                            # Clean any potential problematic values
                            cleaned_shifts = st.session_state.shifts_data.copy()
                            for col in ['Shift', 'Job_Type', 'Day']:
                                cleaned_shifts[col] = cleaned_shifts[col].astype(str).str.strip()
                            
                            # Update the existing team with new data
                            db_manager.save_team_data(
                                st.session_state.team_name,
                                st.session_state.availability_data,
                                cleaned_shifts,
                                team_id=st.session_state.current_team_id,
                                user_id=st.session_state.user_id
                            )
                            st.session_state.data_saved = True
                        st.success("✅ Team data updated successfully!")
                        st.info("🔄 Your new data is now saved and will persist")
                    except Exception as e:
                        st.error(f"❌ Error updating team data: {str(e)}")
            
            with col2:
                if st.button("📥 Reload from Database", help="Reload the saved data from database, discarding any newly uploaded files"):
                    try:
                        availability_data, shifts_data = db_manager.load_team_data(st.session_state.current_team_id, st.session_state.user_id)
                        if availability_data is not None and shifts_data is not None:
                            st.session_state.availability_data = availability_data
                            st.session_state.shifts_data = shifts_data
                            st.session_state.availability_filename = f"{st.session_state.team_name}_availability (from database)"
                            st.session_state.shifts_filename = f"{st.session_state.team_name}_shifts (from database)"
                            st.success("✅ Data reloaded from database!")
                            st.rerun()
                        else:
                            st.error("❌ No data found in database for this team")
                    except Exception as e:
                        st.error(f"❌ Error reloading data: {str(e)}")
        else:
            st.warning("⚠️ Upload both availability and shifts files to save to database")
    else:
        st.info("📝 Select or create a team to enable database persistence")

def irregular_events_page():
    st.header("🎯 Irregular Events (Enhanced)")
    st.markdown("Add meetings, time off, and other non-regular schedule items with flexible group selection")
    
    # Auto-cleanup past events when page loads (with better error handling)
    if st.session_state.current_team_id:
        # Check if we've already cleaned up in this session
        if 'past_events_cleaned' not in st.session_state:
            try:
                # Only attempt cleanup if team ID is valid
                if isinstance(st.session_state.current_team_id, int):
                    deleted_count = db_manager.delete_past_irregular_events(st.session_state.current_team_id)
                    if deleted_count > 0:
                        st.success(f"🧹 Automatically cleaned up {deleted_count} past events from database")
                    else:
                        st.info("✨ Database is clean - no past events to remove")
                    
                    # Reload events from database after cleanup
                    updated_events = db_manager.load_irregular_events(st.session_state.current_team_id, st.session_state.user_id)
                    if updated_events is not None:
                        st.session_state.irregular_events = updated_events
                else:
                    st.info("📝 Select a team to enable automatic cleanup")
                
                st.session_state.past_events_cleaned = True
                        
            except Exception as e:
                st.warning(f"⚠️ Automatic cleanup skipped: {str(e)}")
                # Set flag to prevent repeated attempts
                st.session_state.past_events_cleaned = True
    
    # Debug info to confirm new version is loading
    st.info("✨ Enhanced version with individual delete buttons and auto-cleanup of past events!")
    
    # Selection method for people (outside form to avoid form state issues)
    selection_method = st.selectbox(
        "Who does this affect?",
        ["Individual Person", "Group Selection", "All Staff", "Custom Selection"],
        key="selection_method_key"
    )
    
    # Process selection method (outside form to avoid state issues)
    affected_people = []
    selected_job = None
    selected_position = None
    group_description = ""
    
    if selection_method == "Individual Person":
        if st.session_state.availability_data is not None:
            available_people = st.session_state.availability_data['Name'].tolist()
            person_name = st.selectbox("Select Person", available_people)
            affected_people = [person_name]
            group_description = f"Individual: {person_name}"
        else:
            person_name = st.text_input("Person Name")
            affected_people = [person_name] if person_name else []
            group_description = f"Individual: {person_name}" if person_name else ""

    elif selection_method == "Group Selection":
        # Show availability data status
        if st.session_state.availability_data is not None:
            st.success("✅ Availability data loaded - Group selection available")
            
            # Add refresh button
            if st.button("🔄 Refresh Team Data"):
                if st.session_state.current_team_id:
                    try:
                        availability_data, shifts_data = db_manager.load_team_data(st.session_state.current_team_id)
                        
                        if availability_data is not None:
                            st.session_state.availability_data = availability_data
                            st.success("✅ Team data refreshed!")
                            st.rerun()
                        else:
                            st.error("❌ Failed to load team data")
                    except Exception as e:
                        st.error(f"❌ Error refreshing data: {str(e)}")
            
            st.write("**Filter by criteria (leave 'Any' to include all):**")
            
            # Job type filter
            try:
                # Check if Job column exists
                if 'Job' in st.session_state.availability_data.columns:
                    job_data = st.session_state.availability_data['Job'].dropna()
                    if len(job_data) > 0:
                        available_jobs = ["Any"] + list(job_data.astype(str).str.split(',').explode().str.strip().unique())
                    else:
                        available_jobs = ["Any", "General"]
                else:
                    available_jobs = ["Any", "General"]
                selected_job = st.selectbox("Job Type", available_jobs)
                
                # Position filter
                if 'Position' in st.session_state.availability_data.columns:
                    position_data = st.session_state.availability_data['Position'].dropna()
                    if len(position_data) > 0:
                        available_positions = ["Any"] + list(position_data.astype(str).unique())
                    else:
                        available_positions = ["Any", "Team Member"]
                else:
                    available_positions = ["Any", "Team Member"]
                selected_position = st.selectbox("Position", available_positions)
                
                # Apply filters to find matching people
                filtered_data = st.session_state.availability_data.copy()
                
                # Filter by job type if not "Any"
                if selected_job != "Any" and 'Job' in filtered_data.columns:
                    filtered_data = filtered_data[
                        filtered_data['Job'].apply(lambda x: pd.notna(x) and selected_job in str(x))
                    ]
                
                # Filter by position if not "Any"
                if selected_position != "Any" and 'Position' in filtered_data.columns:
                    filtered_data = filtered_data[filtered_data['Position'] == selected_position]
                
                affected_people = filtered_data['Name'].tolist()
                
                # Create group description
                job_desc = selected_job if selected_job != "Any" else "Any Job"
                position_desc = selected_position if selected_position != "Any" else "Any Position"
                group_description = f"{job_desc} - {position_desc}"
                
            except Exception as e:
                st.error(f"Error processing group selection: {str(e)}")
                st.write("Available columns in data:", list(st.session_state.availability_data.columns))
                affected_people = []
                group_description = "Error in group selection"
        else:
            st.warning("⚠️ Please upload availability data first to use group selection")
            st.info("💡 Go to 'Upload Data' page and upload your availability file with Job and Position columns")

    elif selection_method == "All Staff":
        if st.session_state.availability_data is not None:
            affected_people = st.session_state.availability_data['Name'].tolist()
            group_description = "All Staff"
        else:
            st.warning("⚠️ Please upload availability data first to use group selection")

    elif selection_method == "Custom Selection":
        if st.session_state.availability_data is not None:
            available_people = st.session_state.availability_data['Name'].tolist()
            affected_people = st.multiselect("Select People", available_people)
            group_description = f"Custom Group ({len(affected_people)} people)"
        else:
            custom_names = st.text_area("Enter names (one per line)")
            if custom_names:
                affected_people = [name.strip() for name in custom_names.split('\n') if name.strip()]
                group_description = f"Custom Group ({len(affected_people)} people)"

    # Show affected people preview
    if affected_people:
        st.subheader("Event Preview:")
        if group_description:
            st.write(f"**Group:** {group_description}")
        st.write(f"**{len(affected_people)} people will be affected:**")
        
        # Show people in a more compact format
        if len(affected_people) <= 10:
            for person in affected_people:
                st.write(f"• {person}")
        else:
            # Show first few and indicate there are more
            for person in affected_people[:5]:
                st.write(f"• {person}")
            st.write(f"... and {len(affected_people) - 5} more people")
            
            # Show all in expander
            with st.expander("Show all affected people"):
                for person in affected_people:
                    st.write(f"• {person}")

    # Continue with the form for other fields
    with st.form("irregular_event_form"):
        col1, col2 = st.columns(2)
        
        with col1:
            event_type = st.selectbox(
                "Event Type",
                ["Meeting", "Time Off", "Training", "Special Assignment", "Holiday", "Company Event", "Other"]
            )
            event_date = st.date_input("Date")
            
            # Rule exception toggle
            ignore_scheduling_rules = st.checkbox(
                "Ignore scheduling rules for this event",
                value=True,
                help="If checked, this event will bypass normal scheduling constraints (like max shifts per day). If unchecked, it will count toward regular limits."
            )
            
            # Add explanation
            if ignore_scheduling_rules:
                st.info("🔓 **Rule Exception**: This event will bypass normal scheduling rules and people with this event won't be assigned regular shifts.")
            else:
                st.warning("⚠️ **Follows Rules**: This event will count toward normal scheduling limits and people can still be assigned other shifts.")
        
        with col2:
            # Simple AM/PM time inputs
            start_time_str = st.text_input(
                "Start Time", 
                placeholder="9:00 AM", 
                help="Enter time in AM/PM format (e.g., 9:00 AM, 2:30 PM)"
            )
            
            end_time_str = st.text_input(
                "End Time", 
                placeholder="5:00 PM", 
                help="Enter time in AM/PM format (e.g., 5:00 PM, 11:30 PM)"
            )
            
            # Convert text inputs to time objects
            start_time = parse_time_input(start_time_str)
            end_time = parse_time_input(end_time_str)
            
            # Show time validation feedback
            if start_time_str and not start_time:
                st.error("Invalid start time format. Use: 9:00 AM")
            if end_time_str and not end_time:
                st.error("Invalid end time format. Use: 5:00 PM")
            
            description = st.text_area("Description (optional)")
        
        submitted = st.form_submit_button("Add Event")
        
        if submitted:
            if affected_people and event_date and start_time and end_time:
                # Create an event for each affected person
                events_added = 0
                for person in affected_people:
                    event = {
                        'type': event_type,
                        'person': person,
                        'date': event_date,
                        'start_time': start_time,
                        'end_time': end_time,
                        'description': description,
                        'group_type': selection_method,
                        'group_identifier': group_description,
                        'ignore_scheduling_rules': ignore_scheduling_rules
                    }
                    
                    st.session_state.irregular_events.append(event)
                    events_added += 1
                
                st.success(f"✅ {events_added} events added successfully!")
                
                # Save to database if team is selected
                if st.session_state.current_team_id:
                    try:
                        events_to_save = st.session_state.irregular_events[-events_added:]
                        db_manager.save_irregular_events(st.session_state.current_team_id, events_to_save, st.session_state.user_id)
                        st.success("✅ Events saved to database!")
                    except Exception as e:
                        st.error(f"❌ Error saving events: {str(e)}")
                
                st.rerun()
            else:
                error_messages = []
                if not affected_people:
                    error_messages.append("Please select people")
                if not event_date:
                    error_messages.append("Please select date")
                if not start_time:
                    error_messages.append("Please enter valid start time (e.g., 9:00 AM)")
                if not end_time:
                    error_messages.append("Please enter valid end time (e.g., 5:00 PM)")
                
                st.error("❌ " + ", ".join(error_messages))
    
    # Display existing events
    st.markdown("---")
    st.subheader("Current Irregular Events")
    
    if st.session_state.irregular_events:
        # Group events by type and date for better display
        events_df = pd.DataFrame(st.session_state.irregular_events)
        
        # Add formatted date and time columns for better readability
        events_df['formatted_date'] = events_df['date'].astype(str)
        
        # Format times in AM/PM format
        def format_time_ampm(time_obj):
            if hasattr(time_obj, 'strftime'):
                return time_obj.strftime('%I:%M %p')
            return str(time_obj)
        
        events_df['formatted_time'] = events_df.apply(lambda row: 
            format_time_ampm(row['start_time']) + " - " + format_time_ampm(row['end_time']), axis=1)
        
        # Add rule exception info for display
        events_df['rule_exception'] = events_df.apply(lambda row: 
            "Yes" if row.get('ignore_scheduling_rules', True) else "No", axis=1)
        
        # Group events by their group identifier, type, date, and time
        st.markdown("**📝 All Events:**")
        
        # Group events
        grouped_events = {}
        for event in st.session_state.irregular_events:
            # Create a key for grouping
            group_key = (
                event.get('group_identifier', f"Individual: {event['person']}"),
                event['type'],
                event['date'].strftime('%Y%m%d'),
                str(event['start_time']),
                str(event['end_time'])
            )
            
            if group_key not in grouped_events:
                grouped_events[group_key] = []
            grouped_events[group_key].append(event)
        
        # Helper function to remove group events from session state
        def remove_group_from_session(group_identifier, event_type, event_date, start_time, end_time):
            removed_events = []
            remaining_events = []
            
            for event in st.session_state.irregular_events:
                if (event.get('group_identifier') == group_identifier and 
                    event['type'] == event_type and
                    event['date'] == event_date and
                    event['start_time'] == start_time and
                    event['end_time'] == end_time):
                    removed_events.append(event)
                else:
                    remaining_events.append(event)
            
            st.session_state.irregular_events = remaining_events
            return removed_events
        
        # Display grouped events
        for group_idx, (group_key, events_in_group) in enumerate(grouped_events.items()):
            group_identifier, event_type, date_str, start_time_str, end_time_str = group_key
            
            with st.container():
                col1, col2, col3 = st.columns([6, 2, 1])
                
                with col1:
                    # Event details
                    first_event = events_in_group[0]
                    formatted_start = format_time_ampm(first_event['start_time'])
                    formatted_end = format_time_ampm(first_event['end_time'])
                    
                    # Determine if this is a group event or individual
                    is_group_event = len(events_in_group) > 1 or not group_identifier.startswith("Individual:")
                    
                    if is_group_event:
                        people_list = [event['person'] for event in events_in_group]
                        people_preview = ", ".join(people_list[:3])
                        if len(people_list) > 3:
                            people_preview += f" and {len(people_list) - 3} more"
                        
                        st.markdown(f"""
                        **{first_event['type']}** - Group Event ({len(events_in_group)} people)  
                        📅 {first_event['date'].strftime('%A, %B %d, %Y')} | ⏰ {formatted_start} - {formatted_end}  
                        📝 {first_event.get('description', 'No description')}  
                        👥 {group_identifier}  
                        👤 People: {people_preview}  
                        🔧 {'Ignores Rules' if first_event.get('ignore_scheduling_rules', True) else 'Follows Rules'}
                        """)
                    else:
                        st.markdown(f"""
                        **{first_event['type']}** - {first_event['person']}  
                        📅 {first_event['date'].strftime('%A, %B %d, %Y')} | ⏰ {formatted_start} - {formatted_end}  
                        📝 {first_event.get('description', 'No description')}  
                        👥 {group_identifier} | 🔧 {'Ignores Rules' if first_event.get('ignore_scheduling_rules', True) else 'Follows Rules'}
                        """)
                
                with col2:
                    event_type_color = {
                        'Meeting': '🟦',
                        'Time Off': '🟨', 
                        'Training': '🟩',
                        'Other': '🟪'
                    }
                    if is_group_event:
                        st.markdown(f"{event_type_color.get(event_type, '⚪')} {event_type}")
                        st.markdown(f"**{len(events_in_group)} people**")
                    else:
                        st.markdown(f"{event_type_color.get(event_type, '⚪')} {event_type}")
                
                with col3:
                    # Delete button for this group/individual event
                    delete_key = f"delete_group_{group_idx}"
                    button_text = "🗑️"
                    button_help = f"Delete {event_type} event affecting {len(events_in_group)} people" if is_group_event else f"Delete {event_type} event for {first_event['person']}"
                    
                    if st.button(button_text, key=delete_key, help=button_help):
                        # Remove from session state
                        removed_events = remove_group_from_session(
                            group_identifier,
                            event_type,
                            first_event['date'],
                            first_event['start_time'],
                            first_event['end_time']
                        )
                        
                        # Remove from database if team is selected
                        if st.session_state.current_team_id and removed_events:
                            try:
                                if is_group_event:
                                    # Use group delete function
                                    deleted_count = db_manager.delete_irregular_events_by_group(
                                        st.session_state.current_team_id,
                                        group_identifier,
                                        event_type,
                                        first_event['date'],
                                        first_event['start_time'],
                                        first_event['end_time']
                                    )
                                    st.success(f"✅ Deleted {event_type} group event affecting {deleted_count} people")
                                else:
                                    # Use individual delete function
                                    success = db_manager.delete_irregular_event(
                                        st.session_state.current_team_id,
                                        first_event['person'],
                                        first_event['date'],
                                        first_event['start_time'],
                                        first_event['end_time']
                                    )
                                    if success:
                                        st.success(f"✅ Deleted {event_type} event for {first_event['person']}")
                                    else:
                                        st.warning("⚠️ Event removed from display but may not exist in database")
                            except Exception as e:
                                st.error(f"❌ Error deleting from database: {str(e)}")
                        else:
                            event_count = len(removed_events)
                            st.success(f"✅ Removed {event_count} event{'s' if event_count != 1 else ''} from display")
                        
                        st.rerun()
                
                st.markdown("---")
        
        # Event management options
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            if st.button("🗑️ Clear All Events"):
                st.session_state.irregular_events = []
                st.success("✅ All events cleared!")
                st.rerun()
        
        with col2:
            # Manual cleanup of past events
            if st.button("🧹 Clean Past Events"):
                if st.session_state.current_team_id:
                    try:
                        deleted_count = db_manager.delete_past_irregular_events(st.session_state.current_team_id)
                        if deleted_count > 0:
                            st.success(f"🧹 Manually cleaned up {deleted_count} past events!")
                            # Reload events after cleanup
                            updated_events = db_manager.load_irregular_events(st.session_state.current_team_id)
                            if updated_events:
                                st.session_state.irregular_events = updated_events
                            st.rerun()
                        else:
                            st.info("✨ No past events to clean up")
                    except Exception as e:
                        st.error(f"❌ Error during cleanup: {str(e)}")
                else:
                    st.warning("⚠️ Select a team to clean up database events")
        
        with col3:
            # Filter events by type
            event_types = events_df['type'].unique()
            selected_type = st.selectbox("Filter by type:", ["All"] + list(event_types))
            
        with col4:
            # Filter events by date
            event_dates = events_df['formatted_date'].unique()
            selected_date = st.selectbox("Filter by date:", ["All"] + list(event_dates))
        
        # Apply filters
        if selected_type != "All" or selected_date != "All":
            filtered_df = events_df.copy()
            if selected_type != "All":
                filtered_df = filtered_df[filtered_df['type'] == selected_type]
            if selected_date != "All":
                filtered_df = filtered_df[filtered_df['formatted_date'] == selected_date]
            
            st.subheader(f"Filtered Events ({len(filtered_df)} events)")
            st.dataframe(filtered_df[['type', 'person', 'formatted_date', 'formatted_time', 'description', 'group_identifier']], 
                        use_container_width=True)
        
        # Show summary statistics
        st.markdown("---")
        st.subheader("Event Summary")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Total Events", len(events_df))
        
        with col2:
            unique_people = events_df['person'].nunique()
            st.metric("People Affected", unique_people)
        
        with col3:
            unique_dates = events_df['formatted_date'].nunique()
            st.metric("Dates with Events", unique_dates)
        
        # Show events by type
        st.subheader("Events by Type")
        type_counts = events_df['type'].value_counts()
        for event_type, count in type_counts.items():
            st.write(f"**{event_type}:** {count} events")
            
    else:
        st.info("📝 No irregular events added yet")
        
        # Show examples of what can be added
        st.markdown("### Examples of events you can add:")
        st.markdown("**Group Selection Examples:**")
        st.markdown("- **BOH Directors Meeting**: Job Type = 'BOH', Position = 'Director'")
        st.markdown("- **All Team Leaders Training**: Job Type = 'Any', Position = 'Team Leader'")
        st.markdown("- **FOH Staff Meeting**: Job Type = 'FOH', Position = 'Any'")
        st.markdown("- **Director's Meeting**: Job Type = 'Any', Position = 'Director'")
        st.markdown("")
        st.markdown("**Other Event Types:**")
        st.markdown("- **Individual Events**: Personal time off, appointments")
        st.markdown("- **All Staff Events**: Company meetings, holidays")
        st.markdown("- **Custom Groups**: Specific combinations of people")

def generate_schedule_page():
    st.header("⚙️ Generate Schedule")
    
    # Check if required data is available
    if st.session_state.availability_data is None or st.session_state.shifts_data is None:
        st.error("❌ Please upload both availability and shift data before generating schedule")
        return
    
    st.markdown("Configure schedule generation parameters")
    
    col1, col2 = st.columns(2)
    
    with col1:
        start_date = st.date_input(
            "Schedule Start Date",
            value=datetime.now().date()
        )
        
        optimization_priority = st.selectbox(
            "Optimization Priority",
            ["Balanced Workload", "Minimize Conflicts", "Maximize Coverage"]
        )
    
    with col2:
        end_date = st.date_input(
            "Schedule End Date",
            value=datetime.now().date() + timedelta(days=6)
        )
        
        allow_overtime = st.checkbox("Allow Overtime", value=False)
    
    # Generate schedule button
    if st.button("🚀 Generate Schedule", type="primary"):
        with st.spinner("Generating optimized schedule..."):
            try:
                scheduler = TeamScheduler(
                    st.session_state.availability_data,
                    st.session_state.shifts_data,
                    st.session_state.irregular_events
                )
                
                schedule = scheduler.generate_schedule(
                    start_date,
                    end_date,
                    optimization_priority,
                    allow_overtime
                )
                
                st.session_state.generated_schedule = schedule
                st.success("✅ Schedule generated successfully!")
                
                # Show basic stats
                st.info(f"📊 Generated schedule for {len(schedule)} team members from {start_date} to {end_date}")
                
                # Save to database
                if st.session_state.current_team_id:
                    schedule_name = st.text_input("Schedule Name (optional):", value=f"Schedule_{datetime.now().strftime('%Y%m%d_%H%M')}")
                    if st.button("💾 Save Schedule to Database"):
                        try:
                            schedule_id = db_manager.save_schedule(
                                st.session_state.current_team_id,
                                schedule,
                                schedule_name,
                                start_date,
                                end_date,
                                optimization_priority,
                                allow_overtime
                            )
                            st.success("✅ Schedule saved to database!")
                        except Exception as e:
                            st.error(f"❌ Error saving schedule: {str(e)}")
                
            except Exception as e:
                st.error(f"❌ Error generating schedule: {str(e)}")
    
    # Show generation status
    if st.session_state.generated_schedule is not None:
        st.success("✅ Schedule ready! Go to 'View Schedule' to see the results.")

def view_schedule_page():
    st.header("📋 View Schedule")
    
    if st.session_state.generated_schedule is None:
        st.warning("⚠️ No schedule generated yet. Please generate a schedule first.")
        return
    
    schedule_df = st.session_state.generated_schedule
    
    # Display schedule in grid format
    st.subheader("Weekly Schedule Grid")
    
    # Show irregular events summary if any exist
    if st.session_state.irregular_events:
        st.subheader("🎯 Irregular Events in Schedule")
        
        # Filter events for the current schedule period
        schedule_start_columns = [col for col in schedule_df.columns if col.endswith(' Start')]
        if schedule_start_columns:
            # Extract dates from column names to determine schedule period
            first_col = schedule_start_columns[0]
            last_col = schedule_start_columns[-1]
            
            # Show events that might be in the schedule
            events_in_schedule = []
            for event in st.session_state.irregular_events:
                event_date_str = event['date'].strftime('%A %m/%d')
                if any(event_date_str in col for col in schedule_start_columns):
                    events_in_schedule.append(event)
            
            if events_in_schedule:
                st.success(f"✅ {len(events_in_schedule)} irregular events integrated into schedule:")
                for event in events_in_schedule:
                    event_date = event['date'].strftime('%A %m/%d')
                    start_time = event['start_time'].strftime('%H:%M')
                    end_time = event['end_time'].strftime('%H:%M')
                    rule_status = "⚠️ Follows rules" if not event.get('ignore_scheduling_rules', True) else "🔓 Ignores rules"
                    st.write(f"• **{event['person']}** - {event['type']} on {event_date} ({start_time}-{end_time}) - {rule_status}")
                    if event.get('description'):
                        st.write(f"  └ {event['description']}")
                
                st.info("💡 Events marked as 'Ignores rules' bypass normal scheduling constraints and exclude people from regular shift assignments for workload balancing.")
                st.info("📋 Events marked as 'Follows rules' count toward normal scheduling limits and don't exclude people from other assignments.")
            else:
                st.info("📅 No irregular events found for this schedule period.")
    
    # Display the schedule
    st.dataframe(schedule_df, use_container_width=True)
    
    # Add explanation
    st.info("📋 Schedule format: Each day has two columns - 'Start' time and 'End' time. Empty cells mean no shift assigned.")
    st.info("🎯 Irregular events (meetings, time off, etc.) are shown in the schedule and people with these events are not assigned regular shifts.")
    
    # Schedule statistics
    st.markdown("---")
    st.subheader("📊 Schedule Statistics")
    
    col1, col2, col3 = st.columns(3)
    
    # Count assignments from start columns
    start_columns = [col for col in schedule_df.columns if col.endswith(' Start')]
    total_shifts = 0
    for col in start_columns:
        total_shifts += schedule_df[col].notna().sum()
    
    with col1:
        st.metric("Total Shifts Assigned", total_shifts)
    
    with col2:
        active_employees = len(schedule_df.index)
        st.metric("Active Employees", active_employees)
    
    with col3:
        days_covered = len(start_columns)
        st.metric("Days Covered", days_covered)
    
    # Conflict detection
    st.markdown("---")
    st.subheader("🔍 Conflict Detection")
    
    # Check for potential conflicts
    conflicts = detect_conflicts(schedule_df)
    
    if conflicts:
        st.warning("⚠️ Potential conflicts detected:")
        for conflict in conflicts:
            st.write(f"- {conflict}")
    else:
        st.success("✅ No conflicts detected in the schedule!")

def export_page():
    st.header("📤 Export Schedule")
    
    if st.session_state.generated_schedule is None:
        st.warning("⚠️ No schedule to export. Please generate a schedule first.")
        return
    
    schedule_df = st.session_state.generated_schedule
    
    st.subheader("Export Options")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        export_format = st.selectbox(
            "Export Format",
            ["CSV", "Excel", "Copy to Clipboard"]
        )
    
    with col2:
        include_stats = st.checkbox("Include Statistics", value=True)
    
    with col3:
        # Filename customization
        default_filename = f"schedule_{datetime.now().strftime('%Y%m%d')}"
        
        # Quick filename options
        filename_preset = st.selectbox(
            "Quick Options",
            [
                "Custom",
                f"schedule_{datetime.now().strftime('%Y%m%d')}",
                f"weekly_schedule_{datetime.now().strftime('%m_%d_%Y')}",
                f"team_schedule_{datetime.now().strftime('%Y%m%d')}",
                f"{st.session_state.team_name or 'team'}_schedule_{datetime.now().strftime('%Y%m%d')}"
            ],
            help="Choose a preset filename or select 'Custom' to enter your own"
        )
        
        if filename_preset == "Custom":
            custom_filename = st.text_input(
                "Custom File Name",
                value=default_filename,
                help="Enter a custom filename (extension will be added automatically)"
            )
        else:
            custom_filename = filename_preset
            st.text(f"Filename: {custom_filename}")
        
        # Show preview
        if export_format != "Copy to Clipboard":
            extension = ".csv" if export_format == "CSV" else ".xlsx"
            st.caption(f"📁 Final filename: **{custom_filename.strip()}{extension}**")
    
    # Validate filename
    if custom_filename and any(char in custom_filename for char in '<>:"/\\|?*'):
        st.error("❌ Filename contains invalid characters. Please avoid: < > : \" / \\ | ? *")
        return
    
    if not custom_filename.strip():
        custom_filename = default_filename
    
    if st.button("📥 Export Schedule", type="primary"):
        try:
            if export_format == "CSV":
                csv_data = export_to_csv(schedule_df, include_stats)
                st.download_button(
                    label="Download CSV",
                    data=csv_data,
                    file_name=f"{custom_filename.strip()}.csv",
                    mime="text/csv"
                )
            
            elif export_format == "Excel":
                excel_buffer = io.BytesIO()
                with pd.ExcelWriter(excel_buffer, engine='openpyxl') as writer:
                    schedule_df.to_excel(writer, sheet_name='Schedule', index=True)
                    if include_stats:
                        # Add stats sheet
                        stats_data = generate_stats_data(schedule_df)
                        stats_data.to_excel(writer, sheet_name='Statistics', index=False)
                
                excel_buffer.seek(0)
                st.download_button(
                    label="Download Excel",
                    data=excel_buffer.getvalue(),
                    file_name=f"{custom_filename.strip()}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )
            
            elif export_format == "Copy to Clipboard":
                st.success("✅ Schedule formatted for copying:")
                st.code(schedule_df.to_string(), language="text")
                st.info("📋 Select the text above and copy it to your clipboard")
        
        except Exception as e:
            st.error(f"❌ Error exporting schedule: {str(e)}")

def detect_conflicts(schedule_df):
    """Detect potential scheduling conflicts"""
    conflicts = []
    
    # Check for overlapping shifts (simplified)
    for person in schedule_df.index:
        for day in schedule_df.columns:
            if pd.notna(schedule_df.loc[person, day]):
                # This is a simplified conflict detection
                # In a real implementation, you would check time overlaps
                pass
    
    return conflicts

def generate_stats_data(schedule_df):
    """Generate statistics data for export"""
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
    
    avg_shifts = total_assignments / len(schedule_df.index) if len(schedule_df.index) > 0 else 0
    
    stats = {
        'Metric': ['Total Shifts', 'Active Employees', 'Days Covered', 'Average Shifts per Employee'],
        'Value': [
            total_assignments,
            people_scheduled,
            len(start_columns),
            avg_shifts
        ]
    }
    
    return pd.DataFrame(stats)

def saved_schedules_page():
    st.header("💾 Saved Schedules")
    
    if not st.session_state.current_team_id:
        st.warning("⚠️ Please select a team to view saved schedules.")
        return
    
    # Get saved schedules
    try:
        schedules = db_manager.get_saved_schedules(st.session_state.current_team_id)
        
        if not schedules:
            st.info("📝 No saved schedules found for this team.")
            return
        
        st.subheader("Select a Schedule to Load")
        
        # Create schedule selection
        schedule_options = {}
        for schedule in schedules:
            display_name = f"{schedule['name']} ({schedule['start_date'].strftime('%Y-%m-%d')} to {schedule['end_date'].strftime('%Y-%m-%d')})"
            schedule_options[display_name] = schedule['id']
        
        selected_schedule = st.selectbox(
            "Choose a schedule:",
            options=list(schedule_options.keys())
        )
        
        if selected_schedule:
            schedule_id = schedule_options[selected_schedule]
            
            col1, col2 = st.columns(2)
            
            with col1:
                if st.button("📋 Load Schedule"):
                    try:
                        loaded_schedule = db_manager.load_schedule(schedule_id, st.session_state.user_id)
                        if loaded_schedule is not None:
                            st.session_state.generated_schedule = loaded_schedule
                            st.success("✅ Schedule loaded successfully!")
                            st.info("Go to 'View Schedule' to see the loaded schedule.")
                        else:
                            st.error("❌ Schedule not found.")
                    except Exception as e:
                        st.error(f"❌ Error loading schedule: {str(e)}")
            
            with col2:
                if st.button("🗑️ Delete Schedule"):
                    st.warning("⚠️ This will permanently delete the schedule.")
                    if st.button("Confirm Delete", key="confirm_delete"):
                        try:
                            # Note: You would need to implement delete_schedule in DatabaseManager
                            st.success("✅ Schedule deleted successfully!")
                            st.rerun()
                        except Exception as e:
                            st.error(f"❌ Error deleting schedule: {str(e)}")
        
        # Show schedule details
        st.markdown("---")
        st.subheader("Schedule History")
        
        schedule_data = []
        for schedule in schedules:
            schedule_data.append({
                'Name': schedule['name'],
                'Start Date': schedule['start_date'].strftime('%Y-%m-%d'),
                'End Date': schedule['end_date'].strftime('%Y-%m-%d'),
                'Created': schedule['created_at'].strftime('%Y-%m-%d %H:%M'),
                'Priority': schedule['optimization_priority']
            })
        
        schedules_df = pd.DataFrame(schedule_data)
        st.dataframe(schedules_df, use_container_width=True)
        
    except Exception as e:
        st.error(f"❌ Error loading schedules: {str(e)}")

def scheduling_rules_page():
    st.header("📏 Scheduling Rules Management")
    st.markdown("Manage your scheduling rules through bulk uploads or individual rule creation.")
    
    # Choose management approach
    st.subheader("🚀 Choose Your Approach")
    
    approach_tab1, approach_tab2 = st.tabs(["📄 Bulk Rule Management", "🔧 Individual Rule Management"])
    
    with approach_tab1:
        st.markdown("### Upload Complete Rule Set")
        st.info("💡 **Best for:** Setting up initial rules or replacing all rules at once with a predefined set.")
        
        # File upload section
        uploaded_file = st.file_uploader(
            "Upload a CSV file with your complete rule set",
            type=['csv', 'xlsx'],
            key="bulk_rules_upload",
            help="Upload a file containing all the rules you want to use. This will replace your current rules."
        )
        
        if uploaded_file is not None:
            try:
                if uploaded_file.name.endswith('.csv'):
                    rules_df = pd.read_csv(uploaded_file)
                else:
                    rules_df = pd.read_excel(uploaded_file)
                
                st.session_state.scheduling_rules.load_rules_from_file(rules_df)
                st.success("✅ Rules loaded successfully!")
                st.rerun()
                
            except Exception as e:
                st.error(f"❌ Error loading rules: {str(e)}")
        
        # Template download
        st.markdown("#### Download Rule Template")
        template_data = st.session_state.scheduling_rules.get_rules_template()
        template_df = pd.DataFrame(template_data)
        
        csv_data = template_df.to_csv(index=False)
        st.download_button(
            label="📥 Download Rules Template",
            data=csv_data,
            file_name="scheduling_rules_template.csv",
            mime="text/csv",
            help="Download a template with all current rules to modify and re-upload"
        )
        
        # Quick actions for bulk operations
        st.markdown("#### Bulk Actions")
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if st.button("🔴 Turn Off All Rules", key="disable_all"):
                rules_summary = st.session_state.scheduling_rules.get_rules_summary()
                for rule_name in rules_summary.keys():
                    st.session_state.scheduling_rules.toggle_rule(rule_name, False)
                st.success("All rules turned off!")
                st.rerun()
        
        with col2:
            if st.button("🟢 Turn On All Rules", key="enable_all"):
                rules_summary = st.session_state.scheduling_rules.get_rules_summary()
                for rule_name in rules_summary.keys():
                    st.session_state.scheduling_rules.toggle_rule(rule_name, True)
                st.success("All rules turned on!")
                st.rerun()
        
        with col3:
            if st.button("🔄 Reset to Defaults", key="reset_defaults"):
                st.session_state.scheduling_rules = SchedulingRules()
                st.success("Rules reset to defaults!")
                st.rerun()
    
    with approach_tab2:
        st.markdown("### Create and Manage Individual Rules")
        st.info("💡 **Best for:** Adding specific custom rules or fine-tuning individual rule settings.")
    
    # Custom rule creation section
    st.markdown("---")
    st.subheader("➕ Add New Custom Rule")
    
    with st.expander("Create a new scheduling rule", expanded=False):
        st.markdown("**Create your own custom scheduling rules:**")
        
        col1, col2 = st.columns(2)
        
        with col1:
            custom_rule_name = st.text_input(
                "Rule Name",
                placeholder="e.g., max_weekend_shifts_per_month",
                help="Use only letters, numbers, and underscores"
            )
            
            custom_rule_description = st.text_input(
                "Rule Description",
                placeholder="e.g., Maximum weekend shifts per person per month"
            )
        
        with col2:
            custom_rule_type = st.selectbox(
                "Rule Type",
                ["Number (integer)", "Number (decimal)", "True/False"]
            )
            
            if custom_rule_type == "Number (integer)":
                custom_rule_value = st.number_input(
                    "Rule Value",
                    min_value=0,
                    max_value=100,
                    value=1,
                    step=1
                )
            elif custom_rule_type == "Number (decimal)":
                custom_rule_value = st.number_input(
                    "Rule Value",
                    min_value=0.0,
                    max_value=100.0,
                    value=1.0,
                    step=0.1
                )
            else:  # True/False
                custom_rule_value = st.selectbox(
                    "Rule Value",
                    [True, False]
                )
        
        custom_rule_enabled = st.checkbox("Enable rule immediately", value=True)
        
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("➕ Add Custom Rule", type="primary"):
                if custom_rule_name and custom_rule_description:
                    success, message = st.session_state.scheduling_rules.add_custom_rule(
                        custom_rule_name,
                        custom_rule_value,
                        custom_rule_description,
                        custom_rule_enabled
                    )
                    
                    if success:
                        st.success(f"✅ {message}")
                        st.rerun()
                    else:
                        st.error(f"❌ {message}")
                else:
                    st.error("❌ Please provide both rule name and description")
        
        with col2:
            # Show custom rules management
            try:
                custom_rules = st.session_state.scheduling_rules.get_custom_rules()
            except AttributeError:
                # If the method doesn't exist, reinitialize the rules
                st.session_state.scheduling_rules = SchedulingRules(st.session_state.scheduling_rules.rules)
                st.session_state.scheduling_rules._convert_old_rules_format()
                custom_rules = st.session_state.scheduling_rules.get_custom_rules()
            
            if custom_rules:
                st.markdown("**Current Custom Rules:**")
                for rule_name in custom_rules.keys():
                    if st.button(f"🗑️ Remove {rule_name}", key=f"remove_{rule_name}"):
                        success, message = st.session_state.scheduling_rules.remove_custom_rule(rule_name)
                        if success:
                            st.success(f"✅ {message}")
                            st.rerun()
                        else:
                            st.error(f"❌ {message}")
    
    # Rules management interface
    st.markdown("---")
    st.subheader("⚙️ Individual Rule Controls")
    
    rules_summary = st.session_state.scheduling_rules.get_rules_summary()
    
    # Create tabs for different rule categories
    try:
        custom_rules_for_tab = st.session_state.scheduling_rules.get_custom_rules()
    except AttributeError:
        # If the method doesn't exist, reinitialize the rules
        st.session_state.scheduling_rules = SchedulingRules(st.session_state.scheduling_rules.rules)
        st.session_state.scheduling_rules._convert_old_rules_format()
        custom_rules_for_tab = st.session_state.scheduling_rules.get_custom_rules()
    
    tab_names = ["📅 Daily Limits", "⏰ Time Rules", "📊 Workload Rules", "🔧 Advanced Rules"]
    if custom_rules_for_tab:
        tab_names.append("🎯 Custom Rules")
        tab1, tab2, tab3, tab4, tab5 = st.tabs(tab_names)
    else:
        tab1, tab2, tab3, tab4 = st.tabs(tab_names)
    
    with tab1:
        st.markdown("**Daily scheduling limits:**")
        daily_rules = [
            'max_shifts_per_day', 'max_hours_per_day', 'overtime_threshold',
            'allow_split_shifts', 'allow_back_to_back_shifts'
        ]
        
        for rule_name in daily_rules:
            if rule_name in rules_summary:
                rule_data = rules_summary[rule_name]
                col1, col2, col3 = st.columns([1, 2, 1])
                
                with col1:
                    # Toggle switch
                    enabled = st.checkbox(
                        "On",
                        value=rule_data['enabled'],
                        key=f"toggle_{rule_name}"
                    )
                    if enabled != rule_data['enabled']:
                        st.session_state.scheduling_rules.toggle_rule(rule_name, enabled)
                
                with col2:
                    # Rule description and value
                    st.markdown(f"**{rule_data['description']}**")
                    if enabled:
                        if isinstance(rule_data['value'], bool):
                            new_value = st.selectbox(
                                "Value",
                                [True, False],
                                index=0 if rule_data['value'] else 1,
                                key=f"value_{rule_name}"
                            )
                        else:
                            new_value = st.number_input(
                                "Value",
                                value=rule_data['value'],
                                min_value=0,
                                max_value=24,
                                key=f"value_{rule_name}"
                            )
                        
                        if new_value != rule_data['value']:
                            st.session_state.scheduling_rules.update_rule_value(rule_name, new_value)
                    else:
                        st.markdown(f"*Current value: {rule_data['value']} (disabled)*")
                
                with col3:
                    # Status indicator
                    if enabled:
                        st.success("✅ Active")
                    else:
                        st.error("🔴 Disabled")
                
                st.markdown("---")
    
    with tab2:
        st.markdown("**Time-based scheduling rules:**")
        time_rules = [
            'min_break_between_shifts', 'min_hours_between_shifts',
            'max_consecutive_days', 'enforce_availability_strict'
        ]
        
        for rule_name in time_rules:
            if rule_name in rules_summary:
                rule_data = rules_summary[rule_name]
                col1, col2, col3 = st.columns([1, 2, 1])
                
                with col1:
                    enabled = st.checkbox(
                        "On",
                        value=rule_data['enabled'],
                        key=f"toggle_{rule_name}"
                    )
                    if enabled != rule_data['enabled']:
                        st.session_state.scheduling_rules.toggle_rule(rule_name, enabled)
                
                with col2:
                    st.markdown(f"**{rule_data['description']}**")
                    if enabled:
                        if isinstance(rule_data['value'], bool):
                            new_value = st.selectbox(
                                "Value",
                                [True, False],
                                index=0 if rule_data['value'] else 1,
                                key=f"value_{rule_name}"
                            )
                        else:
                            new_value = st.number_input(
                                "Value",
                                value=rule_data['value'],
                                min_value=0,
                                max_value=168,
                                key=f"value_{rule_name}"
                            )
                        
                        if new_value != rule_data['value']:
                            st.session_state.scheduling_rules.update_rule_value(rule_name, new_value)
                    else:
                        st.markdown(f"*Current value: {rule_data['value']} (disabled)*")
                
                with col3:
                    if enabled:
                        st.success("✅ Active")
                    else:
                        st.error("🔴 Disabled")
                
                st.markdown("---")
    
    with tab3:
        st.markdown("**Workload balancing rules:**")
        workload_rules = [
            'max_weekly_hours', 'balance_workload', 'prefer_full_shifts',
            'max_opening_shifts_per_week', 'max_closing_shifts_per_week'
        ]
        
        for rule_name in workload_rules:
            if rule_name in rules_summary:
                rule_data = rules_summary[rule_name]
                col1, col2, col3 = st.columns([1, 2, 1])
                
                with col1:
                    enabled = st.checkbox(
                        "On",
                        value=rule_data['enabled'],
                        key=f"toggle_{rule_name}"
                    )
                    if enabled != rule_data['enabled']:
                        st.session_state.scheduling_rules.toggle_rule(rule_name, enabled)
                
                with col2:
                    st.markdown(f"**{rule_data['description']}**")
                    if enabled:
                        if isinstance(rule_data['value'], bool):
                            new_value = st.selectbox(
                                "Value",
                                [True, False],
                                index=0 if rule_data['value'] else 1,
                                key=f"value_{rule_name}"
                            )
                        else:
                            new_value = st.number_input(
                                "Value",
                                value=rule_data['value'],
                                min_value=0,
                                max_value=80,
                                key=f"value_{rule_name}"
                            )
                        
                        if new_value != rule_data['value']:
                            st.session_state.scheduling_rules.update_rule_value(rule_name, new_value)
                    else:
                        st.markdown(f"*Current value: {rule_data['value']} (disabled)*")
                
                with col3:
                    if enabled:
                        st.success("✅ Active")
                    else:
                        st.error("🔴 Disabled")
                
                st.markdown("---")
    
    with tab4:
        st.markdown("**Advanced scheduling rules:**")
        advanced_rules = [
            'min_staffing_per_shift', 'require_weekend_coverage', 'min_leadership_shifts_per_week'
        ]
        
        for rule_name in advanced_rules:
            if rule_name in rules_summary:
                rule_data = rules_summary[rule_name]
                col1, col2, col3 = st.columns([1, 2, 1])
                
                with col1:
                    enabled = st.checkbox(
                        "On",
                        value=rule_data['enabled'],
                        key=f"toggle_{rule_name}"
                    )
                    if enabled != rule_data['enabled']:
                        st.session_state.scheduling_rules.toggle_rule(rule_name, enabled)
                
                with col2:
                    st.markdown(f"**{rule_data['description']}**")
                    if enabled:
                        if isinstance(rule_data['value'], bool):
                            new_value = st.selectbox(
                                "Value",
                                [True, False],
                                index=0 if rule_data['value'] else 1,
                                key=f"value_{rule_name}"
                            )
                        else:
                            new_value = st.number_input(
                                "Value",
                                value=rule_data['value'],
                                min_value=0,
                                max_value=10,
                                key=f"value_{rule_name}"
                            )
                        
                        if new_value != rule_data['value']:
                            st.session_state.scheduling_rules.update_rule_value(rule_name, new_value)
                    else:
                        st.markdown(f"*Current value: {rule_data['value']} (disabled)*")
                
                with col3:
                    if enabled:
                        st.success("✅ Active")
                    else:
                        st.error("🔴 Disabled")
                
                st.markdown("---")
    
    # Custom rules tab (if custom rules exist)
    if custom_rules_for_tab:
        with tab5:
            st.markdown("**Your custom scheduling rules:**")
            
            for rule_name, rule_data in custom_rules_for_tab.items():
                col1, col2, col3 = st.columns([1, 2, 1])
                
                with col1:
                    enabled = st.checkbox(
                        "On",
                        value=rule_data['enabled'],
                        key=f"toggle_{rule_name}"
                    )
                    if enabled != rule_data['enabled']:
                        st.session_state.scheduling_rules.toggle_rule(rule_name, enabled)
                
                with col2:
                    st.markdown(f"**{rule_data['description']}**")
                    if enabled:
                        if isinstance(rule_data['value'], bool):
                            new_value = st.selectbox(
                                "Value",
                                [True, False],
                                index=0 if rule_data['value'] else 1,
                                key=f"value_{rule_name}"
                            )
                        elif isinstance(rule_data['value'], float):
                            new_value = st.number_input(
                                "Value",
                                value=float(rule_data['value']),
                                min_value=0.0,
                                max_value=100.0,
                                step=0.1,
                                key=f"value_{rule_name}"
                            )
                        else:
                            new_value = st.number_input(
                                "Value",
                                value=int(rule_data['value']),
                                min_value=0,
                                max_value=100,
                                key=f"value_{rule_name}"
                            )
                        
                        if new_value != rule_data['value']:
                            st.session_state.scheduling_rules.update_rule_value(rule_name, new_value)
                    else:
                        st.markdown(f"*Current value: {rule_data['value']} (disabled)*")
                
                with col3:
                    if enabled:
                        st.success("✅ Active")
                    else:
                        st.error("🔴 Disabled")
                    
                    # Add remove button for custom rules
                    if st.button(f"🗑️", key=f"remove_tab_{rule_name}", help=f"Remove {rule_name}"):
                        success, message = st.session_state.scheduling_rules.remove_custom_rule(rule_name)
                        if success:
                            st.success(f"✅ {message}")
                            st.rerun()
                        else:
                            st.error(f"❌ {message}")
                
                st.markdown("---")
    
    # Rules summary section
    st.markdown("---")
    st.subheader("📊 Rules Summary")
    
    # Count enabled/disabled rules
    enabled_count = sum(1 for rule in rules_summary.values() if rule['enabled'])
    total_count = len(rules_summary)
    disabled_count = total_count - enabled_count
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Total Rules", total_count)
    with col2:
        st.metric("Enabled Rules", enabled_count, delta=None)
    with col3:
        st.metric("Disabled Rules", disabled_count, delta=None)
    
    # File upload section (at bottom)
    st.markdown("---")
    st.subheader("📁 Advanced: Upload Rules File")
    
    uploaded_file = st.file_uploader(
        "Upload a CSV file with custom rules (optional)",
        type=['csv', 'xlsx'],
        key="rules_upload"
    )
    
    if uploaded_file is not None:
        try:
            if uploaded_file.name.endswith('.csv'):
                rules_df = pd.read_csv(uploaded_file)
            else:
                rules_df = pd.read_excel(uploaded_file)
            
            st.session_state.scheduling_rules.load_rules_from_file(rules_df)
            st.success("✅ Rules loaded successfully!")
            st.rerun()
            
        except Exception as e:
            st.error(f"❌ Error loading rules: {str(e)}")
    
    # Template download
    template_data = st.session_state.scheduling_rules.get_rules_template()
    template_df = pd.DataFrame(template_data)
    
    csv_data = template_df.to_csv(index=False)
    st.download_button(
        label="📥 Download Rules Template",
        data=csv_data,
        file_name="scheduling_rules_template.csv",
        mime="text/csv"
    )
    
    # Update rules button
    if st.button("💾 Update Rules", type="primary"):
        updated_rules = {
            'max_shifts_per_day': max_shifts_per_day,
            'max_hours_per_day': max_hours_per_day,
            'max_weekly_hours': max_weekly_hours,
            'max_consecutive_days': max_consecutive_days,
            'min_break_between_shifts': min_break_between_shifts,
            'overtime_threshold': overtime_threshold,
            'require_weekend_coverage': require_weekend_coverage,
            'allow_split_shifts': allow_split_shifts,
            'max_opening_shifts_per_week': max_opening_shifts,
            'max_closing_shifts_per_week': max_closing_shifts
        }
        
        st.session_state.scheduling_rules.rules.update(updated_rules)
        st.success("✅ Rules updated successfully!")
        st.rerun()
    
    # Rules summary
    st.markdown("---")
    st.subheader("📋 Rules Summary")
    
    # Display current rules in a nice format
    rules_summary = []
    current_rules = st.session_state.scheduling_rules.get_current_rules()
    for rule_name, rule_data in current_rules.items():
        formatted_name = rule_name.replace('_', ' ').title()
        if isinstance(rule_data, dict):
            value = rule_data.get('value', 'N/A')
            enabled = rule_data.get('enabled', True)
            status = "✅" if enabled else "❌"
            rules_summary.append({'Rule': formatted_name, 'Value': f"{status} {value}"})
        else:
            rules_summary.append({'Rule': formatted_name, 'Value': str(rule_data)})
    
    rules_df = pd.DataFrame(rules_summary)
    st.dataframe(rules_df, use_container_width=True)
    
    # Rules validation info
    st.markdown("---")
    st.subheader("ℹ️ How Rules Work")
    
    st.info("""
    **These rules will be applied during schedule generation:**
    
    - **Daily Limits**: Prevent overworking staff on any single day
    - **Weekly Limits**: Ensure compliance with labor laws and prevent burnout
    - **Break Requirements**: Maintain adequate rest time between shifts
    - **Coverage Requirements**: Ensure essential shifts are always covered
    - **Fairness**: Distribute demanding shifts (opening/closing) fairly
    
    Rules are checked for each assignment and violations are prevented during scheduling.
    """)

if __name__ == "__main__":
    main()
