import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, mean_absolute_error, mean_squared_error, r2_score
from datetime import datetime
import database

def get_training_data():
    conn = database.get_db()
    # Fetch from energy_history and classrooms
    df_hist = pd.read_sql_query('''
        SELECT energy_kwh, occupancy, temperature, lights_on, fans_on, hour 
        FROM energy_history
    ''', conn)
    conn.close()
    
    if len(df_hist) < 20:
        # Generate synthetic dataset if history is small
        np.random.seed(42)
        n = 500
        occupancy = np.random.choice([0, 1], size=n, p=[0.4, 0.6])
        temperature = np.random.uniform(20.0, 32.0, size=n)
        light_intensity = np.random.uniform(100, 800, size=n)
        lights_on = np.array([np.random.randint(1, 6) if occ == 1 else np.random.choice([0, 0, 2]) for occ in occupancy])
        fans_on = np.array([np.random.randint(1, 5) if occ == 1 else np.random.choice([0, 0, 1]) for occ in occupancy])
        hour = np.random.randint(8, 19, size=n)
        
        # Energy consumption calculation with noise
        energy_kwh = (lights_on * 0.1 + fans_on * 0.075) * (1.0 + (temperature - 22) * 0.02) + np.random.normal(0, 0.05, size=n)
        energy_kwh = np.clip(energy_kwh, 0.05, 3.0)
        
        df_hist = pd.DataFrame({
            'energy_kwh': energy_kwh,
            'occupancy': occupancy,
            'temperature': temperature,
            'lights_on': lights_on,
            'fans_on': fans_on,
            'hour': hour
        })
        
    return df_hist

def train_models():
    df = get_training_data()
    
    # 1. Occupancy Prediction Model (Classification)
    # Features: temperature, light_intensity (or lights/fans/hour)
    # Target: occupancy
    X_occ = df[['temperature', 'lights_on', 'fans_on', 'hour']]
    y_occ = df['occupancy']
    
    X_train_o, X_test_o, y_train_o, y_test_o = train_test_split(X_occ, y_occ, test_size=0.2, random_state=42)
    
    clf = RandomForestClassifier(n_estimators=50, random_state=42)
    clf.fit(X_train_o, y_train_o)
    y_pred_o = clf.predict(X_test_o)
    
    acc = accuracy_score(y_test_o, y_pred_o)
    prec = precision_score(y_test_o, y_pred_o, zero_division=0)
    rec = recall_score(y_test_o, y_pred_o, zero_division=0)
    f1 = f1_score(y_test_o, y_pred_o, zero_division=0)
    
    # 2. Energy Consumption Prediction Model (Regression)
    # Features: occupancy, temperature, lights_on, fans_on, hour
    # Target: energy_kwh
    X_eng = df[['occupancy', 'temperature', 'lights_on', 'fans_on', 'hour']]
    y_eng = df['energy_kwh']
    
    X_train_e, X_test_e, y_train_e, y_test_e = train_test_split(X_eng, y_eng, test_size=0.2, random_state=42)
    
    reg = RandomForestRegressor(n_estimators=50, random_state=42)
    reg.fit(X_train_e, y_train_e)
    y_pred_e = reg.predict(X_test_e)
    
    mae = mean_absolute_error(y_test_e, y_pred_e)
    rmse = np.sqrt(mean_squared_error(y_test_e, y_pred_e))
    r2 = r2_score(y_test_e, y_pred_e)
    
    # Save metrics to DB
    conn = database.get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM model_metrics")
    cursor.execute('''
        INSERT INTO model_metrics (model_type, accuracy, precision_score, recall_score, f1_score, mae, rmse, r2_score, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', ('Random Forest Ensemble', acc, prec, rec, f1, mae, rmse, r2, datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
    conn.commit()
    conn.close()
    
    return {
        "clf": clf,
        "reg": reg,
        "occupancy_metrics": {"accuracy": round(acc, 4), "precision": round(prec, 4), "recall": round(rec, 4), "f1": round(f1, 4)},
        "energy_metrics": {"mae": round(mae, 4), "rmse": round(rmse, 4), "r2": round(r2, 4)}
    }

# Global models cache
models_cache = None

def get_models():
    global models_cache
    if models_cache is None:
        models_cache = train_models()
    return models_cache

def predict_occupancy(temperature, lights_on, fans_on, hour):
    models = get_models()
    clf = models["clf"]
    pred = clf.predict([[temperature, lights_on, fans_on, hour]])[0]
    prob = clf.predict_proba([[temperature, lights_on, fans_on, hour]])[0][1]
    return int(pred), float(prob)

def predict_energy(occupancy, temperature, lights_on, fans_on, hour):
    models = get_models()
    reg = models["reg"]
    pred = reg.predict([[occupancy, temperature, lights_on, fans_on, hour]])[0]
    return max(0.05, float(pred))

def analyze_wastage_and_recommendations():
    conn = database.get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM classrooms")
    classrooms = cursor.fetchall()
    
    recommendations = []
    total_potential_savings = 0.0
    
    for c in classrooms:
        c_id = c['id']
        name = c['name']
        occ = c['current_occupants']
        status = c['occupancy_status']
        lights = c['lights_on']
        fans = c['fans_on']
        temp = c['temperature']
        
        # Check wastage: Vacant but lights/fans are ON
        if status == 'Vacant' and (lights > 0 or fans > 0):
            wasted_kwh = (lights * 0.1 + fans * 0.075) * 2.0 # estimated 2 hours wastage
            total_potential_savings += wasted_kwh
            msg = f"Wastage Detected in {name}: Room is vacant but {lights} lights and {fans} fans are left ON."
            recommendations.append({
                "classroom_id": c_id,
                "message": msg,
                "priority": "High",
                "savings": round(wasted_kwh, 2)
            })
        elif status == 'Occupied' and temp > 27.0 and fans < 3:
            msg = f"Comfort Alert in {name}: Temperature is high ({temp}°C) with only {fans} fans ON. Consider turning on more fans."
            recommendations.append({
                "classroom_id": c_id,
                "message": msg,
                "priority": "Medium",
                "savings": 0.0
            })
        elif status == 'Occupied' and lights > 4:
            msg = f"Energy Optimization in {name}: High light count ({lights}) detected while natural light is sufficient. Turn off 2 lights to save energy."
            savings = 0.2
            total_potential_savings += savings
            recommendations.append({
                "classroom_id": c_id,
                "message": msg,
                "priority": "Low",
                "savings": savings
            })
            
    # Save recommendations to DB
    cursor.execute("DELETE FROM recommendations")
    for r in recommendations:
        cursor.execute('''
            INSERT INTO recommendations (classroom_id, timestamp, message, priority, savings_kwh)
            VALUES (?, ?, ?, ?, ?)
        ''', (r['classroom_id'], datetime.now().strftime('%Y-%m-%d %H:%M:%S'), r['message'], r['priority'], r['savings']))
    conn.commit()
    conn.close()
    
    return recommendations, round(total_potential_savings, 2)

if __name__ == '__main__':
    train_models()
    print("ML models trained and evaluated successfully.")
