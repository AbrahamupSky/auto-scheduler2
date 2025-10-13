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
- **Models**: Users, UserTeams, Sessions, Teams, Employees, Availability, Shifts, Schedules, Assignments, Irregular Events.
- **Features**: Persistent storage, team management, schedule history, data relationships, user authentication, team-based access control.
- **Security**: Encrypted database connections (SSL), salted password hashing (PBKDF2), token-based session management.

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
- **Automated Data Persistence**: Automatic saving of data to the database upon file uploads with proper user authentication.
- **Authentication System**: Secure user authentication with password hashing, session management, and role-based access control.
- **Team Ownership**: Team-based data isolation ensures users only access their own teams' data.
- **Orphaned Team Recovery**: Users can claim teams created before authentication was added to regain access to historical data.

## Authentication & Data Persistence

### User Authentication
- **Login/Signup**: Secure user registration and authentication system.
- **Password Security**: Salted PBKDF2-HMAC (SHA-256, 100k iterations) password hashing.
- **Session Management**: Token-based sessions with 7-day expiry and automatic validation.
- **Access Control**: Role-based permissions (Owner, Admin, Member) for team operations.

### Data Persistence Workflow
1. **Login**: Users authenticate and receive a secure session token.
2. **Team Selection**: Users select or create a team (automatically loads saved data).
3. **File Upload**: Upload availability and shift files (automatically saved to database).
4. **Schedule Generation**: Create schedules with all data persisted between sessions.
5. **Logout**: Session ends, but all data remains saved to user's teams.

### Orphaned Team Recovery
- Teams created before authentication can be claimed by users.
- Expandable "Old Teams Available to Claim" section appears when orphaned teams exist.
- Click "Claim" to take ownership and access historical team data.

## External Dependencies

### Core Libraries
- **Streamlit**: Web application framework.
- **Pandas**: Data manipulation and analysis.
- **NumPy**: Numerical computations.
- **datetime**: Date and time handling.
- **io**: File input/output operations.
- **SQLAlchemy**: ORM for database interaction.
- **hashlib**: Secure password hashing.
- **secrets**: Cryptographically strong random token generation.

### File Format Support
- **CSV**: Standard comma-separated values.
- **Excel**: Microsoft Excel format support via pandas.

### Database
- **PostgreSQL**: Relational database system.