# Agra Rollers Backend - Project Setup and Running Guide

## Overview

The Agra Rollers Backend is a Django REST API system designed for agricultural equipment and vehicle management. This guide provides comprehensive instructions for setting up and running the project in both development and production environments.

## Prerequisites

### System Requirements

- **Operating System**: Windows 10/11, macOS, or Linux
- **Python**: 3.8 or higher
- **PostgreSQL**: 12 or higher (for production)
- **Redis**: 6.0 or higher (for OCR caching)
- **Git**: For version control

### Software Installation

#### 1. Python Installation

**Windows:**
```bash
# Download from https://www.python.org/downloads/
# Or use winget
winget install Python.Python.3.11
```

**macOS:**
```bash
# Using Homebrew
brew install python@3.11

# Or download from https://www.python.org/downloads/
```

**Linux (Ubuntu/Debian):**
```bash
sudo apt update
sudo apt install python3.11 python3.11-venv python3.11-pip
```

#### 2. PostgreSQL Installation

**Windows:**
```bash
# Download from https://www.postgresql.org/download/windows/
# Or use winget
winget install PostgreSQL.PostgreSQL
```

**macOS:**
```bash
# Using Homebrew
brew install postgresql@14
brew services start postgresql@14
```

**Linux (Ubuntu/Debian):**
```bash
sudo apt update
sudo apt install postgresql postgresql-contrib
sudo systemctl start postgresql
sudo systemctl enable postgresql
```

#### 3. Redis Installation

**Windows:**
```bash
# Download from https://redis.io/download
# Or use WSL2 with Ubuntu
```

**macOS:**
```bash
# Using Homebrew
brew install redis
brew services start redis
```

**Linux (Ubuntu/Debian):**
```bash
sudo apt update
sudo apt install redis-server
sudo systemctl start redis-server
sudo systemctl enable redis-server
```

## Project Setup

### 1. Clone the Repository

```bash
git clone <repository-url>
cd agraroller_backend
```

### 2. Create Virtual Environment

**Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

**macOS/Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Environment Configuration

Create a `.env` file in the project root:

```bash
# Copy the example environment file
cp .env.example .env
```

Edit the `.env` file with your configuration:

```env
# Django Settings
SECRET_KEY=your-secret-key-here
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# Database Configuration
USE_SQLITE=True  # Set to False for PostgreSQL
DB_NAME=agraroller_db
DB_USER=postgres
DB_PASSWORD=your-db-password
DB_HOST=localhost
DB_PORT=5432

# Redis Configuration
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0
REDIS_PASSWORD=

# Gemini AI Configuration (for OCR)
GEMINI_API_KEY=your-gemini-api-key

# CORS Settings
CORS_ALLOWED_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
```

### 5. Database Setup

#### Option A: SQLite (Development)

For development, you can use SQLite which requires no additional setup:

```bash
# Make sure USE_SQLITE=True in your .env file
python manage.py makemigrations
python manage.py migrate
```

#### Option B: PostgreSQL (Production)

1. **Create Database:**
```bash
sudo -u postgres psql
CREATE DATABASE agraroller_db;
CREATE USER agraroller_user WITH PASSWORD 'your-password';
GRANT ALL PRIVILEGES ON DATABASE agraroller_db TO agraroller_user;
\q
```

2. **Update .env file:**
```env
USE_SQLITE=False
DB_NAME=agraroller_db
DB_USER=agraroller_user
DB_PASSWORD=your-password
DB_HOST=localhost
DB_PORT=5432
```

3. **Run Migrations:**
```bash
python manage.py makemigrations
python manage.py migrate
```

### 6. Create Superuser

```bash
python manage.py createsuperuser
```

Follow the prompts to create an admin user:
- Email: admin@example.com
- Name: Admin User
- Password: (enter a secure password)

### 7. Load Initial Data (Optional)

```bash
# Create sample data for testing
python manage.py loaddata initial_data.json
```

## Running the Project

### Development Server

#### 1. Start the Development Server

```bash
python manage.py runserver
```

