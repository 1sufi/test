from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
import sqlite3
import json
import datetime
from typing import Dict, List, Tuple

app = Flask(__name__)
CORS(app)

# Database initialization
def init_db():
    """Initialize SQLite database for storing submissions"""
    conn = sqlite3.connect('symptom_logger.db')
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS submissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            age INTEGER NOT NULL,
            conditions TEXT,
            symptoms TEXT NOT NULL,
            risk_score INTEGER NOT NULL,
            emergency_level TEXT NOT NULL,
            suggestions TEXT NOT NULL,
            reasoning TEXT NOT NULL
        )
    ''')
    
    conn.commit()
    conn.close()

# Symptom weights and emergency detection
SYMPTOM_WEIGHTS = {
    # Emergency symptoms (high weight)
    'chest_pain': 10,
    'difficulty_breathing': 10,
    'uncontrolled_bleeding': 10,
    'severe_headache': 8,
    'loss_of_consciousness': 10,
    'severe_abdominal_pain': 8,
    'stroke_symptoms': 10,
    'heart_attack_symptoms': 10,
    
    # High priority symptoms
    'high_fever': 7,
    'severe_nausea': 6,
    'dizziness': 5,
    'rapid_heartbeat': 6,
    'severe_fatigue': 5,
    'confusion': 7,
    'vision_changes': 6,
    
    # Medium priority symptoms
    'cough': 3,
    'sore_throat': 2,
    'runny_nose': 2,
    'mild_headache': 3,
    'body_aches': 3,
    'mild_fever': 4,
    'nausea': 4,
    'diarrhea': 3,
    
    # Low priority symptoms
    'mild_cough': 1,
    'sneezing': 1,
    'mild_fatigue': 2,
    'mild_aches': 2
}

EMERGENCY_SYMPTOMS = [
    'chest_pain', 'difficulty_breathing', 'uncontrolled_bleeding',
    'loss_of_consciousness', 'stroke_symptoms', 'heart_attack_symptoms'
]

# Age risk multipliers
AGE_RISK_MULTIPLIERS = {
    '0-12': 1.2,    # Children
    '13-17': 1.0,   # Teens
    '18-64': 1.0,   # Adults
    '65+': 1.5      # Elderly
}

# Comorbidity risk multipliers
COMORBIDITY_RISKS = {
    'diabetes': 1.3,
    'hypertension': 1.2,
    'heart_disease': 1.5,
    'asthma': 1.3,
    'copd': 1.4,
    'cancer': 1.4,
    'immunocompromised': 1.6,
    'pregnancy': 1.2
}

def calculate_risk_score(age: int, conditions: List[str], symptoms: List[Dict]) -> Tuple[int, str, List[str]]:
    """
    Calculate risk score based on age, conditions, and symptoms
    Returns: (risk_score, emergency_level, emergency_symptoms)
    """
    base_score = 0
    emergency_symptoms = []
    
    # Calculate age risk
    if age <= 12:
        age_multiplier = AGE_RISK_MULTIPLIERS['0-12']
    elif age <= 17:
        age_multiplier = AGE_RISK_MULTIPLIERS['13-17']
    elif age <= 64:
        age_multiplier = AGE_RISK_MULTIPLIERS['18-64']
    else:
        age_multiplier = AGE_RISK_MULTIPLIERS['65+']
    
    # Calculate symptom scores
    for symptom in symptoms:
        symptom_name = symptom['name'].lower().replace(' ', '_')
        severity = symptom['severity']
        
        # Get base weight for symptom
        weight = SYMPTOM_WEIGHTS.get(symptom_name, 2)  # Default weight for unknown symptoms
        
        # Apply severity multiplier
        severity_multiplier = {
            'mild': 0.5,
            'moderate': 1.0,
            'severe': 1.5,
            'critical': 2.0
        }.get(severity.lower(), 1.0)
        
        symptom_score = weight * severity_multiplier
        base_score += symptom_score
        
        # Check for emergency symptoms
        if symptom_name in EMERGENCY_SYMPTOMS and severity.lower() in ['severe', 'critical']:
            emergency_symptoms.append(symptom_name)
    
    # Apply age multiplier
    age_adjusted_score = base_score * age_multiplier
    
    # Apply comorbidity multipliers
    final_score = age_adjusted_score
    for condition in conditions:
        condition_lower = condition.lower().replace(' ', '_')
        multiplier = COMORBIDITY_RISKS.get(condition_lower, 1.0)
        final_score *= multiplier
    
    # Determine emergency level
    if emergency_symptoms:
        emergency_level = 'emergency'
    elif final_score >= 25:
        emergency_level = 'urgent'
    elif final_score >= 15:
        emergency_level = 'moderate'
    else:
        emergency_level = 'low'
    
    return int(final_score), emergency_level, emergency_symptoms

def generate_suggestions(risk_score: int, emergency_level: str, emergency_symptoms: List[str], 
                        age: int, conditions: List[str]) -> Tuple[List[str], str]:
    """
    Generate suggestions based on risk assessment
    Returns: (suggestions, reasoning)
    """
    suggestions = []
    reasoning_parts = []
    
    # Age-based alert system (NEW FEATURE)
    if age > 55:
        # Red alert for age > 55
        suggestions.append("🔴 AGE ALERT: You are over 55 years old - enhanced monitoring recommended")
        suggestions.append("👨‍⚕️ Schedule regular checkup with your doctor")
        suggestions.append("📊 Consider more frequent health monitoring due to age")
        reasoning_parts.append(f"Age {age} (>55) triggers enhanced monitoring protocol")
        
        # Override emergency level for age > 55 if not already emergency
        if emergency_level != 'emergency':
            emergency_level = 'urgent'
            suggestions.insert(0, "⚠️ Age-based risk assessment: Enhanced care recommended")
    
    elif age < 55:
        # Yellow alert for age < 55
        suggestions.append("🟡 AGE ALERT: Regular checkup recommended for your age group")
        suggestions.append("👨‍⚕️ Schedule routine doctor visit for preventive care")
        suggestions.append("💡 Maintain regular health monitoring habits")
        reasoning_parts.append(f"Age {age} (<55) - routine checkup recommended")
    
    if emergency_level == 'emergency':
        suggestions.insert(0, "🚨 CALL 911 IMMEDIATELY - This is a medical emergency!")
        suggestions.insert(1, "Do not drive yourself - call emergency services")
        suggestions.insert(2, "If possible, have someone stay with you")
        reasoning_parts.insert(0, f"Emergency symptoms detected: {', '.join(emergency_symptoms)}")
        
    elif emergency_level == 'urgent':
        suggestions.insert(0, "🏥 Seek urgent medical care today")
        suggestions.insert(1, "Visit urgent care center or emergency room")
        suggestions.insert(2, "Do not wait - symptoms require prompt attention")
        reasoning_parts.insert(0, f"High risk score ({risk_score}) indicates urgent care needed")
        
    elif emergency_level == 'moderate':
        suggestions.insert(0, "📞 Schedule appointment with your doctor within 24-48 hours")
        suggestions.insert(1, "Consider telemedicine consultation if available")
        suggestions.insert(2, "Monitor symptoms closely and seek care if they worsen")
        reasoning_parts.insert(0, f"Moderate risk score ({risk_score}) suggests professional evaluation needed")
        
    else:  # low
        suggestions.insert(0, "🏠 Self-care and monitor symptoms")
        suggestions.insert(1, "Rest, stay hydrated, and use over-the-counter remedies as appropriate")
        suggestions.insert(2, "Contact healthcare provider if symptoms persist or worsen")
        reasoning_parts.insert(0, f"Low risk score ({risk_score}) suggests self-care is appropriate")
    
    # Additional age-specific recommendations
    if age >= 65:
        suggestions.append("👴 Consider your age - older adults may need more careful monitoring")
        reasoning_parts.append("Age 65+ increases risk factors")
    elif age <= 12:
        suggestions.append("👶 For children, consider pediatric-specific care")
        reasoning_parts.append("Pediatric age group requires special consideration")
    
    # Condition-specific recommendations
    if any(condition.lower() in ['diabetes', 'heart disease', 'hypertension'] for condition in conditions):
        suggestions.append("💊 Monitor your chronic conditions closely")
        reasoning_parts.append("Existing chronic conditions may complicate symptoms")
    
    reasoning = " | ".join(reasoning_parts)
    return suggestions, reasoning

def store_submission(age: int, conditions: List[str], symptoms: List[Dict], 
                    risk_score: int, emergency_level: str, suggestions: List[str], reasoning: str):
    """Store submission in database"""
    conn = sqlite3.connect('symptom_logger.db')
    cursor = conn.cursor()
    
    cursor.execute('''
        INSERT INTO submissions (timestamp, age, conditions, symptoms, risk_score, 
                               emergency_level, suggestions, reasoning)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        datetime.datetime.now().isoformat(),
        age,
        json.dumps(conditions),
        json.dumps(symptoms),
        risk_score,
        emergency_level,
        json.dumps(suggestions),
        reasoning
    ))
    
    conn.commit()
    conn.close()

