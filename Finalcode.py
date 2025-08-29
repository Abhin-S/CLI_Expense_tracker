import sqlite3
import hashlib
import csv
import os
import shlex
from datetime import datetime

class Database:
    def __init__(self, db_name='expense_reporting_system.db'):
        self.conn = sqlite3.connect(db_name)
        self.cursor = self.conn.cursor()
        self._create_tables()
        self._create_default_admin()

    def _create_tables(self):
        """Create tables based on the project schema."""
        self.cursor.executescript('''
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                role TEXT CHECK (role IN ('Admin', 'User')) NOT NULL
            );

            CREATE TABLE IF NOT EXISTS categories (
                category_id INTEGER PRIMARY KEY AUTOINCREMENT,
                category_name TEXT UNIQUE NOT NULL
            );

            CREATE TABLE IF NOT EXISTS payment_methods (
                payment_method_id INTEGER PRIMARY KEY AUTOINCREMENT,
                method_name TEXT UNIQUE NOT NULL
            );

            CREATE TABLE IF NOT EXISTS tags (
                tag_id INTEGER PRIMARY KEY AUTOINCREMENT,
                tag_name TEXT UNIQUE NOT NULL
            );

            CREATE TABLE IF NOT EXISTS csv_imports (
                import_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                file_name TEXT NOT NULL,
                import_date TEXT NOT NULL DEFAULT (DATETIME('now', 'localtime')),
                FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS expenses (
                expense_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                category_id INTEGER NOT NULL,
                payment_method_id INTEGER NOT NULL,
                tag_id INTEGER,
                amount REAL NOT NULL CHECK (amount > 0),
                date TEXT NOT NULL,
                description TEXT,
                FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
                FOREIGN KEY (category_id) REFERENCES categories(category_id) ON DELETE CASCADE,
                FOREIGN KEY (payment_method_id) REFERENCES payment_methods(payment_method_id) ON DELETE CASCADE,
                FOREIGN KEY (tag_id) REFERENCES tags(tag_id) ON DELETE CASCADE
            );
        ''')
        self.conn.commit()

    def _create_default_admin(self):
        """Initialize default admin user if not exists."""
        try:
            self.cursor.execute("SELECT * FROM users WHERE username='admin'")
            if not self.cursor.fetchone():
                hashed_pw = hashlib.sha256('admin123'.encode()).hexdigest()
                self.cursor.execute(
                    "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
                    ('admin', hashed_pw, 'Admin')
                )
                self.conn.commit()
        except sqlite3.Error as e:
            self.conn.rollback()
            print("Caught an error:", e) 

    def execute_query(self, query, params=()):
        """Execute a SQL query with error handling."""
        try:
            self.cursor.execute(query, params)
            self.conn.commit()
            if query.strip().upper().startswith("SELECT"):  # Return only for SELECT
                return self.cursor.fetchall()
            # Otherwise, return affected row count
            return self.cursor.rowcount  
        except sqlite3.Error as e:
            self.conn.rollback()
            print("Caught an error:", e)
            return None
    
    def Close(self):
        self.conn.close()

class Session:
    def __init__(self, db):
        self.current_user = None  # {user_id: int, role: str}
        self.db = db

    def login(self, username, password):
        if self.current_user:
            print("Error: A user is already logged in. Logout first.")
            return False
        
        hashed_pw = hashlib.sha256(password.encode()).hexdigest()
        #print(hashed_pw)
        result = self.db.execute_query("SELECT user_id, role FROM users WHERE username=? AND password=?", (username, hashed_pw))
        
        if result:
            self.current_user = {'user_id': result[0][0], 'role': result[0][1]}
            print(f"Logged in as {username} ({result[0][1]})")
            return True
        print("Invalid credentials")
        return False

    def logout(self):
        if not self.current_user:
            print("Error: No user is logged in")
            return
        self.current_user = None
        print("Logged out successfully")

    def is_admin(self):
        return self.current_user and self.current_user['role'] == 'Admin'

class UserManager:
    def __init__(self, session, db):
        self.session = session
        self.db = db

    def add_user(self, username, password, role):
        if not self.session.is_admin():
            print("Permission denied: Requires Admin role or The Admin is not logged in.")
            return

        # Normalize role to 'Admin' or 'User'
        role = role.strip().lower()
        if role == 'admin':
            role_proper = 'Admin'
        elif role == 'user':
            role_proper = 'User'
        else:
            print("Invalid role. Must be 'Admin' or 'User'")
            return

        hashed_pw = hashlib.sha256(password.encode()).hexdigest()
        try:
            status = self.db.execute_query("INSERT INTO users (username, password, role) VALUES (?, ?, ?)", (username, hashed_pw, role_proper))
            if status:
               print(f"User {username} added as {role_proper}")
        except sqlite3.Error as e:
            print("Caught an error:", e)
        
    def list_users(self):
        if not self.session.is_admin():
            print("Permission denied: Requires Admin role or The Admin is not logged in.")
            return
        users = self.db.execute_query("SELECT username, role FROM users")
        if users:
            for user in users:
                print(f"Username: {user[0]}, Role: {user[1]}")
        else:
            print("No users found")

class CategoryManager:
    def __init__(self, session, db):
        self.session = session
        self.db = db

    def add_category(self, category_name):
        if not self.session.is_admin():
            print("Permission denied: Requires Admin role or The Admin is not logged in.")
            return
        
        try:
            #Normalize category_name
            category_name = category_name.title()
            status = self.db.execute_query("INSERT INTO categories (category_name) VALUES (?)", (category_name,))
            if status:
                print(f"Category '{category_name}' added successfully")
        except sqlite3.IntegrityError:
            print("Error: Category already exists")
        except sqlite3.Error as e:
            print("Caught an error:", e)

    def list_categories(self):
        if not self.session.current_user:
            print("Permission denied: The User is not logged in.")
            return
        
        categories = self.db.execute_query("SELECT category_name FROM categories")
        if categories:
            for category in categories:
                print(f"Category: {category[0]}")
        else:
            print("No categories found")

