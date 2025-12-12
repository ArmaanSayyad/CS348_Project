from flask import Flask, render_template, request, jsonify, redirect, url_for
import sqlite3
from datetime import datetime, timedelta
from database import get_db_connection, get_transaction_connection, init_database, DATABASE_PATH
import os
import re

app = Flask(__name__)

# Initialize database if it doesn't exist
if not os.path.exists(DATABASE_PATH):
    init_database()

# ============================================
# STAGE 3: SQL INJECTION PREVENTION
# Input Sanitization and Validation Helpers
# ============================================

def sanitize_string(value, max_length=255):
    """
    Sanitize string input to prevent injection attacks.
    
    Defense-in-depth: Even though we use prepared statements,
    sanitizing input provides an additional layer of security.
    
    Actions:
    1. Convert to string (type safety)
    2. Strip leading/trailing whitespace
    3. Remove control characters (ASCII 0-31 except tab, newline)
    4. Limit length to prevent buffer overflow attacks
    5. Remove null bytes which can truncate strings
    """
    if value is None:
        return None
    
    # Convert to string
    value = str(value)
    
    # Strip whitespace
    value = value.strip()
    
    # Remove null bytes (can cause string truncation attacks)
    value = value.replace('\x00', '')
    
    # Remove control characters except tab and newline
    value = ''.join(char for char in value if ord(char) >= 32 or char in '\t\n')
    
    # Limit length
    if len(value) > max_length:
        value = value[:max_length]
    
    return value


def validate_email(email):
    """
    Validate email format using regex.
    Returns (is_valid, error_message)
    """
    if not email:
        return False, "Email is required"
    
    # Basic email regex pattern
    email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    
    if not re.match(email_pattern, email):
        return False, "Invalid email format"
    
    if len(email) > 254:  # RFC 5321 limit
        return False, "Email too long (max 254 characters)"
    
    return True, None


def validate_phone(phone):
    """
    Validate phone number format.
    Allows digits, spaces, dashes, parentheses, and plus sign.
    Returns (is_valid, error_message)
    """
    if not phone:
        return True, None  # Phone is optional
    
    # Allow only phone-safe characters
    phone_pattern = r'^[\d\s\-\(\)\+\.]+$'
    
    if not re.match(phone_pattern, phone):
        return False, "Invalid phone format (use only digits, spaces, dashes, parentheses)"
    
    if len(phone) > 20:
        return False, "Phone number too long (max 20 characters)"
    
    return True, None


def validate_age(age):
    """
    Validate age is a reasonable value.
    Returns (is_valid, error_message)
    """
    if age is None:
        return True, None  # Age is optional
    
    try:
        age = int(age)
    except (ValueError, TypeError):
        return False, "Age must be a number"
    
    if age < 0:
        return False, "Age cannot be negative"
    
    if age > 150:
        return False, "Age must be 150 or less"
    
    return True, None


def validate_name(name):
    """
    Validate name field.
    Returns (is_valid, error_message)
    """
    if not name:
        return False, "Name is required"
    
    if len(name) < 1:
        return False, "Name cannot be empty"
    
    if len(name) > 100:
        return False, "Name too long (max 100 characters)"
    
    return True, None


def validate_member_data(data, is_update=False):
    """
    Validate all member data fields.
    Returns (is_valid, errors_dict, sanitized_data)
    """
    errors = {}
    sanitized = {}
    
    # Sanitize and validate name
    sanitized['name'] = sanitize_string(data.get('name'), max_length=100)
    is_valid, error = validate_name(sanitized['name'])
    if not is_valid:
        errors['name'] = error
    
    # Sanitize and validate email
    sanitized['email'] = sanitize_string(data.get('email'), max_length=254)
    is_valid, error = validate_email(sanitized['email'])
    if not is_valid:
        errors['email'] = error
    
    # Sanitize and validate phone
    sanitized['phone'] = sanitize_string(data.get('phone', ''), max_length=20)
    is_valid, error = validate_phone(sanitized['phone'])
    if not is_valid:
        errors['phone'] = error
    
    # Validate age
    age = data.get('age')
    if age is not None and age != '':
        is_valid, error = validate_age(age)
        if not is_valid:
            errors['age'] = error
        else:
            sanitized['age'] = int(age)
    else:
        sanitized['age'] = None
    
    # Validate status (whitelist approach)
    status = data.get('status', 'active')
    if status not in ['active', 'inactive']:
        errors['status'] = "Status must be 'active' or 'inactive'"
    else:
        sanitized['status'] = status
    
    return len(errors) == 0, errors, sanitized


