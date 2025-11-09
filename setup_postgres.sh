#!/bin/bash

echo "Setting up PostgreSQL for Agra Rollers Backend..."

# Check if PostgreSQL is installed
if ! command -v psql &> /dev/null; then
    echo "PostgreSQL is not installed. Installing..."
    sudo apt-get update
    sudo apt-get install -y postgresql postgresql-contrib libpq-dev
fi

# Start PostgreSQL service
echo "Starting PostgreSQL service..."
sudo systemctl start postgresql
sudo systemctl enable postgresql

# Wait for PostgreSQL to be ready
echo "Waiting for PostgreSQL to be ready..."
sleep 2

# Create database and configure user
echo "Creating database and user..."
sudo -u postgres psql << EOSQL
-- Create database if it doesn't exist
SELECT 'CREATE DATABASE agraroller_db'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'agraroller_db')\gexec

-- Set password for postgres user (if not already set)
ALTER USER postgres WITH PASSWORD 'postgres';

-- Configure postgres role
ALTER ROLE postgres SET client_encoding TO 'utf8';
ALTER ROLE postgres SET default_transaction_isolation TO 'read committed';
ALTER ROLE postgres SET timezone TO 'UTC';

-- Grant privileges
GRANT ALL PRIVILEGES ON DATABASE agraroller_db TO postgres;
\q
EOSQL

echo ""
echo "PostgreSQL setup complete!"
echo "Database: agraroller_db"
echo "User: postgres"
echo "Password: postgres"
echo ""
echo "You can now run migrations with:"
echo "  ./venv/bin/python3 manage.py migrate"
