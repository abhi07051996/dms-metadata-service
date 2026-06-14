from flask import Flask, request, jsonify
import psycopg2
import os
import time

app = Flask(__name__)

# Fetch database connection details from environment variables
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_NAME = os.getenv("DB_NAME", "postgres")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "password")

def get_db_connection():
    # Retry logic to wait for PostgreSQL to fully boot up
    retries = 5
    while retries > 0:
        try:
            conn = psycopg2.connect(
                host=DB_HOST,
                database=DB_NAME,
                user=DB_USER,
                password=DB_PASSWORD
            )
            return conn
        except psycopg2.OperationalError:
            retries -= 1
            print("Database initializing, waiting 2 seconds...")
            time.sleep(2)
    raise Exception("Could not connect to the database.")

def init_db():
    """Mimics Documentum's core dm_sysobject table initialization"""
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS dm_sysobject (
            r_object_id SERIAL PRIMARY KEY,
            object_name VARCHAR(255) NOT NULL,
            r_object_type VARCHAR(100) DEFAULT 'dm_document',
            a_content_type VARCHAR(100),
            i_contents_id VARCHAR(255),
            r_creation_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    conn.commit()
    cur.close()
    conn.close()

@app.route('/api/objects', methods=['POST'])
def create_object():
    """API endpoint to create a new metadata object"""
    data = request.json
    if not data or 'object_name' not in data:
        return jsonify({"error": "Missing required field: object_name"}), 400
    
    object_name = data['object_name']
    r_object_type = data.get('r_object_type', 'dm_document')
    a_content_type = data.get('a_content_type', 'application/pdf')
    i_contents_id = data.get('i_contents_id', 'none') # Points to storage pointer later
    
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO dm_sysobject (object_name, r_object_type, a_content_type, i_contents_id) VALUES (%s, %s, %s, %s) RETURNING r_object_id;",
            (object_name, r_object_type, a_content_type, i_contents_id)
        )
        new_id = cur.fetchone()[0]
        conn.commit()
        cur.close()
        conn.close()
        
        return jsonify({
            "status": "success",
            "message": "Object created successfully in repository",
            "r_object_id": new_id,
            "object_name": object_name
        }), 201
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=5001)