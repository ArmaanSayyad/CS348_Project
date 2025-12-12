# Library Management System - Stage 2 Demo Video Script

**Total Time:** 12-15 minutes  
**Due Date:** November 7, 2025  
**Project:** Library Management System

---

## 🎬 PRE-RECORDING CHECKLIST

**Before you start recording:**
- [ ] Flask server running: `python app.py`
- [ ] Browser open to http://localhost:5000
- [ ] Code editor open with `app.py` loaded
- [ ] Google Doc open with database tables (copy from DATABASE_TABLES.md)
- [ ] Screen recording software ready
- [ ] Audio test completed
- [ ] Close unnecessary apps/notifications

**Screen layout suggestion:**
- Main screen: Browser with application
- Secondary window: Code editor (app.py)
- Secondary window: Google Doc with tables

---

## 📺 VIDEO SCRIPT

---

### **[0:00 - 0:30] INTRODUCTION (30 seconds)**

**[SCREEN: Show home page of application]**

**SAY:**
> "Hello, my name is [YOUR NAME] and this is my Stage 2 demo for the Library Management System project. Today I'll be demonstrating three main requirements: first, CRUD operations on a main table; second, a report interface with filtering and statistics; and third, dynamic user interface components populated from the database. I'll also show you the database design and the code that makes it all work. Let's get started."

---

### **[0:30 - 3:00] DATABASE DESIGN (2.5 minutes) - 10% of grade**

**[SCREEN: Switch to Google Doc with database tables]**

**SAY:**
> "First, let me show you the database design. I'm using SQLite with five normalized tables."

**[SHOW: Scroll slowly through the tables]**

**SAY:**
> "Table one is the AUTHORS table. It has an author_id as the primary key which auto-increments, plus columns for name, country, and birth year. The name field is required, indicated by the NOT NULL constraint."

**[PAUSE on authors table for 3 seconds]**

**SAY:**
> "Table two is CATEGORIES, which stores book genres. It has category_id as the primary key, and category_name which is both NOT NULL and UNIQUE to prevent duplicates."

**[PAUSE on categories table for 3 seconds]**

**SAY:**
> "Table three is MEMBERS - this is our main CRUD table that I'll demonstrate operations on. It has member_id as the primary key, and fields for name, email, phone, age, membership date, and status. Notice the email has a UNIQUE constraint, and status defaults to 'active'."

**[PAUSE on members table for 4 seconds]**

**SAY:**
> "Table four is BOOKS. This table has two foreign keys. The author_id references the authors table, and category_id references the categories table. This demonstrates proper normalization - we don't repeat author and category information. We also track total_copies and available_copies for inventory management."

**[PAUSE on books table for 5 seconds, highlight the foreign keys]**

**SAY:**
> "Table five is CHECKOUTS, which tracks all book borrowing transactions. It also has two foreign keys: book_id references the books table, and member_id references the members table. We store checkout_date, due_date, return_date - which is null if not returned yet - and status."

**[PAUSE on checkouts table for 4 seconds]**

**SAY:**
> "Finally, I've created six indexes to optimize performance. The idx_members_age and idx_checkouts_date indexes speed up the range filtering queries in my reports. The idx_books_author and idx_books_category indexes optimize the dynamic dropdown queries. These indexes support all the frequent operations in the application."

**[SHOW: Indexes table, scroll through]**

**SAY:**
> "So in summary: five tables, five primary keys, four foreign keys demonstrating proper relationships, and six strategic indexes for performance."

---

### **[3:00 - 7:30] REQUIREMENT 1: CRUD OPERATIONS (4.5 minutes) - 25% of grade**

**[SCREEN: Switch to browser, navigate to Members page]**

**SAY:**
> "Now let's move to Requirement 1: demonstrating add, edit, and delete operations on the Members table. I'm on the Members page where you can see all current library members."

**[SHOW: Members table with existing data]**

#### **INSERT Operation (1.5 minutes)**

**SAY:**
> "First, I'll demonstrate the INSERT operation by adding a new member."

**[ACTION: Click "Add New Member" button]**

**SAY:**
> "When I click 'Add New Member', a modal form appears. Let me fill in the details for a new member."

**[ACTION: Fill in form while speaking]**

