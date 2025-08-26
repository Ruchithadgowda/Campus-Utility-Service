from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import sqlite3
import hashlib
from datetime import datetime, timedelta
import os
from lab_alert_system import LabAlertSystem
from dotenv import load_dotenv

load_dotenv()
app = Flask(__name__)
# Secret key from environment with safe default for development
app.secret_key = os.environ.get('FLASK_SECRET_KEY', 'campus_wrap_secret_key_2024')

# Initialize lab alert system
lab_alert_system = None

def init_db():
    """Initialize the database with all required tables"""
    conn = sqlite3.connect('campus_db.sqlite')
    cursor = conn.cursor()
    
    # Users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL,
            full_name TEXT NOT NULL,
            email TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Rooms table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS rooms (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            room_number TEXT NOT NULL,
            room_type TEXT NOT NULL,
            capacity INTEGER,
            is_available BOOLEAN DEFAULT 1
        )
    ''')
    
    # Room bookings table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS room_bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            room_id INTEGER,
            user_id INTEGER,
            booking_date DATE,
            start_time TIME,
            end_time TIME,
            purpose TEXT,
            status TEXT DEFAULT 'pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (room_id) REFERENCES rooms (id),
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    # Issues table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS issues (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            issue_type TEXT NOT NULL,
            location TEXT,
            description TEXT,
            priority TEXT DEFAULT 'medium',
            status TEXT DEFAULT 'open',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            resolved_at TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    # Teacher availability table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS teacher_availability (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            teacher_id INTEGER,
            day_of_week TEXT,
            start_time TIME,
            end_time TIME,
            location TEXT,
            status TEXT DEFAULT 'available',
            FOREIGN KEY (teacher_id) REFERENCES users (id)
        )
    ''')
    
    # Bus schedules table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS bus_schedules (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            route_name TEXT NOT NULL,
            departure_time TIME,
            arrival_time TIME,
            stops TEXT,
            bus_number TEXT
        )
    ''')
    
    # Canteen menu table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS canteen_menu (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_name TEXT NOT NULL,
            price DECIMAL(10,2),
            category TEXT,
            availability_date DATE,
            is_available BOOLEAN DEFAULT 1
        )
    ''')
    
    # Washroom status table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS washroom_status (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            location TEXT NOT NULL,
            status TEXT DEFAULT 'clean',
            last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_by INTEGER,
            FOREIGN KEY (updated_by) REFERENCES users (id)
        )
    ''')
    
    # Events table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            event_date DATE,
            event_time TIME,
            location TEXT,
            created_by INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (created_by) REFERENCES users (id)
        )
    ''')
    
    # Notifications table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            message TEXT NOT NULL,
            type TEXT DEFAULT 'info',
            is_read BOOLEAN DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    # Room cameras table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS room_cameras (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            room_id INTEGER,
            camera_name TEXT NOT NULL,
            camera_url TEXT,
            is_active BOOLEAN DEFAULT 1,
            last_checked TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (room_id) REFERENCES rooms (id)
        )
    ''')
    
    # Room occupancy status table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS room_occupancy (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            room_id INTEGER,
            is_occupied BOOLEAN DEFAULT 0,
            occupancy_count INTEGER DEFAULT 0,
            last_detected TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            detected_by INTEGER,
            confidence_score DECIMAL(3,2),
            FOREIGN KEY (room_id) REFERENCES rooms (id),
            FOREIGN KEY (detected_by) REFERENCES users (id)
        )
    ''')
    
    # Camera access logs table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS camera_access_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            room_id INTEGER,
            access_type TEXT,
            access_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            ip_address TEXT,
            FOREIGN KEY (user_id) REFERENCES users (id),
            FOREIGN KEY (room_id) REFERENCES rooms (id)
        )
    ''')
    
    # Insert default admin user
    cursor.execute("SELECT * FROM users WHERE username = 'admin'")
    if not cursor.fetchone():
        admin_password = hashlib.sha256('admin123'.encode()).hexdigest()
        cursor.execute('''
            INSERT INTO users (username, password, role, full_name, email)
            VALUES (?, ?, 'admin', 'System Administrator', 'admin@campus.edu')
        ''', ('admin', admin_password))
    
    # Insert sample rooms
    cursor.execute("SELECT COUNT(*) FROM rooms")
    if cursor.fetchone()[0] == 0:
        sample_rooms = [
            ('101', 'classroom', 30),
            ('102', 'classroom', 25),
            ('103', 'lab', 20),
            ('201', 'classroom', 35),
            ('202', 'conference', 15),
            ('301', 'library', 100)
        ]
        cursor.executemany('INSERT INTO rooms (room_number, room_type, capacity) VALUES (?, ?, ?)', sample_rooms)
    
    conn.commit()
    conn.close()

def get_db_connection():
    conn = sqlite3.connect('campus_db.sqlite')
    conn.row_factory = sqlite3.Row
    return conn

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def create_notification_for_all_users(message, notification_type='info', exclude_user_id=None):
    """Create a notification for all users except the one specified"""
    conn = get_db_connection()
    
    # Get all users except the one who created the content
    if exclude_user_id:
        users = conn.execute('SELECT id FROM users WHERE id != ?', (exclude_user_id,)).fetchall()
    else:
        users = conn.execute('SELECT id FROM users').fetchall()
    
    # Create notification for each user
    for user in users:
        conn.execute('''
            INSERT INTO notifications (user_id, message, type)
            VALUES (?, ?, ?)
        ''', (user['id'], message, notification_type))
    
    conn.commit()
    conn.close()

@app.route('/pitch')
def pitch():
    """Smart Campus Pitch & Impact page"""
    return render_template('pitch.html')

@app.route('/ar_demo')
def ar_demo():
    """Augmented Reality demo placeholder page"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('ar_demo.html')

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        role = request.form.get('role')
        full_name = request.form.get('full_name')
        email = request.form.get('email')
        
        conn = get_db_connection()
        try:
            hashed_password = hash_password(password)
            conn.execute('''
                INSERT INTO users (username, password, role, full_name, email)
                VALUES (?, ?, ?, ?, ?)
            ''', (username, hashed_password, role, full_name, email))
            conn.commit()
            flash('Registration successful! Please login.', 'success')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('Username already exists!', 'error')
        finally:
            conn.close()
    
    return render_template('signup.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        print(f"DEBUG: Login attempt - Username: {username}, Password length: {len(password)}")
        
        conn = get_db_connection()
        user = conn.execute(
            'SELECT * FROM users WHERE username = ? AND password = ?',
            (username, hash_password(password))
        ).fetchone()
        conn.close()
        
        print(f"DEBUG: User found: {user is not None}")
        
        if user:
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            session['full_name'] = user['full_name']
            print(f"DEBUG: Session set for user {username}, redirecting to dashboard")
            return redirect(url_for('dashboard'))
        else:
            print(f"DEBUG: Login failed for username: {username}")
            flash('Invalid username or password!', 'error')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('index'))

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    
    # Get user notifications
    notifications = conn.execute(
        'SELECT * FROM notifications WHERE user_id = ? AND is_read = 0 ORDER BY created_at DESC LIMIT 5',
        (session['user_id'],)
    ).fetchall()
    
    # Get upcoming events
    events = conn.execute(
        'SELECT * FROM events WHERE event_date >= date("now") ORDER BY event_date, event_time LIMIT 5'
    ).fetchall()
    
    # Get today's menu
    menu_items = conn.execute(
        'SELECT * FROM canteen_menu WHERE availability_date = date("now") AND is_available = 1'
    ).fetchall()
    
    conn.close()
    
    return render_template('dashboard.html', 
                         notifications=notifications, 
                         events=events, 
                         menu_items=menu_items)

@app.route('/rooms')
def view_rooms():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    rooms = conn.execute('SELECT * FROM rooms WHERE is_available = 1').fetchall()
    conn.close()
    
    return render_template('rooms.html', rooms=rooms)

@app.route('/room_bookings')
def room_bookings():
    """View all room bookings with timings - accessible to all users"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    
    # Get all room bookings with room and user details
    bookings = conn.execute('''
        SELECT rb.*, r.room_number, r.room_type, r.capacity, u.full_name as booked_by,
               DATE(rb.booking_date) as formatted_date,
               TIME(rb.start_time) as formatted_start_time,
               TIME(rb.end_time) as formatted_end_time
        FROM room_bookings rb
        JOIN rooms r ON rb.room_id = r.id
        JOIN users u ON rb.user_id = u.id
        WHERE rb.booking_date >= DATE('now')
        ORDER BY rb.booking_date, rb.start_time, r.room_number
    ''').fetchall()
    
    # Get room statistics
    stats = conn.execute('''
        SELECT 
            COUNT(*) as total_bookings,
            COUNT(CASE WHEN status = 'pending' THEN 1 END) as pending_bookings,
            COUNT(CASE WHEN status = 'approved' THEN 1 END) as approved_bookings,
            COUNT(CASE WHEN status = 'rejected' THEN 1 END) as rejected_bookings
        FROM room_bookings 
        WHERE booking_date >= DATE('now')
    ''').fetchone()
    
    # Get today's bookings for quick view
    today_bookings = conn.execute('''
        SELECT rb.*, r.room_number, r.room_type, u.full_name as booked_by
        FROM room_bookings rb
        JOIN rooms r ON rb.room_id = r.id
        JOIN users u ON rb.user_id = u.id
        WHERE DATE(rb.booking_date) = DATE('now')
        AND rb.status IN ('pending', 'approved')
        ORDER BY rb.start_time
    ''').fetchall()
    
    conn.close()
    
    return render_template('room_bookings.html', 
                         bookings=bookings, 
                         stats=stats, 
                         today_bookings=today_bookings)

@app.route('/book_room', methods=['GET', 'POST'])
def book_room():
    if 'user_id' not in session or session['role'] not in ['faculty', 'admin']:
        flash('Access denied!', 'error')
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        room_id = request.form['room_id']
        booking_date = request.form['booking_date']
        start_time = request.form['start_time']
        end_time = request.form['end_time']
        purpose = request.form['purpose']
        
        conn = get_db_connection()
        
        # Check for conflicts with more detailed query
        conflicts = conn.execute('''
            SELECT rb.*, r.room_number, u.full_name 
            FROM room_bookings rb
            JOIN rooms r ON rb.room_id = r.id
            JOIN users u ON rb.user_id = u.id
            WHERE rb.room_id = ? AND rb.booking_date = ? 
            AND (
                (rb.start_time <= ? AND rb.end_time > ?) OR 
                (rb.start_time < ? AND rb.end_time >= ?) OR
                (rb.start_time >= ? AND rb.end_time <= ?)
            )
            AND rb.status IN ('pending', 'approved')
        ''', (room_id, booking_date, start_time, start_time, end_time, end_time, start_time, end_time)).fetchall()
        
        if conflicts:
            conflict_details = []
            for conflict in conflicts:
                conflict_details.append(f"Room {conflict['room_number']} is already booked by {conflict['full_name']} from {conflict['start_time']} to {conflict['end_time']} (Status: {conflict['status']})")
            
            error_message = "Cannot book room due to time conflicts:\n" + "\n".join(conflict_details)
            flash(error_message, 'error')
        else:
            conn.execute('''
                INSERT INTO room_bookings (room_id, user_id, booking_date, start_time, end_time, purpose)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (room_id, session['user_id'], booking_date, start_time, end_time, purpose))
            conn.commit()
            
            # Get room details for notification
            room = conn.execute('SELECT room_number FROM rooms WHERE id = ?', (room_id,)).fetchone()
            
            # Notify admins about room booking
            admin_users = conn.execute('SELECT id FROM users WHERE role = "admin"').fetchall()
            for admin in admin_users:
                conn.execute('''
                    INSERT INTO notifications (user_id, message, type)
                    VALUES (?, ?, ?)
                ''', (admin['id'], f"Room {room['room_number']} booked by {session['full_name']} for {booking_date} ({start_time}-{end_time}) - {purpose}", 'info'))
            conn.commit()
            
            flash('Room booking request submitted successfully!', 'success')
        
        conn.close()
        return redirect(url_for('view_rooms'))
    
    conn = get_db_connection()
    rooms = conn.execute('SELECT * FROM rooms WHERE is_available = 1').fetchall()
    conn.close()
    
    return render_template('book_room.html', rooms=rooms)

