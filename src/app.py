from flask import Flask, request, jsonify
from datetime import datetime, timedelta

# Mocking database setup for the sake of the case study structure
app = Flask(__name__)
# In a real app, these would be SQLAlchemy models imported from a models.py file
db = None 
Product = None
Inventory = None
Supplier = None
Warehouse = None

# ==========================================
# PART 1: FIXED CODE (Create Product)
# ==========================================
@app.route('/api/products', methods=['POST'])
def create_product():
    data = request.json
    
    # 1. Validation
    required_fields = ['name', 'sku', 'price', 'warehouse_id', 'initial_quantity', 'company_id']
    if not data:
        return jsonify({"error": "Invalid JSON"}), 400
    
    for field in required_fields:
        if field not in data:
            return jsonify({"error": f"Missing field: {field}"}), 400

    if data['price'] < 0 or data['initial_quantity'] < 0:
        return jsonify({"error": "Price and Quantity must be non-negative"}), 400

    try:
        # Start Transaction
        # db.session.begin() 
        
        # Create Product
        product = Product(
            name=data['name'],
            sku=data['sku'],
            price=data['price'],
            company_id=data['company_id'] 
            # Note: Removed warehouse_id from Product table as per Schema Design in Part 2. 
            # Products belong to Companies; Inventory belongs to Warehouses.
        )
        db.session.add(product)
        db.session.flush() # Generates ID without committing transaction

        # Create Inventory
        inventory = Inventory(
            product_id=product.id,
            warehouse_id=data['warehouse_id'],
            quantity=data['initial_quantity'],
            low_stock_threshold=data.get('threshold', 10) # Default threshold
        )
        db.session.add(inventory)

        # 2. Atomic Commit
        db.session.commit()
        
        return jsonify({
            "message": "Product created successfully", 
            "product_id": product.id
        }), 201

    except Exception as e:
        db.session.rollback() # 3. Rollback on failure
        return jsonify({"error": str(e)}), 500


# ==========================================
# PART 3: API IMPLEMENTATION (Low Stock Alerts)
# ==========================================
@app.route('/api/companies/<int:company_id>/alerts/low-stock', methods=['GET'])
def get_low_stock_alerts(company_id):
    """
    Returns alerts for products where current_stock <= threshold,
    ONLY if there has been sales activity in the last 30 days.
    """
    try:
        # Business Rule: "Only alert for products with recent sales activity"
        # We define "recent" as activity within the last 30 days.
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)

        # Query Logic (Pseudo-SQLAlchemy):
        # SELECT * FROM Inventory 
        # JOIN Product ON ... 
        # JOIN Warehouse ON ...
        # WHERE product.company_id == company_id
        # AND inventory.quantity <= inventory.low_stock_threshold
        # AND inventory.last_sold_at >= thirty_days_ago
        
        # Assuming we have a helper to fetch this data joined:
        low_stock_items = db.session.query(Inventory, Product, Warehouse, Supplier).\
            join(Product, Inventory.product_id == Product.id).\
            join(Warehouse, Inventory.warehouse_id == Warehouse.id).\
            join(Supplier, Product.supplier_id == Supplier.id).\
            filter(Product.company_id == company_id).\
            filter(Inventory.quantity <= Inventory.low_stock_threshold).\
            filter(Inventory.last_sold_at >= thirty_days_ago).\
            all()

        alerts = []
        for inv, prod, wh, sup in low_stock_items:
            
            # Helper logic to calculate burn rate (Sales velocity)
            # In production, this would query the InventoryHistory table
            daily_burn_rate = calculate_burn_rate(inv.id, days=30) 
            
            if daily_burn_rate > 0:
                days_left = inv.quantity / daily_burn_rate
            else:
                days_left = 999 # Static items
            
            alerts.append({
                "product_id": prod.id,
                "product_name": prod.name,
                "sku": prod.sku,
                "warehouse_id": wh.id,
                "warehouse_name": wh.name,
                "current_stock": inv.quantity,
                "threshold": inv.low_stock_threshold,
                "days_until_stockout": round(days_left, 1),
                "supplier": {
                    "id": sup.id,
                    "name": sup.name,
                    "contact_email": sup.email
                }
            })

        return jsonify({
            "alerts": alerts,
            "total_alerts": len(alerts)
        }), 200

    except Exception as e:
        # Log error in production
        return jsonify({"error": "Failed to fetch alerts"}), 500

def calculate_burn_rate(inventory_id, days):
    """
    Mock function to calculate average daily sales.
    In real life, this sums negative changes in InventoryHistory over X days.
    """
    return 1.5 # Mock return value