def safe_error_response(error, context="operation"):
    """
    Return a safe error message that doesn't expose SQL details.
    This prevents information leakage that could help attackers.
    """
    error_str = str(error).lower()
    
    # Map common database errors to safe messages
    if 'unique constraint' in error_str or 'unique' in error_str:
        return "A record with this information already exists"
    elif 'foreign key' in error_str:
        return "Referenced record does not exist"
    elif 'not null' in error_str:
        return "Required field is missing"
    else:
        # Generic message that doesn't expose internals
        return f"Unable to complete {context}. Please check your input and try again."


# ============================================
# REQUIREMENT 1: CRUD OPERATIONS ON MEMBERS
# ============================================

@app.route('/')
def index():
    """Home page with navigation"""
    return render_template('index.html')

@app.route('/members')
def members_page():
    """Display all members (Requirement 1 - Show data)"""
    conn = get_db_connection()
    members = conn.execute('SELECT * FROM members ORDER BY member_id').fetchall()
    conn.close()
    return render_template('members.html', members=members)

@app.route('/api/members', methods=['GET'])
def get_members():
    """Get all members (API endpoint)"""
    conn = get_db_connection()
    members = conn.execute('SELECT * FROM members ORDER BY member_id').fetchall()
    conn.close()
    return jsonify([dict(m) for m in members])

@app.route('/api/members/<int:member_id>', methods=['GET'])
def get_member(member_id):
    """Get a specific member by ID"""
    conn = get_db_connection()
    # Using prepared statement (parameterized query) for security
    member = conn.execute('SELECT * FROM members WHERE member_id = ?', (member_id,)).fetchone()
    conn.close()
    if member is None:
        return jsonify({'error': 'Member not found'}), 404
    return jsonify(dict(member))