@app.route('/report_issue', methods=['GET', 'POST'])
def report_issue():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        issue_type = request.form['issue_type']
        location = request.form['location']
        description = request.form['description']
        priority = request.form['priority']
        
        conn = get_db_connection()
        conn.execute('''
            INSERT INTO issues (user_id, issue_type, location, description, priority)
            VALUES (?, ?, ?, ?, ?)
        ''', (session['user_id'], issue_type, location, description, priority))
        conn.commit()
        
        # Notify admins and coordinators about the issue
        relevant_users = conn.execute(
            'SELECT id FROM users WHERE role IN ("admin", "buscoordinator")'
        ).fetchall()
        
        for user in relevant_users:
            conn.execute('''
                INSERT INTO notifications (user_id, message, type)
                VALUES (?, ?, ?)
            ''', (user['id'], f"New {priority} priority {issue_type} issue reported by {session['full_name']} at {location}: {description[:100]}{'...' if len(description) > 100 else ''}", 'warning'))
        
        conn.commit()
        conn.close()
        
        flash('Issue reported successfully!', 'success')
        return redirect(url_for('dashboard'))
    
    return render_template('report_issue.html')

@app.route('/issues')
def view_issues():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    
    if session['role'] in ['admin', 'buscoordinator']:
        issues = conn.execute('''
            SELECT i.*, u.full_name as reporter_name 
            FROM issues i 
            JOIN users u ON i.user_id = u.id 
            ORDER BY i.created_at DESC
        ''').fetchall()
        # Server-side stats for all issues
        critical_count = conn.execute("SELECT COUNT(*) FROM issues WHERE priority = 'critical'").fetchone()[0]
        high_count = conn.execute("SELECT COUNT(*) FROM issues WHERE priority = 'high'").fetchone()[0]
        open_count = conn.execute("SELECT COUNT(*) FROM issues WHERE status IN ('open','pending','in_progress')").fetchone()[0]
        resolved_count = conn.execute("SELECT COUNT(*) FROM issues WHERE status = 'resolved'").fetchone()[0]
    else:
        issues = conn.execute('''
            SELECT * FROM issues WHERE user_id = ? ORDER BY created_at DESC
        ''', (session['user_id'],)).fetchall()
        # Server-side stats scoped to current user
        critical_count = conn.execute("SELECT COUNT(*) FROM issues WHERE user_id = ? AND priority = 'critical'", (session['user_id'],)).fetchone()[0]
        high_count = conn.execute("SELECT COUNT(*) FROM issues WHERE user_id = ? AND priority = 'high'", (session['user_id'],)).fetchone()[0]
        open_count = conn.execute("SELECT COUNT(*) FROM issues WHERE user_id = ? AND status IN ('open','pending','in_progress')", (session['user_id'],)).fetchone()[0]
        resolved_count = conn.execute("SELECT COUNT(*) FROM issues WHERE user_id = ? AND status = 'resolved'", (session['user_id'],)).fetchone()[0]
    
    conn.close()
    stats = {
        'critical': critical_count,
        'high': high_count,
        'open': open_count,
        'resolved': resolved_count
    }
    return render_template('issues.html', issues=issues, stats=stats)

