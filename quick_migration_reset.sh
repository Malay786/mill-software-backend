#!/bin/bash

# Quick Migration Reset Script
# This script removes all migrations and recreates them

echo "🔄 Quick Migration Reset"
echo "========================"

# Activate virtual environment
source venv/bin/activate

# Remove all migration files except __init__.py
echo "🗑️  Removing migration files..."
find apps -path "*/migrations/*.py" -not -name "__init__.py" -delete
echo "✅ Migration files removed"

# Create fresh migrations
echo "📝 Creating fresh migrations..."
python manage.py makemigrations users
python manage.py makemigrations suppliers
python manage.py makemigrations products
python manage.py makemigrations purchase_orders
python manage.py makemigrations weight_bridge
python manage.py makemigrations ocr_processing
echo "✅ Fresh migrations created"

# Apply migrations
echo "🚀 Applying migrations..."
python manage.py migrate
echo "✅ Migrations applied"

# Create superuser (optional)
read -p "Do you want to create a superuser? (y/n): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    python manage.py createsuperuser
fi

echo "🎉 Migration reset completed!"