The server will start at `http://127.0.0.1:8000/`

#### 2. Access the Application

- **Django Admin**: http://127.0.0.1:8000/admin/
- **API Base URL**: http://127.0.0.1:8000/api/v1/

#### 3. Test the API

```bash
# Test the API endpoints
curl -X GET http://127.0.0.1:8000/api/v1/users/ -H "Authorization: Bearer <your-token>"
```

### Production Server

#### 1. Install Gunicorn

```bash
pip install gunicorn
```

#### 2. Collect Static Files

```bash
python manage.py collectstatic
```

#### 3. Run with Gunicorn

```bash
gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 4
```

#### 4. Using Nginx (Recommended)

Create an Nginx configuration file:

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location /static/ {
        alias /path/to/agraroller_backend/staticfiles/;
    }

    location /media/ {
        alias /path/to/agraroller_backend/media/;
    }

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

## API Testing

### 1. Authentication

First, get a JWT token:

```bash
curl -X POST http://127.0.0.1:8000/api/v1/users/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "admin@example.com",
    "password": "your-password"
  }'
```

### 2. Test Endpoints

```bash
# Set your token
TOKEN="your-jwt-token-here"

# Test users endpoint
curl -X GET http://127.0.0.1:8000/api/v1/users/ \
  -H "Authorization: Bearer $TOKEN"

# Test suppliers endpoint
curl -X GET http://127.0.0.1:8000/api/v1/suppliers/ \
  -H "Authorization: Bearer $TOKEN"

# Test weight bridge entries
curl -X GET http://127.0.0.1:8000/api/v1/weight-bridge/api/entries/ \
  -H "Authorization: Bearer $TOKEN"
```

### 3. Using Postman

1. Import the API collection (if available)
2. Set the base URL: `http://127.0.0.1:8000/api/v1/`
3. Set up authentication using Bearer Token
4. Test the endpoints

## Development Workflow

### 1. Code Changes

```bash
# Make your code changes
# Test locally
python manage.py test

# Run linting
pip install flake8 black
flake8 .
black .
```

### 2. Database Changes

```bash
# Create new migrations
python manage.py makemigrations

# Apply migrations
python manage.py migrate

# Check migration status
python manage.py showmigrations
```

### 3. Testing

```bash
# Run all tests
python manage.py test

# Run specific app tests
python manage.py test apps.users
python manage.py test apps.weight_bridge

# Run with coverage
pip install coverage
coverage run --source='.' manage.py test
coverage report
```

## Troubleshooting

### Common Issues

#### 1. Database Connection Issues

**Error**: `connection to database failed`

**Solution**:
```bash
# Check PostgreSQL service
sudo systemctl status postgresql

# Check database credentials in .env
# Ensure database exists
sudo -u postgres psql -c "\l"
```

#### 2. Migration Issues

**Error**: `no such table`

**Solution**:
```bash
# Reset migrations (WARNING: This will delete data)
python manage.py migrate --fake-initial
python manage.py migrate

# Or recreate the database
python manage.py flush
```

#### 3. Redis Connection Issues

**Error**: `Redis connection failed`

**Solution**:
```bash
# Check Redis service
sudo systemctl status redis

# Test Redis connection
redis-cli ping
```

#### 4. Port Already in Use

**Error**: `port 8000 already in use`

**Solution**:
```bash
# Find process using port 8000
lsof -i :8000

# Kill the process
kill -9 <process-id>

# Or use a different port
python manage.py runserver 8001
```

#### 5. Permission Issues

**Error**: `permission denied`

**Solution**:
```bash
# Check file permissions
ls -la

# Fix permissions
chmod +x manage.py
chmod -R 755 staticfiles/
```

### Performance Issues

#### 1. Slow Database Queries

```bash
# Enable query logging
python manage.py shell
from django.db import connection
connection.queries_log = True
```

#### 2. Memory Issues

```bash
# Monitor memory usage
htop
# or
top

# Optimize Django settings
# Add caching
# Use database connection pooling
```

