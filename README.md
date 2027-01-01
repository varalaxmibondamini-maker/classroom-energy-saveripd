# Classroom Energy Saver – AI-Based Smart Energy Management System

An intelligent full-stack AI/ML web application designed to monitor classroom conditions, analyze electricity usage, predict classroom occupancy and energy consumption, and provide intelligent recommendations for controlling lights and fans to eliminate energy wastage.

---

## Key Features

1. **Actual Machine Learning Implementation (Scikit-Learn)**:
   - **Occupancy Prediction:** Random Forest Classifier trained on environmental parameters (temperature, lights ON, fans ON, hour of day) with accuracy, precision, recall, and F1-score evaluation metrics.
   - **Energy Consumption Prediction:** Random Forest Regressor predicting real-time electricity consumption with MAE, RMSE, and $R^2$ evaluation metrics.
   - **Smart Wastage Detection & Recommendations:** Automated identification of vacant classrooms with lights or fans left ON, generating prioritized energy-saving actions.

2. **Input Parameters & Telemetry**:
   - Number of people / students in the classroom.
   - Room temperature (°C).
   - Light intensity (lux).
   - Classroom occupancy status (Occupied vs Vacant).
   - Number of lights switched ON (0-6).
   - Number of fans switched ON (0-4).
   - Time of day and day of week.

3. **Modern Dashboard & Smart Monitoring**:
   - Live overview of monitored classrooms, current occupancy, current energy consumption, predicted energy demand, and estimated savings.
   - Daily, weekly, and monthly energy usage charts powered by Chart.js.
   - Interactive classroom monitoring cards with occupancy badges and live simulation controls.

4. **AI Prediction & Evaluation Section**:
   - Dedicated page showing model performance metrics (Accuracy, Precision, Recall, F1, MAE, RMSE, $R^2$).
   - Interactive AI prediction sandbox to test model inference with custom parameters.

5. **Technology Stack**:
   - **Backend:** Python, Flask, Pandas, NumPy, Scikit-Learn, SQLite.
   - **Frontend:** HTML5, Tailwind CSS, JavaScript, Chart.js.
   - **Authentication:** Session-based user authentication.

---

## Setup & Running Instructions

### Prerequisites
- Python 3.10+ installed on your system.
- Git.

### Installation Steps

1. **Clone or open project directory** in your terminal.

2. **Install Python Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Initialize Database & Train ML Models**:
   The application automatically initializes the SQLite database (`classroom_energy.db`) and trains the Scikit-Learn models on startup. You can also run them explicitly:
   ```bash
   python database.py
   python ml_model.py
   ```

4. **Run the Flask Web Application**:
   ```bash
   python app.py
   ```

5. **Access the Web App**:
   Open your browser and navigate to:
   `http://127.0.0.1:5000`

6. **Default Login Credentials**:
   - **Username:** `admin`
   - **Password:** `admin123`

---

## Project Structure

```text
├── app.py                 # Flask web server and API routes
├── database.py            # SQLite database initialization & seeding
├── ml_model.py            # Scikit-learn ML models (Occupancy & Energy) & evaluation
├── requirements.txt       # Python dependencies
├── README.md              # Setup and project documentation
├── templates/             # HTML templates (Tailwind CSS + Chart.js)
│   ├── layout.html        # Base layout with sidebar navigation
│   ├── login.html         # Login page
│   ├── dashboard.html     # Main energy management dashboard & charts
│   ├── classrooms.html    # Smart classroom monitoring & live simulation
│   ├── ai_prediction.html # AI model metrics & interactive prediction sandbox
│   └── history.html       # Energy history table & CSV report download
```
