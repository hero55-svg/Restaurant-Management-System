import mysql.connector
from db import get_connection

def main():
    try:
        conn = get_connection()
        cur = conn.cursor()
        print("Connected to Database. Adding columns...")
        
        # Add payment_method
        try:
            cur.execute("ALTER TABLE orders ADD COLUMN payment_method VARCHAR(50) DEFAULT 'COD';")
            print("Added payment_method column.")
        except Exception as e:
            print("Error or column exists:", e)
            
        # Add transaction_id
        try:
            cur.execute("ALTER TABLE orders ADD COLUMN transaction_id VARCHAR(100) DEFAULT NULL;")
            print("Added transaction_id column.")
        except Exception as e:
            print("Error or column exists:", e)
            
        # Add completed_at
        try:
            cur.execute("ALTER TABLE orders ADD COLUMN completed_at DATETIME DEFAULT NULL;")
            print("Added completed_at column.")
        except Exception as e:
            print("Error or column exists:", e)
            
        conn.commit()
        cur.close()
        conn.close()
        print("Database updated successfully!")
    except Exception as e:
        print("Failed to update database:", e)

if __name__ == '__main__':
    main()
