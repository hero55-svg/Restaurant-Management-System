from db import get_connection

try:
    print("Connecting to database...")
    conn = get_connection()
    cur = conn.cursor()
    
    print("Adding 'img' column to menu_items table...")
    # This checks if column exists before adding to avoid errors
    cur.execute("""
        SELECT count(*) 
        FROM information_schema.COLUMNS 
        WHERE TABLE_SCHEMA = 'restaurant_db' 
        AND TABLE_NAME = 'menu_items' 
        AND COLUMN_NAME = 'img'
    """)
    
    if cur.fetchone()[0] == 0:
        cur.execute("ALTER TABLE menu_items ADD COLUMN img VARCHAR(500) DEFAULT NULL")
        conn.commit()
        print("✅ SUCCESS: Column 'img' added!")
    else:
        print("ℹ️ Column 'img' already exists.")

    cur.close()
    conn.close()

except Exception as e:
    print("❌ ERROR:", e)

input("\nPress Enter to exit...")