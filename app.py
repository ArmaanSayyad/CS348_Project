from flask import Flask, render_template, request, jsonify, redirect, url_for
import sqlite3
from datetime import datetime, timedelta
from database import get_db_connection, get_transaction_connection, init_database, DATABASE_PATH
import os
import time

app = Flask(__name__)

# Initialize database if it doesn't exist
if not os.path.exists(DATABASE_PATH):
    init_database()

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
    """INSERT - Create a new member (Requirement 1a)"""
    data = request.json
    
    # Validate input
    if not data.get('name') or not data.get('email'):
        return jsonify({'error': 'Name and email are required'}), 400
    
    conn = get_db_connection()
    try:
        # Using prepared statement to prevent SQL injection
        cursor = conn.execute('''
            INSERT INTO members (name, email, phone, age, membership_date, status)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            data['name'],
            data['email'],
            data.get('phone', ''),
            data.get('age'),
            data.get('membership_date', datetime.now().date().isoformat()),
            data.get('status', 'active')
        ))
        conn.commit()
        member_id = cursor.lastrowid
        conn.close()
        return jsonify({'success': True, 'member_id': member_id, 'message': 'Member created successfully'}), 201
    except sqlite3.IntegrityError as e:
        conn.close()
        return jsonify({'error': f'Database error: {str(e)}'}), 400

@app.route('/api/members/<int:member_id>', methods=['PUT'])
def update_member(member_id):
    """UPDATE - Update an existing member (Requirement 1a)"""
    data = request.json
    
    conn = get_db_connection()
    # Using prepared statement to prevent SQL injection
    cursor = conn.execute('''
        UPDATE members
        SET name = ?, email = ?, phone = ?, age = ?, status = ?
        WHERE member_id = ?
    ''', (
        data['name'],
        data['email'],
        data.get('phone', ''),
        data.get('age'),
        data.get('status', 'active'),
        member_id
    ))
    conn.commit()
    
    if cursor.rowcount == 0:
        conn.close()
        return jsonify({'error': 'Member not found'}), 404
    
    conn.close()
    return jsonify({'success': True, 'message': 'Member updated successfully'})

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

# ============================================
# STAGE 3: TRANSACTIONS DEMONSTRATION
# ============================================

@app.route('/transactions')
def transactions_page():
    """
    Transactions demonstration page (Stage 3 Requirement)
    Shows how transactions work and demonstrates concurrent access scenarios
    """
    return render_template('transactions.html')


@app.route('/api/transactions/info', methods=['GET'])
def get_transaction_info():
    """
    Get information about how transactions are implemented in this application.
    This endpoint is used for the Stage 3 demo to explain transaction concepts.
    """
    return jsonify({
        'database': 'SQLite',
        'isolation_levels_supported': ['DEFERRED', 'IMMEDIATE', 'EXCLUSIVE'],
        'default_isolation_level': 'IMMEDIATE',
        'transactional_operations': [
            {
                'endpoint': 'POST /api/checkouts',
                'operations': ['INSERT checkout record', 'UPDATE book available_copies'],
                'isolation_level': 'IMMEDIATE',
                'description': 'Creates a checkout and decrements available copies atomically'
            },
            {
                'endpoint': 'PUT /api/checkouts/<id>/return',
                'operations': ['UPDATE checkout status', 'UPDATE book available_copies'],
                'isolation_level': 'IMMEDIATE',
                'description': 'Returns a book and increments available copies atomically'
            }
        ],
        'isolation_level_explanations': {
            'DEFERRED': 'Locks are acquired only when needed. Good for read-heavy workloads.',
            'IMMEDIATE': 'Write lock acquired at BEGIN. Prevents write conflicts between transactions.',
            'EXCLUSIVE': 'Full exclusive lock. No other connections can read or write.'
        },
        'why_immediate': 'We use IMMEDIATE isolation level because checkout/return operations '
                        'modify multiple tables. IMMEDIATE ensures that once we start a transaction, '
                        'no other transaction can modify the same data until we commit or rollback.'
    })


@app.route('/api/transactions/simulate-concurrent', methods=['POST'])
def simulate_concurrent_access():
    """
    Simulate a concurrent access scenario to demonstrate transaction isolation.
    
    This endpoint simulates what would happen if two users tried to checkout
    the same book simultaneously. With proper transaction handling:
    - User 1 gets the lock first and completes their checkout
    - User 2 waits for the lock, then either succeeds or fails based on availability
    
    Without transactions, both users might read available_copies=1 and both
    try to checkout, leaving available_copies=-1 (data corruption).
    """
    data = request.json
    book_id = data.get('book_id')
    simulate_delay = data.get('delay', 2)  # Seconds to hold the lock
    
    conn = get_transaction_connection(isolation_level='EXCLUSIVE')  # Use EXCLUSIVE for demo
    
    try:
        # Read current state
        book = conn.execute(
            'SELECT title, available_copies FROM books WHERE book_id = ?',
            (book_id,)
        ).fetchone()
        
        if book is None:
            conn.rollback()
            conn.close()
            return jsonify({'error': 'Book not found'}), 404
        
        initial_copies = book['available_copies']
        
        # Simulate processing time (this holds the lock)
        time.sleep(simulate_delay)
        
        # Check availability after the delay
        if initial_copies <= 0:
            conn.rollback()
            conn.close()
            return jsonify({
                'success': False,
                'message': 'Book not available',
                'initial_copies': initial_copies,
                'simulation_info': f'Lock held for {simulate_delay} seconds, then released (no change made)'
            })
        
        # In a real scenario, we would do the checkout here
        # For demo purposes, we just show that the lock was held
        conn.rollback()  # We don't actually make changes in this simulation
        conn.close()
        
        return jsonify({
            'success': True,
            'message': 'Simulation completed',
            'book_title': book['title'],
            'available_copies': initial_copies,
            'simulation_info': f'EXCLUSIVE lock held for {simulate_delay} seconds. '
                              f'Other transactions would wait during this time.'
        })
        
    except sqlite3.OperationalError as e:
        conn.rollback()
        conn.close()
        return jsonify({
            'error': f'Lock conflict: {str(e)}',
            'simulation_info': 'Another transaction is holding the lock. This demonstrates isolation!'
        }), 503


@app.route('/api/transactions/test-rollback', methods=['POST'])
def test_rollback():
    """
    Demonstrate rollback behavior by intentionally causing an error mid-transaction.
    
    This endpoint shows that if an error occurs after the first operation
    but before the commit, all changes are rolled back.
    """
    data = request.json
    book_id = data.get('book_id', 1)
    member_id = data.get('member_id', 1)
    simulate_error = data.get('simulate_error', True)
    
    conn = get_transaction_connection(isolation_level='IMMEDIATE')
    
    try:
        # Get initial state
        book_before = conn.execute(
            'SELECT available_copies FROM books WHERE book_id = ?',
            (book_id,)
        ).fetchone()
        
        if book_before is None:
            conn.rollback()
            conn.close()
            return jsonify({'error': 'Book not found'}), 404
        
        initial_copies = book_before['available_copies']
        
        # OPERATION 1: Decrement available copies (this will be rolled back if error occurs)
        conn.execute('''
            UPDATE books SET available_copies = available_copies - 1 WHERE book_id = ?
        ''', (book_id,))
        
        # Check the "in-transaction" state (not yet committed)
        book_during = conn.execute(
            'SELECT available_copies FROM books WHERE book_id = ?',
            (book_id,)
        ).fetchone()
        
        mid_transaction_copies = book_during['available_copies']
        
        if simulate_error:
            # Simulate an error (e.g., network issue, constraint violation)
            # This will trigger rollback
            raise Exception("Simulated error to demonstrate rollback")
        
        # OPERATION 2: Would create checkout record (we never get here if error)
        checkout_date = datetime.now().date().isoformat()
        due_date = (datetime.now().date() + timedelta(days=14)).isoformat()
        conn.execute('''
            INSERT INTO checkouts (book_id, member_id, checkout_date, due_date, status)
            VALUES (?, ?, ?, ?, 'checked_out')
        ''', (book_id, member_id, checkout_date, due_date))
        
        conn.commit()
        conn.close()
        
        return jsonify({
            'success': True,
            'message': 'Transaction committed (no error simulated)',
            'initial_copies': initial_copies,
            'final_copies': mid_transaction_copies
        })
        
    except Exception as e:
        # ROLLBACK - undo all changes made in this transaction
        conn.rollback()
        
        # Verify the rollback worked by checking the current state
        conn2 = get_db_connection()
        book_after = conn2.execute(
            'SELECT available_copies FROM books WHERE book_id = ?',
            (book_id,)
        ).fetchone()
        conn2.close()
        conn.close()
        
        final_copies = book_after['available_copies'] if book_after else None
        
        return jsonify({
            'success': False,
            'message': 'Transaction rolled back due to error',
            'error': str(e),
            'initial_copies': initial_copies,
            'mid_transaction_copies': mid_transaction_copies,
            'final_copies_after_rollback': final_copies,
            'rollback_verified': initial_copies == final_copies,
            'explanation': 'Even though available_copies was decremented to '
                          f'{mid_transaction_copies} during the transaction, '
                          f'the ROLLBACK restored it to {final_copies}.'
        })


if __name__ == '__main__':
    app.run(debug=True, port=5000)

