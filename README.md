# InstaMed CMS - Comprehensive Medical Management System

A powerful, modern Content Management System designed for medical institutions, featuring real-time chat management, appointment scheduling, analytics dashboard, and admin user management.

## 🌟 Features

### 📊 **Analytics Dashboard**
- Real-time conversation metrics
- Appointment statistics
- Response time analytics
- Resolution rate tracking
- Interactive charts and visualizations

### 💬 **Conversation Management**
- Real-time chat monitoring
- Multi-language support (English, Spanish)
- Conversation filtering and search
- User information management
- Message history tracking

### 👥 **Admin User Management**
- Secure JWT-based authentication
- Role-based access control
- Add/remove admin users
- Password management
- Session persistence

### 🏥 **Medical Features**
- Appointment scheduling integration
- Patient communication tracking
- Medical inquiry categorization
- Emergency request handling
- Multi-channel communication support

## 🚀 Tech Stack

### **Frontend**
- **React 18** with TypeScript
- **Vite** for fast development and building
- **Tailwind CSS** for modern styling
- **Recharts** for data visualization
- **React Router** for navigation
- **Lucide React** for icons

### **Backend**
- **FastAPI** (Python) for REST API
- **JWT** authentication with custom secret key
- **MySQL/PostgreSQL** database support
- **Uvicorn** ASGI server
- **Real-time database integration**

### **Infrastructure**
- **Nginx** reverse proxy
- **PM2** process management
- **SSL/TLS** encryption support
- **Docker** ready (optional)

## 📁 Project Structure

```
instamed-cms/
├── 📁 cms/
│   ├── 📁 frontend-new/          # React TypeScript Frontend
│   │   ├── 📁 src/
│   │   │   ├── 📁 components/    # Reusable UI components
│   │   │   ├── 📁 pages/         # Main application pages
│   │   │   ├── 📁 lib/           # Utilities and API services
│   │   │   └── 📁 types/         # TypeScript type definitions
│   │   └── 📄 package.json
│   └── 📁 api-server/            # FastAPI Backend
│       ├── 📄 simple_main.py     # Main API server
│       ├── 📄 database.py        # Database operations
│       └── 📄 config.py          # Configuration settings
├── 📄 database_schema.sql         # Database schema
├── 📄 DEPLOYMENT_GUIDE.md         # VPS deployment guide
├── 📄 deploy.sh                  # Automated deployment script
└── 📄 .env.example               # Environment variables template
```

## 🛠 Installation & Development

### Prerequisites
- **Node.js** 18+ and npm
- **Python** 3.9+
- **MySQL** or **PostgreSQL**
- **Git**

### Quick Start

1. **Clone the repository**
```bash
git clone https://github.com/Gabrieldev1810/instamed-cms.git
cd instamed-cms
```

2. **Setup Backend**
```bash
cd cms/api-server
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install fastapi uvicorn python-dotenv mysql-connector-python PyJWT python-multipart
```

3. **Setup Database**
```bash
# Create database and import schema
mysql -u root -p
CREATE DATABASE instamed_ai;
USE instamed_ai;
SOURCE database_schema.sql;
EXIT;
```

4. **Configure Environment**
```bash
# Copy and edit environment file
cp .env.example .env
# Edit .env with your database credentials
```

5. **Setup Frontend**
```bash
cd ../frontend-new
npm install
npm run dev
```

6. **Start Backend**
```bash
cd ../api-server
python simple_main.py
```

7. **Access Application**
- Frontend: http://localhost:5173
- Backend API: http://localhost:8001
- Health Check: http://localhost:8001/api/health

## 🔧 Environment Configuration

Create a `.env` file in the root directory:

```env
# Database Configuration
DB_TYPE=mysql
DB_HOST_MYSQL=localhost
DB_PORT_MYSQL=3306
DB_NAME_MYSQL=instamed_ai
DB_USER_MYSQL=your_username
DB_PASSWORD_MYSQL=your_password

# JWT Configuration
JWT_SECRET_KEY=your-secret-key-here
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_HOURS=24

# Application Settings
DEBUG=True
HOST=0.0.0.0
PORT=8001
```

## 🚀 Production Deployment

### VPS Deployment (Recommended)

We provide a comprehensive deployment guide and automated scripts:

1. **Automated Deployment**
```bash
chmod +x deploy.sh
sudo ./deploy.sh
```

2. **Manual Deployment**
Follow the detailed [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md)

### Key Production Features
- **Nginx** reverse proxy with SSL
- **PM2** process management
- **Database** optimization and indexing  
- **Security** headers and firewall configuration
- **Monitoring** and logging setup
- **Automated backups**

## 📊 Database Schema

The system includes optimized database tables:

- **`admin_users`** - CMS user authentication
- **`chat`** - Real-time conversation data
- **`appointments`** - Medical appointment scheduling
- **`analytics`** - Dashboard metrics storage

## 🔐 Authentication & Security

- **JWT-based authentication** with custom secret keys
- **Session persistence** across browser refreshes
- **Role-based access control**
- **Secure password hashing** (bcrypt)
- **CORS protection** and security headers
- **SQL injection prevention**

## 📱 API Endpoints

### Authentication
- `POST /api/auth/login` - User login
- `POST /api/auth/verify` - Token verification
- `GET /api/health` - Health check

### Conversations
- `GET /api/conversations` - List conversations with pagination
- `GET /api/conversations/{id}` - Get specific conversation
- `DELETE /api/conversations/{id}` - Archive conversation

### Analytics
- `GET /api/analytics/dashboard` - Dashboard statistics
- `GET /api/analytics/trends` - Trend analysis

### Admin Management
- `GET /api/admin/users` - List admin users
- `POST /api/admin/users` - Create admin user
- `PUT /api/admin/users/{id}` - Update admin user
- `DELETE /api/admin/users/{id}` - Delete admin user

## 🔍 Monitoring & Maintenance

### Health Monitoring
```bash
# Check API health
curl http://your-domain.com/api/health

# Monitor processes
pm2 status
pm2 logs

# Check database
mysql -u instamed_user -p -e "SHOW PROCESSLIST;"
```

### Backup & Recovery
```bash
# Database backup
mysqldump -u instamed_user -p instamed_ai > backup.sql

# Application backup
tar -czf instamed-cms-backup.tar.gz /var/www/instamed-cms/
```

## 🐛 Troubleshooting

### Common Issues
1. **Database Connection Error**: Check MySQL service and credentials
2. **502 Bad Gateway**: Backend not running - restart with PM2
3. **CORS Error**: Check frontend API base URL configuration
4. **JWT Token Issues**: Verify secret key matches in backend

### Debug Commands
```bash
# Backend logs
pm2 logs instamed-cms-backend

# Nginx logs
sudo tail -f /var/log/nginx/error.log

# Database logs
sudo tail -f /var/log/mysql/error.log
```

## 🤝 Contributing

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 👨‍💻 Developer

**Gabriel** - [@Gabrieldev1810](https://github.com/Gabrieldev1810)

## 🙏 Acknowledgments

- FastAPI team for the excellent web framework
- React team for the powerful frontend library
- All contributors who have helped improve this project

---

## 🎯 Default Admin Credentials

**⚠️ Change these in production!**

- **Username**: admin
- **Password**: admin123  
- **Email**: admin@instamed.com

---

**🚀 InstaMed CMS - Empowering Medical Communication & Management**