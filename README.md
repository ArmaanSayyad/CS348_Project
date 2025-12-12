# Library Management System

**Course:** CS348 - Introduction to Database Systems  
**Stage 2 Due Date:** 11/7/2025  
**Stage 3 Due Date:** 12/12/2025  

**Database:** SQLite with prepared statements for SQL injection protection  
**Backend:** Python Flask  
**Frontend:** HTML/CSS/JavaScript

---

## 📋 Project Overview

A complete Library Management System that demonstrates database concepts including:

- ✅ Database design with normalized tables, primary keys, and foreign keys
- ✅ CRUD operations with prepared statements (SQL injection protection)
- ✅ Filtering and reporting with range queries
- ✅ Dynamic UI components populated from database
- ✅ Indexes for query optimization
- ✅ Transactions with isolation levels and rollback support
- ✅ Input sanitization and validation (defense-in-depth security)

---

## 🗄️ Database Design

### Tables & Relationships

**5 Tables with Primary Keys (PK) and Foreign Keys (FK):**

| Table | Primary Key | Foreign Keys | Description |
|-------|-------------|--------------|-------------|
| `authors` | `author_id` | - | Author information |
| `categories` | `category_id` | - | Book genres/categories |
| `members` | `member_id` | - | Library members |
| `books` | `book_id` | `author_id`, `category_id` | Book inventory |
| `checkouts` | `checkout_id` | `book_id`, `member_id` | Borrowing transactions |

### Indexes (Stage 3)

6 indexes created for query optimization:

| Index | Table | Column(s) | Supports |
|-------|-------|-----------|----------|
| `idx_members_age` | members | age | Age range filtering in reports |
| `idx_checkouts_date` | checkouts | checkout_date | Date range filtering in reports |
| `idx_checkouts_status` | checkouts | status | Status filtering in checkouts |
| `idx_books_author` | books | author_id | Author dropdown population |
| `idx_books_category` | books | category_id | Category dropdown population |
| `idx_books_title` | books | title | Book search functionality |

---

## 🔒 Security Features (Stage 3)

### SQL Injection Protection - Defense in Depth

We implement **multiple layers** of protection against SQL injection:

#### 1. Prepared Statements (Primary Defense)

All database queries use parameterized queries with `?` placeholders:

```python
# ❌ VULNERABLE (String concatenation - DO NOT USE)
cursor.execute(f"SELECT * FROM members WHERE member_id = {user_input}")

# ✅ SECURE (Prepared statement with ? placeholder)
cursor.execute('SELECT * FROM members WHERE member_id = ?', (user_input,))
```

#### 2. Input Sanitization (`sanitize_string()` - Lines 27-56)

Before data reaches the database, we sanitize all string inputs:
- Strip leading/trailing whitespace
- Remove null bytes (prevents string truncation attacks)
- Remove control characters (ASCII 0-31)
- Enforce maximum length limits

```python
def sanitize_string(value, max_length=255):
    value = str(value).strip()
    value = value.replace('\x00', '')  # Remove null bytes
    value = ''.join(char for char in value if ord(char) >= 32 or char in '\t\n')
    return value[:max_length]
```

#### 3. Input Validation (Lines 59-150)

We validate all inputs before processing:

| Function | Validates |
|----------|-----------|
| `validate_email()` | Email format using regex, max 254 chars |
| `validate_phone()` | Only digits, dashes, spaces, parentheses |
| `validate_age()` | Integer between 0-150 |
| `validate_name()` | Required, 1-100 characters |

#### 4. Whitelist Validation

For fields with known valid values, we use whitelist validation:

```python
if status not in ['active', 'inactive']:
    return error  # Reject unknown values
```

#### 5. Safe Error Messages (`safe_error_response()` - Lines 153-168)

Error messages never expose SQL details to users:

```python
# Instead of: "UNIQUE constraint failed: members.email"
# We return: "A record with this information already exists"
```

**Implementation locations in `app.py`:**
- Lines 238-288: INSERT member with full validation pipeline
- Lines 290-344: UPDATE member with full validation pipeline
- Lines 346-378: DELETE member with prepared statement
- Lines 381-403: Age range filtering with prepared statement
- Lines 406-440: Date range filtering with prepared statement

---

## 🔄 Transactions & Isolation Levels (Stage 3)

### Transaction Implementation

Multi-table operations use explicit transactions with the **IMMEDIATE** isolation level:

| Operation | Tables Modified | Isolation Level |
|-----------|-----------------|-----------------|
| Book Checkout | `checkouts` (INSERT), `books` (UPDATE) | IMMEDIATE |
| Book Return | `checkouts` (UPDATE), `books` (UPDATE) | IMMEDIATE |

### Isolation Levels Explained

