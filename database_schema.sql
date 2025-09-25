-- InstaMed CMS Database Schema
-- Run this script after creating the database and user

USE instamed_ai;

-- Create admin_users table for CMS authentication
CREATE TABLE IF NOT EXISTS admin_users (
    id INT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    last_login TIMESTAMP NULL,
    is_active BOOLEAN DEFAULT TRUE,
    role VARCHAR(20) DEFAULT 'admin',
    INDEX idx_username (username),
    INDEX idx_email (email),
    INDEX idx_active (is_active)
);

-- Create chat table for conversations (adjust based on your actual schema)
CREATE TABLE IF NOT EXISTS chat (
    id INT PRIMARY KEY AUTO_INCREMENT,
    id_ses VARCHAR(100),
    sid VARCHAR(100),
    cid VARCHAR(100),
    type VARCHAR(50),
    lang VARCHAR(10) DEFAULT 'en',
    msg TEXT,
    r_sid VARCHAR(100),
    r_url TEXT,
    tr_text TEXT,
    user_name VARCHAR(100),
    user_email VARCHAR(100),
    user_phone VARCHAR(20),
    dt_inserted TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    dt_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    inactive BOOLEAN DEFAULT FALSE,
    status VARCHAR(20) DEFAULT 'active',
    priority INT DEFAULT 1,
    INDEX idx_session (id_ses),
    INDEX idx_user_email (user_email),
    INDEX idx_inactive (inactive),
    INDEX idx_dt_inserted (dt_inserted),
    INDEX idx_status (status)
);

-- Create appointments table (if needed)
CREATE TABLE IF NOT EXISTS appointments (
    id INT PRIMARY KEY AUTO_INCREMENT,
    patient_name VARCHAR(100) NOT NULL,
    patient_email VARCHAR(100),
    patient_phone VARCHAR(20),
    appointment_date DATE NOT NULL,
    appointment_time TIME NOT NULL,
    doctor_name VARCHAR(100),
    department VARCHAR(50),
    status VARCHAR(20) DEFAULT 'scheduled',
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_appointment_date (appointment_date),
    INDEX idx_patient_email (patient_email),
    INDEX idx_status (status)
);

-- Create analytics table for dashboard statistics
CREATE TABLE IF NOT EXISTS analytics (
    id INT PRIMARY KEY AUTO_INCREMENT,
    metric_name VARCHAR(50) NOT NULL,
    metric_value VARCHAR(100) NOT NULL,
    date_recorded DATE NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_metric_date (metric_name, date_recorded)
);

-- Insert default admin user
-- Password: admin123 (hashed with bcrypt)
INSERT INTO admin_users (username, email, password_hash, role) 
VALUES ('admin', 'admin@instamed.com', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewvwqZ6xaWdKxUyW', 'admin')
ON DUPLICATE KEY UPDATE email = VALUES(email);

-- Insert sample chat data (remove in production)
INSERT INTO chat (id_ses, sid, cid, type, lang, msg, user_name, user_email, user_phone, status) VALUES
('ses_001', 'sid_001', 'cid_001', 'inquiry', 'en', 'Hello, I need help with my medication refill.', 'John Doe', 'john.doe@email.com', '+1234567890', 'active'),
('ses_002', 'sid_002', 'cid_002', 'appointment', 'en', 'I would like to schedule an appointment.', 'Jane Smith', 'jane.smith@email.com', '+1234567891', 'active'),
('ses_003', 'sid_003', 'cid_003', 'support', 'en', 'I have a question about my prescription.', 'Mike Johnson', 'mike.j@email.com', '+1234567892', 'active'),
('ses_004', 'sid_004', 'cid_004', 'inquiry', 'es', 'Necesito ayuda con mi receta médica.', 'Maria Garcia', 'maria.garcia@email.com', '+1234567893', 'active'),
('ses_005', 'sid_005', 'cid_005', 'emergency', 'en', 'This is urgent, I need immediate assistance.', 'Emergency User', 'emergency@email.com', '+1234567894', 'active')
ON DUPLICATE KEY UPDATE msg = VALUES(msg);

-- Insert sample appointments
INSERT INTO appointments (patient_name, patient_email, patient_phone, appointment_date, appointment_time, doctor_name, department, status) VALUES
('John Doe', 'john.doe@email.com', '+1234567890', '2024-01-15', '10:00:00', 'Dr. Smith', 'General Medicine', 'scheduled'),
('Jane Smith', 'jane.smith@email.com', '+1234567891', '2024-01-16', '14:30:00', 'Dr. Johnson', 'Cardiology', 'scheduled'),
('Mike Johnson', 'mike.j@email.com', '+1234567892', '2024-01-17', '09:15:00', 'Dr. Williams', 'Orthopedics', 'confirmed'),
('Maria Garcia', 'maria.garcia@email.com', '+1234567893', '2024-01-18', '11:45:00', 'Dr. Brown', 'Pediatrics', 'scheduled'),
('Emergency User', 'emergency@email.com', '+1234567894', '2024-01-19', '16:00:00', 'Dr. Davis', 'Emergency', 'urgent')
ON DUPLICATE KEY UPDATE status = VALUES(status);

-- Insert sample analytics data
INSERT INTO analytics (metric_name, metric_value, date_recorded) VALUES
('total_conversations', '342', CURDATE()),
('today_conversations', '12', CURDATE()),
('total_appointments', '298', CURDATE()),
('avg_response_time', '1.8m', CURDATE()),
('resolution_rate', '87.4%', CURDATE())
ON DUPLICATE KEY UPDATE metric_value = VALUES(metric_value);

-- Create indexes for better performance
CREATE INDEX idx_chat_composite ON chat(inactive, dt_inserted);
CREATE INDEX idx_admin_users_composite ON admin_users(is_active, username);

-- Show tables created
SHOW TABLES;

-- Show admin user created
SELECT id, username, email, role, is_active, created_at FROM admin_users;

SELECT 'Database schema created successfully!' as message;