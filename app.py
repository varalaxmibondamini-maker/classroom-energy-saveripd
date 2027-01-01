from flask import Flask, render_template, request, redirect, url_for, session, jsonify, Response
import database
import ml_model
from datetime import datetime, timedelta
import random
import csv
import io

app = Flask(__name__)
app.secret_key = "classroom_energy_saver_secret_key_2027"

# Initialize database and train ML models on startup
database.init_db()
ml_model.train_models()

@app.before_request
def require_login():
    allowed_routes = ['login', 'static']
    if request.endpoint not in allowed_routes and 'user' not in session:
        return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        conn = database.get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE username = ? AND password = ?", (username, password))
        user = cursor.fetchone()
        conn.close()
        
        if user:
            session['user'] = user['username']
            session['role'] = user['role']
            return redirect(url_for('dashboard'))
        else:
            error = "Invalid username or password. Try admin / admin123"
            
    return render_template('login.html', error=error)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/')
def dashboard():
    conn = database.get_db()
    cursor = conn.cursor()
    
    # Fetch classrooms
    cursor.execute("SELECT * FROM classrooms")
    classrooms = cursor.fetchall()
    
    total_classrooms = len(classrooms)
    occupied_count = sum(1 for c in classrooms if c['occupancy_status'] == 'Occupied')
    vacant_count = total_classrooms - occupied_count
    current_energy = sum(c['current_energy_kw'] for c in classrooms)
    
    # ML predicted energy for current state
    current_hour = datetime.now().hour
    predicted_energy = 0.0
    for c in classrooms:
        occ = 1 if c['occupancy_status'] == 'Occupied' else 0
        pred_e = ml_model.predict_energy(occ, c['temperature'], c['lights_on'], c['fans_on'], current_hour)
        predicted_energy += pred_e
        
    # Run wastage analysis and get recommendations
    recommendations, potential_savings = ml_model.analyze_wastage_and_recommendations()
    
    # Fetch historical energy for charts (last 7 days daily totals)
    cursor.execute('''
        SELECT DATE(timestamp) as dt, SUM(energy_kwh) as total_kwh 
        FROM energy_history 
        GROUP BY DATE(timestamp) 
        ORDER BY dt DESC 
        LIMIT 7
    ''')
    daily_history = cursor.fetchall()
    daily_labels = [row['dt'] for row in reversed(daily_history)]
    daily_values = [round(row['total_kwh'], 2) for row in reversed(daily_history)]
    
    conn.close()
    
    return render_template('dashboard.html',
                           total_classrooms=total_classrooms,
                           occupied_count=occupied_count,
                           vacant_count=vacant_count,
                           current_energy=round(current_energy, 2),
                           predicted_energy=round(predicted_energy, 2),
                           potential_savings=potential_savings,
                           classrooms=classrooms,
                           recommendations=recommendations,
                           daily_labels=daily_labels,
                           daily_values=daily_values)

@app.route('/classrooms')
def classrooms_page():
    conn = database.get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM classrooms")
    classrooms = cursor.fetchall()
    conn.close()
    return render_template('classrooms.html', classrooms=classrooms)

@app.route('/classroom/update/<int:c_id>', methods=['POST'])
def update_classroom(c_id):
    data = request.json
    occupants = int(data.get('occupants', 0))
    temperature = float(data.get('temperature', 25.0))
    lights_on = int(data.get('lights_on', 0))
    fans_on = int(data.get('fans_on', 0))
    
    status = 'Occupied' if occupants > 0 else 'Vacant'
    current_hour = datetime.now().hour
    
    # Calculate energy using ML regressor
    occ_val = 1 if status == 'Occupied' else 0
    energy = ml_model.predict_energy(occ_val, temperature, lights_on, fans_on, current_hour)
    
    conn = database.get_db()
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE classrooms 
        SET current_occupants = ?, temperature = ?, lights_on = ?, fans_on = ?, occupancy_status = ?, current_energy_kw = ?
        WHERE id = ?
    ''', (occupants, temperature, lights_on, fans_on, status, round(energy, 3), c_id))
    
    # Record history
    cursor.execute('''
        INSERT INTO energy_history (classroom_id, timestamp, energy_kwh, occupancy, temperature, lights_on, fans_on, day_of_week, hour)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (c_id, datetime.now().strftime('%Y-%m-%d %H:%M:%S'), energy, occ_val, temperature, lights_on, fans_on, datetime.now().strftime('%A'), current_hour))
    
    conn.commit()
    conn.close()
    
    return jsonify({"success": True, "energy": round(energy, 3), "status": status})

@app.route('/ai-prediction')
def ai_prediction_page():
    models = ml_model.get_models()
    occ_metrics = models["occupancy_metrics"]
    eng_metrics = models["energy_metrics"]
    
    conn = database.get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM recommendations ORDER BY timestamp DESC")
    recommendations = cursor.fetchall()
    conn.close()
    
    return render_template('ai_prediction.html', 
                           occ_metrics=occ_metrics, 
                           eng_metrics=eng_metrics,
                           recommendations=recommendations)

@app.route('/api/predict', methods=['POST'])
def api_predict():
    data = request.json
    try:
        temp = float(data.get('temperature', 25.0))
        lights = int(data.get('lights_on', 2))
        fans = int(data.get('fans_on', 2))
        hour = int(data.get('hour', 10))
        
        occ_pred, occ_prob = ml_model.predict_occupancy(temp, lights, fans, hour)
        eng_pred = ml_model.predict_energy(occ_pred, temp, lights, fans, hour)
        
        recommendation = "All systems optimal."
        if occ_pred == 0 and (lights > 0 or fans > 0):
            recommendation = "Wastage Warning: Room is predicted VACANT but lights/fans are ON. Recommend turning OFF."
        elif occ_pred == 1 and temp > 26 and fans < 3:
            recommendation = "Comfort Notice: Room is OCCUPIED and warm. Recommend turning ON additional fans."
            
        return jsonify({
            "success": True,
            "occupancy": "Occupied" if occ_pred == 1 else "Vacant",
            "occupancy_probability": round(occ_prob * 100, 1),
            "predicted_energy_kw": round(eng_pred, 3),
            "recommendation": recommendation
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 400

@app.route('/history')
def history_page():
    conn = database.get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT h.*, c.name as classroom_name 
        FROM energy_history h 
        JOIN classrooms c ON h.classroom_id = c.id 
        ORDER BY h.timestamp DESC 
        LIMIT 100
    ''')
    history = cursor.fetchall()
    conn.close()
    return render_template('history.html', history=history)

@app.route('/download-report')
def download_report():
    conn = database.get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT h.timestamp, c.name, h.energy_kwh, h.occupancy, h.temperature, h.lights_on, h.fans_on, h.day_of_week
        FROM energy_history h 
        JOIN classrooms c ON h.classroom_id = c.id 
        ORDER BY h.timestamp DESC
    ''')
    rows = cursor.fetchall()
    conn.close()
    
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['Timestamp', 'Classroom', 'Energy (kWh)', 'Occupancy Status', 'Temperature (°C)', 'Lights ON', 'Fans ON', 'Day'])
    
    for r in rows:
        writer.writerow([
            r['timestamp'],
            r['name'],
            r['energy_kwh'],
            'Occupied' if r['occupancy'] == 1 else 'Vacant',
            r['temperature'],
            r['lights_on'],
            r['fans_on'],
            r['day_of_week']
        ])
        
    output.seek(0)
    return Response(
        output,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment;filename=classroom_energy_report.csv"}
    )

if __name__ == '__main__':
    app.run(debug=True, port=5000)