| Level | Behavior | Use Case |
|-------|----------|----------|
| DEFERRED | Lock acquired on first write | Read-heavy workloads |
| **IMMEDIATE** ✓ | Write lock at BEGIN | Prevents write conflicts |
| EXCLUSIVE | Full exclusive lock | Critical operations |

### Why IMMEDIATE?

We use IMMEDIATE isolation because checkout/return operations modify multiple tables atomically. This prevents race conditions where two users might try to checkout the last copy of a book simultaneously.

### Rollback Support

All transactions include proper error handling with rollback:

```python
conn = get_transaction_connection(isolation_level='IMMEDIATE')
try:
    # Operation 1: Insert checkout
    conn.execute('INSERT INTO checkouts ...')
    # Operation 2: Update book copies
    conn.execute('UPDATE books SET available_copies = available_copies - 1 ...')
    conn.commit()  # Success - commit both operations
except Exception as e:
    conn.rollback()  # Error - undo all changes
    raise
```

---

## 🚀 Setup Instructions

### Prerequisites

- Python 3.7 or higher
- pip (Python package manager)

### Installation

1. **Clone the repository:**
   ```bash
   git clone https://github.com/ArmaanSayyad/CS348_Project.git
   cd CS348_Project
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Initialize the database with sample data:**
   ```bash
   python database.py
   ```
   This creates `library.db` with pre-populated sample data.

4. **Run the Flask application:**
   ```bash
   python app.py
   ```

5. **Open your browser and navigate to:**
   ```
   http://localhost:5000
   ```

### Quick Start (Alternative)

```bash
./start.sh
```

---

## 📊 Features & Pages

| Page | URL | Description |
|------|-----|-------------|
| Home | `/` | Dashboard with navigation cards |
| Members | `/members` | CRUD operations on members table |
| Books | `/books` | Book catalog with dynamic dropdowns |
| Checkouts | `/checkouts` | Book checkout/return management |
| Reports | `/reports` | Filtering by age/date ranges with statistics |

---

## 📁 File Structure

```
CS348_Project/
├── app.py                 # Flask backend with all API endpoints
├── database.py            # Database schema, indexes, and initialization
├── library.db             # SQLite database (auto-generated)
├── requirements.txt       # Python dependencies (Flask)
├── start.sh               # Quick start shell script
├── README.md              # This file
├── .gitignore             # Git ignore rules
├── static/                # Static assets (if any)
└── templates/
    ├── base.html          # Base template with navigation
    ├── index.html         # Home page
    ├── members.html       # Members CRUD (Requirement 1)
    ├── reports.html       # Filtering & Reports (Requirement 2)
    ├── books.html         # Books with dynamic dropdowns (Requirement 3)
    └── checkouts.html     # Checkouts with dynamic dropdowns (Requirement 3)
```

---

## 📝 Stage 2 Requirements Met

| Requirement | Grade % | Implementation |
|-------------|---------|----------------|
| Database Design | 10% | 5 tables, PKs, FKs, 6 indexes |
| CRUD Operations (Req 1) | 25% | Insert/Update/Delete on Members with prepared statements |
| Filtering & Reports (Req 2) | 25% | Age/date range filters, before/after reports, statistics |
| Dynamic UI (Req 3) | 5% | Dropdowns from database (authors, categories, members, books) |

---

## 📝 Stage 3 Requirements Met

| Requirement | Grade % | Implementation |
|-------------|---------|----------------|
| SQL Injection Protection | 9% | Defense-in-depth: Prepared statements, input sanitization, input validation, whitelist validation, safe error messages |
| Indexes | 8% | 6 indexes supporting reports, filtering, and dropdown queries |
| Transactions & Isolation | 8% | IMMEDIATE isolation level, explicit commit/rollback, atomic multi-table operations |

---

## 🛠️ Technology Stack

| Component | Technology | Reason |
|-----------|------------|--------|
| Database | SQLite | Simple setup, supports transactions and indexes |
| Backend | Python + Flask | Clear code structure, easy to demonstrate |
| Frontend | HTML/CSS/JS | Clean, responsive UI |
| Security | Defense-in-depth | Prepared statements, input sanitization, validation, safe errors |

---

## 📊 Sample Data Included

The database is pre-populated with:
- **10 Authors** (J.K. Rowling, George Orwell, Jane Austen, etc.)
- **10 Categories** (Fiction, Science Fiction, Mystery, etc.)
- **8 Members** (with varying ages for filtering demos)
- **12 Books** (with varying availability)
- **6 Checkouts** (some active, some returned)

---

## 👨‍💻 Author

**Armaan Sayyad**  
CS348 - Introduction to Database Systems  
Fall 2025

---

## 📄 License

This project is for educational purposes as part of CS348 coursework.
