# SSH Tunnel Setup for Database Access
# 
# If you have SSH access to cai.instamedications.com, you can create an SSH tunnel
# to access the MySQL database securely.
#
# Command to create SSH tunnel:
# ssh -L 3307:localhost:3306 your_username@cai.instamedications.com
#
# This would map local port 3307 to the remote MySQL port 3306
# Then update your .env file to use:
# DB_HOST=localhost
# DB_PORT=3307

# Example .env configuration with SSH tunnel:
DB_TYPE=mysql
DB_HOST=localhost
DB_PORT=3307
DB_NAME=instamed_ai
DB_USER=root
DB_PASSWORD=$l92Lo7qTB@037HGTnps_