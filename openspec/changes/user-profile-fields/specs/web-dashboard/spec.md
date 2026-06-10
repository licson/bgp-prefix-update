## MODIFIED Requirements

### Requirement: Multi-User Authentication
The system SHALL support multi-user authentication with local user accounts stored in the database, using bcrypt-hashed passwords and JWT session tokens. Each user record SHALL include an optional full name and email address.

#### Scenario: User login
- **WHEN** a user submits valid username and password
- **THEN** the system SHALL verify the bcrypt hash
- **AND** issue a JWT token for the session
- **AND** log the login event in the audit log

#### Scenario: Invalid login attempt
- **WHEN** a user submits an incorrect password
- **THEN** the system SHALL reject the login attempt
- **AND** log the failed login event in the audit log

#### Scenario: View user profile including full name and email
- **WHEN** a user navigates to their profile
- **THEN** the system SHALL display their username, full name, email, and role
- **AND** allow them to edit their full name and email

## ADDED Requirements

### Requirement: User Profile with Full Name and Email
Users SHALL have optional `full_name` and `email` fields stored in the database.

#### Scenario: Create user with full name and email
- **WHEN** an admin creates a new user with full name "Jane Doe" and email "jane@example.com"
- **THEN** the system SHALL store the full name and email in the user record
- **AND** return them in the API response

#### Scenario: Update user profile
- **WHEN** a user updates their full name via the profile page
- **THEN** the system SHALL update the user record
- **AND** return the updated full name in subsequent API calls

#### Scenario: User fields in management table
- **WHEN** an admin views the user management page
- **THEN** the table SHALL display Username, Full Name, Email, Role, and Created At columns