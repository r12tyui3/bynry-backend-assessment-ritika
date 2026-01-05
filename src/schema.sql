-- Part 2: Database Schema Design for StockFlow

CREATE TABLE companies (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE warehouses (
    id SERIAL PRIMARY KEY,
    company_id INT REFERENCES companies(id),
    name VARCHAR(255) NOT NULL,
    address TEXT
);

CREATE TABLE suppliers (
    id SERIAL PRIMARY KEY,
    company_id INT REFERENCES companies(id),
    name VARCHAR(255) NOT NULL,
    email VARCHAR(255) NOT NULL,
    lead_time_days INT DEFAULT 7
);

CREATE TABLE products (
    id SERIAL PRIMARY KEY,
    company_id INT REFERENCES companies(id),
    supplier_id INT REFERENCES suppliers(id), -- Preferred supplier
    name VARCHAR(255) NOT NULL,
    sku VARCHAR(50) NOT NULL,
    price DECIMAL(10, 2) NOT NULL,
    is_bundle BOOLEAN DEFAULT FALSE,
    UNIQUE(company_id, sku) -- SKUs must be unique within a company
);

-- Handling Bundles (Recursive Relationship)
CREATE TABLE bundle_items (
    parent_product_id INT REFERENCES products(id),
    child_product_id INT REFERENCES products(id),
    quantity_required INT NOT NULL,
    PRIMARY KEY (parent_product_id, child_product_id)
);

CREATE TABLE inventory (
    id SERIAL PRIMARY KEY,
    product_id INT REFERENCES products(id),
    warehouse_id INT REFERENCES warehouses(id),
    quantity INT NOT NULL DEFAULT 0,
    low_stock_threshold INT DEFAULT 10,
    last_sold_at TIMESTAMP, -- Optimization for "recent sales activity" check
    UNIQUE(product_id, warehouse_id)
);

-- Audit Log for "Tracking when inventory levels change"
CREATE TABLE inventory_history (
    id SERIAL PRIMARY KEY,
    inventory_id INT REFERENCES inventory(id),
    change_amount INT NOT NULL, -- e.g., -5 for sale, +100 for restock
    reason VARCHAR(50), -- 'SALE', 'RESTOCK', 'RETURN', 'DAMAGE'
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
