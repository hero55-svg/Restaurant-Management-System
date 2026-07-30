import os
import datetime
from decimal import Decimal, ROUND_HALF_UP
from flask import Flask, request, jsonify
from flask_cors import CORS
from mysql.connector import Error
from db import get_connection
import jwt
from functools import wraps

app = Flask(__name__)

# CORS: Allow requests from local dev and the live Netlify frontend.
# When deployed, set the FRONTEND_URL environment variable in Render's dashboard
# to your Netlify URL (e.g., https://burgerkeep.netlify.app)
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://127.0.0.1:8001")
CORS(app, origins=[
    FRONTEND_URL,
    "http://127.0.0.1:8000",
    "http://127.0.0.1:8001",
    "http://localhost:8001",
    "https://newburgisto.netlify.app",
], supports_credentials=False)




# --- HELPERS ---
def dec_to_str(v):
    """Converts Decimal objects to string to ensure JSON compatibility."""
    if v is None: return "0.00"
    return str(Decimal(v).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))

def serialize_row(row):
    """Converts DB rows into frontend-friendly JSON, handling Decimals and Dates."""
    out = {}
    for k, v in row.items():
        if isinstance(v, Decimal):
            out[k] = dec_to_str(v)
        elif isinstance(v, (datetime.date, datetime.datetime)):
            out[k] = v.strftime("%Y-%m-%d %H:%M:%S")
        else:
            out[k] = v
    return out

def serialize_rows(rows):
    return [serialize_row(r) for r in rows]

# --- AUTHENTICATION ---
JWT_SECRET = os.getenv("JWT_SECRET", "supersecretkey123")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "DUET")

def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        if "Authorization" in request.headers:
            parts = request.headers["Authorization"].split()
            if len(parts) == 2 and parts[0] == "Bearer":
                token = parts[1]
        
        if not token:
            return jsonify({"error": "Token is missing"}), 401
            
        try:
            data = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
        except Exception as e:
            return jsonify({"error": "Token is invalid"}), 401
            
        return f(*args, **kwargs)
    return decorated

@app.route("/api/login", methods=["POST"])
def login():
    data = request.get_json() or {}
    username = data.get("username", "").lower()
    password = data.get("password", "")
    
    authorized_users = ['zain', 'hayan', 'subhan', 'admin']
    
    if username in authorized_users and password == ADMIN_PASSWORD:
        token = jwt.encode({
            "user": username,
            "role": "admin",
            "exp": datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=24)
        }, JWT_SECRET, algorithm="HS256")
        
        return jsonify({"token": token, "user": username})
    
    return jsonify({"error": "Invalid credentials"}), 401

# --- ROUTES ---

@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "message": "Backend is running"}), 200

@app.route("/api/menu", methods=["GET"])
def get_menu():
    try:
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        # Select 'img' if it exists. Fallback if not.
        query = "SELECT id, name, description, price, img FROM menu_items"
        try:
            cur.execute(query)
        except Error:
            cur.execute("SELECT id, name, description, price FROM menu_items")
        rows = cur.fetchall()
        cur.close()
        conn.close()
        return jsonify(serialize_rows(rows))
    except Exception as e:
        print("Error fetching menu:", e)
        return jsonify({"error": str(e)}), 500

@app.route("/api/customers", methods=["POST"])
def create_customer():
    data = request.get_json() or {}
    try:
        conn = get_connection()
        cur = conn.cursor()
        name = data.get("first_name") or data.get("name") or "Guest"
        phone = data.get("phone") or ""
        address = data.get("address") or ""
        cur.execute(
            "INSERT INTO customers (first_name, phone, address) VALUES (%s, %s, %s)",
            (name, phone, address)
        )
        conn.commit()
        new_id = cur.lastrowid
        cur.close()
        conn.close()
        return jsonify({"id": new_id}), 201
    except Exception as e:
        print("Error creating customer:", e)
        return jsonify({"error": str(e)}), 500

@app.route("/api/orders", methods=["POST"])
def create_order():
    data = request.get_json() or {}
    items = data.get("items", [])
    if not items:
        return jsonify({"error": "No items in order"}), 400
    try:
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        conn.start_transaction()
        total_price = Decimal("0.00")
        order_items_data = []

        # 1. Calculate Totals & Verify Items
        for item in items:
            menu_id = item.get("menu_item_id")
            qty = int(item.get("qty", 1))
            cur.execute("SELECT price FROM menu_items WHERE id = %s", (menu_id,))
            row = cur.fetchone()
            if not row:
                raise Exception(f"Menu item ID {menu_id} not found")
            price = Decimal(row["price"])
            line_total = price * qty
            total_price += line_total
            order_items_data.append((menu_id, qty, price, line_total))

        # 2. Insert Order Record
        cur.execute(
            "INSERT INTO orders (customer_id, total, status, placed_at, payment_method, transaction_id) VALUES (%s, %s, 'NEW', NOW(), %s, %s)",
            (data.get("customer_id"), total_price, data.get("payment_method", "COD"), data.get("transaction_id", None))
        )
        order_id = cur.lastrowid

        # 3. Insert Order Items
        for (mid, qty, price, l_total) in order_items_data:
            cur.execute(
                "INSERT INTO order_items (order_id, menu_item_id, qty, unit_price, line_total) VALUES (%s, %s, %s, %s, %s)",
                (order_id, mid, qty, price, l_total)
            )

        # 4. Commit Transaction
        conn.commit()
        cur.close()
        conn.close()
        print(f"Order created successfully: ID {order_id}")
        return jsonify({
            "status": "success",
            "order_id": order_id, 
            "total": str(total_price)
        }), 201
    except Exception as e:
        try: conn.rollback()
        except: pass
        print("ORDER ERROR:", e)
        return jsonify({"error": str(e)}), 500