@app.route('/resolve_issue/<int:issue_id>', methods=['POST'])
def resolve_issue(issue_id):
    """Resolve an issue - Admin/Coordinator only"""
    if 'user_id' not in session or session['role'] not in ['admin', 'buscoordinator']:
        return jsonify({'error': 'Access denied'}), 403
    
    conn = get_db_connection()
    
    # Update issue status to resolved
    conn.execute('''
        UPDATE issues 
        SET status = 'resolved', resolved_at = CURRENT_TIMESTAMP 
        WHERE id = ?
    ''', (issue_id,))
    
    # Get issue details for notification
    issue = conn.execute(
        'SELECT * FROM issues WHERE id = ?', 
        (issue_id,)
    ).fetchone()
    
    if issue:
        # Notify the reporter
        conn.execute('''
            INSERT INTO notifications (user_id, message, type)
            VALUES (?, ?, ?)
        ''', (
            issue['user_id'], 
            f'Your issue #{issue_id} ({issue["issue_type"]}) has been resolved by {session["full_name"]}',
            'success'
        ))
    
    conn.commit()
    conn.close()
    
    return jsonify({'success': True, 'message': 'Issue resolved successfully'})

@app.route('/teacher_availability', methods=['GET', 'POST'])
def teacher_availability():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    if request.method == 'POST' and session['role'] in ['faculty', 'admin']:
        day_of_week = request.form['day_of_week']
        start_time = request.form['start_time']
        end_time = request.form['end_time']
        location = request.form['location']
        status = request.form['status']
        
        conn = get_db_connection()
        conn.execute('''
            INSERT OR REPLACE INTO teacher_availability 
            (teacher_id, day_of_week, start_time, end_time, location, status)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (session['user_id'], day_of_week, start_time, end_time, location, status))
        conn.commit()
        conn.close()
        
        flash('Availability updated!', 'success')
        return redirect(url_for('teacher_availability'))
    
    conn = get_db_connection()
    if session['role'] in ['faculty', 'admin']:
        availability = conn.execute(
            'SELECT * FROM teacher_availability WHERE teacher_id = ?',
            (session['user_id'],)
        ).fetchall()
    else:
        availability = conn.execute('''
            SELECT ta.*, u.full_name as teacher_name 
            FROM teacher_availability ta 
            JOIN users u ON ta.teacher_id = u.id 
            ORDER BY u.full_name, ta.day_of_week
        ''').fetchall()
    
    conn.close()
    return render_template('teacher_availability.html', availability=availability)

@app.route('/delete_availability/<int:avail_id>', methods=['POST'])
def delete_availability(avail_id):
    if 'user_id' not in session or session['role'] not in ['faculty', 'admin']:
        flash('Access denied!', 'error')
        return redirect(url_for('teacher_availability'))
    
    conn = get_db_connection()
    conn.execute('DELETE FROM teacher_availability WHERE id = ? AND teacher_id = ?', 
                (avail_id, session['user_id']))
    conn.commit()
    conn.close()
    
    flash('Availability deleted successfully!', 'success')
    return redirect(url_for('teacher_availability'))

@app.route('/update_availability_status/<int:avail_id>', methods=['POST'])
def update_availability_status(avail_id):
    if 'user_id' not in session or session['role'] not in ['faculty', 'admin']:
        flash('Access denied!', 'error')
        return redirect(url_for('teacher_availability'))
    
    new_status = request.form.get('status')
    if new_status not in ['available', 'busy', 'unavailable']:
        flash('Invalid status!', 'error')
        return redirect(url_for('teacher_availability'))
    
    conn = get_db_connection()
    conn.execute('''
        UPDATE teacher_availability 
        SET status = ?, updated_at = CURRENT_TIMESTAMP
        WHERE id = ? AND teacher_id = ?
    ''', (new_status, avail_id, session['user_id']))
    conn.commit()
    conn.close()
    
    flash(f'Status updated to {new_status}!', 'success')
    return redirect(url_for('teacher_availability'))

@app.route('/bus_schedule')
def bus_schedule():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    schedules = conn.execute('SELECT * FROM bus_schedules ORDER BY departure_time').fetchall()
    conn.close()
    
    return render_template('bus_schedule.html', schedules=schedules)

@app.route('/manage_bus', methods=['GET', 'POST'])
def manage_bus():
    if 'user_id' not in session or session['role'] not in ['buscoordinator', 'admin']:
        flash('Access denied!', 'error')
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        route_name = request.form['route_name']
        departure_time = request.form['departure_time']
        arrival_time = request.form['arrival_time']
        stops = request.form['stops']
        bus_number = request.form['bus_number']
        
        conn = get_db_connection()
        conn.execute('''
            INSERT INTO bus_schedules (route_name, departure_time, arrival_time, stops, bus_number)
            VALUES (?, ?, ?, ?, ?)
        ''', (route_name, departure_time, arrival_time, stops, bus_number))
        conn.commit()
        conn.close()
        
        # Send notification to all users
        create_notification_for_all_users(
            f"New bus schedule added: {route_name} - Bus {bus_number} departing at {departure_time}",
            'info',
            session['user_id']
        )
        
        flash('Bus schedule added and notifications sent!', 'success')
    
    return render_template('manage_bus.html')

@app.route('/canteen_menu')
def canteen_menu():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    menu_items = conn.execute(
        'SELECT * FROM canteen_menu WHERE availability_date = date("now") AND is_available = 1'
    ).fetchall()
    conn.close()
    
    return render_template('canteen_menu.html', menu_items=menu_items)

@app.route('/manage_menu', methods=['GET', 'POST'])
def manage_menu():
    if 'user_id' not in session or session['role'] not in ['admin', 'chef']:
        flash('Access denied!', 'error')
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        item_name = request.form['item_name']
        price = request.form['price']
        category = request.form['category']
        availability_date = request.form['availability_date']
        
        conn = get_db_connection()
        conn.execute('''
            INSERT INTO canteen_menu (item_name, price, category, availability_date)
            VALUES (?, ?, ?, ?)
        ''', (item_name, price, category, availability_date))
        conn.commit()
        conn.close()
        
        # Send notification to all users
        create_notification_for_all_users(
            f"New menu item added: {item_name} (₹{price}) - Available on {availability_date}",
            'success',
            session['user_id']
        )
        
        flash('Menu item added and notifications sent!', 'success')
        return redirect(url_for('manage_menu'))
    
    conn = get_db_connection()
    menu_items = conn.execute('SELECT * FROM canteen_menu ORDER BY availability_date DESC').fetchall()
    conn.close()
    
    return render_template('manage_menu.html', menu_items=menu_items)

@app.route('/delete_menu_item/<int:item_id>', methods=['POST'])
def delete_menu_item(item_id):
    if 'user_id' not in session or session['role'] not in ['admin', 'chef']:
        flash('Access denied!', 'error')
        return redirect(url_for('manage_menu'))
    
    conn = get_db_connection()
    conn.execute('DELETE FROM canteen_menu WHERE id = ?', (item_id,))
    conn.commit()
    conn.close()
    
    flash('Menu item deleted successfully!', 'success')
    return redirect(url_for('manage_menu'))

@app.route('/washroom_status', methods=['GET', 'POST'])
def washroom_status():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        location = request.form['location']
        status = request.form['status']
        
        conn = get_db_connection()
        conn.execute('''
            INSERT OR REPLACE INTO washroom_status (location, status, updated_by)
            VALUES (?, ?, ?)
        ''', (location, status, session['user_id']))
        conn.commit()
        conn.close()
        
        flash('Washroom status updated!', 'success')
    
    conn = get_db_connection()
    statuses = conn.execute('''
        SELECT ws.*, u.full_name as updated_by_name 
        FROM washroom_status ws 
        LEFT JOIN users u ON ws.updated_by = u.id 
        ORDER BY ws.last_updated DESC
    ''').fetchall()
    conn.close()
    
    return render_template('washroom_status.html', statuses=statuses)

@app.route('/events', methods=['GET', 'POST'])
def events():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    if request.method == 'POST' and session['role'] in ['admin', 'faculty']:
        title = request.form['title']
        description = request.form['description']
        event_date = request.form['event_date']
        event_time = request.form['event_time']
        location = request.form['location']
        
        conn = get_db_connection()
        conn.execute('''
            INSERT INTO events (title, description, event_date, event_time, location, created_by)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (title, description, event_date, event_time, location, session['user_id']))
        conn.commit()
        conn.close()
        
        # Send notification to all users
        create_notification_for_all_users(
            f"New event: {title} - {event_date} at {event_time} ({location})",
            'info',
            session['user_id']
        )
        
        flash('Event created and notifications sent!', 'success')
        return redirect(url_for('events'))
    
    conn = get_db_connection()
    events = conn.execute('''
        SELECT e.*, u.full_name as creator_name 
        FROM events e 
        LEFT JOIN users u ON e.created_by = u.id 
        WHERE e.event_date >= date("now") 
        ORDER BY e.event_date, e.event_time
    ''').fetchall()
    conn.close()
    
    return render_template('events.html', events=events)