@app.route('/')
def index():
    """Serve the main page"""
    return render_template('index.html')

@app.route('/api/analyze', methods=['POST'])
def analyze_symptoms():
    """Analyze symptoms and return suggestions"""
    try:
        data = request.get_json()
        
        # Validate input
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        age = data.get('age')
        conditions = data.get('conditions', [])
        symptoms = data.get('symptoms', [])
        
        if not age or not symptoms:
            return jsonify({'error': 'Age and symptoms are required'}), 400
        
        # Calculate risk score and emergency level
        risk_score, emergency_level, emergency_symptoms = calculate_risk_score(
            age, conditions, symptoms
        )
        
        # Generate suggestions
        suggestions, reasoning = generate_suggestions(
            risk_score, emergency_level, emergency_symptoms, age, conditions
        )
        
        # Store submission
        store_submission(age, conditions, symptoms, risk_score, 
                        emergency_level, suggestions, reasoning)
        
        # Prepare response
        response = {
            'risk_score': risk_score,
            'emergency_level': emergency_level,
            'emergency_symptoms': emergency_symptoms,
            'suggestions': suggestions,
            'reasoning': reasoning,
            'timestamp': datetime.datetime.now().isoformat()
        }
        
        return jsonify(response)
        
    except Exception as e:
        return jsonify({'error': f'Analysis failed: {str(e)}'}), 500

@app.route('/api/history')
def get_history():
    """Get submission history"""
    try:
        conn = sqlite3.connect('symptom_logger.db')
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT timestamp, age, conditions, symptoms, risk_score, 
                   emergency_level, suggestions, reasoning
            FROM submissions 
            ORDER BY timestamp DESC 
            LIMIT 10
        ''')
        
        rows = cursor.fetchall()
        conn.close()
        
        history = []
        for row in rows:
            history.append({
                'timestamp': row[0],
                'age': row[1],
                'conditions': json.loads(row[2]),
                'symptoms': json.loads(row[3]),
                'risk_score': row[4],
                'emergency_level': row[5],
                'suggestions': json.loads(row[6]),
                'reasoning': row[7]
            })
        
        return jsonify(history)
        
    except Exception as e:
        return jsonify({'error': f'Failed to retrieve history: {str(e)}'}), 500

if __name__ == '__main__':
    init_db()
    print("🚀 Starting Help mee!!! Symptom Logger & Suggestion System")
    print("📊 Database initialized")
    print("🌐 Server starting on http://localhost:5000")
    app.run(debug=True, host='0.0.0.0', port=5000)
