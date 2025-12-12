import sqlite3
import os
from datetime import datetime, timedelta

DATABASE_PATH = 'library.db'

# ============================================
# STAGE 3: TRANSACTION AND ISOLATION LEVELS
# ============================================
# SQLite supports the following isolation levels:
# - DEFERRED (default): Locks are acquired lazily
# - IMMEDIATE: Acquires a reserved lock immediately
# - EXCLUSIVE: Acquires an exclusive lock immediately
#
# Python's sqlite3 module also supports:
# - None: Autocommit mode (each statement is committed immediately)
# - '' (empty string): Uses SQLite default
# - 'DEFERRED', 'IMMEDIATE', 'EXCLUSIVE': Explicit transaction modes

def get_db_connection(isolation_level=None):
    """
    Create a database connection with row factory for dict-like access.
    
    Args:
        isolation_level: Controls transaction behavior
            - None: Autocommit mode (default for simple reads)
            - 'DEFERRED': Delays locking until first write (good for read-heavy)
            - 'IMMEDIATE': Acquires write lock at BEGIN (prevents write conflicts)
            - 'EXCLUSIVE': Full exclusive lock (for critical operations)
    
    Returns:
        sqlite3.Connection with row factory configured
    """
    conn = sqlite3.connect(DATABASE_PATH, timeout=30.0)
    conn.row_factory = sqlite3.Row
    # Set isolation level for transaction control
    # isolation_level=None means autocommit mode
    if isolation_level is not None:
        conn.isolation_level = isolation_level
    return conn


def get_transaction_connection(isolation_level='IMMEDIATE'):
    """
    Create a database connection specifically for transactional operations.
    Uses IMMEDIATE isolation by default to prevent write conflicts.
    
    This is used for operations that modify multiple tables atomically,
    such as checkout (insert checkout + update book copies) and 
    return (update checkout + update book copies).
    
    Args:
        isolation_level: 'DEFERRED', 'IMMEDIATE', or 'EXCLUSIVE'
        
    Returns:
        sqlite3.Connection configured for transactions
    """
    conn = sqlite3.connect(DATABASE_PATH, timeout=30.0)
    conn.row_factory = sqlite3.Row
    conn.isolation_level = isolation_level
    return conn

