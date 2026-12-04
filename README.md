# Inventory Management System (IMS)

A modern, feature-rich inventory management system built with Flask, SQLite, and vanilla JavaScript.

## Features

✅ **Dashboard** - View inventory statistics and low stock alerts
✅ **Product Management** - Add, edit, delete, and search products
✅ **Inventory Tracking** - Monitor stock levels in real-time
✅ **Category Organization** - Organize products by category
✅ **Stock Alerts** - Automatic warnings for low inventory
✅ **Transaction History** - Track all inventory movements
✅ **Responsive Design** - Works seamlessly on desktop and mobile
✅ **RESTful API** - Complete API for programmatic access

## Project Structure

```
IMS/
│
├── app.py                 # Main Flask application
├── requirements.txt       # Python dependencies
├── inventory.db          # SQLite database (auto-created)
│
├── templates/
│   ├── dashboard.html    # Dashboard view
│   ├── products.html     # Products list and management
│   └── add_product.html  # Add new product form
│
├── static/
│   ├── css/
│   │   └── style.css     # Stylesheet
│   │
│   └── js/
│       └── script.js     # JavaScript utilities
```

## Installation

### Prerequisites
- Python 3.7+
- Flask

### Setup

1. **Install Dependencies**
```bash
pip install -r requirements.txt
```

2. **Run the Application**
```bash
python app.py
```

3. **Access the Application**
Open your browser and navigate to:
```
http://localhost:5000
```

## Usage

### Dashboard
- View total products, quantity, and inventory value
- See low stock alerts
- Quick access to add products

### Products Page
- View all products in a table format
- Filter by category or search by name/SKU
- Edit product details
- Adjust inventory quantities
- Delete products
- View product stock status

### Add Product
- Create new products with details:
  - Product name and SKU
  - Category
  - Initial quantity and unit price
  - Reorder level (for low stock alerts)
- Real-time preview of product details

## API Endpoints

### Products
- `GET /api/products` - Get all products
- `POST /api/products` - Create new product
- `GET /api/products/<id>` - Get product details
- `PUT /api/products/<id>` - Update product
- `DELETE /api/products/<id>` - Delete product
- `POST /api/products/<id>/adjust` - Adjust quantity
- `GET /api/transactions/<id>` - Get transaction history

## Database Schema

### Products Table
- `id` - Primary key
- `name` - Product name (unique)
- `sku` - Stock keeping unit (unique)
- `category` - Product category
- `quantity` - Current stock quantity
- `price` - Unit price
- `reorder_level` - Quantity threshold for alerts
- `created_at` - Creation timestamp
- `updated_at` - Last update timestamp

### Transactions Table
- `id` - Primary key
- `product_id` - Foreign key to products
- `transaction_type` - IN or OUT
- `quantity` - Amount adjusted
- `reason` - Reason for adjustment
- `created_at` - Transaction timestamp

## Features in Detail

### Dashboard
- Summary cards showing key metrics
- Low stock items alert table
- Quick action buttons
- Real-time statistics

### Inventory Management
- Add products with complete details
- Edit existing product information
- Adjust stock quantities with reasons
- Track all transactions
- View transaction history
- Delete products

### Smart Filtering
- Search by product name or SKU
- Filter by category
- View low/medium/high stock items
- Status indicators

### User Interface
- Clean, modern design
- Responsive layout
- Modal dialogs for edits
- Confirmation prompts for destructive actions
- Status badges and indicators
- Mobile-friendly navigation

## Keyboard Shortcuts

- `Ctrl + S` - Save form (in modals)
- `Esc` - Close modals

## Notes

- The database is created automatically on first run
- All data is stored in `inventory.db`
- Reorder levels help identify when to restock
- Transaction history tracks all inventory movements
- Low stock alerts appear on the dashboard when items drop below reorder level

## Future Enhancements

- User authentication and roles
- Batch import/export
- Advanced reporting and analytics
- Stock forecasting
- Supplier management
- Barcode scanning
- Multi-warehouse support
- Email notifications

## Support

For issues or questions, please check the application logs or review the code comments.

## License

© 2024 Inventory Management System. All rights reserved.