class PaymentMethodManager:
    def __init__(self, session, db):
        self.session = session
        self.db = db

    def add_payment_method(self, method_name):
        if not self.session.is_admin():
            print("Permission denied: Requires Admin role or The Admin is not logged in.")
            return
        
        try:
            #Normalize method_name
            method_name = method_name.title()
            status = self.db.execute_query("INSERT INTO payment_methods (method_name) VALUES (?)", (method_name,))
            if status:
                print(f"Payment method '{method_name}' added successfully")
        except sqlite3.IntegrityError:
            print("Error: Payment method already exists")
        except sqlite3.Error as e:
            print("Caught an error:", e)

    def list_payment_methods(self):
        if not self.session.current_user:
            print("Permission denied: The User is not logged in.")
            return
        
        methods = self.db.execute_query("SELECT method_name FROM payment_methods")
        if methods:
            for method in methods:
                print(f"Payment Method: {method[0]}")
        else:
            print("No payment methods found")

class ExpenseManager:
    def __init__(self, session, db):
        self.session = session
        self.db = db

    def _get_category_id(self, category_name):
        """Retrieve category ID after normalizing the name."""
        category_name = category_name.title()
        result = self.db.execute_query(
            "SELECT category_id FROM categories WHERE category_name = ?",
            (category_name,)
        )
        return result[0][0] if result else None

    def _get_payment_method_id(self, method_name):
        """Retrieve payment method ID after normalizing the name."""
        method_name = method_name.title()
        result = self.db.execute_query(
            "SELECT payment_method_id FROM payment_methods WHERE method_name = ?",
            (method_name,)
        )
        return result[0][0] if result else None

    def _get_or_create_tag_id(self, tag_name):
        """Retrieve or create tag ID after normalizing the name."""
        if not tag_name.strip():
            return None
        tag_name = tag_name.title()
        result = self.db.execute_query(
            "SELECT tag_id FROM tags WHERE tag_name = ?",
            (tag_name,)
        )
        if result:
            return result[0][0]
        else:
            self.db.execute_query(
                "INSERT INTO tags (tag_name) VALUES (?)",
                (tag_name,)
            )
            return self.db.cursor.lastrowid

    def add_expense(self, amount, category, payment_method, date, description, tag):
        if not self.session.current_user:
            print("Error: You must be logged in.")
            return

        # Restrict to regular users only
        if self.session.current_user["role"] == "Admin":
            print("Error: Admins cannot add expenses.")
            return

        user_id = self.session.current_user['user_id']

        # Validate category
        category_id = self._get_category_id(category)
        if not category_id:
            print(f"Error: Category '{category}' does not exist.")
            return

        # Validate payment method
        payment_method_id = self._get_payment_method_id(payment_method)
        if not payment_method_id:
            print(f"Error: Payment method '{payment_method}' does not exist.")
            return

        # Handle tag
        tag_id = self._get_or_create_tag_id(tag) if tag else print("Missing tag. Enter a tag.")

        # Validate date
        try:
            datetime.strptime(date, "%Y-%m-%d")
        except ValueError:
            print("Error: Date must be in YYYY-MM-DD format.")
            return

        # Validate amount
        try:
            amount = float(amount)
            if amount <= 0:
                print("Error: Amount must be a positive number.")
                return
        except ValueError:
            print("Error: Invalid amount.")
            return

        # Insert expense
        query = """
            INSERT INTO expenses 
            (user_id, category_id, payment_method_id, tag_id, amount, date, description)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """
        params = (user_id, category_id, payment_method_id, tag_id, amount, date, description)
        if self.db.execute_query(query, params):
            print("Expense added successfully.")
            return True
        return False

    def update_expense(self, expense_id, field, new_value):
        if not self.session.current_user:
            print("Error: You must be logged in.")
            return

        # Restrict to regular users only
        if self.session.current_user["role"] == "Admin":
            print("Error: Admins cannot update expenses.")
            return

        user_id = self.session.current_user['user_id']

        # Check if expense belongs to the user
        expense = self.db.execute_query(
            "SELECT * FROM expenses WHERE expense_id = ? AND user_id = ?",
            (expense_id, user_id)
        )
        if not expense:
            print("Error: Expense not found or access denied.")
            return

        allowed_fields = {
            "amount", "category", "payment_method", "date", "description", "tag"
        }
        if field not in allowed_fields:
            print(f"Error: Invalid field '{field}'.")
            return

        # Handle field-specific logic
        if field == "amount":
            try:
                new_value = float(new_value)
                if new_value <= 0:
                    print("Error: Amount must be positive.")
                    return
            except ValueError:
                print("Error: Invalid amount.")
                return
            query = "UPDATE expenses SET amount = ? WHERE expense_id = ?"
            params = (new_value, expense_id)
        elif field == "category":
            category_id = self._get_category_id(new_value)
            if not category_id:
                print(f"Error: Category '{new_value}' does not exist.")
                return
            query = "UPDATE expenses SET category_id = ? WHERE expense_id = ?"
            params = (category_id, expense_id)
        elif field == "payment_method":
            payment_method_id = self._get_payment_method_id(new_value)
            if not payment_method_id:
                print(f"Error: Payment method '{new_value}' does not exist.")
                return
            query = "UPDATE expenses SET payment_method_id = ? WHERE expense_id = ?"
            params = (payment_method_id, expense_id)
        elif field == "date":
            try:
                datetime.strptime(new_value, "%Y-%m-%d")
            except ValueError:
                print("Error: Date must be in YYYY-MM-DD format.")
                return
            query = "UPDATE expenses SET date = ? WHERE expense_id = ?"
            params = (new_value, expense_id)
        elif field == "description":
            query = "UPDATE expenses SET description = ? WHERE expense_id = ?"
            params = (new_value, expense_id)
        elif field == "tag":
            tag_id = self._get_or_create_tag_id(new_value) if new_value else None
            query = "UPDATE expenses SET tag_id = ? WHERE expense_id = ?"
            params = (tag_id, expense_id)

        if self.db.execute_query(query, params):
            print("Expense updated successfully.")

    def delete_expense(self, expense_id):
        if not self.session.current_user:
            print("Error: You must be logged in.")
            return

        # Restrict to regular users only
        if self.session.current_user["role"] == "Admin":
            print("Error: Admins cannot delete expenses.")
            return

        user_id = self.session.current_user['user_id']

        # Check ownership
        expense = self.db.execute_query(
            "SELECT * FROM expenses WHERE expense_id = ? AND user_id = ?",
            (expense_id, user_id)
        )
        if not expense:
            print("Error: Expense not found or access denied.")
            return

        if self.db.execute_query("DELETE FROM expenses WHERE expense_id = ?", (expense_id,)):
            print("Expense deleted successfully.")

    def list_expenses(self, filters):
        if not self.session.current_user:
            print("Error: You must be logged in.")
            return

        user_id = self.session.current_user['user_id']
        is_admin = self.session.is_admin()

        # Base query
        query = """
            SELECT e.expense_id, e.amount, c.category_name, p.method_name, 
                t.tag_name, e.date, e.description, u.username
            FROM expenses e
            JOIN categories c ON e.category_id = c.category_id
            JOIN payment_methods p ON e.payment_method_id = p.payment_method_id
            LEFT JOIN tags t ON e.tag_id = t.tag_id
            JOIN users u ON e.user_id = u.user_id
        """

        conditions = []
        params = []

        if not is_admin:
            conditions.append("e.user_id = ?")
            params.append(user_id)

        category_filters = []
        payment_method_filters = []
        tag_filters = []
        date_range = None
        amount_range = None

        i = 0
        while i < len(filters):
            filter_arg = filters[i]
            if self._is_category_filter(filter_arg):
                category_filters.append(filter_arg.strip().title())
                i += 1
            elif self._is_payment_method_filter(filter_arg):
                payment_method_filters.append(filter_arg.strip().title())
                i += 1
            elif self._is_tag_filter(filter_arg):
                tag_filters.append(filter_arg.strip().title())
                i += 1
            elif filter_arg.startswith("("):
                # Handle amount range
                range_parts = [filter_arg]
                found_closing = False
                
                if filter_arg.endswith(")"):
                    found_closing = True
                else:
                    i += 1
                    while i < len(filters):
                        next_arg = filters[i]
                        range_parts.append(next_arg)
                        i += 1
                        if next_arg.endswith(")"):
                            found_closing = True
                            break
                
                if not found_closing:
                    print("Error: Missing closing ')' for amount range.")
                    return
                
                range_str = " ".join(range_parts)
                range_content = range_str[1:-1].strip()
                parts = [p.strip() for p in range_content.split(",", 1)]
                
                if len(parts) != 2 or not all(self._is_valid_amount(p) for p in parts):
                    print(f"Invalid amount range: {range_str}")
                    return
                
                amount_min = float(parts[0])
                amount_max = float(parts[1])
                if amount_min > amount_max:
                    print("Error: Minimum amount cannot exceed maximum amount.")
                    return
                amount_range = (amount_min, amount_max)
            elif ':' in filter_arg:
                # Handle date range
                parts = filter_arg.split(':', 1)
                if len(parts) != 2 or not all(self._is_valid_date(p.strip()) for p in parts):
                    print(f"Invalid date range: {filter_arg}")
                    return
                
                start_date = parts[0].strip()
                end_date = parts[1].strip()
                if start_date > end_date:
                    print("Error: Start date cannot be after end date.")
                    return
                date_range = (start_date, end_date)
                i += 1
            else:
                print(f"Invalid filter: {filter_arg}")
                return

        # Validate category/payment method/tag existence
        valid_categories = self._get_all_categories()
        invalid_categories = [c for c in category_filters if c not in valid_categories]
        if invalid_categories:
            print(f"Error: Invalid categories: {', '.join(invalid_categories)}")
            return

        valid_payment_methods = self._get_all_payment_methods()
        invalid_payment_methods = [p for p in payment_method_filters if p not in valid_payment_methods]
        if invalid_payment_methods:
            print(f"Error: Invalid payment methods: {', '.join(invalid_payment_methods)}")
            return

        valid_tags = self._get_all_tags()
        invalid_tags = [t for t in tag_filters if t not in valid_tags]
        if invalid_tags:
            print(f"Error: Invalid tags: {', '.join(invalid_tags)}")
            return

        # Build query conditions
        if category_filters:
            conditions.append(f"c.category_name IN ({','.join(['?']*len(category_filters))})")
            params.extend(category_filters)
        if payment_method_filters:
            conditions.append(f"p.method_name IN ({','.join(['?']*len(payment_method_filters))})")
            params.extend(payment_method_filters)
        if tag_filters:
            conditions.append(f"t.tag_name IN ({','.join(['?']*len(tag_filters))})")
            params.extend(tag_filters)
        if date_range:
            conditions.append("e.date BETWEEN ? AND ?")
            params.extend(date_range)
        if amount_range:
            conditions.append("e.amount BETWEEN ? AND ?")
            params.extend(amount_range)

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        results = self.db.execute_query(query, params)
        if not results:
            print("No expenses found")
            return

        # Print results with explicit username
        print("\n{:<5} {:<10} {:<15} {:<15} {:<15} {:<12} {:<30} {:<15}".format(
            "Expense_ID", "Amount", "Category", "Payment Method", "Tag", "Date", "Description", "User"))
        for row in results:
            print("{:<5} {:<10.2f} {:<15} {:<15} {:<15} {:<12} {:<30} {:<15}".format(
                row[0], row[1], row[2], row[3], row[4] or "-",
                row[5], row[6] or "-", row[7]))

    def _is_category_filter(self, arg):
        return arg.title() in self._get_all_categories()

    def _is_payment_method_filter(self, arg):
        return arg.title() in self._get_all_payment_methods()

    def _is_tag_filter(self, arg):
        return arg.title() in self._get_all_tags()

    def _is_valid_date(self, date_str):
        try:
            datetime.strptime(date_str, "%Y-%m-%d")
            return True
        except ValueError:
            return False

    def _is_valid_amount(self, amount_str):
        try:
            float(amount_str)
            return True
        except ValueError:
            return False

    def _get_all_categories(self):
        return {row[0] for row in self.db.execute_query("SELECT category_name FROM categories")}

    def _get_all_payment_methods(self):
        return {row[0] for row in self.db.execute_query("SELECT method_name FROM payment_methods")}

    def _get_all_tags(self):
        return {row[0] for row in self.db.execute_query("SELECT tag_name FROM tags")}
    
