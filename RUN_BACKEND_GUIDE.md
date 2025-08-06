# 🚀 Agra Rollers Backend - Setup & Run Guide

## 📋 Table of Contents
1. [Prerequisites](#prerequisites)
2. [Initial Setup](#initial-setup)
3. [Database Configuration](#database-configuration)
4. [Running the Backend](#running-the-backend)
5. [API Testing](#api-testing)
6. [Troubleshooting](#troubleshooting)
7. [Production Deployment](#production-deployment)

---

## 📦 Prerequisites

### System Requirements
- **Python**: 3.8+ (recommended: 3.9 or 3.10)
- **PostgreSQL**: 12+ (optional - can use SQLite for development)
- **Git**: For version control
- **Virtual Environment**: `venv` or `virtualenv`

### Windows-Specific Tools
- **PowerShell**: For running test scripts
- **Visual Studio Build Tools**: For some Python packages (if needed)

---

## 🛠 Initial Setup

### 1. Clone & Navigate to Project
```bash
git clone <repository-url>
cd agraroller_backend
```

### 2. Create Virtual Environment
```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate

# On macOS/Linux:
source venv/bin/activate
```

### 3. Install Dependencies
```bash
# Upgrade pip first
pip install --upgrade pip

# Install core dependencies
pip install Django==4.2.7
pip install djangorestframework==3.14.0
pip install djangorestframework-simplejwt==5.3.0
pip install python-decouple==3.8
pip install django-filter==23.3

# Install database drivers
pip install psycopg2-binary==2.9.7  # For PostgreSQL
# SQLite is included with Python

# Install additional packages
pip install Pillow==10.0.1
pip install setuptools

# Or install all at once (if requirements.txt is working)
pip install -r requirements.txt
```

---

## 🗄 Database Configuration

### Option 1: SQLite (Recommended for Development)

Create `.env` file in project root:
```env
# Django Settings
SECRET_KEY=your-secret-key-here-make-it-long-and-random
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# Database - SQLite
USE_SQLITE=True

# Optional PostgreSQL settings (not used when USE_SQLITE=True)
DB_NAME=agraroller_db
DB_USER=postgres
DB_PASSWORD=your_password
DB_HOST=localhost
DB_PORT=5432
```

### Option 2: PostgreSQL (Production/Advanced Development)

1. **Install PostgreSQL** (if not already installed)
2. **Create Database**:
   ```sql
   CREATE DATABASE agraroller_db;
   CREATE USER agraroller_user WITH PASSWORD 'your_password';
   GRANT ALL PRIVILEGES ON DATABASE agraroller_db TO agraroller_user;
   ```

3. **Update `.env` file**:
   ```env
   # Django Settings
   SECRET_KEY=your-secret-key-here-make-it-long-and-random
   DEBUG=True
   ALLOWED_HOSTS=localhost,127.0.0.1

   # Database - PostgreSQL
   USE_SQLITE=False
   DB_NAME=agraroller_db
   DB_USER=agraroller_user
   DB_PASSWORD=your_password
   DB_HOST=localhost
   DB_PORT=5432
   ```

---

## 🚀 Running the Backend

### 1. Apply Database Migrations
```bash
# Make sure virtual environment is activated
venv\Scripts\activate  # Windows
# source venv/bin/activate  # macOS/Linux

# Run migrations
python manage.py makemigrations
python manage.py migrate
```

### 2. Create Superuser (Admin)
```bash
python manage.py createsuperuser
```
Follow prompts to create admin user:
- **Email**: admin@agrarollers.com
- **Name**: Admin User
- **Password**: (choose secure password)

### 3. Start Development Server
```bash
# Start server on default port (8000)
python manage.py runserver

# Or specify custom host/port
python manage.py runserver 127.0.0.1:8000
```

### 4. Verify Server is Running
Open browser and visit:
- **API Root**: http://localhost:8000/api/v1/
- **Admin Panel**: http://localhost:8000/admin/

---

## 🧪 API Testing

### Method 1: Using PowerShell (Windows)

Create `test_api.ps1`:
```powershell
# Test script to verify API functionality
$baseUrl = "http://localhost:8000/api/v1"

# Test login
$loginData = @{
    email = "admin@agrarollers.com"
    password = "your_password"
} | ConvertTo-Json

Write-Host "Testing login..." -ForegroundColor Yellow
$loginResponse = Invoke-RestMethod -Uri "$baseUrl/users/auth/login/" -Method POST -Body $loginData -ContentType "application/json"
$token = $loginResponse.access

Write-Host "Login successful! Token received." -ForegroundColor Green

# Set headers for authenticated requests
$headers = @{
    "Authorization" = "Bearer $token"
    "Content-Type" = "application/json"
}

# Test endpoints
Write-Host "`nTesting endpoints..." -ForegroundColor Yellow

# Test users
$users = Invoke-RestMethod -Uri "$baseUrl/users/" -Headers $headers
Write-Host "Users endpoint: OK ($($users.data.count) users)" -ForegroundColor Green

# Test suppliers
$suppliers = Invoke-RestMethod -Uri "$baseUrl/suppliers/" -Headers $headers
Write-Host "Suppliers endpoint: OK ($($suppliers.data.count) suppliers)" -ForegroundColor Green

# Test products
$products = Invoke-RestMethod -Uri "$baseUrl/products/" -Headers $headers
Write-Host "Products endpoint: OK ($($products.data.count) products)" -ForegroundColor Green

# Test purchase orders
$pos = Invoke-RestMethod -Uri "$baseUrl/purchase-orders/" -Headers $headers
Write-Host "Purchase Orders endpoint: OK ($($pos.data.count) POs)" -ForegroundColor Green

Write-Host "`nAll tests passed! 🎉" -ForegroundColor Green
```

Run the test:
```bash
powershell -ExecutionPolicy Bypass -File test_api.ps1
```

### Method 2: Using cURL (Cross-platform)

```bash
# Login
curl -X POST http://localhost:8000/api/v1/users/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@agrarollers.com","password":"your_password"}'

# Use the returned token for other requests
curl -X GET http://localhost:8000/api/v1/users/ \
  -H "Authorization: Bearer YOUR_TOKEN_HERE"
```

### Method 3: Using Django Admin
1. Visit: http://localhost:8000/admin/
2. Login with superuser credentials
3. Browse and manage data through admin interface

---

## 🔧 Troubleshooting

### Common Issues & Solutions

#### 1. **ModuleNotFoundError: No module named 'django'**
```bash
# Solution: Activate virtual environment
venv\Scripts\activate  # Windows
source venv/bin/activate  # macOS/Linux
```

#### 2. **Database Connection Errors**
```bash
# For PostgreSQL issues, try SQLite instead
# Set USE_SQLITE=True in .env file

# Or check PostgreSQL service is running
# Windows: services.msc -> PostgreSQL
# macOS: brew services start postgresql
# Linux: sudo systemctl start postgresql
```

#### 3. **Migration Errors**
```bash
# Reset migrations (development only!)
rm -rf apps/*/migrations/0*.py  # macOS/Linux
# Or manually delete migration files in Windows

python manage.py makemigrations
python manage.py migrate
```

#### 4. **Port Already in Use**
```bash
# Kill process using port 8000
# Windows:
netstat -ano | findstr :8000
taskkill /PID <PID_NUMBER> /F

# macOS/Linux:
lsof -ti:8000 | xargs kill -9

# Or use different port
python manage.py runserver 8001
```

#### 5. **JWT Token Issues**
- Check if `USER_ID_FIELD` is set to `'user_id'` in settings
- Verify custom User model is properly configured
- Clear browser cache/cookies

#### 6. **Package Installation Errors**
```bash
# Update pip and setuptools
pip install --upgrade pip setuptools

# Install packages individually
pip install Django==4.2.7
pip install djangorestframework==3.14.0
# ... etc
```

---

## 🌐 Production Deployment

### Environment Configuration
Create production `.env`:
```env
SECRET_KEY=your-very-long-random-secret-key-for-production
DEBUG=False
ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com,your-server-ip

# Production Database
USE_SQLITE=False
DB_NAME=agraroller_prod
DB_USER=agraroller_prod_user
DB_PASSWORD=very-secure-password
DB_HOST=localhost
DB_PORT=5432
```

### Using Gunicorn (WSGI Server)
```bash
# Install gunicorn
pip install gunicorn

# Run with gunicorn
gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 3
```

### Using Docker (Optional)
Create `Dockerfile`:
```dockerfile
FROM python:3.10
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000"]
```

### Static Files (Production)
```bash
# Collect static files
python manage.py collectstatic --noinput

# Serve with nginx or similar web server
```

---

## 📊 Monitoring & Logs

### Development Logs
```bash
# Run server with verbose logging
python manage.py runserver --verbosity=2

# View Django logs in console
```

### Production Logs
```python
# Add to settings.py for production
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'file': {
            'level': 'INFO',
            'class': 'logging.FileHandler',
            'filename': 'django.log',
        },
    },
    'loggers': {
        'django': {
            'handlers': ['file'],
            'level': 'INFO',
            'propagate': True,
        },
    },
}
```

---

## 🎯 Quick Start Summary

For immediate setup and testing:

```bash
# 1. Setup
git clone <repo>
cd agraroller_backend
python -m venv venv
venv\Scripts\activate
pip install Django djangorestframework djangorestframework-simplejwt python-decouple django-filter

# 2. Configure
# Create .env with USE_SQLITE=True

# 3. Initialize
python manage.py migrate
python manage.py createsuperuser

# 4. Run
python manage.py runserver

# 5. Test
# Visit http://localhost:8000/api/v1/
```

---

## 📞 Support

### Useful Commands
```bash
# Check Django version
python -m django --version

# Check installed packages
pip list

# Check server status
curl http://localhost:8000/api/v1/

# Access Django shell
python manage.py shell
```

### API Endpoints Quick Reference
- **Authentication**: `/api/v1/users/auth/login/`
- **Users**: `/api/v1/users/`
- **Suppliers**: `/api/v1/suppliers/`
- **Products**: `/api/v1/products/`
- **Purchase Orders**: `/api/v1/purchase-orders/`
- **Order Items**: `/api/v1/order-items/`

### Documentation Files
- **API Documentation**: `API_DOCUMENTATION.md`
- **REST Endpoints**: `REST_ENDPOINTS.md`
- **This Guide**: `RUN_BACKEND_GUIDE.md`

---

**🎉 Your Agra Rollers backend is now ready to roll!**