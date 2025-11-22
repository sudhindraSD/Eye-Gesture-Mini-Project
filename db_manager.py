"""
Database Manager for Gesture Recognition System
Handles MySQL connection and gesture logging
"""

import mysql.connector
from datetime import datetime
import time
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class GestureDB:
    def __init__(self, host='localhost', user='root', password=None, database='gesture_db'):
        """Initialize database connection"""
        # Use password from parameter, or fall back to .env, or use default
        if password is None:
            password = os.getenv('DB_PASSWORD', 'mantralaya@2006')
        """Initialize database connection"""
        self.host = host
        self.user = user
        self.password = password
        self.database = database
        self.conn = None
        self.cursor = None
        
    def connect(self):
        """Connect to MySQL and create database/table if needed"""
        try:
            # First connect without database to create it if needed
            self.conn = mysql.connector.connect(
                host=self.host,
                user=self.user,
                password=self.password
            )
            self.cursor = self.conn.cursor()
            
            # Create database if not exists
            self.cursor.execute(f"CREATE DATABASE IF NOT EXISTS {self.database}")
            self.cursor.execute(f"USE {self.database}")
            
            # Create table if not exists
            create_table_query = """
            CREATE TABLE IF NOT EXISTS gesture_logs (
                id INT AUTO_INCREMENT PRIMARY KEY,
                timestamp DATETIME NOT NULL,
                gesture_type VARCHAR(50) NOT NULL,
                ear_value FLOAT,
                INDEX idx_timestamp (timestamp)
            )
            """
            self.cursor.execute(create_table_query)
            self.conn.commit()
            
            print("✅ Database connected successfully")
            return True
            
        except mysql.connector.Error as err:
            print(f"❌ Database error: {err}")
            print("⚠️ Running without database (logs will be printed only)")
            self.conn = None
            return False
    
    def log_gesture(self, gesture_type, ear_value=None):
        """Insert a gesture record into the database"""
        if self.conn is None:
            # Fallback: just print if no DB connection
            print(f"[LOG] {datetime.now()} | {gesture_type} | EAR: {ear_value}")
            return False
            
        try:
            query = "INSERT INTO gesture_logs (timestamp, gesture_type, ear_value) VALUES (%s, %s, %s)"
            values = (datetime.now(), gesture_type, ear_value)
            self.cursor.execute(query, values)
            self.conn.commit()
            return True
            
        except mysql.connector.Error as err:
            print(f"❌ Insert error: {err}")
            return False
    
    def get_recent_gestures(self, limit=10):
        """Get recent gesture logs"""
        if self.conn is None:
            return []
            
        try:
            query = "SELECT timestamp, gesture_type, ear_value FROM gesture_logs ORDER BY timestamp DESC LIMIT %s"
            self.cursor.execute(query, (limit,))
            return self.cursor.fetchall()
            
        except mysql.connector.Error as err:
            print(f"❌ Query error: {err}")
            return []
    
    def get_gestures_per_minute(self, minutes=5):
        """Get gesture count per minute for the last N minutes"""
        if self.conn is None:
            return []
            
        try:
            query = """
            SELECT 
                DATE_FORMAT(timestamp, '%H:%i') as minute,
                COUNT(*) as count
            FROM gesture_logs
            WHERE timestamp >= NOW() - INTERVAL %s MINUTE
            GROUP BY minute
            ORDER BY minute
            """
            self.cursor.execute(query, (minutes,))
            return self.cursor.fetchall()
            
        except mysql.connector.Error as err:
            print(f"❌ Query error: {err}")
            return []
    
    def close(self):
        """Close database connection"""
        if self.conn:
            self.cursor.close()
            self.conn.close()
            print("✅ Database connection closed")


# Test function
def test_db():
    """Test database functionality"""
    db = GestureDB(password='your_mysql_password')  # Change this
    
    if db.connect():
        # Test insert
        db.log_gesture("SINGLE_BLINK", 0.21)
        db.log_gesture("DOUBLE_BLINK", 0.19)
        
        # Test query
        recent = db.get_recent_gestures(5)
        print("\nRecent gestures:")
        for row in recent:
            print(f"  {row[0]} | {row[1]} | {row[2]}")
        
        db.close()
    else:
        print("Database test failed - will run without DB")


if __name__ == "__main__":
    test_db()
