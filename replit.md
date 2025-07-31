# Team Scheduling Application

## Overview
This Streamlit-based application optimizes work schedules for teams by processing availability and shift requirements. It generates balanced schedules, accounts for irregular events, and incorporates various optimization priorities. The project aims to provide organizations with an efficient tool for team scheduling, enhancing operational efficiency and resource allocation.

## User Preferences
Preferred communication style: Simple, everyday language.

## System Architecture

### Frontend
- **Framework**: Streamlit for rapid prototyping and deployment.
- **Navigation**: Multi-page application with sidebar navigation.
- **State Management**: Streamlit's session state.
- **Layout**: Wide layout for data visualization.

### Backend
- **Core Components**: Modular Python classes for distinct responsibilities.
- **Data Processing**: Dedicated `DataProcessor` class for validation and cleaning.
- **Scheduling Logic**: `TeamScheduler` class implementing optimization algorithms.
- **Utilities**: Helper functions for file operations and data export.

### Database
- **Database**: PostgreSQL with SQLAlchemy ORM for persistent data storage.
- **Models**: Teams, Employees, Availability, Shifts, Schedules, Assignments, Irregular Events.
- **Features**: Persistent storage, team management, schedule history, data relationships.

### Data Processing Pipeline
1. **File Upload**: Supports CSV and Excel.
2. **Data Validation**: Ensures required columns and data integrity.
3. **Data Cleaning**: Standardizes format and handles missing values.
4. **Schedule Generation**: Applies optimization algorithms based on constraints.

### Key Architectural Decisions
- **Streamlit Choice**: Selected for rapid development and deployment without complex frontend requirements.
- **Modular Design**: Separated concerns into distinct classes for maintainability.
- **Session State**: Used for maintaining application state across page navigation.
- **Database Integration**: PostgreSQL for persistent storage and multi-team support.
- **In-app Rule Creation**: Implemented interface for creating and managing custom scheduling rules directly within the application.
- **Time Parsing Robustness**: Enhanced time parsing to handle malformed entries and various time formats (12-hour AM/PM and 24-hour).
- **Automated Data Persistence**: Automatic saving of data to the database upon file uploads.

## External Dependencies

### Core Libraries
- **Streamlit**: Web application framework.
- **Pandas**: Data manipulation and analysis.
- **NumPy**: Numerical computations.
- **datetime**: Date and time handling.
- **io**: File input/output operations.
- **SQLAlchemy**: ORM for database interaction.

### File Format Support
- **CSV**: Standard comma-separated values.
- **Excel**: Microsoft Excel format support via pandas.

### Database
- **PostgreSQL**: Relational database system.