@app.route('/delete_event/<int:event_id>', methods=['POST'])
def delete_event(event_id):
    if 'user_id' not in session or session['role'] not in ['admin', 'faculty']:
        flash('Access denied!', 'error')
        return redirect(url_for('events'))
    
    conn = get_db_connection()
    conn.execute('DELETE FROM events WHERE id = ?', (event_id,))
    conn.commit()
    conn.close()
    
    flash('Event deleted successfully!', 'success')
    return redirect(url_for('events'))

@app.route('/notifications')
def notifications():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    notifications = conn.execute(
        'SELECT * FROM notifications WHERE user_id = ? ORDER BY created_at DESC',
        (session['user_id'],)
    ).fetchall()
    
    # Mark notifications as read
    conn.execute('UPDATE notifications SET is_read = 1 WHERE user_id = ?', (session['user_id'],))
    conn.commit()
    conn.close()
    
    return render_template('notifications.html', notifications=notifications)

@app.route('/manage_users')
def manage_users():
    if 'user_id' not in session or session['role'] != 'admin':
        flash('Access denied!', 'error')
        return redirect(url_for('dashboard'))
    
    conn = get_db_connection()
    users = conn.execute('SELECT * FROM users ORDER BY created_at DESC').fetchall()
    conn.close()
    
    return render_template('manage_users.html', users=users)

