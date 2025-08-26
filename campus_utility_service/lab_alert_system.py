import cv2
import numpy as np
import sqlite3
import threading
import time
from datetime import datetime, timedelta
import json
import requests
from flask import jsonify
import logging
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class LabAlertSystem:
    def __init__(self, db_path='campus_db.sqlite'):
        self.db_path = db_path
        self.monitoring_active = False
        self.alert_threads = {}
        self.person_detectors = {}
        self.last_person_detected = {}
        self.alert_cooldown = {}  # Prevent spam alerts
        
        # Initialize person detection model (YOLOv8 if available, fallback to HOG)
        self.setup_person_detection()
        
        # Initialize database tables
        self.init_lab_monitoring_tables()
        
    def setup_person_detection(self):
        """Initialize YOLOv8 via ultralytics if available, otherwise use HOG"""
        self.use_yolo = False
        try:
            # Toggle via env: ENABLE_YOLO=1
            enable_yolo = os.environ.get('ENABLE_YOLO', '0') in ['1', 'true', 'True']
            if enable_yolo:
                try:
                    from ultralytics import YOLO
                    # Allow model path override via env YOLO_MODEL
                    model_path = os.environ.get('YOLO_MODEL', 'yolov8n.pt')
                    self.yolo_model = YOLO(model_path)
                    self.use_yolo = True
                    logging.info(f"YOLOv8 model loaded: {model_path}")
                except Exception as yolo_err:
                    logging.warning(f"YOLOv8 unavailable or failed to load ({yolo_err}); falling back to HOG")
            if not self.use_yolo:
                # Using HOG (Histogram of Oriented Gradients) for person detection
                self.hog = cv2.HOGDescriptor()
                self.hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())
                logging.info("HOG person detection initialized")
        except Exception as e:
            logging.error(f"Error initializing person detection: {e}")
    
    def init_lab_monitoring_tables(self):
        """Create tables for lab monitoring system"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Lab monitoring configuration table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS lab_monitoring_config (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                lab_id INTEGER NOT NULL,
                camera_url TEXT NOT NULL,
                monitoring_enabled BOOLEAN DEFAULT 1,
                alert_threshold_minutes INTEGER DEFAULT 30,
                alert_email TEXT,
                alert_phone TEXT,
                business_hours_start TIME DEFAULT '08:00:00',
                business_hours_end TIME DEFAULT '18:00:00',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (lab_id) REFERENCES rooms (id)
            )
        ''')
        
        # Lab alerts table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS lab_alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                lab_id INTEGER NOT NULL,
                alert_type TEXT NOT NULL,
                alert_message TEXT,
                confidence_score DECIMAL(3,2),
                is_resolved BOOLEAN DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                resolved_at TIMESTAMP,
                resolved_by INTEGER,
                FOREIGN KEY (lab_id) REFERENCES rooms (id),
                FOREIGN KEY (resolved_by) REFERENCES users (id)
            )
        ''')
        
        # Person detection logs table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS person_detection_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                lab_id INTEGER NOT NULL,
                persons_detected INTEGER DEFAULT 0,
                detection_confidence DECIMAL(3,2),
                detection_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                camera_snapshot TEXT,
                FOREIGN KEY (lab_id) REFERENCES rooms (id)
            )
        ''')
        
        # Lab occupancy schedule table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS lab_schedule (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                lab_id INTEGER NOT NULL,
                day_of_week TEXT NOT NULL,
                start_time TIME NOT NULL,
                end_time TIME NOT NULL,
                expected_occupancy INTEGER DEFAULT 1,
                is_active BOOLEAN DEFAULT 1,
                FOREIGN KEY (lab_id) REFERENCES rooms (id)
            )
        ''')
        
        conn.commit()
        conn.close()
        logging.info("Lab monitoring tables initialized")
    
    def detect_persons_in_frame(self, frame):
        """Detect persons using YOLOv8 if enabled, otherwise HOG"""
        try:
            if self.use_yolo:
                results = self.yolo_model(frame)
                persons = []
                confidences = []
                for r in results:
                    for box in r.boxes:
                        cls = int(box.cls[0]) if hasattr(box, 'cls') else None
                        # COCO class 0 is 'person'
                        if cls == 0:
                            x1, y1, x2, y2 = box.xyxy[0].tolist()
                            conf = float(box.conf[0]) if hasattr(box, 'conf') else 0.0
                            persons.append({'bbox': (int(x1), int(y1), int(x2-x1), int(y2-y1)), 'confidence': conf})
                            confidences.append(conf)
                avg_conf = float(np.mean(confidences)) if confidences else 0.0
                return len(persons), persons, avg_conf
            else:
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                boxes, weights = self.hog.detectMultiScale(gray, winStride=(8,8), padding=(32,32), scale=1.05)
                persons = []
                for i, (x, y, w, h) in enumerate(boxes):
                    if weights[i] > 0.5:
                        persons.append({'bbox': (x, y, w, h), 'confidence': float(weights[i])})
                return len(persons), persons, float(np.mean(weights)) if len(weights) > 0 else 0.0
        except Exception as e:
            logging.error(f"Error in person detection: {e}")
            return 0, [], 0.0
    
    def monitor_lab_camera(self, lab_id, camera_url, alert_threshold_minutes=30):
        """Monitor a single lab camera for person detection"""
        logging.info(f"Starting monitoring for lab {lab_id} with camera {camera_url}")
        
        cap = None
        consecutive_empty_count = 0
        empty_detection_start = None
        
        try:
            # Initialize camera connection
            cap = cv2.VideoCapture(camera_url)
            if not cap.isOpened():
                logging.error(f"Cannot open camera {camera_url} for lab {lab_id}")
                return
            
            while self.monitoring_active and lab_id in self.alert_threads:
                ret, frame = cap.read()
                if not ret:
                    logging.warning(f"Cannot read frame from camera {camera_url}")
                    time.sleep(5)
                    continue
                
                # Detect persons in current frame
                person_count, detected_persons, confidence = self.detect_persons_in_frame(frame)
                
                # Log detection to database
                self.log_person_detection(lab_id, person_count, confidence)
                
                current_time = datetime.now()
                
                if person_count == 0:
                    # No person detected
                    consecutive_empty_count += 1
                    
                    if empty_detection_start is None:
                        empty_detection_start = current_time
                    
                    # Check if lab has been empty for threshold duration
                    if empty_detection_start:
                        empty_duration = (current_time - empty_detection_start).total_seconds() / 60
                        
                        if empty_duration >= alert_threshold_minutes:
                            # Check if lab should be occupied during business hours
                            if self.should_lab_be_occupied(lab_id):
                                self.trigger_empty_lab_alert(lab_id, empty_duration, confidence)
                                empty_detection_start = None  # Reset to prevent spam
                else:
                    # Person detected - reset empty detection
                    consecutive_empty_count = 0
                    empty_detection_start = None
                    self.last_person_detected[lab_id] = current_time
                
                # Update room occupancy in main system
                self.update_room_occupancy(lab_id, person_count > 0, person_count, confidence)
                
                # Process frame every 2 seconds to reduce CPU load
                time.sleep(2)
                
        except Exception as e:
            logging.error(f"Error monitoring lab {lab_id}: {e}")
        finally:
            if cap:
                cap.release()
            logging.info(f"Stopped monitoring lab {lab_id}")
    
    def log_person_detection(self, lab_id, person_count, confidence):
        """Log person detection results to database"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO person_detection_logs 
                (lab_id, persons_detected, detection_confidence)
                VALUES (?, ?, ?)
            ''', (lab_id, person_count, confidence))
            
            conn.commit()
            conn.close()
        except Exception as e:
            logging.error(f"Error logging person detection: {e}")
    
    def should_lab_be_occupied(self, lab_id):
        """Check if lab should be occupied based on schedule and business hours"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            current_time = datetime.now()
            current_day = current_time.strftime('%A').lower()
            current_hour_minute = current_time.strftime('%H:%M:%S')
            
            # Check lab schedule
            cursor.execute('''
                SELECT COUNT(*) FROM lab_schedule 
                WHERE lab_id = ? AND day_of_week = ? 
                AND start_time <= ? AND end_time >= ?
                AND is_active = 1
            ''', (lab_id, current_day, current_hour_minute, current_hour_minute))
            
            scheduled_sessions = cursor.fetchone()[0]
            
            # Check business hours
            cursor.execute('''
                SELECT business_hours_start, business_hours_end 
                FROM lab_monitoring_config 
                WHERE lab_id = ?
            ''', (lab_id,))
            
            config = cursor.fetchone()
            conn.close()
            
            if config and scheduled_sessions > 0:
                start_time = config[0]
                end_time = config[1]
                return start_time <= current_hour_minute <= end_time
            
            return False
            
        except Exception as e:
            logging.error(f"Error checking lab schedule: {e}")
            return False
    
    def trigger_empty_lab_alert(self, lab_id, duration_minutes, confidence):
        """Trigger alert when lab is detected empty for threshold duration"""
        try:
            # Check cooldown to prevent spam alerts
            if lab_id in self.alert_cooldown:
                if (datetime.now() - self.alert_cooldown[lab_id]).total_seconds() < 300:  # 5 minutes cooldown
                    return
            
            self.alert_cooldown[lab_id] = datetime.now()
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Get lab details
            cursor.execute('''
                SELECT room_number, room_type FROM rooms WHERE id = ?
            ''', (lab_id,))
            lab_info = cursor.fetchone()
            
            if not lab_info:
                return
            
            lab_name = f"{lab_info[1]} {lab_info[0]}"
            alert_message = f"ALERT: {lab_name} has been empty for {duration_minutes:.1f} minutes during expected occupied hours"
            
            # Insert alert into database
            cursor.execute('''
                INSERT INTO lab_alerts 
                (lab_id, alert_type, alert_message, confidence_score)
                VALUES (?, ?, ?, ?)
            ''', (lab_id, 'EMPTY_LAB', alert_message, confidence))
            
            # Create notification for relevant users - exclude library alerts for student, chef, and buscoordinator
            if lab_info[1].lower() == 'library':
                # For library alerts, exclude student, chef, and buscoordinator roles
                cursor.execute('''
                    INSERT INTO notifications (user_id, message, type)
                    SELECT u.id, ?, 'warning'
                    FROM users u 
                    WHERE u.role IN ('admin', 'faculty', 'security', 'labcoordinator')
                    AND u.role NOT IN ('student', 'chef', 'buscoordinator')
                ''', (alert_message,))
            else:
                # For non-library alerts, use standard notification list
                cursor.execute('''
                    INSERT INTO notifications (user_id, message, type)
                    SELECT u.id, ?, 'warning'
                    FROM users u 
                    WHERE u.role IN ('admin', 'faculty', 'security', 'labcoordinator')
                ''', (alert_message,))
            
            conn.commit()
            conn.close()
            
            # Send additional alerts (email, SMS, etc.)
            self.send_alert_notifications(lab_id, alert_message)
            
            logging.info(f"Empty lab alert triggered for lab {lab_id}: {alert_message}")
            
        except Exception as e:
            logging.error(f"Error triggering empty lab alert: {e}")
    
    def send_alert_notifications(self, lab_id, message):
        """Send alert notifications via email, SMS, etc."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Get alert configuration
            cursor.execute('''
                SELECT alert_email, alert_phone FROM lab_monitoring_config 
                WHERE lab_id = ?
            ''', (lab_id,))
            
            config = cursor.fetchone()
            conn.close()
            
            if config:
                alert_email = config[0]
                alert_phone = config[1]
                
                # Send email alert
                if alert_email:
                    self.send_email_alert(alert_email, "Lab Empty Alert", message)
                
                # Send SMS alert (implement based on your SMS service)
                if alert_phone:
                    self.send_sms_alert(alert_phone, message)
                    
        except Exception as e:
            logging.error(f"Error sending alert notifications: {e}")
    
    def send_email_alert(self, email, subject, message):
        """Send email alert notification"""
        try:
            # Configure your SMTP settings
            smtp_server = os.environ.get("SMTP_SERVER", "smtp.gmail.com")
            smtp_port = int(os.environ.get("SMTP_PORT", "587"))
            sender_email = os.environ.get("SMTP_SENDER", "alerts@campus.edu")
            sender_password = os.environ.get("SMTP_PASSWORD", "your_app_password")
            
            msg = MIMEMultipart()
            msg['From'] = sender_email
            msg['To'] = email
            msg['Subject'] = subject
            
            msg.attach(MIMEText(message, 'plain'))
            
            server = smtplib.SMTP(smtp_server, smtp_port)
            server.starttls()
            server.login(sender_email, sender_password)
            server.send_message(msg)
            server.quit()
            
            logging.info(f"Email alert sent to {email}")
            
        except Exception as e:
            logging.error(f"Error sending email alert: {e}")
    
    def send_sms_alert(self, phone, message):
        """Send SMS alert notification"""
        try:
            # Implement SMS sending using your preferred SMS service
            # Example using Twilio (you'll need to install twilio package)
            # from twilio.rest import Client
            # 
            # account_sid = 'your_account_sid'
            # auth_token = 'your_auth_token'
            # client = Client(account_sid, auth_token)
            # 
            # message = client.messages.create(
            #     body=message,
            #     from_='+1234567890',  # Your Twilio phone number
            #     to=phone
            # )
            
            logging.info(f"SMS alert would be sent to {phone}: {message}")
            
        except Exception as e:
            logging.error(f"Error sending SMS alert: {e}")
    
    def update_room_occupancy(self, lab_id, is_occupied, person_count, confidence):
        """Update room occupancy in the main system"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO room_occupancy 
                (room_id, is_occupied, occupancy_count, confidence_score)
                VALUES (?, ?, ?, ?)
            ''', (lab_id, is_occupied, person_count, confidence))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logging.error(f"Error updating room occupancy: {e}")
    
    def start_monitoring(self):
        """Start monitoring all configured labs"""
        try:
            self.monitoring_active = True
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Get all labs with monitoring enabled
            cursor.execute('''
                SELECT lmc.lab_id, lmc.camera_url, lmc.alert_threshold_minutes, r.room_number
                FROM lab_monitoring_config lmc
                JOIN rooms r ON lmc.lab_id = r.id
                WHERE lmc.monitoring_enabled = 1
            ''')
            
            labs = cursor.fetchall()
            conn.close()
            
            for lab_id, camera_url, threshold, room_number in labs:
                # Start monitoring thread for each lab
                thread = threading.Thread(
                    target=self.monitor_lab_camera,
                    args=(lab_id, camera_url, threshold),
                    daemon=True
                )
                thread.start()
                self.alert_threads[lab_id] = thread
                logging.info(f"Started monitoring for Lab {room_number} (ID: {lab_id})")
            
            logging.info(f"Started monitoring {len(labs)} labs")
            
        except Exception as e:
            logging.error(f"Error starting lab monitoring: {e}")
    
    def stop_monitoring(self):
        """Stop monitoring all labs"""
        self.monitoring_active = False
        self.alert_threads.clear()
        logging.info("Lab monitoring stopped")
    
    def add_lab_monitoring(self, lab_id, camera_url, alert_threshold=30, 
                          alert_email=None, alert_phone=None):
        """Add a new lab to monitoring system"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT OR REPLACE INTO lab_monitoring_config 
                (lab_id, camera_url, alert_threshold_minutes, alert_email, alert_phone)
                VALUES (?, ?, ?, ?, ?)
            ''', (lab_id, camera_url, alert_threshold, alert_email, alert_phone))
            
            conn.commit()
            conn.close()
            
            logging.info(f"Added lab {lab_id} to monitoring system")
            return True
            
        except Exception as e:
            logging.error(f"Error adding lab to monitoring: {e}")
            return False
    
    def get_lab_alerts(self, lab_id=None, unresolved_only=True):
        """Get lab alerts from database"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            if lab_id:
                if unresolved_only:
                    cursor.execute('''
                        SELECT la.*, r.room_number 
                        FROM lab_alerts la
                        JOIN rooms r ON la.lab_id = r.id
                        WHERE la.lab_id = ? AND la.is_resolved = 0
                        ORDER BY la.created_at DESC
                    ''', (lab_id,))
                else:
                    cursor.execute('''
                        SELECT la.*, r.room_number 
                        FROM lab_alerts la
                        JOIN rooms r ON la.lab_id = r.id
                        WHERE la.lab_id = ?
                        ORDER BY la.created_at DESC
                    ''', (lab_id,))
            else:
                if unresolved_only:
                    cursor.execute('''
                        SELECT la.*, r.room_number 
                        FROM lab_alerts la
                        JOIN rooms r ON la.lab_id = r.id
                        WHERE la.is_resolved = 0
                        ORDER BY la.created_at DESC
                    ''')
                else:
                    cursor.execute('''
                        SELECT la.*, r.room_number 
                        FROM lab_alerts la
                        JOIN rooms r ON la.lab_id = r.id
                        ORDER BY la.created_at DESC
                    ''')
            
            alerts = cursor.fetchall()
            conn.close()
            
            return alerts
            
        except Exception as e:
            logging.error(f"Error getting lab alerts: {e}")
            return []
    
    def resolve_alert(self, alert_id, resolved_by_user_id):
        """Mark an alert as resolved"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                UPDATE lab_alerts 
                SET is_resolved = 1, resolved_at = CURRENT_TIMESTAMP, resolved_by = ?
                WHERE id = ?
            ''', (resolved_by_user_id, alert_id))
            
            conn.commit()
            conn.close()
            
            logging.info(f"Alert {alert_id} resolved by user {resolved_by_user_id}")
            return True
            
        except Exception as e:
            logging.error(f"Error resolving alert: {e}")
            return False

# Main execution and Flask integration functions
if __name__ == "__main__":
    # Initialize the lab alert system
    lab_alert_system = LabAlertSystem()
    
    # Example: Add some lab monitoring configurations
    # lab_alert_system.add_lab_monitoring(
    #     lab_id=3,  # Lab room ID from rooms table
    #     camera_url="http://192.168.1.100:8080/video",  # IP camera URL
    #     alert_threshold=30,  # Alert after 30 minutes of being empty
    #     alert_email="admin@campus.edu",
    #     alert_phone="+1234567890"
    # )
    
    # Start monitoring
    lab_alert_system.start_monitoring()
    
    try:
        # Keep the monitoring running
        while True:
            time.sleep(10)
            print(f"Monitoring active - {datetime.now()}")
    except KeyboardInterrupt:
        print("Stopping lab monitoring...")
        lab_alert_system.stop_monitoring()
