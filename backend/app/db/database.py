import sqlite3
import json
import os
from contextlib import contextmanager

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "fitsense.db")

def init_db():
    with get_db() as conn:
        cursor = conn.cursor()
        
        # Create wardrobe_items table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS wardrobe_items (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                image_url TEXT NOT NULL,
                category TEXT,
                color TEXT,
                style_tags TEXT, -- Stored as JSON array
                embedding TEXT, -- Stored as JSON array
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create outfit_suggestions table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS outfit_suggestions (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                base_item_id TEXT NOT NULL,
                recommended_item_ids TEXT, -- Stored as JSON array
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create feedback table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS feedback (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                suggestion_id TEXT NOT NULL,
                liked BOOLEAN NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create catalog_items table for dataset items
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS catalog_items (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                gender TEXT DEFAULT 'Unisex',
                category TEXT NOT NULL,
                sub_category TEXT,
                color TEXT NOT NULL,
                palette_family TEXT,
                season TEXT DEFAULT 'All-Season',
                usage TEXT DEFAULT 'Casual',
                image_url TEXT NOT NULL,
                price TEXT DEFAULT '$49',
                embedding TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_catalog_category ON catalog_items(category)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_catalog_gender ON catalog_items(gender)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_catalog_usage ON catalog_items(usage)")
        
        # Create app_settings table for storing paths like dataset images directory
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS app_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
        """)

        # Create users table for JWT authentication
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'user',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        conn.commit()

@contextmanager
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()

# Initialize the database tables on import
init_db()