# Camera monitoring routes
@app.route('/room_status')
def room_status():
    """Public room status page accessible to all users"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    
    # Get rooms with their latest occupancy status
    rooms_query = '''
        SELECT r.*, 
               ro.is_occupied, 
               ro.occupancy_count, 
               ro.last_detected,
               ro.confidence_score
        FROM rooms r
        LEFT JOIN room_occupancy ro ON r.id = ro.room_id 
            AND ro.id = (SELECT id FROM room_occupancy WHERE room_id = r.id ORDER BY last_detected DESC LIMIT 1)
        WHERE r.is_available = 1
        ORDER BY r.room_number
    '''
    rooms = conn.execute(rooms_query).fetchall()
    
    # Calculate statistics
    stats = {
        'total': len(rooms),
        'available': 0,
        'occupied': 0,
        'unknown': 0
    }
    
    for room in rooms:
        if room['is_occupied'] == 1:
            stats['occupied'] += 1
        elif room['is_occupied'] == 0:
            stats['available'] += 1
        else:
            stats['unknown'] += 1
    
    conn.close()
    
    return render_template('room_status.html', rooms=rooms, stats=stats)

@app.route('/room_monitor')
def room_monitor():
    """Room monitoring dashboard - role-based access"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    # Check role-based access
    allowed_roles = ['admin', 'faculty', 'security']
    if session['role'] not in allowed_roles:
        flash('Access denied! Camera monitoring is restricted to authorized personnel.', 'error')
        return redirect(url_for('dashboard'))
    
    conn = get_db_connection()
    
    # Get rooms with their latest occupancy status
    rooms_query = '''
        SELECT r.*, 
               ro.is_occupied, 
               ro.occupancy_count, 
               ro.last_detected,
               ro.confidence_score,
               rc.camera_name,
               rc.is_active as camera_active
        FROM rooms r
        LEFT JOIN room_occupancy ro ON r.id = ro.room_id 
            AND ro.id = (SELECT id FROM room_occupancy WHERE room_id = r.id ORDER BY last_detected DESC LIMIT 1)
        LEFT JOIN room_cameras rc ON r.id = rc.room_id AND rc.is_active = 1
        WHERE r.is_available = 1
        ORDER BY r.room_number
    '''
    rooms = conn.execute(rooms_query).fetchall()
    
    # Get recent activity logs for admin/security
    activity_logs = []
    if session['role'] in ['admin', 'security']:
        activity_logs = conn.execute('''
            SELECT cal.*, u.full_name as user_name, r.room_number
            FROM camera_access_logs cal
            JOIN users u ON cal.user_id = u.id
            JOIN rooms r ON cal.room_id = r.id
            ORDER BY cal.access_time DESC
            LIMIT 20
        ''').fetchall()
    
    conn.close()
    
    return render_template('room_monitor.html', rooms=rooms, activity_logs=activity_logs)

