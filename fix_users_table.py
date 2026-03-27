import sqlite3
import os

def get_db_path():
    current_dir = os.path.dirname(os.path.abspath(__file__))
    root_db = os.path.join(current_dir, 'candles_db.db')
    if os.path.exists(root_db):
        return root_db
    return os.path.join(current_dir, 'candle_store', 'instance', 'candles_db.db')

def column_exists(cursor, table, column):
    cursor.execute(f"PRAGMA table_info({table})")
    return any(row[1] == column for row in cursor.fetchall())

def add_column_if_missing(cursor, table, column, coltype):
    if not column_exists(cursor, table, column):
        print(f"Adding column: {column} ({coltype}) to {table}")
        cursor.execute(f"ALTER TABLE {table} ADD COLUMN {column} {coltype}")
    else:
        print(f"Column {column} already exists in {table}")

def main():
    db_path = get_db_path()
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    try:
        add_column_if_missing(cursor, 'users', 'last_login', 'DATETIME')
        add_column_if_missing(cursor, 'users', 'admin_level', "TEXT DEFAULT 'admin'")
        add_column_if_missing(cursor, 'users', 'updated_at', 'DATETIME')
        conn.commit()
        print("✅ Users table updated!")
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    main() 