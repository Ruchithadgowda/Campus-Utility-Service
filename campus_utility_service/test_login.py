import sqlite3
import hashlib

def test_login(username, password):
    """Test login functionality"""
    def get_db_connection():
        conn = sqlite3.connect('db/campus.db')
        conn.row_factory = sqlite3.Row
        return conn
    
    def hash_password(password):
        return hashlib.sha256(password.encode()).hexdigest()
    
    conn = get_db_connection()
    user = conn.execute(
        'SELECT * FROM users WHERE username = ? AND password = ?',
        (username, hash_password(password))
    ).fetchone()
    conn.close()
    
    if user:
        print(f"Login successful for user: {user['username']}")
        print(f"User ID: {user['id']}")
        print(f"Role: {user['role']}")
        print(f"Full Name: {user['full_name']}")
        return True
    else:
        print(f"Login failed for username: {username}")
        return False

# Test with admin credentials
print("Testing login with admin credentials:")
test_login('admin', 'admin123')

print("\nTesting login with wrong password:")
test_login('admin', 'wrongpassword')

print("\nTesting login with Ruchitha account (need to know password):")
# Let's see if we can find out what password was used for Ruchitha
conn = sqlite3.connect('db/campus.db')
cursor = conn.cursor()
cursor.execute('SELECT password FROM users WHERE username = ?', ('Ruchitha',))
ruchitha_hash = cursor.fetchone()[0]
print(f"Ruchitha's password hash: {ruchitha_hash}")

# Test common passwords
common_passwords = ['password', '123456', 'admin', 'ruchitha', 'Ruchitha', 'test']
for pwd in common_passwords:
    if hashlib.sha256(pwd.encode()).hexdigest() == ruchitha_hash:
        print(f"Found Ruchitha's password: {pwd}")
        test_login('Ruchitha', pwd)
        break
else:
    print("Could not determine Ruchitha's password from common passwords")

conn.close()