@app.route("/api/orders/<int:order_id>", methods=["GET"])
def get_order(order_id):
    try:
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT * FROM orders WHERE id = %s", (order_id,))
        order = cur.fetchone()
        cur.close()
        conn.close()
        if order:
            return jsonify(serialize_row(order))
        return jsonify({"error": "Order not found"}), 404
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# --- DASHBOARD ROUTES (ADMIN) ---

@app.route("/api/admin/orders", methods=["GET"])
@token_required
def get_all_orders():
    try:
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        query = """
            SELECT 
                o.id, 
                c.first_name as customer, 
                o.total as price, 
                o.placed_at as time, 
                o.completed_at,
                o.payment_method,
                o.transaction_id,
                o.status,
                GROUP_CONCAT(m.name SEPARATOR ', ') as item
            FROM orders o
            LEFT JOIN customers c ON o.customer_id = c.id
            LEFT JOIN order_items oi ON o.id = oi.order_id
            LEFT JOIN menu_items m ON oi.menu_item_id = m.id
            WHERE o.status = 'NEW'
            GROUP BY o.id
            ORDER BY o.placed_at DESC
        """
        cur.execute(query)
        rows = cur.fetchall()
        cur.close()
        conn.close()
        return jsonify(serialize_rows(rows))
    except Exception as e:
        print("Dashboard Error:", e)
        return jsonify({"error": str(e)}), 500

@app.route("/api/admin/orders/<int:order_id>/complete", methods=["POST"])
@token_required
def complete_order(order_id):
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("UPDATE orders SET status = 'COMPLETED', completed_at = NOW() WHERE id = %s", (order_id,))
        conn.commit()
        cur.close()
        conn.close()
        return jsonify({"status": "success"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/admin/orders/<int:order_id>/delete", methods=["DELETE"])
@token_required
def delete_order(order_id):
    try:
        conn = get_connection()
        cur = conn.cursor()
        # 1. Delete items first (Foreign Key Constraint)
        cur.execute("DELETE FROM order_items WHERE order_id = %s", (order_id,))
        # 2. Delete Order
        cur.execute("DELETE FROM orders WHERE id = %s", (order_id,))
        conn.commit()
        cur.close()
        conn.close()
        return jsonify({"status": "deleted"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/admin/summary", methods=["GET"])
@token_required
def get_summary():
    try:
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        # Revenue for today from COMPLETED orders
        query = """
            SELECT 
                COUNT(o.id) as total_orders,
                SUM(o.total) as total_revenue
            FROM orders o
            WHERE o.status = 'COMPLETED' 
            AND DATE(o.placed_at) = CURDATE()
        """
        cur.execute(query)
        today_stats = cur.fetchone()
        
        # Items sold today
        query_items = """
            SELECT SUM(oi.qty) as items_sold
            FROM order_items oi
            JOIN orders o ON oi.order_id = o.id
            WHERE o.status = 'COMPLETED'
            AND DATE(o.placed_at) = CURDATE()
        """
        cur.execute(query_items)
        items_stats = cur.fetchone()
        
        cur.close()
        conn.close()
        
        return jsonify({
            "today_orders": today_stats["total_orders"] or 0,
            "today_revenue": str(today_stats["total_revenue"] or "0.00"),
            "today_items_sold": items_stats["items_sold"] or 0
        })
    except Exception as e:
        print("Summary Error:", e)
        return jsonify({"error": str(e)}), 500

@app.route("/api/admin/history", methods=["GET"])
@token_required
def get_order_history():
    try:
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        query = """
            SELECT 
                o.id, 
                c.first_name as customer, 
                o.total as price, 
                o.placed_at as time, 
                o.completed_at,
                o.payment_method,
                o.transaction_id,
                o.status,
                GROUP_CONCAT(m.name SEPARATOR ', ') as item
            FROM orders o
            LEFT JOIN customers c ON o.customer_id = c.id
            LEFT JOIN order_items oi ON o.id = oi.order_id
            LEFT JOIN menu_items m ON oi.menu_item_id = m.id
            WHERE o.status = 'COMPLETED'
            GROUP BY o.id
            ORDER BY o.placed_at DESC
        """
        cur.execute(query)
        rows = cur.fetchall()
        cur.close()
        conn.close()
        return jsonify(serialize_rows(rows))
    except Exception as e:
        print("History Error:", e)
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    app.run(debug=True, port=5000)