class FileManager:
    def __init__(self, session, db, expense_manager):
        self.session = session
        self.db = db
        self.expense_manager = expense_manager

    def import_expenses(self, file_path):
        """Import expenses from CSV and record the import in csv_imports."""
        if not self.session.current_user:
            print("Error: You must be logged in.")
            return
        
        if self.session.current_user['role'] == 'Admin':
            print("Admin can't import expenses!")
            return

        user_id = self.session.current_user['user_id']
        file_name = os.path.basename(file_path)
        success_count = 0
        error_count = 0

        #Check if this file was already imported by this user
        already_imported = self.db.execute_query(
            "SELECT 1 FROM csv_imports WHERE user_id = ? AND file_name = ?",
            (user_id, file_name)
        )
        if already_imported:
            print("Error: This file has already been imported by you.")
            return

        try:
            with open(file_path, newline='', encoding = "utf-8") as csvfile:
                reader = csv.reader(csvfile)
                header = next(reader)
                expected_header = ['amount', 'category', 'payment_method', 'date', 'description', 'tag']
                if [col.strip().lower() for col in header] != expected_header:
                    print("Error: CSV header does not match expected format.")
                    return

                for row_num, row in enumerate(reader, start=2):
                    if len(row) != 6:
                        print(f"Row {row_num}: Incorrect number of fields. Skipping.")
                        error_count += 1
                        continue

                    amount, category, payment_method, date, description, tag = [field.strip() for field in row]
                    #print(f"Row {row_num} raw data: {row}")

                    # Validate data
                    try:
                        # Check category and payment method existence
                        if not self.expense_manager._get_category_id(category.title()):
                            print(f"Row {row_num}: Category '{category}' does not exist.")
                            error_count += 1
                            continue
                        if not self.expense_manager._get_payment_method_id(payment_method.title()):
                            print(f"Row {row_num}: Payment method '{payment_method}' does not exist.")
                            error_count += 1
                            continue
                        # Validate date and amount
                        datetime.strptime(date, "%Y-%m-%d")
                        amount_val = float(amount)
                        if amount_val <= 0:
                            raise ValueError
                    except ValueError:
                        print(f"Row {row_num}: Invalid data format. Skipping.")
                        error_count += 1
                        continue

                    #Get foreign key IDs
                    category_id = self.expense_manager._get_category_id(category)
                    if not category_id:
                        print(f"Row {row_num}: Category '{category}' does not exist.")
                        error_count += 1
                        continue

                    payment_method_id = self.expense_manager._get_payment_method_id(payment_method)
                    if not payment_method_id:
                        print(f"Row {row_num}: Payment method '{payment_method}' does not exist.")
                        error_count += 1
                        continue

                    tag_id = self.expense_manager._get_or_create_tag_id(tag)

                    #Check if expense already exists (Prevents duplicates)
                    existing_expense = self.db.execute_query("""
                        SELECT 1 FROM expenses 
                        WHERE user_id = ? AND amount = ? AND category_id = ? 
                        AND payment_method_id = ? AND date = ? AND description = ? AND tag_id = ?
                    """, (user_id, amount, category_id, payment_method_id, date, description, tag_id))

                    duplicate_count = 0
                    if existing_expense:
                        print(f"Row {row_num}: Duplicate expense. Skipping.")
                        duplicate_count += 1
                        continue

                    # Add expense if not duplicate
                    if self.expense_manager.add_expense(amount, category, payment_method, date, description, tag):
                        success_count += 1
                    else:
                        error_count += 1
            if not error_count:
                # Record import in csv_imports
                self.db.execute_query(
                    "INSERT INTO csv_imports (user_id, file_name) VALUES (?, ?)",
                    (user_id, file_name)
                )
            print(f"Import completed: {success_count} successful, {error_count} errors.")

        except FileNotFoundError:
            print(f"Error: File '{file_path}' not found.")
        except Exception as e:
            print(f"Error during import: {e}")

    def export_csv(self, file_path, sort_field):
        """Export expenses to CSV sorted by the specified field."""
        if not self.session.current_user:
            print("Error: You must be logged in.")
            return
        
        if self.session.current_user['role'] == 'Admin':
            print("Admin can't export expenses!")
            return

        # Mapping sort fields to database columns
        sort_mapping = {
            'amount': 'e.amount',
            'category': 'c.category_name',
            'payment_method': 'pm.method_name',
            'date': 'e.date',
            'description': 'e.description',
            'tag': 't.tag_name'
        }
        if sort_field not in sort_mapping:
            print(f"Error: Invalid sort field '{sort_field}'.")
            return

        # Build query
        user_id = self.session.current_user['user_id']
        is_admin = self.session.is_admin()
        query = f"""
            SELECT e.amount, c.category_name, pm.method_name, e.date, e.description, t.tag_name
            FROM expenses e
            JOIN categories c ON e.category_id = c.category_id
            JOIN payment_methods pm ON e.payment_method_id = pm.payment_method_id
            LEFT JOIN tags t ON e.tag_id = t.tag_id
            {'WHERE e.user_id = ?' if not is_admin else ''}
            ORDER BY {sort_mapping[sort_field]}
        """
        params = () if is_admin else (user_id,)

        results = self.db.execute_query(query, params)
        if not results:
            print("No expenses found to export.")
            return

        # Write CSV
        try:
            with open(file_path, 'w', newline='') as csvfile:
                writer = csv.writer(csvfile)
                writer.writerow(['amount', 'category', 'payment_method', 'date', 'description', 'tag'])
                for row in results:
                    writer.writerow(row)
            print(f"Exported {len(results)} expenses to {file_path}.")
        except Exception as e:
            print(f"Error exporting CSV: {e}")

