# Team Scheduling Application

## Overview

This is a Streamlit-based team scheduling application that helps organizations create optimized work schedules for their teams. The application processes team availability data and shift requirements to generate balanced schedules while accounting for irregular events and various optimization priorities.

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### Frontend Architecture
- **Framework**: Streamlit - chosen for rapid prototyping and ease of deployment
- **Navigation**: Multi-page application with sidebar navigation
- **State Management**: Streamlit's session state for maintaining data across page interactions
- **Layout**: Wide layout configuration for better data visualization

### Backend Architecture
- **Core Components**: Modular Python classes handling distinct responsibilities
- **Data Processing**: Dedicated `DataProcessor` class for file validation and cleaning
- **Scheduling Logic**: `TeamScheduler` class implementing optimization algorithms
- **Utilities**: Helper functions for file operations and data export
- **Database Layer**: PostgreSQL database with SQLAlchemy ORM for persistent data storage

### Database Architecture
- **Database**: PostgreSQL with SQLAlchemy ORM
- **Models**: Teams, Employees, Availability, Shifts, Schedules, Assignments, Irregular Events
- **Features**: Persistent storage, team management, schedule history, data relationships

### Data Processing Pipeline
1. **File Upload**: Supports CSV and Excel formats
2. **Data Validation**: Ensures required columns and data integrity
3. **Data Cleaning**: Standardizes format and handles missing values
4. **Schedule Generation**: Applies optimization algorithms based on constraints

## Key Components

### DataProcessor (`data_processor.py`)
- **Purpose**: Handles all data ingestion and validation
- **Key Features**:
  - Supports multiple file formats (CSV, Excel)
  - Validates required columns for availability and shifts data
  - Cleans and standardizes data structure
  - Handles missing day columns gracefully

### TeamScheduler (`scheduler.py`)
- **Purpose**: Core scheduling logic and optimization
- **Key Features**:
  - Parses availability data into usable format
  - Manages job capabilities and constraints
  - Generates optimized schedules based on priorities
  - Handles irregular events and overtime allowances

### Utilities (`utils.py`)
- **Purpose**: Supporting functions for file operations and exports
- **Key Features**:
  - File format validation
  - CSV export functionality with statistics
  - Time formatting utilities

### Main Application (`app.py`)
- **Purpose**: User interface and application flow
- **Key Features**:
  - Multi-page navigation system
  - Session state management
  - File upload interfaces
  - Schedule visualization and export

## Data Flow

1. **Data Upload**: Users upload availability and shifts spreadsheets
2. **Data Validation**: Files are validated for format and required columns
3. **Data Processing**: Raw data is cleaned and standardized
4. **Event Management**: Irregular events are added to constraints
5. **Schedule Generation**: Optimization algorithms create balanced schedules
6. **Visualization**: Generated schedules are displayed in tabular format
7. **Export**: Schedules can be exported to CSV with statistics

## External Dependencies

### Core Libraries
- **Streamlit**: Web application framework
- **Pandas**: Data manipulation and analysis
- **NumPy**: Numerical computations
- **datetime**: Date and time handling
- **io**: File input/output operations

### File Format Support
- **CSV**: Standard comma-separated values
- **Excel**: Microsoft Excel format support via pandas

## Deployment Strategy

### Development Environment
- **Platform**: Designed for Replit deployment
- **Requirements**: Python environment with scientific computing libraries
- **Configuration**: Streamlit app configuration for wide layout

### Production Considerations
- **Scalability**: Single-user application suitable for small to medium teams
- **Data Storage**: Session-based storage (no persistent database)
- **File Handling**: In-memory processing of uploaded files

### Architectural Decisions

1. **Streamlit Choice**: Selected for rapid development and deployment without complex frontend requirements
2. **Modular Design**: Separated concerns into distinct classes for maintainability
3. **Session State**: Used for maintaining application state across page navigation
4. **File-based Input**: Chose spreadsheet uploads over database integration for simplicity
5. **In-memory Processing**: Avoided persistent storage to reduce complexity and deployment requirements

### Limitations and Trade-offs
- **Data Persistence**: PostgreSQL database provides persistent storage for teams, schedules, and data
- **Concurrency**: Multi-team support with database-backed persistence
- **Scalability**: Suitable for small to medium teams with database optimization
- **Real-time Updates**: Session-based updates within teams

