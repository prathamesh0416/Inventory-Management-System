from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3
import os
import json
import math
from datetime import date

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-change-this-secret")
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'inventory.db')

DEFAULT_CATEGORIES = [
    ('Electronics', 'Consumer electronics, gadgets and accessories.'),
    ('Furniture', 'Office and home furniture items.'),
    ('Stationery', 'Office supplies and paper products.'),
    ('Groceries', 'Pantry items, fresh food, and essentials.'),
    ('Clothing', 'Apparel and wearable inventory items.')
]


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON')
    return conn


def init_db():
    conn = get_db()
    cursor = conn.cursor()

    # 1. Create categories table first
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS categories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE,
        description TEXT,
        created_at TEXT NOT NULL
    );
    ''')

    # 2. Seed default categories if empty
    cursor.execute('SELECT COUNT(*) FROM categories')
    if cursor.fetchone()[0] == 0:
        today = date.today().isoformat()
        for name, description in DEFAULT_CATEGORIES:
            cursor.execute(
                'INSERT OR IGNORE INTO categories (name, description, created_at) VALUES (?, ?, ?)',
                (name, description, today)
            )
        conn.commit()

    # 3. Create products table (if not exists)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_name TEXT NOT NULL,
        category_id INTEGER NOT NULL,
        quantity INTEGER NOT NULL DEFAULT 0,
        price REAL NOT NULL DEFAULT 0.0,
        created_at TEXT NOT NULL,
        FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE RESTRICT
    );
    ''')

    # 4. Check if products table needs migration columns
    cursor.execute("PRAGMA table_info(products)")
    columns = [row[1] for row in cursor.fetchall()]

    if 'category_id' not in columns:
        # Get first seeded category ID as default
        cursor.execute("SELECT id FROM categories LIMIT 1")
        default_cat_row = cursor.fetchone()
        default_cat_id = default_cat_row[0] if default_cat_row else 1

        cursor.execute(f"ALTER TABLE products ADD COLUMN category_id INTEGER DEFAULT {default_cat_id}")

    if 'created_at' not in columns:
        today = date.today().isoformat()
        cursor.execute(f"ALTER TABLE products ADD COLUMN created_at TEXT DEFAULT '{today}'")

    # 5. Create transactions table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_id INTEGER NOT NULL,
        transaction_type TEXT NOT NULL CHECK (transaction_type IN ('IN','OUT')),
        quantity INTEGER NOT NULL,
        date TEXT NOT NULL,
        remarks TEXT,
        created_at TEXT NOT NULL,
        FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
    );
    ''')

    conn.commit()
    conn.close()


def inventory_status(quantity):
    quantity = int(quantity or 0)
    if quantity == 0:
        return 'Out of Stock'
    if quantity <= 10:
        return 'Low Stock'
    return 'In Stock'


def status_badge(quantity):
    quantity = int(quantity or 0)
    if quantity == 0:
        return 'danger'
    if quantity <= 10:
        return 'warning'
    return 'success'


def format_currency(value):
    try:
        return f'₹{float(value):,.2f}'
    except (TypeError, ValueError):
        return '₹0.00'


@app.context_processor
def utility_processor():
    return dict(
        inventory_status=inventory_status,
        status_badge=status_badge,
        format_currency=format_currency
    )


@app.route('/')
def home():
    return redirect(url_for('dashboard'))


@app.route('/dashboard')
def dashboard():
    conn = get_db()
    cursor = conn.cursor()
    total_products = cursor.execute('SELECT COUNT(*) FROM products').fetchone()[0]
    total_categories = cursor.execute('SELECT COUNT(*) FROM categories').fetchone()[0]
    total_quantity = cursor.execute('SELECT COALESCE(SUM(quantity), 0) FROM products').fetchone()[0]
    total_value = cursor.execute('SELECT COALESCE(SUM(quantity * price), 0) FROM products').fetchone()[0]
    low_stock_count = cursor.execute('SELECT COUNT(*) FROM products WHERE quantity BETWEEN 1 AND 10').fetchone()[0]
    out_of_stock_count = cursor.execute('SELECT COUNT(*) FROM products WHERE quantity = 0').fetchone()[0]
    low_stock_items = cursor.execute(
        'SELECT products.id, products.product_name, categories.name AS category_name, products.quantity FROM products '
        'LEFT JOIN categories ON products.category_id = categories.id '
        'WHERE products.quantity BETWEEN 1 AND 10 ORDER BY products.quantity ASC LIMIT 6'
    ).fetchall()
    out_of_stock_items = cursor.execute(
        'SELECT products.id, products.product_name, categories.name AS category_name FROM products '
        'LEFT JOIN categories ON products.category_id = categories.id '
        'WHERE products.quantity = 0 ORDER BY products.product_name ASC LIMIT 6'
    ).fetchall()
    stock_by_category = cursor.execute(
        'SELECT categories.name AS label, COALESCE(SUM(products.quantity), 0) AS value '
        'FROM categories LEFT JOIN products ON categories.id = products.category_id '
        'GROUP BY categories.id ORDER BY value DESC'
    ).fetchall()
    value_by_category = cursor.execute(
        'SELECT categories.name AS label, COALESCE(SUM(products.quantity * products.price), 0) AS value '
        'FROM categories LEFT JOIN products ON categories.id = products.category_id '
        'GROUP BY categories.id ORDER BY value DESC'
    ).fetchall()
    recent_movements = cursor.execute(
        'SELECT date(date) AS date, transaction_type, SUM(quantity) AS quantity '
        'FROM transactions '
        'WHERE date(date) >= date("now", "-30 days") '
        'GROUP BY date(date), transaction_type '
        'ORDER BY date(date) ASC'
    ).fetchall()
    top_products = cursor.execute(
        'SELECT products.id, products.product_name, categories.name AS category_name, products.quantity, products.price, '
        'products.quantity * products.price AS inventory_value '
        'FROM products LEFT JOIN categories ON products.category_id = categories.id '
        'ORDER BY products.quantity DESC LIMIT 6'
    ).fetchall()
    conn.close()
    dates = sorted({row['date'] for row in recent_movements})
    movement_in = [
        sum(row['quantity'] for row in recent_movements if row['date'] == current_date and row['transaction_type'] == 'IN')
        for current_date in dates
    ]
    movement_out = [
        sum(row['quantity'] for row in recent_movements if row['date'] == current_date and row['transaction_type'] == 'OUT')
        for current_date in dates
    ]
    return render_template(
        'dashboard.html',
        total_products=total_products,
        total_categories=total_categories,
        total_quantity=total_quantity,
        total_value=total_value,
        low_stock_count=low_stock_count,
        out_of_stock_count=out_of_stock_count,
        low_stock_items=low_stock_items,
        out_of_stock_items=out_of_stock_items,
        stock_category_labels=json.dumps([row['label'] for row in stock_by_category]),
        stock_category_values=json.dumps([row['value'] for row in stock_by_category]),
        value_category_labels=json.dumps([row['label'] for row in value_by_category]),
        value_category_values=json.dumps([row['value'] for row in value_by_category]),
        stock_movement_dates=json.dumps(dates),
        stock_movement_in=json.dumps(movement_in),
        stock_movement_out=json.dumps(movement_out),
        top_products=top_products,
        active_page='dashboard'
    )


@app.route('/products')
def products():
    search = request.args.get('search', '').strip()
    category_id = request.args.get('category', '').strip()
    sort = request.args.get('sort', 'product_name')
    order = request.args.get('order', 'asc').lower()
    page = request.args.get('page', 1, type=int)
    per_page = 12
    sort_columns = {
        'product_name': 'products.product_name',
        'category_name': 'category_name',
        'quantity': 'products.quantity',
        'price': 'products.price',
        'inventory_value': 'inventory_value'
    }
    if order not in ['asc', 'desc']:
        order = 'asc'
    conn = get_db()
    cursor = conn.cursor()
    filters = []
    params = []
    if search:
        filters.append('products.product_name LIKE ?')
        params.append(f'%{search}%')
    if category_id.isdigit():
        filters.append('products.category_id = ?')
        params.append(category_id)
    filter_sql = ' WHERE ' + ' AND '.join(filters) if filters else ''
    sort_column = sort_columns.get(sort, 'products.product_name')
    total_records = cursor.execute(
        f'SELECT COUNT(*) FROM products LEFT JOIN categories ON products.category_id = categories.id{filter_sql}',
        params
    ).fetchone()[0]
    total_pages = max(1, math.ceil(total_records / per_page))
    page = max(1, min(page, total_pages))
    offset = (page - 1) * per_page
    products_query = (
        'SELECT products.id, products.product_name, categories.name AS category_name, products.quantity, '
        'products.price, products.quantity * products.price AS inventory_value '
        'FROM products LEFT JOIN categories ON products.category_id = categories.id'
        f'{filter_sql} ORDER BY {sort_column} {order.upper()} LIMIT ? OFFSET ?'
    )
    products = cursor.execute(products_query, (*params, per_page, offset)).fetchall()
    categories = cursor.execute('SELECT id, name FROM categories ORDER BY name').fetchall()
    conn.close()
    return render_template(
        'products.html',
        products=products,
        categories=categories,
        search=search,
        category_id=category_id,
        page=page,
        total_pages=total_pages,
        current_sort=sort,
        current_order=order,
        active_page='products'
    )


@app.route('/add_product', methods=['GET', 'POST'])
def add_product():
    conn = get_db()
    cursor = conn.cursor()
    categories = cursor.execute('SELECT id, name FROM categories ORDER BY name').fetchall()
    if request.method == 'POST':
        product_name = request.form.get('product_name', '').strip()
        category_id = request.form.get('category_id', '')
        quantity = request.form.get('quantity', '0')
        price = request.form.get('price', '0')
        if not product_name or not category_id.isdigit():
            flash('Please enter a valid product name and category.', 'warning')
            return redirect(url_for('add_product'))
        quantity = max(0, int(quantity))
        try:
            price = float(price)
        except ValueError:
            price = 0.0
        created_at = date.today().isoformat()
        cursor.execute(
            'INSERT INTO products (product_name, category_id, quantity, price, created_at) VALUES (?, ?, ?, ?, ?)',
            (product_name, int(category_id), quantity, price, created_at)
        )
        conn.commit()
        conn.close()
        flash('Product has been added successfully.', 'success')
        return redirect(url_for('products'))
    conn.close()
    return render_template('add_product.html', categories=categories, active_page='products')


@app.route('/edit/<int:product_id>', methods=['GET', 'POST'])
def edit_product(product_id):
    conn = get_db()
    cursor = conn.cursor()
    product = cursor.execute('SELECT * FROM products WHERE id = ?', (product_id,)).fetchone()
    categories = cursor.execute('SELECT id, name FROM categories ORDER BY name').fetchall()
    if not product:
        conn.close()
        flash('Product not found.', 'danger')
        return redirect(url_for('products'))
    if request.method == 'POST':
        product_name = request.form.get('product_name', '').strip()
        category_id = request.form.get('category_id', '')
        quantity = request.form.get('quantity', '0')
        price = request.form.get('price', '0')
        if not product_name or not category_id.isdigit():
            flash('Please enter a valid product name and category.', 'warning')
            return redirect(url_for('edit_product', product_id=product_id))
        quantity = max(0, int(quantity))
        try:
            price = float(price)
        except ValueError:
            price = 0.0
        cursor.execute(
            'UPDATE products SET product_name = ?, category_id = ?, quantity = ?, price = ? WHERE id = ?',
            (product_name, int(category_id), quantity, price, product_id)
        )
        conn.commit()
        conn.close()
        flash('Product updated successfully.', 'success')
        return redirect(url_for('products'))
    conn.close()
    return render_template('edit_product.html', product=product, categories=categories, active_page='products')


@app.route('/product/delete/<int:product_id>')
def delete_product(product_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM products WHERE id = ?', (product_id,))
    conn.commit()
    conn.close()
    flash('Product removed from inventory.', 'success')
    return redirect(url_for('products'))


@app.route('/delete/<int:id>')
def delete_product_legacy(id):
    return delete_product(id)


@app.route('/categories')
def categories():
    conn = get_db()
    cursor = conn.cursor()
    categories = cursor.execute('SELECT * FROM categories ORDER BY name').fetchall()
    conn.close()
    return render_template('categories.html', categories=categories, active_page='categories')


@app.route('/categories/add', methods=['POST'])
def add_category():
    name = request.form.get('name', '').strip()
    description = request.form.get('description', '').strip()
    if not name:
        flash('Please enter a category name.', 'warning')
        return redirect(url_for('categories'))
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        'INSERT OR IGNORE INTO categories (name, description, created_at) VALUES (?, ?, ?)',
        (name, description, date.today().isoformat())
    )
    conn.commit()
    conn.close()
    flash('Category added successfully.', 'success')
    return redirect(url_for('categories'))


@app.route('/category/edit/<int:category_id>', methods=['GET', 'POST'])
def edit_category(category_id):
    conn = get_db()
    cursor = conn.cursor()
    category = cursor.execute('SELECT * FROM categories WHERE id = ?', (category_id,)).fetchone()
    if not category:
        conn.close()
        flash('Category not found.', 'danger')
        return redirect(url_for('categories'))
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        description = request.form.get('description', '').strip()
        if not name:
            flash('Please enter a category name.', 'warning')
            return redirect(url_for('edit_category', category_id=category_id))
        cursor.execute(
            'UPDATE categories SET name = ?, description = ? WHERE id = ?',
            (name, description, category_id)
        )
        conn.commit()
        conn.close()
        flash('Category updated successfully.', 'success')
        return redirect(url_for('categories'))
    categories = cursor.execute('SELECT * FROM categories ORDER BY name').fetchall()
    conn.close()
    return render_template(
        'categories.html',
        categories=categories,
        editing_category=category,
        active_page='categories'
    )


@app.route('/category/delete/<int:category_id>')
def delete_category(category_id):
    conn = get_db()
    cursor = conn.cursor()
    product_count = cursor.execute('SELECT COUNT(*) FROM products WHERE category_id = ?', (category_id,)).fetchone()[0]
    if product_count > 0:
        flash('Remove or reassign products before deleting this category.', 'warning')
        conn.close()
        return redirect(url_for('categories'))
    cursor.execute('DELETE FROM categories WHERE id = ?', (category_id,))
    conn.commit()
    conn.close()
    flash('Category deleted successfully.', 'success')
    return redirect(url_for('categories'))


@app.route('/stock_in', methods=['GET', 'POST'])
def stock_in():
    conn = get_db()
    cursor = conn.cursor()
    products = cursor.execute('SELECT id, product_name, quantity FROM products ORDER BY product_name').fetchall()
    if request.method == 'POST':
        product_id = request.form.get('product_id', '')
        quantity = request.form.get('quantity', '0')
        transaction_date = request.form.get('date', date.today().isoformat())
        remarks = request.form.get('remarks', '').strip()
        if not product_id.isdigit() or int(quantity) <= 0:
            flash('Please select a product and enter a valid quantity.', 'warning')
            return redirect(url_for('stock_in'))
        quantity = int(quantity)
        product = cursor.execute('SELECT quantity FROM products WHERE id = ?', (product_id,)).fetchone()
        if not product:
            flash('Selected product does not exist.', 'danger')
            conn.close()
            return redirect(url_for('stock_in'))
        new_quantity = product['quantity'] + quantity
        cursor.execute('UPDATE products SET quantity = ? WHERE id = ?', (new_quantity, product_id))
        cursor.execute(
            'INSERT INTO transactions (product_id, transaction_type, quantity, date, remarks, created_at) VALUES (?, ?, ?, ?, ?, ?)',
            (product_id, 'IN', quantity, transaction_date, remarks, date.today().isoformat())
        )
        conn.commit()
        conn.close()
        flash('Stock has been added successfully.', 'success')
        return redirect(url_for('stock_in'))
    recent_transactions = cursor.execute(
        'SELECT transactions.id, products.product_name, transactions.quantity, transactions.date, transactions.remarks '
        'FROM transactions JOIN products ON transactions.product_id = products.id '
        'WHERE transactions.transaction_type = "IN" '
        'ORDER BY transactions.date DESC LIMIT 6'
    ).fetchall()
    conn.close()
    return render_template('stock_in.html', products=products, recent_transactions=recent_transactions, today=date.today().isoformat(), active_page='stock_in')


@app.route('/stock_out', methods=['GET', 'POST'])
def stock_out():
    conn = get_db()
    cursor = conn.cursor()
    products = cursor.execute('SELECT id, product_name, quantity FROM products ORDER BY product_name').fetchall()
    if request.method == 'POST':
        product_id = request.form.get('product_id', '')
        quantity = request.form.get('quantity', '0')
        transaction_date = request.form.get('date', date.today().isoformat())
        remarks = request.form.get('remarks', '').strip()
        if not product_id.isdigit() or int(quantity) <= 0:
            flash('Please select a product and enter a valid quantity.', 'warning')
            return redirect(url_for('stock_out'))
        quantity = int(quantity)
        product = cursor.execute('SELECT quantity FROM products WHERE id = ?', (product_id,)).fetchone()
        if not product:
            flash('Selected product does not exist.', 'danger')
            conn.close()
            return redirect(url_for('stock_out'))
        if quantity > product['quantity']:
            flash('Insufficient stock for this product.', 'danger')
            conn.close()
            return redirect(url_for('stock_out'))
        new_quantity = product['quantity'] - quantity
        cursor.execute('UPDATE products SET quantity = ? WHERE id = ?', (new_quantity, product_id))
        cursor.execute(
            'INSERT INTO transactions (product_id, transaction_type, quantity, date, remarks, created_at) VALUES (?, ?, ?, ?, ?, ?)',
            (product_id, 'OUT', quantity, transaction_date, remarks, date.today().isoformat())
        )
        conn.commit()
        conn.close()
        flash('Stock has been deducted successfully.', 'success')
        return redirect(url_for('stock_out'))
    recent_transactions = cursor.execute(
        'SELECT transactions.id, products.product_name, transactions.quantity, transactions.date, transactions.remarks '
        'FROM transactions JOIN products ON transactions.product_id = products.id '
        'WHERE transactions.transaction_type = "OUT" '
        'ORDER BY transactions.date DESC LIMIT 6'
    ).fetchall()
    conn.close()
    return render_template('stock_out.html', products=products, recent_transactions=recent_transactions, today=date.today().isoformat(), active_page='stock_out')


@app.route('/transactions')
def transactions():
    product_id = request.args.get('product', '').strip()
    transaction_type = request.args.get('type', '').strip().upper()
    date_from = request.args.get('from', '').strip()
    date_to = request.args.get('to', '').strip()
    page = request.args.get('page', 1, type=int)
    per_page = 12
    filters = []
    params = []
    if product_id.isdigit():
        filters.append('transactions.product_id = ?')
        params.append(product_id)
    if transaction_type in ['IN', 'OUT']:
        filters.append('transactions.transaction_type = ?')
        params.append(transaction_type)
    if date_from:
        filters.append('date(transactions.date) >= date(?)')
        params.append(date_from)
    if date_to:
        filters.append('date(transactions.date) <= date(?)')
        params.append(date_to)
    filter_sql = ' WHERE ' + ' AND '.join(filters) if filters else ''
    conn = get_db()
    cursor = conn.cursor()
    total_records = cursor.execute(
        f'SELECT COUNT(*) FROM transactions JOIN products ON transactions.product_id = products.id{filter_sql}',
        params
    ).fetchone()[0]
    total_pages = max(1, math.ceil(total_records / per_page))
    page = max(1, min(page, total_pages))
    offset = (page - 1) * per_page
    transactions_query = (
        'SELECT transactions.id, products.product_name, transactions.transaction_type, transactions.quantity, '
        'transactions.date, transactions.remarks '
        'FROM transactions JOIN products ON transactions.product_id = products.id '
        f'{filter_sql} ORDER BY transactions.date DESC, transactions.id DESC LIMIT ? OFFSET ?'
    )
    transactions_data = cursor.execute(transactions_query, (*params, per_page, offset)).fetchall()
    products = cursor.execute('SELECT id, product_name FROM products ORDER BY product_name').fetchall()
    conn.close()
    return render_template(
        'transactions.html',
        transactions=transactions_data,
        products=products,
        product_id=product_id,
        transaction_type=transaction_type,
        date_from=date_from,
        date_to=date_to,
        page=page,
        total_pages=total_pages,
        active_page='transactions'
    )


@app.route('/reports')
def reports():
    conn = get_db()
    cursor = conn.cursor()
    total_inventory_value = cursor.execute('SELECT COALESCE(SUM(quantity * price), 0) FROM products').fetchone()[0]
    low_stock_count = cursor.execute('SELECT COUNT(*) FROM products WHERE quantity BETWEEN 1 AND 10').fetchone()[0]
    out_of_stock_count = cursor.execute('SELECT COUNT(*) FROM products WHERE quantity = 0').fetchone()[0]
    category_count = cursor.execute('SELECT COUNT(*) FROM categories').fetchone()[0]
    category_reports = cursor.execute(
        'SELECT categories.name AS category_name, COUNT(products.id) AS product_count, '
        'COALESCE(SUM(products.quantity), 0) AS total_stock, '
        'COALESCE(SUM(products.quantity * products.price), 0) AS inventory_value '
        'FROM categories LEFT JOIN products ON categories.id = products.category_id '
        'GROUP BY categories.id ORDER BY inventory_value DESC'
    ).fetchall()
    low_stock_items = cursor.execute(
        'SELECT products.id, products.product_name, categories.name AS category_name, products.quantity '
        'FROM products LEFT JOIN categories ON products.category_id = categories.id '
        'WHERE products.quantity BETWEEN 1 AND 10 ORDER BY products.quantity ASC LIMIT 8'
    ).fetchall()
    out_of_stock_items = cursor.execute(
        'SELECT products.id, products.product_name, categories.name AS category_name '
        'FROM products LEFT JOIN categories ON products.category_id = categories.id '
        'WHERE products.quantity = 0 ORDER BY products.product_name ASC LIMIT 8'
    ).fetchall()
    conn.close()
    return render_template(
        'reports.html',
        total_inventory_value=total_inventory_value,
        low_stock_count=low_stock_count,
        out_of_stock_count=out_of_stock_count,
        category_count=category_count,
        category_reports=category_reports,
        low_stock_items=low_stock_items,
        out_of_stock_items=out_of_stock_items,
        active_page='reports'
    )


if __name__ == '__main__':
    init_db()
    app.run(debug=True)
