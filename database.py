import sqlite3
from datetime import datetime, timedelta
import random

DB_NAME = "classroom_energy.db"

def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()
    
    # Classrooms table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS classrooms (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            building TEXT NOT NULL,
            capacity INTEGER NOT NULL,
            current_occupants INTEGER DEFAULT 0,
            temperature REAL DEFAULT 24.5,
            light_intensity REAL DEFAULT 350.0,
            lights_on INTEGER DEFAULT 0,
            fans_on INTEGER DEFAULT 0,
            occupancy_status TEXT DEFAULT 'Vacant',
            current_energy_kw REAL DEFAULT 0.0,
            status TEXT DEFAULT 'Active'
        )
    ''')
    
    # Energy History table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS energy_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            classroom_id INTEGER,
            timestamp TEXT NOT NULL,
            energy_kwh REAL NOT NULL,
            occupancy INTEGER NOT NULL,
            temperature REAL NOT NULL,
            lights_on INTEGER NOT NULL,
            fans_on INTEGER NOT NULL,
            day_of_week TEXT NOT NULL,
            hour INTEGER NOT NULL,
            FOREIGN KEY (classroom_id) REFERENCES classrooms(id)
        )
    ''')
    
    # Model Metrics table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS model_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            model_type TEXT NOT NULL,
            accuracy REAL,
            precision_score REAL,
            recall_score REAL,
            f1_score REAL,
            mae REAL,
            rmse REAL,
            r2_score REAL,
            updated_at TEXT NOT NULL
        )
    ''')
    
    # Users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT DEFAULT 'admin'
        )
    ''')
    
    # Recommendations table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS recommendations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            classroom_id INTEGER,
            timestamp TEXT NOT NULL,
            message TEXT NOT NULL,
            priority TEXT NOT NULL,
            savings_kwh REAL,
            resolved INTEGER DEFAULT 0,
            FOREIGN KEY (classroom_id) REFERENCES classrooms(id)
        )
    ''')
    
    conn.commit()
    
    # Seed default user if not exists
    cursor.execute("SELECT COUNT(*) FROM users")
    if cursor.fetchone()[0] == 0:
        cursor.execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)", 
                       ("admin", "admin123", "admin"))
        cursor.execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)", 
                       ("facility", "saveenergy", "manager"))
        conn.commit()
        
    # Seed initial classrooms if empty
    cursor.execute("SELECT COUNT(*) FROM classrooms")
    if cursor.fetchone()[0] == 0:
        sample_classrooms = [
            ("Room 101 - CS Lecture Hall", "Science Block", 60, 45, 26.5, 450.0, 4, 3, "Occupied", 1.25),
            ("Room 102 - AI & ML Lab", "Science Block", 40, 32, 25.0, 300.0, 3, 2, "Occupied", 0.95),
            ("Room 201 - Physics Auditorium", "Engineering Wing", 120, 0, 22.0, 150.0, 6, 4, "Vacant", 0.0),
            ("Room 202 - Electronics Lab", "Engineering Wing", 35, 12, 24.8, 400.0, 2, 2, "Occupied", 0.70),
            ("Room 301 - Seminar Room", "Management Block", 50, 0, 28.0, 520.0, 4, 4, "Vacant", 1.20), # Wastage case!
            ("Room 302 - Tutorial Room", "Management Block", 30, 25, 25.5, 380.0, 2, 2, "Occupied", 0.65)
        ]
        cursor.executemany('''
            INSERT INTO classrooms (name, building, capacity, current_occupants, temperature, light_intensity, lights_on, fans_on, occupancy_status, current_energy_kw)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', sample_classrooms)
        conn.commit()
        
        # Seed historical data for charts
        now = datetime.now()
        cursor.execute("SELECT id FROM classrooms")
        c_ids = [row[0] for row in cursor.fetchall()]
        
        history_records = []
        for i in range(100):
            days_ago = random.randint(0, 30)
            hour = random.randint(8, 18)
            dt = now - timedelta(days=days_ago, hours=now.hour - hour)
            c_id = random.choice(c_ids)
            occ = random.choice([0, 1, 1, 1, 0]) # 60% occupied during daytime
            temp = round(random.uniform(22.0, 29.0), 1)
            lights = random.randint(0, 6) if occ else random.randint(0, 4) # possible wastage
            fans = random.randint(0, 4) if occ else random.randint(0, 3)
            # Energy formula
            energy = round((lights * 0.1 + fans * 0.075) * random.uniform(0.8, 1.2), 3)
            day_name = dt.strftime('%A')
            history_records.append((c_id, dt.strftime('%Y-%m-%d %H:%M:%S'), energy, occ, temp, lights, fans, day_name, hour))
            
        cursor.executemany('''
            INSERT INTO energy_history (classroom_id, timestamp, energy_kwh, occupancy, temperature, lights_on, fans_on, day_of_week, hour)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', history_records)
        conn.commit()
        
    conn.close()

if __name__ == '__main__':
    init_db()
    print("Database initialized successfully.")