## Recent Changes: Latest modifications with dates

### July 18, 2025
- **Implemented interactive rules management system**: Added comprehensive rules control panel with toggle switches for all 16 scheduling rules, organized into logical categories (Daily Limits, Time Rules, Workload Rules, Advanced Rules)
- **Added rules quick actions**: Users can now turn all rules on/off with single buttons or reset to defaults without file uploads
- **Enhanced scheduling rules structure**: Converted rules to include enabled/disabled states and descriptions, allowing granular control over which rules are enforced
- **Enhanced team management system**: Fixed team creation issues by adding dedicated create_team() and delete_team() methods to database manager, enabling users to work with multiple schedules easily
- **Improved team creation interface**: Added proper team management controls in sidebar with create/delete buttons, separate team name input, and better error handling
- **Fixed shift template upload errors**: Added comprehensive error handling for blank cell processing and "partially available5" errors with enhanced data validation
- **Implemented comprehensive data persistence**: Added PostgreSQL database integration with automatic loading of all team data, availability, shifts, and irregular events between sessions
- **Added data status monitoring**: Created real-time sidebar display showing current data status (number of people, shifts, events) for better user awareness
- **Enhanced time parsing error handling**: Fixed malformed time entry parsing to handle entries like '11a' (should be '11am') and '215pm' (should be '2:15pm') gracefully
- **Fixed job/position dropdown loading**: Updated database to properly store and load Job and Position data from uploaded files, enabling correct group selection in irregular events
- **Resolved schedule generation errors**: Fixed NaN and None value handling in data processing to prevent "float has no strip method" errors
- **Corrected irregular events scheduling logic**: Fixed critical bug where people with irregular events were being excluded from regular shift assignments - now people with "ignore rules" events can still receive regular shifts based on their position qualifications
- **Integrated irregular events into schedule generation**: Modified scheduler to include irregular events in the schedule while treating them as exceptions to normal rules
- **Enhanced schedule display**: Added clear visualization of irregular events within the schedule view with event summaries
- **Fixed Streamlit form state issues**: Resolved dropdown selection problems in irregular events page by moving selection logic outside form context
- **Added event exception handling**: Irregular events bypass normal scheduling rules like "only 1 shift per day" - they appear in the schedule but don't count against limits
- **Fixed position qualification enforcement**: Updated scheduler to properly check shift names for "Leadership" designation, preventing Team Members from being assigned to Leadership shifts
- **Resolved irregular events persistence**: Fixed database schema issue by adding missing `ignore_scheduling_rules` column, enabling proper event saving and loading between sessions
- **Implemented AM/PM time format**: Updated irregular events page to use user-friendly AM/PM time inputs instead of 24-hour format, with proper validation and error handling
- **Enhanced time conflict detection**: Improved scheduling logic to prevent double-booking by checking time overlaps between irregular events and regular shifts while maintaining proper time format compatibility
- **Added descriptive shift names**: Implemented clear shift descriptions in schedule display showing "FOH Leadership", "BOH Leadership", "Prep", etc. instead of generic shift names
- **Fixed irregular events display**: Resolved date comparison issues that prevented irregular events from appearing in schedule - now properly shows events with descriptions and AM/PM times
- **Enhanced schedule readability**: Combined irregular events and regular shifts are displayed together (e.g., "Offsite meeting (8:15 AM-9:15 AM); BOH Leadership (1:30 PM-9:00 PM)") for complete schedule visibility
- **Fixed critical availability rule enforcement**: Added proper time-based availability checking to prevent shift assignments outside workers' available time windows - resolved issue where Claudia was incorrectly assigned 2:00 PM-8:00 PM shift when her availability ended at 2:00 PM
- **Added template format support**: Enhanced shifts file processing to support new template format with shift names in first column and days as columns (e.g., "Prep", "BOH - Shift Leader", "FOH General") - automatically detects and processes both formats seamlessly

### July 31, 2025
- **Fixed upload speed issues completely**: Resolved slow uploads caused by malformed time entries like "11aam" and "215pm" in availability data that were causing parsing errors and timeouts
- **Enhanced time parsing robustness**: Updated time normalization to handle malformed entries, extra letters, and incorrectly formatted times (e.g., "215pm" → "2:15 PM")
- **Optimized database upload performance**: Fixed slow data upload by batching database operations instead of committing each individual employee separately, reducing database round trips from hundreds to just a few commits
- **Reduced upload time to under 5 seconds**: Upload time for 29 people reduced from timing out to approximately 4.8 seconds through combined time parsing fixes and database optimization

