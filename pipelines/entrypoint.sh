#!/bin/bash
# Startup command for the Azure App Service (Linux, Python). Shipped in the
# root of the deployment package by azure-pipelines.yml.
#
# 1. Installs the Microsoft ODBC driver if the image does not have it yet
# 2. Runs the database migrations when DB_MIGRATION_TRIGGER is true
# 3. Starts the API
set -euo pipefail

DB_DRIVER_PACKAGE="${DB_DRIVER_PACKAGE:-msodbcsql17}"

if ! odbcinst -q -d 2>/dev/null | grep -qi "ODBC Driver"; then
    echo "Installing $DB_DRIVER_PACKAGE"
    curl -sSL https://packages.microsoft.com/keys/microsoft.asc | apt-key add - >/dev/null
    curl -sSL "https://packages.microsoft.com/config/debian/$(. /etc/os-release && echo "$VERSION_ID")/prod.list" \
        > /etc/apt/sources.list.d/mssql-release.list
    apt-get update -qq
    ACCEPT_EULA=Y apt-get install -y -qq "$DB_DRIVER_PACKAGE" unixodbc
fi

if [ "$(echo "${DB_MIGRATION_TRIGGER:-false}" | tr '[:upper:]' '[:lower:]')" = "true" ]; then
    echo "Running database migrations"
    python -m alembic upgrade head
fi

exec python -m uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}" --proxy-headers
