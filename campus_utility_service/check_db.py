import sqlite3

def check_database():
    conn = sqlite3.connect('campus_db.sqlite')
    cursor = conn.cursor()
    
    # Check tables
    print("=== DATABASE TABLES ===")
    tables = cursor.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    for table in tables:
        print(f"- {table[0]}")
    
    # Check menu items
    print("\n=== CANTEEN MENU ITEMS ===")
    menu_items = cursor.execute("SELECT * FROM canteen_menu").fetchall()
    print(f"Total menu items: {len(menu_items)}")
    for item in menu_items[:5]:  # Show first 5
        print(f"  {item}")
    
    # Check bus schedules
    print("\n=== BUS SCHEDULES ===")
    bus_schedules = cursor.execute("SELECT * FROM bus_schedules").fetchall()
    print(f"Total bus schedules: {len(bus_schedules)}")
    for schedule in bus_schedules[:5]:  # Show first 5
        print(f"  {schedule}")
    
    # Check notifications
    print("\n=== NOTIFICATIONS ===")
    notifications = cursor.execute("SELECT * FROM notifications").fetchall()
    print(f"Total notifications: {len(notifications)}")
    for notif in notifications[:5]:  # Show first 5
        print(f"  {notif}")
    
    # Check users
    print("\n=== USERS ===")
    users = cursor.execute("SELECT id, username, role, full_name FROM users").fetchall()
    print(f"Total users: {len(users)}")
    for user in users:
        print(f"  {user}")
    
    conn.close()

if __name__ == "__main__":
    check_database()
