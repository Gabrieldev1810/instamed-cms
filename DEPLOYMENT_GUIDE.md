# InstaMed CMS VPS Deployment Guide

## 📋 Prerequisites
- VPS server (Ubuntu 20.04+ recommended)
- Domain name (optional but recommended)
- SSH access to your VPS
- Root or sudo privileges

## 🚀 Step-by-Step Deployment

### Step 1: Connect to Your VPS
```bash
ssh root@your-vps-ip
# OR
ssh your-username@your-vps-ip
```

### Step 2: Update System & Install Dependencies
```bash
# Update system packages
sudo apt update && sudo apt upgrade -y

# Install essential packages
sudo apt install -y curl wget git nginx certbot python3-certbot-nginx

# Install Node.js (for frontend)
curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash -
sudo apt install -y nodejs

# Install Python 3.9+ and pip
sudo apt install -y python3 python3-pip python3-venv

# Install MySQL Server
sudo apt install -y mysql-server

# Install PM2 (Process Manager)
sudo npm install -g pm2
```

### Step 3: Secure MySQL Installation
```bash
sudo mysql_secure_installation

# Follow the prompts:
# - Set root password
# - Remove anonymous users: Y
# - Disallow root login remotely: N (we need it for setup)
# - Remove test database: Y
# - Reload privilege tables: Y
```

### Step 4: Configure MySQL Database
```bash
# Login to MySQL
sudo mysql -u root -p

# Create database and user
CREATE DATABASE instamed_ai;
CREATE USER 'instamed_user'@'localhost' IDENTIFIED BY 'your_strong_password';
GRANT ALL PRIVILEGES ON instamed_ai.* TO 'instamed_user'@'localhost';
FLUSH PRIVILEGES;
EXIT;
```

### Step 5: Create Application Directory Structure
```bash
# Create app directory
sudo mkdir -p /var/www/instamed-cms
sudo chown -R $USER:$USER /var/www/instamed-cms
cd /var/www/instamed-cms

# Create subdirectories
mkdir -p backend frontend logs static
```

### Step 6: Upload Your Code to VPS

#### Option A: Using Git (Recommended)
```bash
cd /var/www/instamed-cms
git clone https://github.com/your-username/your-repo.git .
```

#### Option B: Using SCP (from your local machine)
```bash
# From your local machine
scp -r "C:\Users\Gab\OneDrive\Desktop\my projects\instamed-cai\cai" root@your-vps-ip:/var/www/instamed-cms/
```

### Step 7: Setup Backend (FastAPI)
```bash
cd /var/www/instamed-cms

# Create Python virtual environment
python3 -m venv venv
source venv/bin/activate

# Install Python dependencies
pip install fastapi uvicorn python-dotenv mysql-connector-python PyJWT python-multipart

# Create production environment file
cat > .env << 'EOF'
# Database Configuration
DB_TYPE=mysql
DB_HOST_MYSQL=localhost
DB_PORT_MYSQL=3306
DB_NAME_MYSQL=instamed_ai
DB_USER_MYSQL=instamed_user
DB_PASSWORD_MYSQL=your_strong_password

# JWT Configuration
JWT_SECRET_KEY=cf0349f3f0c8176b92d3887f7a203812ae208388399361494ea6dfaa5d7c3b6d
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_HOURS=24

# Application Settings
DEBUG=False
HOST=0.0.0.0
PORT=8001
EOF
```

