# Expense Reporting System

A comprehensive Python-based expense management system with robust user management and detailed financial reporting capabilities.

## Core Features

### User Management System

#### Role-Based Access Control
- **Admin Role**:
  - Create and manage user accounts
  - View all users' expenses using commands like list_expenses
  - Generate system-wide reports
  - Manage categories and payment methods
  - Cannot add/modify expenses
  - Access to highest spender reports

- **User Role**:
  - Manage personal expenses
  - View personal reports
  - Limited to own expense data
  - Cannot create categories/payment methods

#### Authentication
- Secure password hashing using SHA-256
- Session-based user management
- Automatic admin account creation
- Login/logout functionality

#### User Commands
```bash
# Login to the system
> login admin admin123
Logged in as admin (Admin)

> login user wrongpass
Invalid credentials

# Logout from current session
> logout
Logged out successfully

> logout
Error: No user is logged in

# Add new user (Admin only)
> add_user jdoe pass123 User
User jdoe added as User

> add_user jdoe pass123 User
Error: username already exists

# List all users (Admin only)
> list_users
Username: admin, Role: Admin
Username: jdoe, Role: User

### Category Management

#### `add_category <name>` (Admin only)
Adds a new expense category to the system.

```bash
> add_category Entertainment
Category 'Entertainment' added successfully

> add_category Entertainment
Error: Category already exists

> add_category "Business Travel"
Category 'Business Travel' added successfully

> list_categories
Category: Food
Category: Transportation
Category: Utilities
Category: Entertainment

> add_payment_method PayPal #Admin only
Payment method 'PayPal' added successfully

> add_payment_method "Credit Card"
Payment method 'Credit Card' added successfully

> list_payment_methods
Payment Method: Credit Card
Payment Method: Cash
Payment Method: PayPal
Payment Method: Bank Transfer

> add_expense 24.99 Dining CreditCard 2023-06-15 "Business lunch" ClientMeeting
Expense added successfully. ID: 42

> add_expense 9.99 Coffee Cash 2023-06-16 "" Personal
Expense added successfully. ID: 43

> update_expense 42 amount 29.99
Expense updated successfully

> update_expense 42 tag VIPClient
Expense updated successfully

> update_expense 999 amount 10.00
Error: Expense not found or access denied

> delete_expense 43
Expense deleted successfully

> delete_expense 999
Error: Expense not found

> list_expenses Food Transportation
Expense_ID  Amount    Category      Payment Method  Tag         Date        Description   User
1   $29.99    Groceries     Credit Card     Household   2023-05-15  Weekly shopping       user1
4   $15.50    Transportation Bus Pass       Commute     2023-06-01  Monthly pass          user2

> list_expenses 2023-05-01:2023-05-31
Expense_ID  Amount    Category      Payment Method  Tag         Date        Description   User
1   $29.99    Groceries     Credit Card     Household   2023-05-15  Weekly shopping         user1
3   $120.00   Rent          Bank Transfer   -           2023-05-01  May rent                user2

> list_expenses (50, 100)
Expense_ID  Amount    Category      Payment Method  Tag         Date        Description     User
5   $75.00    Dining        Credit Card     Business    2023-06-10  Client dinner           user1
7   $60.00    Entertainment Cash            Personal    2023-06-12  Movie tickets           user1

> list_expenses CreditCard PayPal
Expense_ID  Amount    Category      Payment Method  Tag         Date        Description     User
1   $29.99    Groceries     Credit Card     Household   2023-05-15  Weekly shopping         user1
6   $45.00    Shopping      PayPal          Gift        2023-06-08  Birthday present        user1

> list_expenses Business Travel
Expense_ID  Amount    Category      Payment Method  Tag         Date        Description     User
8   $250.00   Transportation Plane Ticket   Business    2023-06-05  Conference trip         user1
9   $180.00   Hotel         Credit Card     Business    2023-06-06  Conference hotel        user3

#You can also use combinations of these filters as well.

> import_expenses june_expenses.csv
Import completed: 12 successful, 0 errors

> import_expenses invalid_format.csv
Error: CSV header does not match expected format

> export_csv my_expenses.csv sort-on date
Exported 8 expenses to my_expenses.csv

> export_csv report.csv sort-on amount
Exported 8 expenses to report.csv

> report category_spending Groceries
Category Spending Report
----------------------------------
Category: Groceries
Total Expenses: 8
Total Amount: $327.45

> report top_expenses 5 2023-01-01:2023-03-31
Top Expenses Report
Date Range: 2023-01-01 to 2023-03-31
--------------------------------------------------------------------
Expense_ID  Amount    Category      Method      Date       User      Description  Tag
15         $299.00    Electronics  CreditCard 2023-02-15  jdoe      New laptop    Essential

> report above_average_expenses (User)
Expenses above category average:
--------------------------------------------------
Expense_ID  Category      Amount    Date        Description
12          Dining       $85.00    2023-03-22  Client dinner

> report above_average_expenses (Admin)
Expenses above category average:
--------------------------------------------------
Expense_ID  Username  Category      Amount    Date        Description
12           User1        Dining       $85.00    2023-03-22  Client dinner

> report monthly_category_spending (Admin)
Year  Month  Username  Category      Total Spent
2023  05     jdoe      Groceries     $327.45

> report monthly_category_spending (User)
Year  Month  Category      Total Spent
2023  05     Groceries     $327.45

> report highest_spender_per_month #Admin only
Year-Month     Username    Total Spent
2023-05        jsmith      $1,245.67

> report frequent_category
Most Frequent Expense Category:
-----------------------------------
Category            Frequency
Groceries           12
Transportation      8

> report payment_method_usage
Payment Method         Total Spent
CreditCard           $1,245.67
DebitCard            $856.23


> report tag_expenses
Tag Name              Expense Count  Total Amount
Business              15             $1,245.67
Personal              32             $856.23

> report import_log [username]. Username is optional and the command is admin only. This will give:-

Eg:-
> report import_log keeran

CSV Import History (keeran):
-------------------------------------------------------------------------------------
Import ID  Username        Filename                       Import Date
-------------------------------------------------------------------------------------
8          keeran          import_expenses2.csv           2025-04-04 11:38:28

> report import_log -----> It displayed for all users

CSV Import History:
-------------------------------------------------------------------------------------
Import ID  Username        Filename                       Import Date
-------------------------------------------------------------------------------------
8          keeran          import_expenses2.csv           2025-04-04 11:38:28
7          safdar          import_expenses2.csv           2025-04-04 10:06:00
5          safdar          import_expenses1.csv           2025-04-04 09:46:34
4          safdar          import_expenses.csv            2025-04-04 09:27:57