class Reports:
    def __init__(self, session, db):
        self.session = session
        self.db = db

    def above_average_expenses(self):
        """Show expenses greater than the category average."""
        if not self.session.current_user:
            print("Error: You must be logged in.")
            return

        user_role = self.session.current_user['role']
        user_id = self.session.current_user['user_id']

        # Admin sees all users' expenses; User sees their own
        if user_role == 'Admin':
            query = """
                SELECT e.expense_id, u.username, c.category_name, e.amount, e.date, e.description
                FROM expenses e
                JOIN categories c ON e.category_id = c.category_id
                JOIN users u ON e.user_id = u.user_id
                WHERE e.amount > (
                    SELECT AVG(e2.amount)
                    FROM expenses e2
                    WHERE e2.category_id = e.category_id
                )
                ORDER BY e.amount DESC
            """
            params = ()
        else:
            query = """
                SELECT e.expense_id, c.category_name, e.amount, e.date, e.description
                FROM expenses e
                JOIN categories c ON e.category_id = c.category_id
                WHERE e.user_id = ? 
                AND e.amount > (
                    SELECT AVG(e2.amount)
                    FROM expenses e2
                    WHERE e2.category_id = e.category_id
                )
                ORDER BY e.amount DESC
            """
            params = (user_id,)

        results = self.db.execute_query(query, params)
        
        if not results:
            print("No expenses above category average found.")
            return
        
        print("\nExpenses above category average:")
        if user_role == 'Admin':
            print("-" * 80)
            print(f"{'Expense_ID':<12} {'Username':<15} {'Category':<15} {'Amount':<10} {'Date':<12} {'Description':<20}")
            print("-" * 80)
            for row in results:
                print(f"{row[0]:<12} {row[1]:<15} {row[2]:<15} ${row[3]:<9.2f} {row[4]:<12} {row[5] or '':<20}")
        else:
            print("-" * 70)
            print(f"{'Expense_ID':<12} {'Category':<15} {'Amount':<10} {'Date':<12} {'Description':<20}")
            print("-" * 70)
            for row in results:
                print(f"{row[0]:<12} {row[1]:<15} ${row[2]:<9.2f} {row[3]:<12} {row[4] or '':<20}")

    def monthly_category_spending(self):
        """Show total spending per category for each month."""
        if not self.session.current_user:
            print("Error: You must be logged in.")
            return

        user_role = self.session.current_user['role']
        user_id = self.session.current_user['user_id']

        # Admin sees all users' expenses; User sees their own
        if user_role == 'Admin':
            query = """
                SELECT 
                    strftime('%Y', e.date) AS year,
                    strftime('%m', e.date) AS month,
                    u.username,
                    c.category_name,
                    SUM(e.amount) AS total_spent
                FROM expenses e
                JOIN categories c ON e.category_id = c.category_id
                JOIN users u ON e.user_id = u.user_id
                GROUP BY year, month, u.username, c.category_name
                ORDER BY year, month, total_spent DESC
            """
            params = ()
        else:
            query = """
                SELECT 
                    strftime('%Y', e.date) AS year,
                    strftime('%m', e.date) AS month,
                    c.category_name,
                    SUM(e.amount) AS total_spent
                FROM expenses e
                JOIN categories c ON e.category_id = c.category_id
                WHERE e.user_id = ?
                GROUP BY year, month, c.category_name
                ORDER BY year, month, total_spent DESC
            """
            params = (user_id,)

        results = self.db.execute_query(query, params)
        
        if not results:
            print("No expenses found to generate monthly category spending report.")
            return
        
        print("\nMonthly Category Spending:")
        if user_role == 'Admin':
            print("-" * 80)
            print(f"{'Year':<6} {'Month':<6} {'Username':<15} {'Category':<15} {'Total Spent':<15}")
            print("-" * 80)
            for row in results:
                print(f"{row[0]:<6} {row[1]:<6} {row[2]:<15} {row[3]:<15} ${row[4]:<14.2f}")
        else:
            print("-" * 60)
            print(f"{'Year':<6} {'Month':<6} {'Category':<15} {'Total Spent':<15}")
            print("-" * 60)
            for row in results:
                print(f"{row[0]:<6} {row[1]:<6} {row[2]:<15} ${row[3]:<14.2f}")

    def get_highest_spender_per_month(self):
    # Show the user with the highest spending for each month (Admin only)
        if not self.session.is_admin():
            print("Permission denied: Requires Admin role")
            return
    
        query = """
        SELECT 
            strftime('%Y-%m', e.date) as month,
            u.username,
            SUM(e.amount) as total_spent
        FROM 
            expenses e
        JOIN 
            users u ON e.user_id = u.user_id
        GROUP BY 
            month, u.user_id
        HAVING 
            total_spent = (
                SELECT SUM(amount) 
                FROM expenses 
                WHERE strftime('%Y-%m', date) = month 
                GROUP BY user_id 
                ORDER BY SUM(amount) DESC 
                LIMIT 1
            )
        ORDER BY 
            month
    """
        results = self.db.execute_query(query)
        if not results:
            print("No expense data available")
            return
    
        print("\nHighest Spender Per Month:")
        print("{:<15} {:<15} {:<15}".format("Year-Month", "Username", "Total Spent"))
        print("-" * 40)
        for row in results:
            print("{:<15} {:<15} ${:<15.2f}".format(row[0], row[1], row[2]))

    def frequent_category(self):
        """Show the most frequently used expense category."""
        if not self.session.current_user:
            print("Error: You must be logged in.")
            return

        user_role = self.session.current_user['role']
        user_id = self.session.current_user['user_id']

        if user_role == 'Admin':
            query = """
                SELECT c.category_name, COUNT(e.expense_id) as count
                FROM expenses e
                JOIN categories c ON e.category_id = c.category_id
                GROUP BY c.category_name
                ORDER BY count DESC
            """
            params = ()
        else:
            query = """
                SELECT c.category_name, COUNT(e.expense_id) as count
                FROM expenses e
                JOIN categories c ON e.category_id = c.category_id
                WHERE e.user_id = ?
                GROUP BY c.category_name
                ORDER BY count DESC
            """
            params = (user_id,)

        results = self.db.execute_query(query, params)

        if not results:
            print("No expenses found to determine frequent category.")
            return

        # Find the maximum frequency
        max_count = max(row[1] for row in results)

        # Filter all categories with the max frequency
        top_categories = [row for row in results if row[1] == max_count]

        # Output in table format
        print("\nMost Frequent Expense Category:")
        print("-" * 35)
        print("{:<20} {:<15}".format("Category", "Frequency"))
        print("-" * 35)

        # Print all matching categories
        for category_name, count in top_categories:
            print("{:<20} {:<15}".format(category_name, count))

    def payment_method_usage(self):
        """Show total spending breakdown by payment method."""
        if not self.session.current_user:
            print("Error: You must be logged in.")
            return

        user_role = self.session.current_user['role']
        user_id = self.session.current_user['user_id']

        # Admin sees all payment methods; User sees their own
        if user_role == 'Admin':
            query = """
                SELECT p.method_name, SUM(e.amount) as total
                FROM expenses e
                JOIN payment_methods p ON e.payment_method_id = p.payment_method_id
                GROUP BY p.method_name
                ORDER BY total DESC
            """
            params = ()
        else:
            query = """
                SELECT p.method_name, SUM(e.amount) as total
                FROM expenses e
                JOIN payment_methods p ON e.payment_method_id = p.payment_method_id
                WHERE e.user_id = ?
                GROUP BY p.method_name
                ORDER BY total DESC
            """
            params = (user_id,)

        results = self.db.execute_query(query, params)
        
        if not results:
            print("No expenses found to generate payment method usage report.")
            return
        
        print("\nPayment Method Usage Report:")
        print("-" * 45)
        print("{:<25} {:<15}".format("Payment Method", "Total Spent"))
        print("-" * 45)
        for row in results:
            print("{:<25} ${:<14.2f}".format(row[0], row[1]))

    def get_top_expenses(self, n, start_date, end_date, user_id=None):
        """Retrieve top N expenses within a date range (for admin or specific user)"""
        try:
            # Validate dates
            datetime.strptime(start_date, "%Y-%m-%d")
            datetime.strptime(end_date, "%Y-%m-%d")
            if start_date > end_date:
                return {"error": "Start date must be before end date"}
        except ValueError:
            return {"error": "Dates must be in YYYY-MM-DD format"}

        # Validate N
        try:
            n = int(n)
            if n <= 0:
                return {"error": "N must be a positive integer"}
        except ValueError:
            return {"error": "N must be a positive integer"}

        # Build query based on user role
        query = """
            SELECT e.expense_id, e.amount, c.category_name, pm.method_name, 
                   e.date, e.description, t.tag_name, u.username
            FROM expenses e
            JOIN categories c ON e.category_id = c.category_id
            JOIN payment_methods pm ON e.payment_method_id = pm.payment_method_id
            LEFT JOIN tags t ON e.tag_id = t.tag_id
            JOIN users u ON e.user_id = u.user_id
            WHERE e.date BETWEEN ? AND ?
        """
        params = [start_date, end_date]

        # For regular users, only show their own expenses
        if user_id and not self.session.is_admin():
            query += " AND e.user_id = ?"
            params.append(user_id)

        query += " ORDER BY e.amount DESC LIMIT ?"
        params.append(n)

        results = self.db.execute_query(query, params)
        if not results:
            return {"error": "No expenses found in the specified date range"}
        
        return {
            "data": results,
            "start_date": start_date,
            "end_date": end_date
        }

    def format_top_expenses(self, report_data):
        """Format the report data for display"""
        if "error" in report_data:
            return report_data["error"]
        
        results = report_data["data"]
        start_date = report_data["start_date"]
        end_date = report_data["end_date"]

        # Prepare formatted output
        output = []
        output.append("\nTop Expenses Report")
        output.append(f"Date Range: {start_date} to {end_date}")
        output.append("-" * 120)
        output.append(f"{'Expense_ID':<12} {'Amount':<10} {'Category':<15} {'Method':<15} {'Date':<12} {'User':<10} {'Description':<20} {'Tag':<10}")
        output.append("-" * 120)
        
        for expense in results:
            expense_id, amount, category, method, date, desc, tag, user = expense
            output.append(f"{expense_id:<12} ${amount:<10.2f} {category:<15} {method:<15} {date:<12} {user:<10} {desc[:20]:<20} {tag if tag else 'N/A':<10}")
        
        return "\n".join(output)
    def get_category_spending(self, category_name, user_id=None):
        """Retrieve total spending for a specific category"""
        # Validate category exists
        category_name = category_name.title()
        category = self.db.execute_query(
            "SELECT category_id FROM categories WHERE category_name = ?",
            (category_name,)
        )
        if not category:
            return {"error": f"Category '{category_name}' does not exist"}

        # Build query based on user role
        query = """
            SELECT SUM(e.amount) as total, COUNT(e.expense_id) as count
            FROM expenses e
            JOIN categories c ON e.category_id = c.category_id
            WHERE c.category_name = ?
        """
        params = [category_name]

        # For regular users, only show their own expenses
        if user_id and not self.session.is_admin():
            query += " AND e.user_id = ?"
            params.append(user_id)

        result = self.db.execute_query(query, params)
        if not result or result[0][0] is None:
            return {"error": f"No expenses found in category '{category_name}'"}
        
        return {
            "data": result[0],
            "category": category_name
        }

    def format_category_spending(self, report_data):
        """Format the category spending report for display"""
        if "error" in report_data:
            return report_data["error"]
        
        total, count = report_data["data"]
        category = report_data["category"]

        output = []
        output.append("\nCategory Spending Report")
        output.append("-" * 50)
        output.append(f"Category: {category}")
        output.append(f"Total Expenses: {count}")
        output.append(f"Total Amount: ${total:.2f}")
        output.append("-" * 50)
        
        return "\n".join(output)
    
    def tag_expenses(self):
        """Show number of expenses for each tag."""
        if not self.session.current_user:
            print("Error: You must be logged in.")
            return

        user_role = self.session.current_user['role']
        user_id = self.session.current_user['user_id']

        # Admin sees all tags; User sees only their own
        if user_role == 'Admin':
            query = """
                SELECT t.tag_name, COUNT(e.expense_id) as expense_count, 
                    SUM(e.amount) as total_amount
                FROM tags t
                LEFT JOIN expenses e ON t.tag_id = e.tag_id
                GROUP BY t.tag_name
                ORDER BY expense_count DESC
            """
            params = ()
        else:
            query = """
                SELECT t.tag_name, COUNT(e.expense_id) as expense_count, 
                    SUM(e.amount) as total_amount
                FROM tags t
                LEFT JOIN expenses e ON t.tag_id = e.tag_id AND e.user_id = ?
                GROUP BY t.tag_name
                ORDER BY expense_count DESC
            """
            params = (user_id,)

        results = self.db.execute_query(query, params)
        
        if not results:
            print("No tagged expenses found.")
            return
        
        print("\nTag Expenses Report:")
        if user_role == 'Admin':
            print("-" * 60)
            print("{:<25} {:<15} {:<15}".format("Tag Name", "Expense Count", "Total Amount"))
            print("-" * 60)
            for row in results:
                print("{:<25} {:<15} ${:<14.2f}".format(
                    row[0] or "Untagged", 
                    row[1] or 0, 
                    row[2] or 0.0
                ))
        else:
            print("-" * 50)
            print("{:<25} {:<15} {:<15}".format("Tag Name", "Expense Count", "Total Amount"))
            print("-" * 50)
            for row in results:
                if row[1] > 0:  # Only show tags with expenses for regular users
                    print("{:<25} {:<15} ${:<14.2f}".format(
                        row[0] or "Untagged", 
                        row[1], 
                        row[2] or 0.0
                    ))

    def import_log(self, username=None):
        """Show CSV import history (Admin only). 
        Optional: Filter by username."""
        if not self.session.is_admin():
            print("Permission denied: Requires Admin role")
            return

        # Base query
        query = """
            SELECT i.import_id, u.username, i.file_name, i.import_date
            FROM csv_imports i
            JOIN users u ON i.user_id = u.user_id
        """
        params = []

        # Add username filter if provided
        if username:
            # First validate the username exists
            user_exists = self.db.execute_query(
                "SELECT user_id FROM users WHERE username = ?", 
                (username,)
            )
            if not user_exists:
                print(f"Error: User '{username}' not found")
                return
            query += " WHERE u.username = ?"
            params.append(username)

        query += " ORDER BY i.import_date DESC"

        results = self.db.execute_query(query, params)
        
        if not results:
            print(f"No CSV imports found{f' for user {username}' if username else ''}.")
            return

        # Format output
        print(f"\nCSV Import History{f' ({username})' if username else ''}:")
        print("-" * 85)
        print("{:<10} {:<15} {:<30} {:<20}".format(
            "Import ID", "Username", "Filename", "Import Date"))
        print("-" * 85)
        for row in results:
            print("{:<10} {:<15} {:<30} {:<20}".format(
                row[0], row[1], row[2], row[3]))