### Step 8: Import Database Schema
```bash
# Copy your database schema and data
mysql -u instamed_user -p instamed_ai < /path/to/your/database_dump.sql

# OR create tables manually based on your current structure
mysql -u instamed_user -p
USE instamed_ai;

-- Create admin_users table
CREATE TABLE admin_users (
    id INT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE
);

-- Create chat table (adjust based on your actual schema)
CREATE TABLE chat (
    id INT PRIMARY KEY AUTO_INCREMENT,
    id_ses VARCHAR(100),
    sid VARCHAR(100),
    cid VARCHAR(100),
    type VARCHAR(50),
    lang VARCHAR(10),
    msg TEXT,
    r_sid VARCHAR(100),
    r_url TEXT,
    tr_text TEXT,
    user_name VARCHAR(100),
    user_email VARCHAR(100),
    user_phone VARCHAR(20),
    dt_inserted TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    inactive BOOLEAN DEFAULT FALSE
);

-- Insert default admin user (password: admin123)
INSERT INTO admin_users (username, email, password_hash) 
VALUES ('admin', 'admin@instamed.com', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewvwqZ6xaWdKxUyW');

EXIT;
```

### Step 9: Setup Production Backend Script
```bash
# Create production backend script
cat > /var/www/instamed-cms/start_backend.py << 'EOF'
import uvicorn
import os
from dotenv import load_dotenv

load_dotenv()

if __name__ == "__main__":
    uvicorn.run(
        "cms.api-server.simple_main:app",
        host="127.0.0.1",
        port=8001,
        reload=False,
        workers=2,
        access_log=True,
        log_level="info"
    )
EOF
```

### Step 10: Build and Setup Frontend
```bash
cd /var/www/instamed-cms/cms/frontend-new

# Install dependencies
npm install

# Create production build
npm run build

# Copy build files to nginx directory
sudo cp -r dist/* /var/www/instamed-cms/frontend/
```

### Step 11: Configure Nginx
```bash
# Create Nginx configuration
sudo tee /etc/nginx/sites-available/instamed-cms << 'EOF'
server {
    listen 80;
    server_name your-domain.com www.your-domain.com;  # Replace with your domain
    
    root /var/www/instamed-cms/frontend;
    index index.html;

    # Frontend (React/Vite)
    location / {
        try_files $uri $uri/ /index.html;
        
        # CORS headers
        add_header 'Access-Control-Allow-Origin' '*' always;
        add_header 'Access-Control-Allow-Methods' 'GET, POST, PUT, DELETE, OPTIONS' always;
        add_header 'Access-Control-Allow-Headers' 'Accept, Authorization, Cache-Control, Content-Type, DNT, If-Modified-Since, Keep-Alive, Origin, User-Agent, X-Requested-With' always;
    }

    # Backend API
    location /api/ {
        proxy_pass http://127.0.0.1:8001/api/;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_cache_bypass $http_upgrade;
        proxy_read_timeout 86400;
    }

    # Static files
    location /static/ {
        alias /var/www/instamed-cms/static/;
        expires 1M;
        add_header Cache-Control "public, immutable";
    }

    # Security headers
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header Referrer-Policy "no-referrer-when-downgrade" always;
    add_header Content-Security-Policy "default-src 'self' http: https: data: blob: 'unsafe-inline'" always;

    # Gzip compression
    gzip on;
    gzip_vary on;
    gzip_min_length 1024;
    gzip_comp_level 6;
    gzip_types
        application/atom+xml
        application/javascript
        application/json
        application/ld+json
        application/manifest+json
        application/rss+xml
        application/vnd.geo+json
        application/vnd.ms-fontobject
        application/x-font-ttf
        application/x-web-app-manifest+json
        application/xhtml+xml
        application/xml
        font/opentype
        image/bmp
        image/svg+xml
        image/x-icon
        text/cache-manifest
        text/css
        text/plain
        text/vcard
        text/vnd.rim.location.xloc
        text/vtt
        text/x-component
        text/x-cross-domain-policy;
}
EOF

# Enable the site
sudo ln -s /etc/nginx/sites-available/instamed-cms /etc/nginx/sites-enabled/
sudo rm -f /etc/nginx/sites-enabled/default

# Test nginx configuration
sudo nginx -t

# Restart nginx
sudo systemctl restart nginx
```

### Step 12: Setup SSL Certificate (Optional but Recommended)
```bash
# Only if you have a domain name
sudo certbot --nginx -d your-domain.com -d www.your-domain.com

# Follow the prompts to get SSL certificate
```