### July 25, 2025
- **Fixed database persistence issue**: Changed from manual "Save to Database" button to automatic saving when both availability and shifts files are uploaded, ensuring data persists between sessions without user having to remember to click save
- **Enhanced upload feedback**: Added clear database status section showing users when their data is successfully saved and will persist between app reloads
- **Improved user experience**: Users now get immediate confirmation that their data is stored permanently instead of wondering why data disappears on refresh
- **Fixed critical scheduling rule enforcement issues**: Resolved multiple problems causing scheduling rules to fail:
  - Fixed time parsing bug where AM/PM format times (like "9:00 AM") were not being parsed correctly - updated `_parse_time_to_minutes` function to handle both 12-hour AM/PM and 24-hour formats
  - Fixed max shifts per day rule violation where multiple shifts were being concatenated to same person - now properly enforces one shift per person per day when rule is set to 1
  - Enhanced minimum leadership shifts enforcement to respect existing assignments and avoid duplicate assignments
- **Simplified schedule output format**: Changed from confusing dual columns (Start/End) per day to single column per day format, making schedules more readable and eliminating unused empty columns
- **Added in-app custom rule creation**: Implemented interface to create new scheduling rules directly in the app without uploading files, including validation and rule management
- **Enhanced rules interface**: Added dedicated "Custom Rules" tab that appears when custom rules exist, with full control over custom rule values and deletion
- **Added rule validation**: Custom rule names must use only letters, numbers, and underscores; prevents duplicate rule names and protects default rules from deletion
- **Improved rules management**: Custom rules support integer, decimal, and boolean values with appropriate input controls and real-time updates
- **Fixed missing shift assignments**: Resolved critical position qualification bug where Team Leaders with abbreviated position "TL" weren't recognized as qualified for Leadership shifts, combined with improved fair distribution algorithm that ensures everyone gets at least one shift before anyone gets a second shift, completely eliminating the issue where most people were excluded from shifts
- **Enhanced file information display**: Upload data page now shows actual filenames, file contents viewer, and detailed data status instead of generic "data loaded" messages

### July 22, 2025
- **Added minimum leadership shifts rule**: Implemented new scheduling rule ensuring every leader (Director/Team Leader) gets at least 1 leadership shift per week
- **Enhanced schedule enforcement**: Added post-processing logic to automatically assign additional leadership shifts to leaders who haven't met the minimum requirement
- **Fixed rules management compatibility**: Implemented backward compatibility system to handle both old and new rule formats seamlessly during rule management operations
- **Updated interactive rules interface**: Added the new leadership rule to the Advanced Rules tab in the scheduling rules management interface
- **Improved rules conversion**: Added automatic format conversion that upgrades old rule structures to new format with enabled/disabled states and descriptions

### July 17, 2025
- **Fixed scheduling display issue**: Removed conflicting DataFrame styling that was preventing start times from displaying properly
- **Improved workload balancing**: Added randomization and assignment tracking to distribute shifts more evenly among team members
- **Enhanced time format support**: Added 12-hour AM/PM format conversion with configurable option in config.py
- **Added comprehensive scheduling rules system**: Created SchedulingRules class with support for:
  - Daily limits (max shifts per day, max hours per day)
  - Weekly limits (max weekly hours, max consecutive days)
  - Break requirements (minimum time between shifts)
  - Overtime thresholds and coverage requirements
  - File upload support for custom rules
- **Improved shifts file format support**: Enhanced data processor to handle user's specific format with Job/Position columns and days as columns containing time ranges
- **Removed Required_People constraint**: Simplified system to assign one person per shift as requested
- **Fixed time parsing**: Properly extracts and displays both start and end times in separate columns for easy copying to existing scheduling software
- **Enhanced irregular events system**: Added robust group-based event creation supporting:
  - Individual person selection
  - Job type groups (e.g., "all FOH staff")
  - Position groups (e.g., "all Directors", "all Team Leaders")
  - All staff events
  - Custom group selection
  - Better event management with filtering and summary statistics