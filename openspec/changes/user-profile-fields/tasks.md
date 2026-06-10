## 1. Database: Add Full Name and Email Columns

- [x] 1.1 Add `full_name` (text, nullable) and `email` (text, nullable) columns to the users SQLAlchemy model in `db/tables.py`
- [x] 1.2 Generate and run Alembic migration for the new columns
- [x] 1.3 Add columns to the database initialization SQL if applicable

## 2. Backend: User Profile API Updates

- [x] 2.1 Update `POST /api/users` to accept optional `full_name` and `email` fields
- [x] 2.2 Add `PUT /api/users/{id}` endpoint for updating user fields (full_name, email, role)
- [x] 2.3 Update `GET /api/users` and `GET /api/auth/me` to return `full_name` and `email`
- [x] 2.4 Add `PUT /api/auth/me` endpoint for users to update their own full_name and email
- [x] 2.5 Add basic email format validation to the API layer

## 3. Frontend: User Management and Profile UI

- [x] 3.1 Add Full Name and Email columns to the user management table on Users.tsx
- [x] 3.2 Add Full Name and Email fields to the Add User dialog
- [x] 3.3 Add Edit User dialog or inline editing for Full Name and Email
- [x] 3.4 Add user profile section (e.g., in the AppBar user menu) showing full_name, email, role
- [x] 3.5 Allow users to edit their own full_name and email from the profile section

## 4. Verification

- [ ] 4.1 Verify new users can be created with full name and email (requires running app)
- [ ] 4.2 Verify full name and email are displayed in the user management table (requires running app)
- [ ] 4.3 Verify users can update their own profile (requires running app)
- [ ] 4.4 Verify existing users (NULL fields) are handled gracefully (requires running app)