class CLI:
    def __init__(self):
        self.db = Database()
        self.session = Session(self.db)
        self.user_manager = UserManager(self.session, self.db)
        self.category_manager = CategoryManager(self.session, self.db)
        self.payment_manager = PaymentMethodManager(self.session, self.db)
        self.expense_manager = ExpenseManager(self.session, self.db)
        self.reports = Reports(self.session, self.db)
        self.file_manager = FileManager(self.session, self.db, self.expense_manager)

    def run(self):
        print("Expense Reporting System\nType 'help' for commands")
        while True:
            cmd = input("> ").strip()
            try:
                cmd = shlex.split(cmd)
            except ValueError:
                print("Error: Unclosed quotation in command. Please try again.")
                continue
            if not cmd:
                continue
            try:
                if cmd[0].lower() == 'report':
                    if len(cmd) < 2:
                        print("Error: Missing report name. Usage: report <report_name>")
                        continue
                    sub_cmd = cmd[1].lower()
                    # Call method like cmd_above_average_expenses
                    getattr(self, f"cmd_{sub_cmd}")(cmd[2:])  # Pass remaining args
                else:    
                    getattr(self, f"cmd_{cmd[0].lower()}")(cmd[1:])
            except AttributeError:
                print("Invalid command. Type 'help' for options")

    def cmd_login(self, args):
        if len(args) == 2:
            self.session.login(args[0], args[1])
        else:
            print("Usage: login <username> <password>")

    def cmd_logout(self, args):
        if len(args) == 0:
            self.session.logout()
        else:
            print("Usage: logout")

    def cmd_add_user(self, args):
        if len(args) == 3:
            self.user_manager.add_user(args[0], args[1], args[2])
        else:
            print("Usage: add_user <username> <password> <Admin/User>")

    def cmd_list_users(self, args):
        if len(args) == 0:
            self.user_manager.list_users()
        else:
            print("Usage: list_users")

    def cmd_add_category(self, args):
        if len(args) == 1:
            self.category_manager.add_category(args[0])
        else:
            print("Usage: add_category <category_name>")

    def cmd_list_categories(self, args):
        if len(args) == 0:
            self.category_manager.list_categories()
        else:
            print("Usage: list_categories")

    def cmd_add_payment_method(self, args):
        if len(args) == 1:
            self.payment_manager.add_payment_method(args[0])
        else:
            print("Usage: add_payment_method <method_name>")

    def cmd_list_payment_methods(self, args):
        if len(args) == 0:
            self.payment_manager.list_payment_methods()
        else:
            print("Usage: list_payment_methods")
    
    def cmd_add_expense(self, args):
        if len(args) < 5 or len(args) > 6:
            print("Usage: add_expense <amount> <category> <payment_method> <date> [description] <tag>")
            return

        # Ensure description is present in args, even if missing
        if len(args) == 5:
            args.insert(4, "")  # Insert empty description at the correct position

        self.expense_manager.add_expense(*args)

    def cmd_update_expense(self, args):
        if len(args) != 3:
            print("Usage: update_expense <expense_id> <field> <new_value>")
            return
        try:
            expense_id = int(args[0])
        except ValueError:
            print("Error: Expense ID must be an integer.")
            return
        self.expense_manager.update_expense(expense_id, args[1], args[2])

    def cmd_delete_expense(self, args):
        if len(args) != 1:
            print("Usage: delete_expense <expense_id>")
            return
        try:
            expense_id = int(args[0])
        except ValueError:
            print("Error: Expense ID must be an integer.")
            return
        self.expense_manager.delete_expense(expense_id)
    
    def cmd_list_expenses(self, args):
        if len(args) == 0:
            # Show all expenses with no filters
            self.expense_manager.list_expenses([])
        else:
            # Pass filters as-is to the manager
            self.expense_manager.list_expenses(args)

    def cmd_import_expenses(self, args):
        if len(args) != 1:
            print("Usage: import_expenses <file_path>")
            return
        self.file_manager.import_expenses(args[0])

    def cmd_export_csv(self, args):
        if len(args) != 3 or args[1].lower() != 'sort-on':
            print("Usage: export_csv <file_path> sort-on <field>")
            return
        self.file_manager.export_csv(args[0], args[2])

    def cmd_top_expenses(self, args):
        """Handle the report top_expenses command"""
        if not self.session.current_user:
            print("Error: You must be logged in.")
            return

        if len(args) != 2:
            print("Usage: report top_expenses <N> <start_date:end_date>")
            return

        n = args[0]
        date_range = args[1].split(":")
        
        if len(date_range) != 2:
            print("Error: Date range must be in format YYYY-MM-DD:YYYY-MM-DD")
            return

        start_date, end_date = date_range
        user_id = None if self.session.is_admin() else self.session.current_user['user_id']
        
        # Get report data from Reports class
        report_data = self.reports.get_top_expenses(n, start_date, end_date, user_id)
        
        # Format and display the report
        formatted_report = self.reports.format_top_expenses(report_data)
        print(formatted_report)

    def cmd_category_spending(self, args):
        """Handle the report category_spending command"""
        if not self.session.current_user:
            print("Error: You must be logged in.")
            return

        if len(args) != 1:
            print("Usage: report category_spending <category>")
            return

        category = args[0]
        user_id = None if self.session.is_admin() else self.session.current_user['user_id']
        
        # Get report data from Reports class
        report_data = self.reports.get_category_spending(category, user_id)
        
        # Format and display the report
        formatted_report = self.reports.format_category_spending(report_data)
        print(formatted_report)
    
    def cmd_above_average_expenses(self, args):
        if len(args) != 0:
            print("Usage: report above_average_expenses")
            return
        self.reports.above_average_expenses()

    def cmd_monthly_category_spending(self, args):
        if len(args) != 0:
            print("Usage: report monthly_category_spending")
            return
        self.reports.monthly_category_spending()

    def cmd_highest_spender_per_month(self, args):
        if not self.session.is_admin():
            print("Permission denied: Requires Admin role")
            return
        if len(args) > 0:
            print("Usage: report highest_spender_per_month")
            return
        self.reports.get_highest_spender_per_month()
    
    def cmd_frequent_category(self, args):
        if len(args) != 0:
            print("Usage: report frequent_category")
            return
        self.reports.frequent_category()

    def cmd_payment_method_usage(self, args):
        if len(args) != 0:
            print("Usage: report payment_method_usage")
            return
        self.reports.payment_method_usage()

    def cmd_tag_expenses(self, args):
        if len(args) != 0:
            print("Usage: report tag_expenses")
            return
        self.reports.tag_expenses()

    def cmd_import_log(self, args):
        if len(args) > 1:
            print("Usage: report import_log [username]")
            return
        username = args[0] if args else None
        self.reports.import_log(username)

    def cmd_help(self, args):
        if len(args) == 0:
            print('''\nCommands:
- login <username> <password>
- logout
- add_user <username> <password> <Admin/User> (Admin only)
- list_users (Admin only)
- add_category <name> (Admin only)
- list_categories
- add_payment_method <name> (Admin only)
- list_payment_methods
- add_expense <amount> <category> <payment_method> <date> <description> <tag>
- update_expense <expense_id> <field> <new_value>
- delete_expense <expense_id>
- list_expenses <category_name1> <category_name2> <category_name3>
- list_expenses <startdate:enddate> 
- list_expenses <(amount range)> where amount range is <(lesser amount, greater or equal amount)>
- list_expenses <payment_method1> <payment_method2> <payment_method3>
- list_expenses <tag1> <tag2> <tag3>
- import_expenses <file_path>
- export_csv <file_path> sort-on <field>
- report category_spending <category>
- report top_expenses <N> <start_date:end_date>
- report above_average_expenses
- report monthly_category_spending
- report highest_spender_per_month (Admin only)
- report frequent_category
- report payment_method_usage
- report tag_expenses
- report import_log [username] (Admin only) 
''')        

        else:
            print("Usage: help")

    def cmd_exit(self, args):
        if len(args) == 0:
            self.db.Close()
            print("Goodbye!")
            exit()
        else:
            print("Usage: exit")

if __name__ == "__main__":
    cli = CLI()
    cli.run()