**TYPE & SAY:**
- Name: "Sarah Martinez"
- Email: "sarah.martinez@email.com"
- Phone: "555-7890"
- Age: "27"
- Status: "active"

**SAY:**
> "I'll set her name to Sarah Martinez, email to sarah.martinez@email.com, phone number, age 27, and status active."

**[ACTION: Click "Save" button]**

**SAY:**
> "When I click Save, the application sends a POST request to the API endpoint."

**[SHOW: Success message appears]**

**SAY:**
> "You can see the success message, and Sarah now appears at the bottom of the table. The INSERT operation completed successfully."

#### **UPDATE Operation (1.5 minutes)**

**SAY:**
> "Next, let me demonstrate the UPDATE operation. I'll edit Sarah's information."

**[ACTION: Click "Edit" button on Sarah's row]**

**SAY:**
> "When I click Edit, the modal reopens with Sarah's current information pre-populated. Let me change her age."

**[ACTION: Change age from 27 to 28]**

**SAY:**
> "I'll change her age from 27 to 28 to simulate a birthday."

**[ACTION: Click "Save"]**

**SAY:**
> "Clicking Save sends a PUT request to update the database."

**[SHOW: Success message and updated table]**

**SAY:**
> "The success message appears and you can immediately see the age has updated to 28 in the table. The UPDATE operation worked perfectly."

#### **DELETE Operation (1 minute)**

**SAY:**
> "Finally, I'll demonstrate the DELETE operation."

**[ACTION: Click "Delete" button on Sarah's row]**

**SAY:**
> "When I click Delete, a confirmation dialog appears to prevent accidental deletions."

**[SHOW: Confirmation dialog]**

**SAY:**
> "This is a safety feature. I'll confirm the deletion."

**[ACTION: Click "OK" on confirmation]**

**[SHOW: Success message and Sarah removed from table]**

**SAY:**
> "Sarah has been removed from the database. The DELETE operation is complete."

#### **Show Code (30 seconds)**

**[SCREEN: Switch to code editor showing app.py]**

**SAY:**
> "Now let me show you the code behind these operations. I'm in app.py, the Flask backend file."

**[SCROLL to line 50 - INSERT code]**

**SAY:**
> "Here's the INSERT operation. Notice the SQL query uses question mark placeholders - these are prepared statements. The actual values are passed as a tuple parameter. This prevents SQL injection attacks."

**[HIGHLIGHT: The ? placeholders and the tuple parameter]**

**[SCROLL to line 75 - UPDATE code]**

**SAY:**
> "Here's the UPDATE operation, also using prepared statements with parameterized queries."

**[SCROLL to line 95 - DELETE code]**

**SAY:**
> "And here's the DELETE operation. Notice I first check if the member has active checkouts - if they do, deletion is prevented. This maintains data integrity. Again, using prepared statements with the member_id parameter."

**[HIGHLIGHT: The validation check and prepared statement]**

**SAY:**
> "So all three CRUD operations are secure, use prepared statements, and include proper validation."

---

### **[7:30 - 11:00] REQUIREMENT 2: FILTERING & REPORTS (3.5 minutes) - 25% of grade**

**[SCREEN: Switch back to browser, navigate to Reports page]**

**SAY:**
> "Now let's move to Requirement 2: the report interface with filtering and statistics. I'm on the Reports page."

#### **Generate BEFORE Report (1 minute)**

**SAY:**
> "I'll demonstrate filtering members by age range. Let me set the minimum age to 25 and maximum age to 35."

**[ACTION: Type 25 in Min Age, 35 in Max Age]**

**SAY:**
> "I'll generate the report for members aged 25 to 35."

**[ACTION: Click "Generate Report"]**

**[SHOW: Report appears with statistics and table]**

**SAY:**
> "The report generates instantly. Look at these statistics calculated from the database: We have 3 total members in this age range, with an average age of 28 years. There are 5 total checkouts, 2 currently active. The average checkouts per member is 1.67, and the participation rate is 100% - meaning all members in this range have checked out books."

**[SCROLL through the members table]**

**SAY:**
> "Below the statistics, we see the detailed member list with their checkout history. Note the current data: 3 members."

#### **Make Changes (30 seconds)**

**SAY:**
> "Now I'll demonstrate that the report reflects real-time database changes. Let me add a new member in this age range."

**[SCREEN: Navigate to Members page]**

**[ACTION: Click "Add New Member"]**

**[FILL FORM quickly]**
- Name: "Michael Chen"  
- Email: "michael.chen@email.com"
- Age: "29"

**[ACTION: Click "Save"]**

**SAY:**
> "I've added Michael Chen, age 29, which falls in our filter range of 25 to 35."

#### **Generate AFTER Report (1 minute)**

**[SCREEN: Navigate back to Reports page]**

**SAY:**
> "Let me go back to Reports and generate the exact same report with the same age range."

**[ACTION: Set Min Age 25, Max Age 35, Click "Generate Report"]**

**[SHOW: Updated statistics]**

**SAY:**
> "Look at the changes! The total members increased from 3 to 4. The average age recalculated. The participation rate dropped to 75% because Michael hasn't checked out any books yet. And if we scroll down..."

**[SCROLL to members table]**

**SAY:**
> "Michael Chen now appears in the table. This demonstrates that the report is pulling live data from the database, not static or hard-coded information."

#### **Show Checkouts Report Statistics (45 seconds)**

**SAY:**
> "Let me also show the checkouts report which has different statistics."

**[SCROLL down to Checkouts section]**

**[ACTION: Use default date range, click "Generate Report"]**

**[SHOW: Checkouts statistics]**

**SAY:**
> "This report shows comprehensive statistics: total checkouts, currently checked out, returned, and overdue count. More importantly, it calculates averages: the average checkout duration is 8.5 days, average checkouts per member is 2.5, and the return rate is 66.7%. These are exactly the kind of statistics mentioned in the requirements - average duration, average per member, and rate calculations."

#### **Show Code (45 seconds)**

**[SCREEN: Switch to code editor]**

**[SCROLL to line 130 - members filter code]**

**SAY:**
> "Here's the code for the members age filtering. The SQL query uses WHERE age BETWEEN with two question mark parameters for min and max age. This query uses the idx_members_age index I showed earlier for fast performance."

**[HIGHLIGHT: WHERE m.age BETWEEN ? AND ? and the parameters]**

**[SCROLL to line 260 - statistics calculation]**

**SAY:**
> "And here's where the statistics are calculated - average checkout duration, average per member, return rates. These are computed from the database results and match the requirement for showing averages and rates in reports."

---

### **[11:00 - 12:30] REQUIREMENT 3: DYNAMIC UI (1.5 minutes) - 5% of grade**

**[SCREEN: Switch back to browser, navigate to Books page]**

**SAY:**
> "Finally, Requirement 3: dynamic user interface components populated from the database. I'm on the Books page."

**[ACTION: Click "Add New Book"]**

**SAY:**
> "When I click Add New Book, notice the Author dropdown and Category dropdown."

**[ACTION: Click Author dropdown, show list]**

**SAY:**
> "The Author dropdown is populated with all authors from the authors table - J.K. Rowling, George Orwell, Jane Austen, and so on. These are NOT hard-coded. They come from a database query."

**[ACTION: Click Category dropdown, show list]**

**SAY:**
> "Same with categories - Fiction, Science Fiction, Mystery, Romance - all pulled from the categories table in the database."

**[ACTION: Close modal, navigate to Checkouts page]**

**SAY:**
> "Let me show another example on the Checkouts page."

**[ACTION: Click "New Checkout"]**

**SAY:**
> "The Member dropdown shows all active members from the database."

**[ACTION: Click Available Books dropdown]**

**SAY:**
> "And critically, the Available Books dropdown only shows books where available_copies is greater than zero. This is a real-time query. If all copies of a book are checked out, it disappears from this list automatically."

#### **Show Code (30 seconds)**

**[SCREEN: Switch to code editor]**

**[SCROLL to line 167 - get_authors endpoint]**

**SAY:**
> "Here's the API endpoint that populates the author dropdown. It's a simple SELECT query from the authors table, ordered by name. The frontend JavaScript fetches this and dynamically builds the dropdown options."

**[SCROLL to line 190 - get_available_books endpoint]**

**SAY:**
> "And here's the available books query with WHERE available_copies greater than zero. This ensures the dropdown only shows books that can actually be checked out. It's truly dynamic and reflects real-time inventory."

---

### **[12:30 - 13:30] SECURITY & ADDITIONAL FEATURES (1 minute)**

**[SCREEN: Stay in code editor or show both code and browser]**

**SAY:**
> "Before I conclude, I want to highlight the security measures. Every single database query in this application uses prepared statements. You've seen the question mark placeholders throughout. This protects against SQL injection attacks, which is mentioned as a critical requirement in the project guidelines."

**[SCREEN: Switch to browser, show any page]**

**SAY:**
> "I've also added filter bars on the Members, Books, and Checkouts pages. These allow instant client-side filtering - you can search, filter by status, filter by author, by category, by date range. This makes the application more professional and user-friendly."

**[ACTION: Quickly demonstrate a filter - type in search box on Members page]**

**SAY:**
> "For example, I can search for a member by name, and the results filter instantly."

---

### **[13:30 - 14:00] CONCLUSION (30 seconds)**

**[SCREEN: Return to home page or show professional summary screen]**

**SAY:**
> "To summarize what I've demonstrated today: A properly normalized database with five tables, four foreign keys, and six strategic indexes. Complete CRUD operations on the Members table with all operations secured by prepared statements. A comprehensive reporting interface with age and date range filtering that generates statistics including averages, rates, and percentages. And dynamic UI components where all dropdowns are populated from database queries, not hard-coded. The application also handles before-and-after scenarios, as you saw when I added Michael Chen and the report statistics immediately updated. All requirements for Stage 2 have been met. Thank you for watching."

**[SCREEN: Fade out or end recording]**

---

## 🎬 POST-RECORDING CHECKLIST

After recording:
- [ ] Review video for audio quality
- [ ] Check that all demonstrations are visible
- [ ] Verify video is 5-15 minutes (should be ~13-14 minutes with this script)
- [ ] Add title card at beginning (optional)
- [ ] Export in required format (usually MP4)
- [ ] Test video playback before submission

---

## 📊 TIME ALLOCATION SUMMARY

| Section | Time | Grade % |
|---------|------|---------|
| Introduction | 0:30 | - |
| Database Design | 2:30 | 10% |
| Requirement 1 (CRUD) | 4:30 | 25% |
| Requirement 2 (Reports) | 3:30 | 25% |
| Requirement 3 (Dynamic UI) | 1:30 | 5% |
| Security & Extras | 1:00 | - |
| Conclusion | 0:30 | - |
| **TOTAL** | **~14:00** | **65%** |

---

## 💡 TIPS FOR A GREAT VIDEO

1. **Speak Clearly:** Pace yourself, don't rush
2. **Show, Don't Tell:** Let viewers see the operations happening
3. **Highlight Key Points:** Emphasize prepared statements, indexes, foreign keys
4. **Smooth Transitions:** Practice switching between browser and code
5. **Professional Appearance:** Clean desktop, organized windows
6. **Test Everything:** Make sure app works before recording
7. **Have Backup Data:** In case you need to redo demonstrations

---

## 🎯 GRADING FOCUS AREAS

Make sure to emphasize:
- ✅ **Prepared statements** (security requirement)
- ✅ **Foreign keys** (database relationships)
- ✅ **Indexes** (performance optimization)
- ✅ **Before/After** (report reflects changes)
- ✅ **Dynamic UI** (NOT hard-coded)
- ✅ **Statistics** (averages, rates, percentages)

---

## 📝 SCRIPT VARIATIONS

**If running short on time (10 minutes):**
- Shorten database design section to 1.5 minutes
- Do only 1 CRUD operation in detail (INSERT), mention others briefly
- Show only 1 report (Members)
- Skip some code walkthroughs

**If running long (need to cut to 15 minutes):**
- Add more detailed code explanations
- Show additional filter demonstrations
- Add query execution time discussions
- Show database file in terminal

---

## 🎥 CAMERA/SCREEN SETUP

**Option 1: Screen Recording Only**
- Use screen recording software (OBS, QuickTime, etc.)
- Narrate over the screen
- Easier to edit and redo

**Option 2: Picture-in-Picture**
- Screen recording + webcam in corner
- More personal connection
- Shows presentation skills

**Recommended:** Option 1 (screen only) for technical demos

---

**Good luck with your demo video! You've got this! 🚀**