@app.route('/api/members', methods=['POST'])
def create_member():
    """
    INSERT - Create a new member (Requirement 1a)
    
    SQL Injection Prevention (Stage 3):
    1. Input Sanitization - sanitize_string() removes dangerous characters
    2. Input Validation - validate_member_data() checks format and constraints
    3. Prepared Statements - ? placeholders separate SQL from data
    4. Safe Error Messages - safe_error_response() hides SQL details
    """
    data = request.json
    
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    # STEP 1 & 2: Sanitize and validate all input
    is_valid, errors, sanitized = validate_member_data(data)
    
    if not is_valid:
        return jsonify({
            'error': 'Validation failed',
            'details': errors
        }), 400
    
    conn = get_db_connection()
    try:
        # STEP 3: Using prepared statement to prevent SQL injection
        # The ? placeholders ensure user input is treated as DATA, not SQL code
        cursor = conn.execute('''
            INSERT INTO members (name, email, phone, age, membership_date, status)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            sanitized['name'],      # Sanitized and validated
            sanitized['email'],     # Sanitized and validated
            sanitized['phone'],     # Sanitized and validated
            sanitized['age'],       # Validated as integer or None
            data.get('membership_date', datetime.now().date().isoformat()),
            sanitized['status']     # Validated against whitelist
        ))
        conn.commit()
        member_id = cursor.lastrowid
        conn.close()
        return jsonify({'success': True, 'member_id': member_id, 'message': 'Member created successfully'}), 201
    except sqlite3.IntegrityError as e:
        conn.close()
        # STEP 4: Safe error message that doesn't expose SQL details
        return jsonify({'error': safe_error_response(e, 'member creation')}), 400
    except Exception as e:
        conn.close()
        return jsonify({'error': safe_error_response(e, 'member creation')}), 500

@app.route('/api/members/<int:member_id>', methods=['PUT'])
def update_member(member_id):
    """
    UPDATE - Update an existing member (Requirement 1a)
    
    SQL Injection Prevention (Stage 3):
    1. Input Sanitization - sanitize_string() removes dangerous characters
    2. Input Validation - validate_member_data() checks format and constraints
    3. Prepared Statements - ? placeholders separate SQL from data
    4. Safe Error Messages - safe_error_response() hides SQL details
    """
    data = request.json
    
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    # STEP 1 & 2: Sanitize and validate all input
    is_valid, errors, sanitized = validate_member_data(data, is_update=True)
    
    if not is_valid:
        return jsonify({
            'error': 'Validation failed',
            'details': errors
        }), 400
    
    conn = get_db_connection()
    try:
        # STEP 3: Using prepared statement to prevent SQL injection
        cursor = conn.execute('''
            UPDATE members
            SET name = ?, email = ?, phone = ?, age = ?, status = ?
            WHERE member_id = ?
        ''', (
            sanitized['name'],      # Sanitized and validated
            sanitized['email'],     # Sanitized and validated
            sanitized['phone'],     # Sanitized and validated
            sanitized['age'],       # Validated as integer or None
            sanitized['status'],    # Validated against whitelist
            member_id               # From URL parameter (integer enforced by Flask)
        ))
        conn.commit()
        
        if cursor.rowcount == 0:
            conn.close()
            return jsonify({'error': 'Member not found'}), 404
        
        conn.close()
        return jsonify({'success': True, 'message': 'Member updated successfully'})
    except sqlite3.IntegrityError as e:
        conn.close()
        # STEP 4: Safe error message
        return jsonify({'error': safe_error_response(e, 'member update')}), 400
    except Exception as e:
        conn.close()
        return jsonify({'error': safe_error_response(e, 'member update')}), 500

@app.route('/api/members/<int:member_id>', methods=['DELETE'])
def delete_member(member_id):
    """DELETE - Delete a member (Requirement 1a)"""
    conn = get_db_connection()
    
    # Check if member has active checkouts
    checkouts = conn.execute(
        'SELECT COUNT(*) as count FROM checkouts WHERE member_id = ? AND status = ?',
        (member_id, 'checked_out')
    ).fetchone()
    
    if checkouts['count'] > 0:
        conn.close()
        return jsonify({'error': 'Cannot delete member with active checkouts'}), 400
    
    # Using prepared statement to prevent SQL injection
    cursor = conn.execute('DELETE FROM members WHERE member_id = ?', (member_id,))
    conn.commit()
    
    if cursor.rowcount == 0:
        conn.close()
        return jsonify({'error': 'Member not found'}), 404
    
    conn.close()
    return jsonify({'success': True, 'message': 'Member deleted successfully'})

# ============================================
# REQUIREMENT 2: FILTERING AND REPORTS
# ============================================

@app.route('/reports')
def reports_page():
    """Reports page (Requirement 2)"""
    return render_template('reports.html')

@app.route('/api/reports/members-filter', methods=['POST'])
def filter_members():
    """Filter members by age range (Requirement 2b)"""
    data = request.json
    min_age = data.get('min_age', 0)
    max_age = data.get('max_age', 120)
    
    conn = get_db_connection()
    # Using prepared statements with parameters for security
    # This query uses the idx_members_age index for performance
    query = '''
        SELECT m.*, 
               COUNT(c.checkout_id) as total_checkouts,
               SUM(CASE WHEN c.status = 'checked_out' THEN 1 ELSE 0 END) as active_checkouts
        FROM members m
        LEFT JOIN checkouts c ON m.member_id = c.member_id
        WHERE m.age BETWEEN ? AND ?
        GROUP BY m.member_id
        ORDER BY m.age, m.name
    '''
    members = conn.execute(query, (min_age, max_age)).fetchall()
    conn.close()
    
    return jsonify([dict(m) for m in members])

@app.route('/api/reports/checkouts-filter', methods=['POST'])
def filter_checkouts():
    """Filter checkouts by date range (Requirement 2b)"""
    data = request.json
    start_date = data.get('start_date')
    end_date = data.get('end_date')
    status = data.get('status', 'all')
    
    conn = get_db_connection()
    # Using prepared statements with parameters for security
    # This query uses the idx_checkouts_date and idx_checkouts_status indexes
    query = '''
        SELECT c.*,
               b.title as book_title,
               b.isbn,
               m.name as member_name,
               m.email as member_email,
               a.name as author_name
        FROM checkouts c
        JOIN books b ON c.book_id = b.book_id
        JOIN members m ON c.member_id = m.member_id
        JOIN authors a ON b.author_id = a.author_id
        WHERE c.checkout_date BETWEEN ? AND ?
    '''
    
    params = [start_date, end_date]
    
    if status != 'all':
        query += ' AND c.status = ?'
        params.append(status)
    
    query += ' ORDER BY c.checkout_date DESC'
    
    checkouts = conn.execute(query, params).fetchall()
    conn.close()
    
    return jsonify([dict(c) for c in checkouts])

# ============================================
# REQUIREMENT 3: DYNAMIC UI FROM DATABASE
# ============================================

@app.route('/api/authors', methods=['GET'])
def get_authors():
    """Get all authors for dropdown (Requirement 3c - Dynamic UI)"""
    conn = get_db_connection()
    # This query uses the authors table to populate dropdowns dynamically
    authors = conn.execute('SELECT * FROM authors ORDER BY name').fetchall()
    conn.close()
    return jsonify([dict(a) for a in authors])

@app.route('/api/categories', methods=['GET'])
def get_categories():
    """Get all categories for dropdown/checkboxes (Requirement 3c - Dynamic UI)"""
    conn = get_db_connection()
    # This query uses the categories table to populate checkboxes dynamically
    categories = conn.execute('SELECT * FROM categories ORDER BY category_name').fetchall()
    conn.close()
    return jsonify([dict(c) for c in categories])

@app.route('/api/books', methods=['GET'])
def get_books():
    """Get all books with author and category info"""
    conn = get_db_connection()
    # Join query to get complete book information
    books = conn.execute('''
        SELECT b.*, a.name as author_name, c.category_name
        FROM books b
        JOIN authors a ON b.author_id = a.author_id
        JOIN categories c ON b.category_id = c.category_id
        ORDER BY b.title
    ''').fetchall()
    conn.close()
    return jsonify([dict(b) for b in books])

@app.route('/api/books/available', methods=['GET'])
def get_available_books():
    """Get available books for checkout dropdown (Requirement 3c)"""
    conn = get_db_connection()
    books = conn.execute('''
        SELECT b.book_id, b.title, a.name as author_name, b.available_copies
        FROM books b
        JOIN authors a ON b.author_id = a.author_id
        WHERE b.available_copies > 0
        ORDER BY b.title
    ''').fetchall()
    conn.close()
    return jsonify([dict(b) for b in books])

# ============================================
# BOOKS CRUD OPERATIONS
# ============================================

@app.route('/books')
def books_page():
    """Display all books"""
    return render_template('books.html')

@app.route('/api/books', methods=['POST'])
def create_book():
    """Create a new book"""
    data = request.json
    
    conn = get_db_connection()
    try:
        cursor = conn.execute('''
            INSERT INTO books (title, isbn, author_id, category_id, publication_year, total_copies, available_copies)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            data['title'],
            data.get('isbn'),
            data['author_id'],
            data['category_id'],
            data.get('publication_year'),
            data.get('total_copies', 1),
            data.get('available_copies', 1)
        ))
        conn.commit()
        book_id = cursor.lastrowid
        conn.close()
        return jsonify({'success': True, 'book_id': book_id, 'message': 'Book created successfully'}), 201
    except sqlite3.IntegrityError as e:
        conn.close()
        return jsonify({'error': f'Database error: {str(e)}'}), 400

