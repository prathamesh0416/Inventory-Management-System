import sqlite3
from datetime import date

conn = sqlite3.connect('inventory.db')
cursor = conn.cursor()

def create_tables():
    cursor.executescript('''
    CREATE TABLE IF NOT EXISTS categories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE,
        description TEXT,
        created_at TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_name TEXT NOT NULL,
        category_id INTEGER NOT NULL,
        quantity INTEGER NOT NULL DEFAULT 0,
        price REAL NOT NULL DEFAULT 0.0,
        created_at TEXT NOT NULL,
        FOREIGN KEY(category_id) REFERENCES categories(id) ON DELETE RESTRICT
    );

    CREATE TABLE IF NOT EXISTS transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_id INTEGER NOT NULL,
        transaction_type TEXT NOT NULL CHECK (transaction_type IN ('IN','OUT')),
        quantity INTEGER NOT NULL,
        date TEXT NOT NULL,
        remarks TEXT,
        created_at TEXT NOT NULL,
        FOREIGN KEY(product_id) REFERENCES products(id) ON DELETE CASCADE
    );
    ''')


def seed_categories():
    default_categories = [
        ('Electronics', 'Consumer electronics, gadgets and accessories.'),
        ('Furniture', 'Office and home furniture items.'),
        ('Stationery', 'Office supplies and paper products.'),
        ('Groceries', 'Pantry items, fresh food, and essentials.'),
        ('Clothing', 'Apparel and wearable inventory items.')
    ]
    today = date.today().isoformat()
    for name, description in default_categories:
        cursor.execute(
            'INSERT OR IGNORE INTO categories (name, description, created_at) VALUES (?, ?, ?)',
            (name, description, today)
        )


if __name__ == '__main__':
    create_tables()
    seed_categories()
    conn.commit()
    conn.close()
    print('Database created and seeded successfully.')
