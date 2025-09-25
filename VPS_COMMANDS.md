# InstaMed CMS - VPS Management Commands

## Quick Commands Reference

### 🔧 Service Management
```bash
# Check all services status
sudo systemctl status nginx mysql
pm2 status

# Restart services
sudo systemctl restart nginx
sudo systemctl restart mysql
pm2 restart all

# View logs
pm2 logs
sudo tail -f /var/log/nginx/access.log
sudo tail -f /var/log/nginx/error.log
sudo tail -f /var/log/mysql/error.log
```

### 📊 Monitoring
```bash
# Check system resources
htop
df -h
free -m

# Check network connections
sudo netstat -tulpn | grep -E ':(80|443|3306|8001)'

# Check processes
ps aux | grep -E '(nginx|mysql|python|node)'
```

### 🗄️ Database Operations
```bash
# Connect to database
mysql -u instamed_user -p instamed_ai

# Backup database
mysqldump -u instamed_user -p instamed_ai > backup_$(date +%Y%m%d_%H%M%S).sql

# Restore database
mysql -u instamed_user -p instamed_ai < backup_file.sql

# Check database size
mysql -u instamed_user -p -e "SELECT table_schema AS 'Database', ROUND(SUM(data_length + index_length) / 1024 / 1024, 2) AS 'Size (MB)' FROM information_schema.tables WHERE table_schema = 'instamed_ai';"
```

### 🔄 Application Updates
```bash
# Update from git
cd /var/www/instamed-cms
git pull origin main

# Rebuild frontend
cd cms/frontend-new
npm install
npm run build
sudo cp -r dist/* /var/www/instamed-cms/frontend/

# Restart backend
pm2 restart all

# Clear cache (if needed)
pm2 flush
```

### 🔐 Security
```bash
# Update system packages
sudo apt update && sudo apt upgrade -y

# Check firewall status
sudo ufw status verbose

# Check failed login attempts
sudo grep "Failed password" /var/log/auth.log

# Check SSL certificate expiry
sudo certbot certificates
```

### 📁 File Operations
```bash
# Check disk usage in app directory
du -sh /var/www/instamed-cms/*

# Clear log files (if they get too large)
> /var/www/instamed-cms/logs/out.log
> /var/www/instamed-cms/logs/err.log

# Check file permissions
ls -la /var/www/instamed-cms/

# Fix permissions if needed
sudo chown -R www-data:www-data /var/www/instamed-cms/frontend
sudo chown -R $USER:$USER /var/www/instamed-cms/backend
sudo chmod -R 755 /var/www/instamed-cms
```

### 🐛 Troubleshooting
```bash
# If backend is not responding
pm2 restart instamed-cms-backend
pm2 logs instamed-cms-backend

# If frontend is not loading
sudo systemctl reload nginx
sudo nginx -t  # Test configuration

# If database connection fails
sudo systemctl restart mysql
mysql -u instamed_user -p  # Test connection

# Check environment variables
cat /var/www/instamed-cms/.env

# Check Python environment
source /var/www/instamed-cms/venv/bin/activate
pip list

# Test API endpoints manually
curl -X GET "http://localhost:8001/api/health"
curl -X POST "http://localhost:8001/api/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}'
```

### 📈 Performance Monitoring
```bash
# Check CPU and memory usage
top -p $(pgrep -f "python|nginx|mysql" | tr '\n' ',' | sed 's/,$//')

# Check nginx access logs for traffic
sudo tail -f /var/log/nginx/access.log | grep -E "(GET|POST)"

# Check MySQL process list
mysql -u instamed_user -p -e "SHOW PROCESSLIST;"

# Monitor PM2 processes
pm2 monit
```

### 🔄 SSL Certificate Management
```bash
# Check certificate status
sudo certbot certificates

# Renew certificates (dry run)
sudo certbot renew --dry-run

# Force renew certificate
sudo certbot renew --force-renewal

# Restart nginx after certificate renewal
sudo systemctl reload nginx
```

### 💾 Backup & Recovery
```bash
# Full application backup
tar -czf instamed-cms-backup-$(date +%Y%m%d).tar.gz /var/www/instamed-cms/

# Database backup with timestamp
mysqldump -u instamed_user -p instamed_ai > /var/backups/instamed_db_$(date +%Y%m%d_%H%M%S).sql

# Automated daily backup script
cat > /usr/local/bin/instamed-backup.sh << 'EOF'
#!/bin/bash
DATE=$(date +%Y%m%d_%H%M%S)
mysqldump -u instamed_user -p$DB_PASSWORD instamed_ai > /var/backups/instamed_db_$DATE.sql
tar -czf /var/backups/instamed_app_$DATE.tar.gz /var/www/instamed-cms/
# Keep only last 7 days of backups
find /var/backups/ -name "instamed_*" -mtime +7 -delete
EOF

# Make backup script executable
sudo chmod +x /usr/local/bin/instamed-backup.sh

# Add to crontab for daily backups at 2 AM
echo "0 2 * * * /usr/local/bin/instamed-backup.sh" | sudo crontab -
```

### 🚀 Quick Deployment Commands
```bash
# Complete restart of all services
sudo systemctl restart nginx mysql
pm2 restart all
pm2 save

# Quick health check
curl -s http://localhost/api/health && echo "✅ API is healthy" || echo "❌ API is down"

# Check if all ports are listening
sudo ss -tulpn | grep -E ':(80|443|3306|8001)' && echo "✅ All ports are listening" || echo "❌ Some ports are not listening"
```

### 📝 Log Analysis
```bash
# Check error patterns in nginx logs
sudo grep -E "(error|404|500)" /var/log/nginx/error.log | tail -20

# Check API response times
sudo grep "POST\|GET" /var/log/nginx/access.log | tail -20

# Monitor real-time API calls
sudo tail -f /var/log/nginx/access.log | grep "/api/"

# Check PM2 application logs
pm2 logs --lines 50
```