#!/bin/bash
# InstaMed CMS - Quick Deploy Script for VPS
# Run this script on your VPS server

set -e  # Exit on any error

echo "🚀 Starting InstaMed CMS Deployment..."

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if running as root
if [[ $EUID -eq 0 ]]; then
   print_warning "Running as root. Consider creating a non-root user for better security."
fi

# Update system
print_status "Updating system packages..."
apt update && apt upgrade -y

# Install dependencies
print_status "Installing system dependencies..."
apt install -y curl wget git nginx certbot python3-certbot-nginx python3 python3-pip python3-venv mysql-server

# Install Node.js
print_status "Installing Node.js..."
curl -fsSL https://deb.nodesource.com/setup_18.x | bash -
apt install -y nodejs

# Install PM2
print_status "Installing PM2..."
npm install -g pm2

# Secure MySQL
print_status "Please secure your MySQL installation..."
mysql_secure_installation

# Get user input for configuration
echo ""
echo "📝 Please provide the following information:"
read -p "Enter your domain name (or press Enter for IP access): " DOMAIN_NAME
read -p "Enter database password for 'instamed_user': " DB_PASSWORD
read -p "Enter your email for SSL certificate (optional): " SSL_EMAIL

# Set defaults
if [ -z "$DOMAIN_NAME" ]; then
    DOMAIN_NAME="_"  # Default server block
fi

# Create application directory
print_status "Creating application directory..."
mkdir -p /var/www/instamed-cms
chown -R $USER:$USER /var/www/instamed-cms
cd /var/www/instamed-cms
mkdir -p backend frontend logs static

# Setup database
print_status "Setting up database..."
mysql -e "CREATE DATABASE IF NOT EXISTS instamed_ai;"
mysql -e "CREATE USER IF NOT EXISTS 'instamed_user'@'localhost' IDENTIFIED BY '$DB_PASSWORD';"
mysql -e "GRANT ALL PRIVILEGES ON instamed_ai.* TO 'instamed_user'@'localhost';"
mysql -e "FLUSH PRIVILEGES;"

# Create environment file
print_status "Creating environment configuration..."
cat > .env << EOF
# Database Configuration
DB_TYPE=mysql
DB_HOST_MYSQL=localhost
DB_PORT_MYSQL=3306
DB_NAME_MYSQL=instamed_ai
DB_USER_MYSQL=instamed_user
DB_PASSWORD_MYSQL=$DB_PASSWORD

# JWT Configuration
JWT_SECRET_KEY=cf0349f3f0c8176b92d3887f7a203812ae208388399361494ea6dfaa5d7c3b6d
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_HOURS=24

# Application Settings
DEBUG=False
HOST=0.0.0.0
PORT=8001
EOF

# Setup Python virtual environment
print_status "Setting up Python environment..."
python3 -m venv venv
source venv/bin/activate

# Install Python packages
print_status "Installing Python dependencies..."
pip install fastapi uvicorn python-dotenv mysql-connector-python PyJWT python-multipart

# Create basic backend server script
print_status "Creating backend server script..."
cat > start_backend.py << 'EOF'
import uvicorn
import os
from dotenv import load_dotenv

load_dotenv()

if __name__ == "__main__":
    uvicorn.run(
        "simple_main:app",
        host="127.0.0.1",
        port=8001,
        reload=False,
        workers=2,
        access_log=True,
        log_level="info"
    )
EOF

# Setup PM2 configuration
print_status "Setting up PM2 configuration..."
cat > ecosystem.config.js << EOF
module.exports = {
  apps: [{
    name: 'instamed-cms-backend',
    script: 'start_backend.py',
    interpreter: '/var/www/instamed-cms/venv/bin/python',
    cwd: '/var/www/instamed-cms',
    instances: 1,
    exec_mode: 'fork',
    watch: false,
    max_memory_restart: '1G',
    env: {
      NODE_ENV: 'production'
    },
    error_file: '/var/www/instamed-cms/logs/err.log',
    out_file: '/var/www/instamed-cms/logs/out.log',
    log_file: '/var/www/instamed-cms/logs/combined.log',
    time: true
  }]
};
EOF

# Configure Nginx
print_status "Configuring Nginx..."
cat > /etc/nginx/sites-available/instamed-cms << EOF
server {
    listen 80;
    server_name $DOMAIN_NAME;
    
    root /var/www/instamed-cms/frontend;
    index index.html;

    location / {
        try_files \$uri \$uri/ /index.html;
        
        add_header 'Access-Control-Allow-Origin' '*' always;
        add_header 'Access-Control-Allow-Methods' 'GET, POST, PUT, DELETE, OPTIONS' always;
        add_header 'Access-Control-Allow-Headers' 'Accept, Authorization, Cache-Control, Content-Type, DNT, If-Modified-Since, Keep-Alive, Origin, User-Agent, X-Requested-With' always;
    }

    location /api/ {
        proxy_pass http://127.0.0.1:8001/api/;
        proxy_http_version 1.1;
        proxy_set_header Upgrade \$http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
        proxy_cache_bypass \$http_upgrade;
        proxy_read_timeout 86400;
    }

    location /static/ {
        alias /var/www/instamed-cms/static/;
        expires 1M;
        add_header Cache-Control "public, immutable";
    }

    gzip on;
    gzip_vary on;
    gzip_min_length 1024;
    gzip_comp_level 6;
    gzip_types application/javascript application/json text/css text/plain text/xml application/xml application/xml+rss text/javascript;
}
EOF

# Enable site
ln -sf /etc/nginx/sites-available/instamed-cms /etc/nginx/sites-enabled/
rm -f /etc/nginx/sites-enabled/default

# Test nginx configuration
if nginx -t; then
    print_status "Nginx configuration is valid"
else
    print_error "Nginx configuration has errors. Please check."
    exit 1
fi

# Setup firewall
print_status "Configuring firewall..."
ufw allow OpenSSH
ufw allow 'Nginx Full'
ufw --force enable

# Set permissions
print_status "Setting up permissions..."
chown -R www-data:www-data /var/www/instamed-cms/frontend
chown -R $USER:$USER /var/www/instamed-cms/backend
chmod -R 755 /var/www/instamed-cms

# Restart services
print_status "Restarting services..."
systemctl restart nginx
systemctl enable nginx
systemctl enable mysql

print_status "✅ Base deployment completed!"
echo ""
echo "📝 Next steps:"
echo "1. Upload your application code to /var/www/instamed-cms/"
echo "2. Build your frontend and copy files to /var/www/instamed-cms/frontend/"
echo "3. Copy your backend files to /var/www/instamed-cms/"
echo "4. Import your database schema"
echo "5. Start the backend with: pm2 start ecosystem.config.js"
echo ""
if [ ! -z "$SSL_EMAIL" ] && [ "$DOMAIN_NAME" != "_" ]; then
    echo "6. Setup SSL with: certbot --nginx -d $DOMAIN_NAME --email $SSL_EMAIL"
fi
echo ""
print_status "Deployment script completed successfully! 🎉"