@app.route('/camera_feed/<int:room_id>')
def camera_feed(room_id):
    """Access camera feed for a specific room"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    # Check role-based access
    allowed_roles = ['admin', 'faculty', 'security']
    if session['role'] not in allowed_roles:
        flash('Access denied! Camera access is restricted to authorized personnel.', 'error')
        return redirect(url_for('dashboard'))
    
    conn = get_db_connection()
    
    # Log camera access
    conn.execute('''
        INSERT INTO camera_access_logs (user_id, room_id, access_type, ip_address)
        VALUES (?, ?, 'view_feed', ?)
    ''', (session['user_id'], room_id, request.environ.get('REMOTE_ADDR')))
    
    # Get room and camera details
    room_data = conn.execute('''
        SELECT r.*, rc.camera_name, rc.camera_url, rc.is_active
        FROM rooms r
        LEFT JOIN room_cameras rc ON r.id = rc.room_id
        WHERE r.id = ?
    ''', (room_id,)).fetchone()
    
    if not room_data:
        flash('Room not found!', 'error')
        conn.close()
        return redirect(url_for('room_monitor'))
    
    # Get latest occupancy data
    occupancy = conn.execute('''
        SELECT * FROM room_occupancy 
        WHERE room_id = ? 
        ORDER BY last_detected DESC 
        LIMIT 1
    ''', (room_id,)).fetchone()
    
    conn.commit()
    conn.close()
    
    return render_template('camera_feed.html', room=room_data, occupancy=occupancy)

@app.route('/update_occupancy', methods=['POST'])
def update_occupancy():
    """Update room occupancy status (for camera/AI integration)"""
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    # Only allow admin, security, or system users to update occupancy
    allowed_roles = ['admin', 'security', 'system']
    if session['role'] not in allowed_roles:
        return jsonify({'error': 'Access denied'}), 403
    
    data = request.get_json()
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    room_id = data.get('room_id')
    is_occupied = data.get('is_occupied', False)
    occupancy_count = data.get('occupancy_count', 0)
    confidence_score = data.get('confidence_score', 0.0)
    
    if not room_id:
        return jsonify({'error': 'Room ID is required'}), 400
    
    conn = get_db_connection()
    
    try:
        # Update occupancy status
        conn.execute('''
            INSERT INTO room_occupancy 
            (room_id, is_occupied, occupancy_count, detected_by, confidence_score)
            VALUES (?, ?, ?, ?, ?)
        ''', (room_id, is_occupied, occupancy_count, session['user_id'], confidence_score))
        
        conn.commit()
        
        # Get updated room info
        room = conn.execute('SELECT room_number FROM rooms WHERE id = ?', (room_id,)).fetchone()
        
        conn.close()
        
        return jsonify({
            'success': True,
            'message': f'Occupancy updated for Room {room["room_number"]}',
            'room_id': room_id,
            'is_occupied': is_occupied,
            'occupancy_count': occupancy_count
        })
    
    except Exception as e:
        conn.rollback()
        conn.close()
        return jsonify({'error': str(e)}), 500

@app.route('/room_occupancy_api/<int:room_id>')
def room_occupancy_api(room_id):
    """API endpoint to get current room occupancy status"""
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    conn = get_db_connection()
    
    # Get latest occupancy data
    occupancy = conn.execute('''
        SELECT ro.*, r.room_number, r.room_type, r.capacity
        FROM room_occupancy ro
        JOIN rooms r ON ro.room_id = r.id
        WHERE ro.room_id = ?
        ORDER BY ro.last_detected DESC
        LIMIT 1
    ''', (room_id,)).fetchone()
    
    conn.close()
    
    if occupancy:
        return jsonify({
            'room_id': room_id,
            'room_number': occupancy['room_number'],
            'room_type': occupancy['room_type'],
            'capacity': occupancy['capacity'],
            'is_occupied': occupancy['is_occupied'],
            'occupancy_count': occupancy['occupancy_count'],
            'last_detected': occupancy['last_detected'],
            'confidence_score': occupancy['confidence_score']
        })
    else:
        return jsonify({
            'room_id': room_id,
            'is_occupied': False,
            'occupancy_count': 0,
            'message': 'No occupancy data available'
        })

@app.route('/manage_cameras', methods=['GET', 'POST'])
def manage_cameras():
    """Manage room cameras - Admin only"""
    if 'user_id' not in session or session['role'] != 'admin':
        flash('Access denied! Only administrators can manage cameras.', 'error')
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        room_id = request.form.get('room_id')
        camera_name = request.form.get('camera_name')
        camera_url = request.form.get('camera_url')
        
        conn = get_db_connection()
        
        try:
            conn.execute('''
                INSERT INTO room_cameras (room_id, camera_name, camera_url)
                VALUES (?, ?, ?)
            ''', (room_id, camera_name, camera_url))
            
            conn.commit()
            flash('Camera added successfully!', 'success')
        
        except Exception as e:
            conn.rollback()
            flash(f'Error adding camera: {str(e)}', 'error')
        
        finally:
            conn.close()
        
        return redirect(url_for('manage_cameras'))
    
    conn = get_db_connection()
    
    # Get all rooms for dropdown
    rooms = conn.execute('SELECT * FROM rooms ORDER BY room_number').fetchall()
    
    # Get all cameras with room details
    cameras = conn.execute('''
        SELECT rc.*, r.room_number, r.room_type
        FROM room_cameras rc
        JOIN rooms r ON rc.room_id = r.id
        ORDER BY r.room_number
    ''').fetchall()
    
    conn.close()
    
    return render_template('manage_cameras.html', rooms=rooms, cameras=cameras)

@app.route('/toggle_camera/<int:camera_id>', methods=['POST'])
def toggle_camera(camera_id):
    """Toggle camera active status - Admin only"""
    if 'user_id' not in session or session['role'] != 'admin':
        flash('Access denied!', 'error')
        return redirect(url_for('manage_cameras'))
    
    conn = get_db_connection()
    
    # Toggle camera status
    conn.execute('''
        UPDATE room_cameras 
        SET is_active = CASE WHEN is_active = 1 THEN 0 ELSE 1 END,
            last_checked = CURRENT_TIMESTAMP
        WHERE id = ?
    ''', (camera_id,))
    
    conn.commit()
    conn.close()
    
    flash('Camera status updated!', 'success')
    return redirect(url_for('manage_cameras'))

@app.route('/delete_camera/<int:camera_id>', methods=['POST'])
def delete_camera(camera_id):
    """Delete camera - Admin only"""
    if 'user_id' not in session or session['role'] != 'admin':
        flash('Access denied!', 'error')
        return redirect(url_for('manage_cameras'))
    
    conn = get_db_connection()
    conn.execute('DELETE FROM room_cameras WHERE id = ?', (camera_id,))
    conn.commit()
    conn.close()
    
    flash('Camera deleted successfully!', 'success')
    return redirect(url_for('manage_cameras'))

# Lab Alert System Routes
@app.route('/lab_alerts')
def lab_alerts():
    """View lab alerts dashboard"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    # Check role-based access
    allowed_roles = ['admin', 'faculty', 'security', 'labcoordinator']
    if session['role'] not in allowed_roles:
        flash('Access denied! Lab alerts are restricted to authorized personnel.', 'error')
        return redirect(url_for('dashboard'))
    
    global lab_alert_system
    if not lab_alert_system:
        lab_alert_system = LabAlertSystem()
    
    # Get lab alerts
    unresolved_alerts = lab_alert_system.get_lab_alerts(unresolved_only=True)
    all_alerts = lab_alert_system.get_lab_alerts(unresolved_only=False)
    
    return render_template('lab_alerts.html', 
                         unresolved_alerts=unresolved_alerts,
                         all_alerts=all_alerts)

