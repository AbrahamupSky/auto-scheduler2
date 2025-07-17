# Configuration file for customizing shift templates and data requirements

# Shift Template Configuration
# You can modify these values to match your specific needs

SHIFT_TEMPLATE_DATA = {
    'Shift': ['Opening', 'Mid-Day', 'Closing', 'Weekend', 'Evening', 'Morning'],
    'Day': ['Monday', 'Tuesday', 'Monday', 'Saturday', 'Wednesday', 'Thursday'],
    'Start_Time': ['8:00', '12:00', '17:00', '10:00', '18:00', '7:00'],
    'End_Time': ['16:00', '20:00', '23:00', '18:00', '22:00', '15:00'],
    'Job_Type': ['General', 'General', 'General', 'General', 'General', 'General']
}

# Alternative template examples - uncomment and modify as needed:

# RESTAURANT_TEMPLATE = {
#     'Shift': ['Breakfast', 'Lunch', 'Dinner', 'Late Night'],
#     'Day': ['Monday', 'Tuesday', 'Wednesday', 'Thursday'],
#     'Start_Time': ['6:00', '11:00', '17:00', '22:00'],
#     'End_Time': ['11:00', '17:00', '22:00', '2:00'],
#     'Job_Type': ['Cook', 'Server', 'Manager', 'Cleaner'],
#     'Required_People': [2, 3, 1, 1]
# }

# RETAIL_TEMPLATE = {
#     'Shift': ['Opening', 'Mid-Morning', 'Afternoon', 'Closing'],
#     'Day': ['Monday', 'Tuesday', 'Wednesday', 'Thursday'],
#     'Start_Time': ['9:00', '10:00', '14:00', '18:00'],
#     'End_Time': ['13:00', '14:00', '18:00', '21:00'],
#     'Job_Type': ['Cashier', 'Sales', 'Manager', 'Stock'],
#     'Required_People': [2, 2, 1, 1]
# }

# HEALTHCARE_TEMPLATE = {
#     'Shift': ['Day Shift', 'Evening Shift', 'Night Shift', 'Weekend'],
#     'Day': ['Monday', 'Tuesday', 'Wednesday', 'Saturday'],
#     'Start_Time': ['7:00', '15:00', '23:00', '7:00'],
#     'End_Time': ['15:00', '23:00', '7:00', '19:00'],
#     'Job_Type': ['Nurse', 'Doctor', 'Nurse', 'Technician'],
#     'Required_People': [3, 2, 2, 1]
# }

# Availability Template Configuration
AVAILABILITY_TEMPLATE_DATA = {
    'Name': ['Employee 1', 'Employee 2', 'Employee 3'],
    'Monday': ['9:00am-5:00pm', '8:00-16:00', 'Unavailable'],
    'Tuesday': ['9:00am-5:00pm', '10:00-18:00', '12:00-20:00'],
    'Wednesday': ['All day', '8:00-16:00', '12:00-20:00'],
    'Thursday': ['9:00am-5:00pm', 'Off', '12:00-20:00'],
    'Friday': ['9:00am-3:00pm', '8:00-16:00', '12:00-20:00'],
    'Saturday': ['Off', '10:00-14:00', '12:00-20:00'],
    'Sunday': ['Off', 'Off', '12:00-20:00']
}

# Time format preference
TIME_FORMAT_12_HOUR = True  # Set to False for 24-hour format

# Required columns for data processing
REQUIRED_AVAILABILITY_COLUMNS = ['Name']  # Days are added automatically if missing
REQUIRED_SHIFT_COLUMNS = ['Shift', 'Day', 'Start_Time', 'End_Time']
OPTIONAL_SHIFT_COLUMNS = ['Job_Type']

# Default values for optional columns
DEFAULT_JOB_TYPE = 'General'

# Valid days of the week
VALID_DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']

# Time format examples for user guidance
TIME_FORMAT_EXAMPLES = [
    '"9:00am-5:00pm" (12-hour format)',
    '"8:00-16:00" (24-hour format)',
    '"All day" or "Anytime" (available all day)',
    '"Off", "Unavailable", or leave blank (not available)'
]

# Shift column descriptions
SHIFT_COLUMN_DESCRIPTIONS = {
    'Shift': 'Name of the shift (e.g., "Opening", "Closing", "Weekend")',
    'Day': 'Day of the week (Monday, Tuesday, etc.)',
    'Start_Time': 'Start time in 24-hour format (8:00, 14:30) or 12-hour (8:00am, 2:30pm)',
    'End_Time': 'End time in same format as start time',
    'Job_Type': 'Type of job/role needed (optional, defaults to "General")'
}

# Availability column descriptions
AVAILABILITY_COLUMN_DESCRIPTIONS = {
    'Name': 'Employee name',
    'Monday-Sunday': 'Available time ranges for each day'
}

# Alternative format: Days as columns (like your uploaded file)
# This format is automatically detected when 'Job' and 'Position' columns are present
NEW_FORMAT_EXAMPLE = {
    'Job': ['FOH', 'BOH', 'Prep'],
    'Position': ['Leadership', 'Leadership', 'Team Member'],
    'Monday': ['6am - 3pm', '5:30am - 2:15pm', '8am - 11am'],
    'Tuesday': ['6am - 3pm', '5:30am - 2:15pm', '8am - 11am'],
    'Wednesday': ['6am - 3pm', '5:30am - 2:15pm', '8am - 11am'],
    'Thursday': ['6am - 3pm', '5:30am - 2:15pm', '8am - 11am'],
    'Friday': ['6am - 3pm', '5:30am - 2:15pm', '8am - 11am'],
    'Saturday': ['6am - 3pm', '5:30am - 2:15pm', '']
}

# Custom templates can be added here
# To use a custom template, change SHIFT_TEMPLATE_DATA to your desired template
# Example:
# SHIFT_TEMPLATE_DATA = RESTAURANT_TEMPLATE