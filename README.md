# Agra Rollers Backend API

A Django REST API backend for the Agra Rollers business management system. This system manages users, suppliers, products, purchase orders, and weight bridge operations.

## Features

- **User Management**: Complete CRUD operations for users with role-based access control
- **Authentication**: JWT-based authentication system
- **Role-based Access**: Support for ADMIN, WEIGHT_OPERATOR, DATA_ENTRY, ACCOUNTANT, SUPERVISOR, and SUPPLIER roles
- **RESTful API**: Clean, documented REST API endpoints
- **Admin Interface**: Django admin interface for system management

## Technology Stack

- **Framework**: Django 4.2.7
- **API**: Django REST Framework 3.14.0
- **Database**: PostgreSQL (configurable)
- **Authentication**: JWT (Simple JWT)
- **Documentation**: Built-in API documentation
- **CORS**: Configured for frontend integration

## Quick Start

### 1. Prerequisites

- Python 3.8+
- PostgreSQL
- pip

### 2. Installation

```bash
# Clone the repository
cd agraroller_backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Environment Setup

Create a `.env` file in the root directory:

```env
# Django Settings
SECRET_KEY=your-secret-key-here
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# Database Configuration
DB_NAME=agraroller_db
DB_USER=postgres
DB_PASSWORD=your_password
DB_HOST=localhost
DB_PORT=5432
```

### 4. Database Setup

```bash
# Create and run migrations
python manage.py makemigrations
python manage.py migrate

# Create superuser
python manage.py createsuperuser
```

### 5. Run the Server

```bash
python manage.py runserver
```

The API will be available at `http://localhost:8000/`

## User API Endpoints

### Authentication

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/users/auth/login/` | Login and get JWT tokens |
| POST | `/api/v1/users/auth/refresh/` | Refresh JWT access token |

### User Management

| Method | Endpoint | Description | Permission |
|--------|----------|-------------|------------|
| GET | `/api/v1/users/` | List all users | Admin only |
| GET | `/api/v1/users/profile/` | Get current user profile | Authenticated |
| POST | `/api/v1/users/` | Create new user | Admin only |
| GET | `/api/v1/users/{user_id}/` | Get user details | Admin only |
| PUT | `/api/v1/users/{user_id}/` | Update user (full) | Admin only |
| PATCH | `/api/v1/users/{user_id}/` | Update user (partial) | Admin only |
| DELETE | `/api/v1/users/{user_id}/` | Delete user (soft delete) | Admin only |

### User Actions

| Method | Endpoint | Description | Permission |
|--------|----------|-------------|------------|
| POST | `/api/v1/users/{user_id}/change-password/` | Change user password | Admin or self |
| POST | `/api/v1/users/{user_id}/activate/` | Activate user account | Admin only |
| POST | `/api/v1/users/{user_id}/deactivate/` | Deactivate user account | Admin only |

## API Usage Examples

### 1. Login

```bash
curl -X POST http://localhost:8000/api/v1/users/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "admin@example.com",
    "password": "your_password"
  }'
```

Response:
```json
{
  "access": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
  "refresh": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9..."
}
```

### 2. Create User

```bash
curl -X POST http://localhost:8000/api/v1/users/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "John Doe",
    "email": "john@example.com",
    "phone": "+1234567890",
    "role": "DATA_ENTRY",
    "password": "secure_password123",
    "password_confirm": "secure_password123"
  }'
```

### 3. List Users

```bash
curl -X GET http://localhost:8000/api/v1/users/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

### 4. Get Current User Profile

```bash
curl -X GET http://localhost:8000/api/v1/users/profile/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

Response:
```json
{
  "success": true,
  "data": {
    "user_id": "uuid",
    "name": "John Doe",
    "email": "john@example.com",
    "phone": "+919876543210",
    "is_active": true,
    "created_at": "2024-01-15T10:30:00Z",
    "updated_at": "2024-01-15T10:30:00Z"
  }
}
```

**Note:** Role field is excluded for security reasons.

### 5. Update User

```bash
curl -X PATCH http://localhost:8000/api/v1/users/{user_id}/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "John Smith",
    "phone": "+1234567891"
  }'
```

### 6. Change Password

```bash
curl -X POST http://localhost:8000/api/v1/users/{user_id}/change-password/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "old_password": "current_password",
    "new_password": "new_secure_password123",
    "new_password_confirm": "new_secure_password123"
  }'
```

## User Schema

```json
{
  "user_id": "uuid",
  "name": "string (max 100 chars)",
  "email": "email (unique)",
  "phone": "string (max 20 chars)",
  "role": "enum (ADMIN, WEIGHT_OPERATOR, DATA_ENTRY, ACCOUNTANT, SUPERVISOR, SUPPLIER)",
  "is_active": "boolean",
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

## User Roles

- **ADMIN**: Full system access, can manage all users and operations
- **WEIGHT_OPERATOR**: Manages weight bridge operations
- **DATA_ENTRY**: Handles data entry tasks
- **ACCOUNTANT**: Manages financial aspects
- **SUPERVISOR**: Supervises operations
- **SUPPLIER**: External supplier access

## Error Handling

The API returns standard HTTP status codes:

- `200 OK`: Success
- `201 Created`: Resource created successfully
- `400 Bad Request`: Invalid request data
- `401 Unauthorized`: Authentication required
- `403 Forbidden`: Insufficient permissions
- `404 Not Found`: Resource not found
- `500 Internal Server Error`: Server error

Error responses include detailed messages:

```json
{
  "detail": "Error description",
  "field_errors": {
    "field_name": ["Field-specific error message"]
  }
}
```

## Filtering and Search

The users API supports:

- **Filtering**: `?role=ADMIN&is_active=true`
- **Search**: `?search=john` (searches name, email, phone)
- **Ordering**: `?ordering=-created_at` (newest first)
- **Pagination**: Automatic pagination with 20 items per page

Example:
```bash
curl "http://localhost:8000/api/v1/users/?role=ADMIN&search=john&ordering=-created_at"
```

## Admin Interface

Access the Django admin at `http://localhost:8000/admin/` with your superuser credentials.

## Database Schema

The User model follows the provided schema:

| Column | Type | Notes |
|--------|------|-------|
| user_id (PK) | UUID | Primary Key |
| name | VARCHAR(100) | Full name |
| email | VARCHAR(100) | Unique Index |
| phone | VARCHAR(20) | Indexed |
| password_hash | VARCHAR(255) | Encrypted |
| role | ENUM | User role |
| created_at | TIMESTAMP | Indexed |

## Next Steps

This implementation provides a complete User management system. The next phase would involve implementing:

1. **Suppliers Management**: Complete supplier CRUD operations
2. **Products Management**: Product catalog management
3. **Purchase Orders**: Order management system
4. **Weight Bridge**: Weight measurement tracking
5. **Deductions**: Financial deductions management

## Development

### Running Tests

```bash
python manage.py test
```

### Creating Migrations

```bash
python manage.py makemigrations
python manage.py migrate
```

### Collecting Static Files

```bash
python manage.py collectstatic
```