@app.route('/manage_lab_monitoring', methods=['GET', 'POST'])
def manage_lab_monitoring():
    """Manage lab monitoring configuration - Admin only"""
    if 'user_id' not in session or session['role'] != 'admin':
        flash('Access denied! Only administrators can manage lab monitoring.', 'error')
        return redirect(url_for('dashboard'))
    
    global lab_alert_system
    if not lab_alert_system:
        lab_alert_system = LabAlertSystem()
    
    if request.method == 'POST':
        lab_id = request.form.get('lab_id')
        camera_url = request.form.get('camera_url')
        alert_threshold = int(request.form.get('alert_threshold', 30))
        alert_email = request.form.get('alert_email')
        alert_phone = request.form.get('alert_phone')
        
        success = lab_alert_system.add_lab_monitoring(
            lab_id=lab_id,
            camera_url=camera_url,
            alert_threshold=alert_threshold,
            alert_email=alert_email,
            alert_phone=alert_phone
        )
        
        if success:
            flash('Lab monitoring configuration added successfully!', 'success')
            # Restart monitoring to include new lab
            lab_alert_system.stop_monitoring()
            lab_alert_system.start_monitoring()
        else:
            flash('Error adding lab monitoring configuration!', 'error')
        
        return redirect(url_for('manage_lab_monitoring'))
    
    # Get labs that are suitable for monitoring (labs only)
    conn = get_db_connection()
    labs = conn.execute('SELECT * FROM rooms WHERE room_type = "lab" ORDER BY room_number').fetchall()
    
    # Get existing monitoring configurations
    monitoring_configs = conn.execute('''
        SELECT lmc.*, r.room_number, r.room_type
        FROM lab_monitoring_config lmc
        JOIN rooms r ON lmc.lab_id = r.id
        ORDER BY r.room_number
    ''').fetchall()
    
    conn.close()
    
    return render_template('manage_lab_monitoring.html', 
                         labs=labs, 
                         monitoring_configs=monitoring_configs)