# ============================================
# CHECKOUTS OPERATIONS
# ============================================

@app.route('/checkouts')
def checkouts_page():
    """Display checkouts management page"""
    return render_template('checkouts.html')

@app.route('/api/checkouts', methods=['GET'])
def get_checkouts():
    """Get all checkouts"""
    conn = get_db_connection()
    checkouts = conn.execute('''
        SELECT c.*,
               b.title as book_title,
               m.name as member_name,
               a.name as author_name
        FROM checkouts c
        JOIN books b ON c.book_id = b.book_id
        JOIN members m ON c.member_id = m.member_id
        JOIN authors a ON b.author_id = a.author_id
        ORDER BY c.checkout_date DESC
    ''').fetchall()
    conn.close()
    return jsonify([dict(c) for c in checkouts])

@app.route('/api/checkouts', methods=['POST'])
def create_checkout():
    """
    Create a new checkout - TRANSACTIONAL OPERATION
    
    Stage 3 Requirement: This operation demonstrates transaction handling.
    We use IMMEDIATE isolation level to acquire a write lock at the start,
    preventing other transactions from modifying the same data concurrently.
    
    This transaction involves TWO operations that must succeed or fail together:
    1. INSERT a new checkout record
    2. UPDATE the book's available_copies (decrement by 1)
    
    If either operation fails, we ROLLBACK to maintain data consistency.
    """
    data = request.json
    
    # Use transaction connection with IMMEDIATE isolation level
    # IMMEDIATE: Acquires a reserved lock at BEGIN, preventing write conflicts
    # This ensures that if two users try to checkout the same book simultaneously,
    # one will wait until the other's transaction completes
    conn = get_transaction_connection(isolation_level='IMMEDIATE')
    
    try:
        # BEGIN TRANSACTION (implicit with isolation_level set)
        # The IMMEDIATE isolation level means we acquire a write lock now
        
        # Check if book is available (within the transaction)
        book = conn.execute(
            'SELECT available_copies FROM books WHERE book_id = ?',
            (data['book_id'],)
        ).fetchone()
        
        if book is None:
            conn.rollback()
            conn.close()
            return jsonify({'error': 'Book not found'}), 404
        
        if book['available_copies'] <= 0:
            conn.rollback()
            conn.close()
            return jsonify({'error': 'Book not available - all copies are checked out'}), 400
        
        # OPERATION 1: Create checkout record
        checkout_date = datetime.now().date().isoformat()
        due_date = (datetime.now().date() + timedelta(days=14)).isoformat()
        
        cursor = conn.execute('''
            INSERT INTO checkouts (book_id, member_id, checkout_date, due_date, status)
            VALUES (?, ?, ?, ?, 'checked_out')
        ''', (data['book_id'], data['member_id'], checkout_date, due_date))
        
        checkout_id = cursor.lastrowid
        
        # OPERATION 2: Update available copies (decrement)
        conn.execute('''
            UPDATE books
            SET available_copies = available_copies - 1
            WHERE book_id = ? AND available_copies > 0
        ''', (data['book_id'],))
        
        # COMMIT TRANSACTION - Both operations succeeded
        conn.commit()
        conn.close()
        
        return jsonify({
            'success': True, 
            'checkout_id': checkout_id, 
            'message': 'Book checked out successfully',
            'transaction_info': 'Transaction committed with IMMEDIATE isolation level'
        }), 201
        
    except sqlite3.IntegrityError as e:
        # ROLLBACK on integrity constraint violation
        conn.rollback()
        conn.close()
        return jsonify({
            'error': f'Database integrity error: {str(e)}',
            'transaction_info': 'Transaction rolled back'
        }), 400
        
    except sqlite3.OperationalError as e:
        # ROLLBACK on operational error (e.g., database locked, timeout)
        conn.rollback()
        conn.close()
        return jsonify({
            'error': f'Database operation error: {str(e)}',
            'transaction_info': 'Transaction rolled back due to lock conflict'
        }), 503
        
    except Exception as e:
        # ROLLBACK on any other error
        conn.rollback()
        conn.close()
        return jsonify({
            'error': f'Unexpected error: {str(e)}',
            'transaction_info': 'Transaction rolled back'
        }), 500

