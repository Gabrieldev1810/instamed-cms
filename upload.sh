#!/bin/bash
# InstaMed CMS - Upload Script
# Run this from your local machine to upload files to VPS

# Configuration
VPS_IP="YOUR_VPS_IP"
VPS_USER="root"
REMOTE_PATH="/var/www/instamed-cms"
LOCAL_PATH="."

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
NC='\033[0m'

print_status() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if we have the required parameters
if [ "$VPS_IP" = "YOUR_VPS_IP" ]; then
    print_error "Please edit this script and set your VPS_IP"
    exit 1
fi

print_status "Starting upload to VPS..."

# Upload main application files
print_status "Uploading application files..."
rsync -avz --progress \
    --exclude 'node_modules/' \
    --exclude '*.log' \
    --exclude '.git/' \
    --exclude 'dist/' \
    --exclude 'build/' \
    --exclude '__pycache__/' \
    --exclude '*.pyc' \
    --exclude '.env.local' \
    ./ ${VPS_USER}@${VPS_IP}:${REMOTE_PATH}/

# Upload environment file separately (if it exists)
if [ -f ".env" ]; then
    print_status "Uploading environment file..."
    scp .env ${VPS_USER}@${VPS_IP}:${REMOTE_PATH}/.env
fi

# Upload database schema
if [ -f "database_schema.sql" ]; then
    print_status "Uploading database schema..."
    scp database_schema.sql ${VPS_USER}@${VPS_IP}:${REMOTE_PATH}/database_schema.sql
fi

# Set permissions on VPS
print_status "Setting permissions on VPS..."
ssh ${VPS_USER}@${VPS_IP} "
    chown -R www-data:www-data ${REMOTE_PATH}/frontend/
    chown -R ${VPS_USER}:${VPS_USER} ${REMOTE_PATH}/
    chmod +x ${REMOTE_PATH}/deploy.sh
    chmod 755 ${REMOTE_PATH}/cms/api-server/simple_main.py
"

print_status "✅ Upload completed successfully!"
echo ""
echo "Next steps to run on your VPS:"
echo "1. ssh ${VPS_USER}@${VPS_IP}"
echo "2. cd ${REMOTE_PATH}"
echo "3. ./deploy.sh"
echo "4. Import database: mysql -u instamed_user -p instamed_ai < database_schema.sql"
echo "5. Build frontend and start services"