@app.route('/start_lab_monitoring', methods=['POST'])
def start_lab_monitoring():
    """Start lab monitoring system - Admin only"""
    if 'user_id' not in session or session['role'] != 'admin':
        flash('Access denied!', 'error')
        return redirect(url_for('dashboard'))
    
    global lab_alert_system
    if not lab_alert_system:
        lab_alert_system = LabAlertSystem()
    
    lab_alert_system.start_monitoring()
    flash('Lab monitoring system started successfully!', 'success')
    return redirect(url_for('manage_lab_monitoring'))

@app.route('/stop_lab_monitoring', methods=['POST'])
def stop_lab_monitoring():
    """Stop lab monitoring system - Admin only"""
    if 'user_id' not in session or session['role'] != 'admin':
        flash('Access denied!', 'error')
        return redirect(url_for('dashboard'))
    
    global lab_alert_system
    if lab_alert_system:
        lab_alert_system.stop_monitoring()
    
    flash('Lab monitoring system stopped!', 'info')
    return redirect(url_for('manage_lab_monitoring'))

@app.route('/resolve_lab_alert/<int:alert_id>', methods=['POST'])
def resolve_lab_alert(alert_id):
    """Resolve a lab alert"""
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    allowed_roles = ['admin', 'faculty', 'security', 'labcoordinator']
    if session['role'] not in allowed_roles:
        return jsonify({'error': 'Access denied'}), 403
    
    global lab_alert_system
    if not lab_alert_system:
        lab_alert_system = LabAlertSystem()
    
    success = lab_alert_system.resolve_alert(alert_id, session['user_id'])
    
    if success:
        return jsonify({'success': True, 'message': 'Alert resolved successfully'})
    else:
        return jsonify({'error': 'Error resolving alert'}), 500

@app.route('/lab_detection_logs/<int:lab_id>')
def lab_detection_logs(lab_id):
    """View person detection logs for a specific lab"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    allowed_roles = ['admin', 'faculty', 'security', 'labcoordinator']
    if session['role'] not in allowed_roles:
        flash('Access denied!', 'error')
        return redirect(url_for('dashboard'))
    
    conn = get_db_connection()
    
    # Get lab details
    lab = conn.execute('SELECT * FROM rooms WHERE id = ?', (lab_id,)).fetchone()
    
    if not lab:
        flash('Lab not found!', 'error')
        return redirect(url_for('lab_alerts'))
    
    # Get recent detection logs
    logs = conn.execute('''
        SELECT * FROM person_detection_logs 
        WHERE lab_id = ? 
        ORDER BY detection_time DESC 
        LIMIT 100
    ''', (lab_id,)).fetchall()
    
    conn.close()
    
    return render_template('lab_detection_logs.html', lab=lab, logs=logs)

@app.route('/add_lab_schedule', methods=['POST'])
def add_lab_schedule():
    """Add lab schedule for monitoring"""
    if 'user_id' not in session or session['role'] not in ['admin', 'faculty']:
        return jsonify({'error': 'Access denied'}), 403
    
    data = request.get_json()
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    lab_id = data.get('lab_id')
    day_of_week = data.get('day_of_week')
    start_time = data.get('start_time')
    end_time = data.get('end_time')
    expected_occupancy = data.get('expected_occupancy', 1)
    
    if not all([lab_id, day_of_week, start_time, end_time]):
        return jsonify({'error': 'Missing required fields'}), 400
    
    try:
        conn = get_db_connection()
        conn.execute('''
            INSERT INTO lab_schedule 
            (lab_id, day_of_week, start_time, end_time, expected_occupancy)
            VALUES (?, ?, ?, ?, ?)
        ''', (lab_id, day_of_week, start_time, end_time, expected_occupancy))
        
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'message': 'Lab schedule added successfully'})
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == "__main__":
    init_db()
    
    # Initialize and start lab alert system
    lab_alert_system = LabAlertSystem()
    
    # Example: Add a lab for monitoring (uncomment and modify as needed)
    # lab_alert_system.add_lab_monitoring(
    #     lab_id=3,  # Lab 103 (ID from rooms table)
    #     camera_url="http://192.168.1.100:8080/video",
    #     alert_threshold=30,
    #     alert_email="admin@campus.edu",
    #     alert_phone="+1234567890"
    # )
    
    # Start lab monitoring (uncomment to enable)
    # lab_alert_system.start_monitoring()
    
    # Debug flag can be controlled via environment; defaults to True for dev
    debug_flag = os.environ.get('FLASK_DEBUG', '1') in ['1', 'true', 'True']
    app.run(debug=debug_flag)