@app.route('/api/checkouts/<int:checkout_id>/return', methods=['PUT'])
def return_book(checkout_id):
    """
    Return a book - TRANSACTIONAL OPERATION
    
    Stage 3 Requirement: This operation demonstrates transaction handling.
    We use IMMEDIATE isolation level to ensure atomic updates.
    
    This transaction involves TWO operations that must succeed or fail together:
    1. UPDATE the checkout record (set return_date and status)
    2. UPDATE the book's available_copies (increment by 1)
    
    If either operation fails, we ROLLBACK to maintain data consistency.
    Without transactions, if the checkout was updated but the book copies
    update failed, we'd have inconsistent data.
    """
    # Use transaction connection with IMMEDIATE isolation level
    conn = get_transaction_connection(isolation_level='IMMEDIATE')
    
    try:
        # BEGIN TRANSACTION (implicit with isolation_level set)
        
        # Get checkout info (within the transaction for consistency)
        checkout = conn.execute(
            'SELECT book_id, status FROM checkouts WHERE checkout_id = ?',
            (checkout_id,)
        ).fetchone()
        
        if checkout is None:
            conn.rollback()
            conn.close()
            return jsonify({'error': 'Checkout not found'}), 404
        
        if checkout['status'] == 'returned':
            conn.rollback()
            conn.close()
            return jsonify({'error': 'Book already returned'}), 400
        
        # OPERATION 1: Update checkout record
        return_date = datetime.now().date().isoformat()
        conn.execute('''
            UPDATE checkouts
            SET return_date = ?, status = 'returned'
            WHERE checkout_id = ? AND status = 'checked_out'
        ''', (return_date, checkout_id))
        
        # OPERATION 2: Update available copies (increment)
        conn.execute('''
            UPDATE books
            SET available_copies = available_copies + 1
            WHERE book_id = ?
        ''', (checkout['book_id'],))
        
        # COMMIT TRANSACTION - Both operations succeeded
        conn.commit()
        conn.close()
        
        return jsonify({
            'success': True, 
            'message': 'Book returned successfully',
            'transaction_info': 'Transaction committed with IMMEDIATE isolation level'
        })
        
    except sqlite3.OperationalError as e:
        # ROLLBACK on operational error
        conn.rollback()
        conn.close()
        return jsonify({
            'error': f'Database operation error: {str(e)}',
            'transaction_info': 'Transaction rolled back'
        }), 503
        
    except Exception as e:
        # ROLLBACK on any other error
        conn.rollback()
        conn.close()
        return jsonify({
            'error': f'Unexpected error: {str(e)}',
            'transaction_info': 'Transaction rolled back'
        }), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)