def init_database():
    """Initialize the database with tables, indexes, and sample data"""
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    # Drop existing tables if they exist (for clean setup)
    cursor.execute('DROP TABLE IF EXISTS checkouts')
    cursor.execute('DROP TABLE IF EXISTS books')
    cursor.execute('DROP TABLE IF EXISTS members')
    cursor.execute('DROP TABLE IF EXISTS categories')
    cursor.execute('DROP TABLE IF EXISTS authors')
    
    # Create Authors table
    cursor.execute('''
        CREATE TABLE authors (
            author_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            country TEXT,
            birth_year INTEGER
        )
    ''')
    
    # Create Categories table
    cursor.execute('''
        CREATE TABLE categories (
            category_id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_name TEXT NOT NULL UNIQUE,
            description TEXT
        )
    ''')
    
    # Create Members table
    cursor.execute('''
        CREATE TABLE members (
            member_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            phone TEXT,
            age INTEGER,
            membership_date DATE NOT NULL,
            status TEXT DEFAULT 'active'
        )
    ''')
    
    # Create Books table
    cursor.execute('''
        CREATE TABLE books (
            book_id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            isbn TEXT UNIQUE,
            author_id INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            publication_year INTEGER,
            total_copies INTEGER DEFAULT 1,
            available_copies INTEGER DEFAULT 1,
            FOREIGN KEY (author_id) REFERENCES authors(author_id),
            FOREIGN KEY (category_id) REFERENCES categories(category_id)
        )
    ''')
    
    # Create Checkouts table
    cursor.execute('''
        CREATE TABLE checkouts (
            checkout_id INTEGER PRIMARY KEY AUTOINCREMENT,
            book_id INTEGER NOT NULL,
            member_id INTEGER NOT NULL,
            checkout_date DATE NOT NULL,
            due_date DATE NOT NULL,
            return_date DATE,
            status TEXT DEFAULT 'checked_out',
            FOREIGN KEY (book_id) REFERENCES books(book_id),
            FOREIGN KEY (member_id) REFERENCES members(member_id)
        )
    ''')
    
    # Create indexes for frequent queries
    # Index for filtering members by age (Requirement 2)
    cursor.execute('CREATE INDEX idx_members_age ON members(age)')
    
    # Index for filtering checkouts by date (Requirement 2)
    cursor.execute('CREATE INDEX idx_checkouts_date ON checkouts(checkout_date)')
    cursor.execute('CREATE INDEX idx_checkouts_status ON checkouts(status)')
    
    # Index for populating dropdowns (Requirement 3)
    cursor.execute('CREATE INDEX idx_books_author ON books(author_id)')
    cursor.execute('CREATE INDEX idx_books_category ON books(category_id)')
    
    # Index for searching books
    cursor.execute('CREATE INDEX idx_books_title ON books(title)')
    
    # Insert sample authors
    authors = [
        ('J.K. Rowling', 'United Kingdom', 1965),
        ('George Orwell', 'United Kingdom', 1903),
        ('Jane Austen', 'United Kingdom', 1775),
        ('Mark Twain', 'United States', 1835),
        ('Leo Tolstoy', 'Russia', 1828),
        ('Harper Lee', 'United States', 1926),
        ('F. Scott Fitzgerald', 'United States', 1896),
        ('Gabriel García Márquez', 'Colombia', 1927),
        ('Toni Morrison', 'United States', 1931),
        ('Haruki Murakami', 'Japan', 1949)
    ]
    cursor.executemany('INSERT INTO authors (name, country, birth_year) VALUES (?, ?, ?)', authors)
    
    # Insert sample categories
    categories = [
        ('Fiction', 'Fictional narratives and stories'),
        ('Science Fiction', 'Speculative fiction based on science'),
        ('Mystery', 'Mystery and detective stories'),
        ('Romance', 'Romantic fiction'),
        ('Fantasy', 'Fantasy and magical realism'),
        ('Classic', 'Classic literature'),
        ('Biography', 'Biographical works'),
        ('History', 'Historical non-fiction'),
        ('Self-Help', 'Self-improvement books'),
        ('Technology', 'Technology and computing')
    ]
    cursor.executemany('INSERT INTO categories (category_name, description) VALUES (?, ?)', categories)
    
    # Insert sample members
    members = [
        ('Alice Johnson', 'alice.johnson@email.com', '555-0101', 25, '2023-01-15', 'active'),
        ('Bob Smith', 'bob.smith@email.com', '555-0102', 34, '2023-02-20', 'active'),
        ('Carol Williams', 'carol.w@email.com', '555-0103', 28, '2023-03-10', 'active'),
        ('David Brown', 'david.brown@email.com', '555-0104', 42, '2022-11-05', 'active'),
        ('Emma Davis', 'emma.davis@email.com', '555-0105', 19, '2024-01-08', 'active'),
        ('Frank Miller', 'frank.m@email.com', '555-0106', 55, '2022-06-12', 'active'),
        ('Grace Lee', 'grace.lee@email.com', '555-0107', 31, '2023-08-22', 'active'),
        ('Henry Wilson', 'henry.w@email.com', '555-0108', 47, '2023-05-30', 'active')
    ]
    cursor.executemany('INSERT INTO members (name, email, phone, age, membership_date, status) VALUES (?, ?, ?, ?, ?, ?)', members)
    
    # Insert sample books
    books = [
        ("Harry Potter and the Philosopher's Stone", '978-0439708180', 1, 5, 1997, 3, 2),
        ('1984', '978-0451524935', 2, 1, 1949, 4, 3),
        ('Pride and Prejudice', '978-0141439518', 3, 6, 1813, 5, 4),
        ('The Adventures of Tom Sawyer', '978-0486400778', 4, 6, 1876, 3, 3),
        ('War and Peace', '978-0199232765', 5, 6, 1869, 2, 2),
        ('To Kill a Mockingbird', '978-0061120084', 6, 6, 1960, 4, 2),
        ('The Great Gatsby', '978-0743273565', 7, 6, 1925, 5, 3),
        ('One Hundred Years of Solitude', '978-0060883287', 8, 5, 1967, 3, 2),
        ('Beloved', '978-1400033416', 9, 1, 1987, 2, 2),
        ('Norwegian Wood', '978-0375704024', 10, 1, 1987, 3, 1),
        ('Animal Farm', '978-0451526342', 2, 1, 1945, 4, 4),
        ('Emma', '978-0141439587', 3, 4, 1815, 3, 3)
    ]
    cursor.executemany('''
        INSERT INTO books (title, isbn, author_id, category_id, publication_year, total_copies, available_copies)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', books)
    
    # Insert sample checkouts
    today = datetime.now().date()
    checkouts = [
        (1, 1, (today - timedelta(days=5)).isoformat(), (today + timedelta(days=9)).isoformat(), None, 'checked_out'),
        (6, 2, (today - timedelta(days=10)).isoformat(), (today + timedelta(days=4)).isoformat(), None, 'checked_out'),
        (10, 3, (today - timedelta(days=3)).isoformat(), (today + timedelta(days=11)).isoformat(), None, 'checked_out'),
        (2, 4, (today - timedelta(days=20)).isoformat(), (today - timedelta(days=6)).isoformat(), (today - timedelta(days=5)).isoformat(), 'returned'),
        (8, 5, (today - timedelta(days=8)).isoformat(), (today + timedelta(days=6)).isoformat(), None, 'checked_out'),
        (3, 6, (today - timedelta(days=25)).isoformat(), (today - timedelta(days=11)).isoformat(), (today - timedelta(days=10)).isoformat(), 'returned')
    ]
    cursor.executemany('''
        INSERT INTO checkouts (book_id, member_id, checkout_date, due_date, return_date, status)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', checkouts)
    
    conn.commit()
    conn.close()
    print("✅ Database initialized successfully with sample data!")
    print(f"📁 Database location: {os.path.abspath(DATABASE_PATH)}")

if __name__ == '__main__':
    init_database()

