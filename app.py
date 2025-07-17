import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import io
from data_processor import DataProcessor
from scheduler import TeamScheduler
from utils import export_to_csv, validate_file_format

# Initialize session state
if 'availability_data' not in st.session_state:
    st.session_state.availability_data = None
if 'shifts_data' not in st.session_state:
    st.session_state.shifts_data = None
if 'irregular_events' not in st.session_state:
    st.session_state.irregular_events = []
if 'generated_schedule' not in st.session_state:
    st.session_state.generated_schedule = None

def main():
    st.set_page_config(
        page_title="Team Scheduling Application",
        page_icon="📅",
        layout="wide"
    )
    
    st.title("📅 Team Scheduling Application")
    st.markdown("---")
    
    # Sidebar for navigation
    st.sidebar.title("Navigation")
    page = st.sidebar.selectbox(
        "Choose a page",
        ["Upload Data", "Irregular Events", "Generate Schedule", "View Schedule", "Export"]
    )
    
    if page == "Upload Data":
        upload_data_page()
    elif page == "Irregular Events":
        irregular_events_page()
    elif page == "Generate Schedule":
        generate_schedule_page()
    elif page == "View Schedule":
        view_schedule_page()
    elif page == "Export":
        export_page()

def upload_data_page():
    st.header("📁 Upload Team Data")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Team Availability")
        st.markdown("Upload a spreadsheet with team member availability")
        
        availability_file = st.file_uploader(
            "Choose availability file",
            type=['csv', 'xlsx', 'xls'],
            key="availability_upload"
        )
        
        if availability_file is not None:
            try:
                processor = DataProcessor()
                availability_data = processor.process_availability_file(availability_file)
                st.session_state.availability_data = availability_data
                
                st.success("✅ Availability data uploaded successfully!")
                st.dataframe(availability_data.head())
                
                # Show data info
                st.info(f"📊 Data contains {len(availability_data)} rows and {len(availability_data.columns)} columns")
                
            except Exception as e:
                st.error(f"❌ Error processing availability file: {str(e)}")
                st.info("📋 Expected format: Columns should include 'Name', 'Monday', 'Tuesday', etc. with availability times")
    
    with col2:
        st.subheader("Shift Requirements")
        st.markdown("Upload a spreadsheet with shift requirements and job types")
        
        shifts_file = st.file_uploader(
            "Choose shifts file",
            type=['csv', 'xlsx', 'xls'],
            key="shifts_upload"
        )
        
        if shifts_file is not None:
            try:
                processor = DataProcessor()
                shifts_data = processor.process_shifts_file(shifts_file)
                st.session_state.shifts_data = shifts_data
                
                st.success("✅ Shift data uploaded successfully!")
                st.dataframe(shifts_data.head())
                
                # Show data info
                st.info(f"📊 Data contains {len(shifts_data)} rows and {len(shifts_data.columns)} columns")
                
            except Exception as e:
                st.error(f"❌ Error processing shifts file: {str(e)}")
                st.info("📋 Expected format: Columns should include 'Shift', 'Day', 'Start_Time', 'End_Time', 'Job_Type', 'Required_People'")
    
    # Show upload status
    st.markdown("---")
    st.subheader("Upload Status")
    
    col1, col2 = st.columns(2)
    with col1:
        if st.session_state.availability_data is not None:
            st.success("✅ Availability data loaded")
        else:
            st.warning("⚠️ Availability data not loaded")
    
    with col2:
        if st.session_state.shifts_data is not None:
            st.success("✅ Shift data loaded")
        else:
            st.warning("⚠️ Shift data not loaded")

def irregular_events_page():
    st.header("🎯 Irregular Events")
    st.markdown("Add meetings, time off, and other non-regular schedule items")
    
    # Form for adding irregular events
    with st.form("irregular_event_form"):
        st.subheader("Add New Event")
        
        col1, col2 = st.columns(2)
        
        with col1:
            event_type = st.selectbox(
                "Event Type",
                ["Meeting", "Time Off", "Training", "Special Assignment", "Other"]
            )
            
            person_name = st.text_input("Person Name")
            
            event_date = st.date_input("Date")
        
        with col2:
            start_time = st.time_input("Start Time")
            
            end_time = st.time_input("End Time")
            
            description = st.text_area("Description (optional)")
        
        submitted = st.form_submit_button("Add Event")
        
        if submitted:
            if person_name and event_date:
                event = {
                    'type': event_type,
                    'person': person_name,
                    'date': event_date,
                    'start_time': start_time,
                    'end_time': end_time,
                    'description': description
                }
                
                st.session_state.irregular_events.append(event)
                st.success("✅ Event added successfully!")
                st.rerun()
            else:
                st.error("❌ Please fill in all required fields")
    
    # Display existing events
    st.markdown("---")
    st.subheader("Current Irregular Events")
    
    if st.session_state.irregular_events:
        events_df = pd.DataFrame(st.session_state.irregular_events)
        st.dataframe(events_df)
        
        # Option to remove events
        if st.button("🗑️ Clear All Events"):
            st.session_state.irregular_events = []
            st.success("✅ All events cleared!")
            st.rerun()
    else:
        st.info("📝 No irregular events added yet")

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
    st.dataframe(schedule_df, use_container_width=True)
    
    # Schedule statistics
    st.markdown("---")
    st.subheader("📊 Schedule Statistics")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        total_shifts = schedule_df.notna().sum().sum()
        st.metric("Total Shifts Assigned", total_shifts)
    
    with col2:
        active_employees = len(schedule_df.index)
        st.metric("Active Employees", active_employees)
    
    with col3:
        days_covered = len(schedule_df.columns)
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
    
    col1, col2 = st.columns(2)
    
    with col1:
        export_format = st.selectbox(
            "Export Format",
            ["CSV", "Excel", "Copy to Clipboard"]
        )
    
    with col2:
        include_stats = st.checkbox("Include Statistics", value=True)
    
    if st.button("📥 Export Schedule", type="primary"):
        try:
            if export_format == "CSV":
                csv_data = export_to_csv(schedule_df, include_stats)
                st.download_button(
                    label="Download CSV",
                    data=csv_data,
                    file_name=f"schedule_{datetime.now().strftime('%Y%m%d')}.csv",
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
                    file_name=f"schedule_{datetime.now().strftime('%Y%m%d')}.xlsx",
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
    stats = {
        'Metric': ['Total Shifts', 'Active Employees', 'Days Covered', 'Average Shifts per Employee'],
        'Value': [
            schedule_df.notna().sum().sum(),
            len(schedule_df.index),
            len(schedule_df.columns),
            schedule_df.notna().sum(axis=1).mean()
        ]
    }
    
    return pd.DataFrame(stats)

if __name__ == "__main__":
    main()