## Deployment

### 1. Production Checklist

- [ ] Set `DEBUG=False` in settings
- [ ] Configure production database
- [ ] Set up proper logging
- [ ] Configure static files
- [ ] Set up SSL/TLS certificates
- [ ] Configure backup strategy
- [ ] Set up monitoring

### 2. Docker Deployment

Create a `Dockerfile`:

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000"]
```

Create `docker-compose.yml`:

```yaml
version: '3.8'

services:
  web:
    build: .
    ports:
      - "8000:8000"
    environment:
      - DEBUG=False
    depends_on:
      - db
      - redis

  db:
    image: postgres:14
    environment:
      - POSTGRES_DB=agraroller_db
      - POSTGRES_USER=agraroller_user
      - POSTGRES_PASSWORD=your-password
    volumes:
      - postgres_data:/var/lib/postgresql/data

  redis:
    image: redis:6-alpine

volumes:
  postgres_data:
```

Run with Docker:

```bash
docker-compose up -d
```

### 3. Cloud Deployment

#### AWS Deployment

1. **EC2 Setup**:
```bash
# Launch EC2 instance
# Install dependencies
sudo apt update
sudo apt install python3-pip postgresql redis-server nginx

# Clone repository
git clone <repository-url>
cd agraroller_backend

# Setup virtual environment
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with production settings

# Run migrations
python manage.py migrate
python manage.py collectstatic

# Setup Gunicorn service
sudo nano /etc/systemd/system/agraroller.service
```

2. **Gunicorn Service**:
```ini
[Unit]
Description=Agra Rollers Backend
After=network.target

[Service]
User=ubuntu
Group=www-data
WorkingDirectory=/home/ubuntu/agraroller_backend
Environment="PATH=/home/ubuntu/agraroller_backend/venv/bin"
ExecStart=/home/ubuntu/agraroller_backend/venv/bin/gunicorn config.wsgi:application --bind 127.0.0.1:8000 --workers 4

[Install]
WantedBy=multi-user.target
```

3. **Start Services**:
```bash
sudo systemctl start agraroller
sudo systemctl enable agraroller
sudo systemctl start nginx
sudo systemctl enable nginx
```

## Monitoring and Maintenance

### 1. Logging

Configure logging in `settings.py`:

```python
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'file': {
            'level': 'INFO',
            'class': 'logging.FileHandler',
            'filename': 'logs/django.log',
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

### 2. Health Checks

Create a health check endpoint:

```python
# In views.py
from django.http import JsonResponse
from django.db import connection

def health_check(request):
    try:
        connection.ensure_connection()
        return JsonResponse({'status': 'healthy'})
    except Exception as e:
        return JsonResponse({'status': 'unhealthy', 'error': str(e)}, status=500)
```

### 3. Backup Strategy

```bash
# Database backup script
#!/bin/bash
DATE=$(date +%Y%m%d_%H%M%S)
pg_dump agraroller_db > backup_$DATE.sql
gzip backup_$DATE.sql

# Keep only last 30 days
find . -name "backup_*.sql.gz" -mtime +30 -delete
```

## Support and Documentation

### Additional Resources

- **API Documentation**: See `API_GUIDE.md`
- **Database Schema**: See `SCHEMA.md`
- **Django Documentation**: https://docs.djangoproject.com/
- **Django REST Framework**: https://www.django-rest-framework.org/

### Getting Help

1. Check the troubleshooting section above
2. Review the logs in `logs/django.log`
3. Check Django documentation
4. Contact the development team

### Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## Security Considerations

### 1. Environment Variables

- Never commit `.env` files to version control
- Use strong, unique passwords
- Rotate secrets regularly

### 2. Database Security

- Use strong database passwords
- Limit database access
- Enable SSL connections
- Regular security updates

### 3. API Security

- Use HTTPS in production
- Implement rate limiting
- Validate all inputs
- Use proper authentication

### 4. Server Security

- Keep systems updated
- Use firewall rules
- Monitor access logs
- Regular security audits
