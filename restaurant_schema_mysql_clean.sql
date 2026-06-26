-- restaurant_schema_mysql_clean.sql
-- Ensure charset is used correctly
SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

DROP DATABASE IF EXISTS restaurant_db;
CREATE DATABASE restaurant_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE restaurant_db;

-- customers
CREATE TABLE customers (
  id INT AUTO_INCREMENT PRIMARY KEY,
  first_name VARCHAR(100) NOT NULL,
  last_name VARCHAR(100),
  phone VARCHAR(30),
  email VARCHAR(200),
  address VARCHAR(400),
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- employees
CREATE TABLE employees (
  id INT AUTO_INCREMENT PRIMARY KEY,
  first_name VARCHAR(100) NOT NULL,
  last_name VARCHAR(100),
  role VARCHAR(100),
  phone VARCHAR(30),
  email VARCHAR(200),
  hire_date DATE,
  is_active TINYINT(1) DEFAULT 1,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- restaurant tables (physical tables)
CREATE TABLE restaurant_tables (
  id INT AUTO_INCREMENT PRIMARY KEY,
  table_number VARCHAR(20) NOT NULL,
  seats INT DEFAULT 4,
  location VARCHAR(100),
  is_available TINYINT(1) DEFAULT 1
) ENGINE=InnoDB;

-- reservations
CREATE TABLE reservations (
  id INT AUTO_INCREMENT PRIMARY KEY,
  customer_id INT,
  table_id INT,
  reserved_for DATETIME NOT NULL,
  party_size INT DEFAULT 1,
  status VARCHAR(50) DEFAULT 'BOOKED',
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE SET NULL,
  FOREIGN KEY (table_id) REFERENCES restaurant_tables(id) ON DELETE SET NULL
) ENGINE=InnoDB;

-- menu categories
CREATE TABLE menu_categories (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(100) NOT NULL,
  description TEXT,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- menu items
CREATE TABLE menu_items (
  id INT AUTO_INCREMENT PRIMARY KEY,
  category_id INT,
  name VARCHAR(200) NOT NULL,
  description TEXT,
  price DECIMAL(10,2) NOT NULL DEFAULT 0.00,
  is_available TINYINT(1) DEFAULT 1,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (category_id) REFERENCES menu_categories(id) ON DELETE SET NULL
) ENGINE=InnoDB;

-- inventory (ingredients / stock)
CREATE TABLE inventory (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(200) NOT NULL,
  unit VARCHAR(50),
  quantity DECIMAL(10,2) DEFAULT 0,
  reorder_level DECIMAL(10,2) DEFAULT 0,
  last_updated DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- menu_item_ingredients (many-to-many)
CREATE TABLE menu_item_ingredients (
  id INT AUTO_INCREMENT PRIMARY KEY,
  menu_item_id INT NOT NULL,
  inventory_id INT NOT NULL,
  qty_required DECIMAL(10,3) DEFAULT 0,
  unit VARCHAR(50),
  FOREIGN KEY (menu_item_id) REFERENCES menu_items(id) ON DELETE CASCADE,
  FOREIGN KEY (inventory_id) REFERENCES inventory(id) ON DELETE RESTRICT
) ENGINE=InnoDB;

-- orders
CREATE TABLE orders (
  id INT AUTO_INCREMENT PRIMARY KEY,
  customer_id INT,
  table_id INT,
  total DECIMAL(10,2) DEFAULT 0.00,
  status VARCHAR(50) DEFAULT 'NEW',
  placed_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  served_at DATETIME,
  created_by INT,
  FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE SET NULL,
  FOREIGN KEY (table_id) REFERENCES restaurant_tables(id) ON DELETE SET NULL,
  FOREIGN KEY (created_by) REFERENCES employees(id) ON DELETE SET NULL
) ENGINE=InnoDB;

-- order items
-- NOTE: removed GENERATED column for compatibility; compute line_total in app or with triggers if needed.
CREATE TABLE order_items (
  id INT AUTO_INCREMENT PRIMARY KEY,
  order_id INT NOT NULL,
  menu_item_id INT NOT NULL,
  qty INT DEFAULT 1,
  unit_price DECIMAL(10,2) DEFAULT 0.00,
  line_total DECIMAL(10,2) NOT NULL DEFAULT 0.00,
  FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
  FOREIGN KEY (menu_item_id) REFERENCES menu_items(id) ON DELETE RESTRICT
) ENGINE=InnoDB;

-- payments
CREATE TABLE payments (
  id INT AUTO_INCREMENT PRIMARY KEY,
  order_id INT,
  amount DECIMAL(10,2) NOT NULL,
  payment_method VARCHAR(50),
  paid_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  reference VARCHAR(200),
  FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE SET NULL
) ENGINE=InnoDB;

-- simple audit table (optional)
CREATE TABLE audit_log (
  id INT AUTO_INCREMENT PRIMARY KEY,
  entity VARCHAR(100),
  entity_id INT,
  action VARCHAR(50),
  payload JSON,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- Sample data (tiny)
INSERT INTO menu_categories (name, description) VALUES
  ('Starters','Appetizers and small plates'),
  ('Mains','Main dishes'),
  ('Desserts','Sweet dishes');

INSERT INTO menu_items (category_id, name, description, price) VALUES
  (1, 'Garlic Bread', 'Toasted garlic bread with herbs', 3.50),
  (2, 'Margherita Pizza', 'Classic pizza with tomato & mozzarella', 8.99),
  (3, 'Chocolate Cake', 'Rich chocolate layered cake', 4.50);

INSERT INTO customers (first_name, last_name, phone, email) VALUES
  ('Ali','Khan','03000000000','ali@example.com'),
  ('Sara','Ahmed','03001111111','sara@example.com');

INSERT INTO employees (first_name, last_name, role, phone) VALUES
  ('Ahsan','Raza','Manager','03002222222');

SET FOREIGN_KEY_CHECKS = 1;