### Step 13: Setup PM2 for Process Management
```bash
cd /var/www/instamed-cms

# Create PM2 ecosystem file
cat > ecosystem.config.js << 'EOF'
module.exports = {
  apps: [{
    name: 'instamed-cms-backend',
    script: 'start_backend.py',
    interpreter: '/var/www/instamed-cms/venv/bin/python',
    cwd: '/var/www/instamed-cms',
    instances: 2,
    exec_mode: 'cluster',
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

# Start the application
pm2 start ecosystem.config.js

# Save PM2 configuration
pm2 save

# Setup PM2 to start on boot
pm2 startup
# Follow the command it gives you (usually something like: sudo env PATH=$PATH:/usr/bin /usr/lib/node_modules/pm2/bin/pm2 startup systemd -u $USER --hp $HOME)
```

### Step 14: Setup Firewall
```bash
# Configure UFW firewall
sudo ufw allow OpenSSH
sudo ufw allow 'Nginx Full'
sudo ufw --force enable

# Check status
sudo ufw status
```

### Step 15: Final Configuration & Testing
```bash
# Ensure correct permissions
sudo chown -R www-data:www-data /var/www/instamed-cms/frontend
sudo chown -R $USER:$USER /var/www/instamed-cms/backend
sudo chmod -R 755 /var/www/instamed-cms

# Restart all services
sudo systemctl restart nginx
pm2 restart all

# Check if everything is running
pm2 status
sudo systemctl status nginx
sudo systemctl status mysql
```

## 🔍 Monitoring & Logs

### Check Application Logs
```bash
# PM2 logs
pm2 logs

# Nginx logs
sudo tail -f /var/log/nginx/access.log
sudo tail -f /var/log/nginx/error.log

# MySQL logs
sudo tail -f /var/log/mysql/error.log
```

### Check Services Status
```bash
# Check all services
sudo systemctl status nginx mysql
pm2 status

# Check if ports are listening
sudo netstat -tulpn | grep -E ':(80|443|3306|8001)'
```

## 🛠 Maintenance Commands

### Update Application
```bash
cd /var/www/instamed-cms
git pull origin main  # If using git

# Rebuild frontend
cd cms/frontend-new
npm run build
sudo cp -r dist/* /var/www/instamed-cms/frontend/

# Restart backend
pm2 restart all
```

### Database Backup
```bash
# Create backup
mysqldump -u instamed_user -p instamed_ai > backup_$(date +%Y%m%d_%H%M%S).sql

# Restore backup
mysql -u instamed_user -p instamed_ai < backup_file.sql
```

### System Updates
```bash
sudo apt update && sudo apt upgrade -y
pm2 update  # Update PM2
```

## 🔧 Troubleshooting

### Common Issues:

1. **502 Bad Gateway**: Backend not running
   ```bash
   pm2 restart all
   pm2 logs
   ```

2. **Database Connection Error**: 
   ```bash
   sudo systemctl restart mysql
   mysql -u instamed_user -p  # Test connection
   ```

3. **Permission Issues**:
   ```bash
   sudo chown -R www-data:www-data /var/www/instamed-cms/frontend
   sudo chmod -R 755 /var/www/instamed-cms
   ```

4. **SSL Certificate Issues**:
   ```bash
   sudo certbot renew --dry-run
   ```

## 🎯 Access Your Application

- **Frontend**: http://your-domain.com or http://your-vps-ip
- **API Health**: http://your-domain.com/api/health
- **Admin Login**: Use the credentials you set in the database

## 📱 Default Admin Credentials
- **Username**: admin
- **Password**: admin123
- **Email**: admin@instamed.com

**⚠️ Important**: Change the default admin password after first login!

## 🚀 Your InstaMed CMS is now live and ready to use!

Remember to:
1. Change default passwords
2. Setup regular backups
3. Monitor logs regularly
4. Keep system updated
5. Setup monitoring alerts