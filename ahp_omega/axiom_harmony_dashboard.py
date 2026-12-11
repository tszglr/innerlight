from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session
import pandas as pd
import matplotlib.pyplot as plt
import os
import time
import random
import asyncio
import secrets
import pendulum
from datetime import datetime, timezone
from axiom_harmony_omega import AxiomHarmonyProtocol
from axiom_harmony_sharing import AxiomHarmonySharing
from zenisys_voice_engine import ZenisysVoiceEngine
from ai_anomaly_detection import AIAnomalyDetector
from blockchain_logger import BlockchainLogger
from cultural_detector import CulturalDetector
from eden_module import EdenModule

app = Flask(__name__)
app.secret_key = os.environ.get("AHP_DASHBOARD_SECRET", os.urandom(24).hex())

if not os.path.exists("static"):
    os.makedirs("static")

logs = []
ahp_contexts = {}
encrypted_record_store = {}


def _context_id():
    return session.get('ahp_context_id')


def _birth_timestamp():
    context = ahp_contexts.get(_context_id())
    return context.get('birth_timestamp') if context else None

def generate_random_log():
    event_types = ["Encryption", "Sharing", "Therapy Session", "Anomaly Detection", "Blockchain Log", "Eden Session"]
    event = random.choice(event_types)
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    status = "Success" if random.random() > 0.1 else "Failed"
    return {"timestamp": timestamp, "event": event, "status": status}

@app.route('/')
def dashboard():
    if not _birth_timestamp():
        return redirect(url_for('setup'))
    return render_template("dashboard.html", user_name=session.get('user_name', 'User'))

@app.route('/setup', methods=['GET', 'POST'])
def setup():
    if request.method == 'POST':
        birthdate = request.form.get('birthdate')  # e.g., "1975-07-12"
        user_name = request.form.get('user_name')
        if not user_name or not birthdate:
            flash('Please provide your name and birthdate.', 'danger')
            return redirect(url_for('setup'))
        
        try:
            # Parse the date using Pendulum (expects YYYY-MM-DD)
            date = pendulum.parse(birthdate, strict=True)
            year = date.year
            month = date.month
            day = date.day
            
            # Format the birthdate as MM/DD/YYYY
            formatted_birthdate = f"{month:02d}/{day:02d}/{year}"  # e.g., "07/12/1975"
            
            # Capture the entry time to the nanosecond
            now_ns = time.time_ns()  # one clock reading, to the nanosecond
            # Written in UTC, the clock Render uses, with 9 digits after the dot.
            entry_timestamp = (datetime.fromtimestamp(now_ns // 1_000_000_000, tz=timezone.utc)
                               .strftime("%Y-%m-%d %H:%M:%S") + f".{now_ns % 1_000_000_000:09d}")
            # Combine into unique birth_timestamp
            birth_timestamp = f"{formatted_birthdate}+{entry_timestamp}"
            
            # Encrypt the birth_timestamp as the key foundation
            ahp_temp = AxiomHarmonyProtocol(birth_timestamp)
            encrypted_key = ahp_temp.encrypt(birth_timestamp)  # One-way hash for storage
            context_id = secrets.token_urlsafe(24)
            ahp_contexts[context_id] = {
                'birth_timestamp': birth_timestamp,
                'encrypted_key': encrypted_key,
            }
            session['ahp_context_id'] = context_id
            session['user_name'] = user_name
            flash('Profile set up with unique security key!', 'success')
            return redirect(url_for('dashboard'))
        except ValueError as e:
            flash(f'Invalid birthdate: {str(e)}. Please select a valid date.', 'danger')
            return redirect(url_for('setup'))
    return render_template("setup.html")

@app.route('/submit_data', methods=['POST'])
def submit_data():
    birth_timestamp = _birth_timestamp()
    if not birth_timestamp:
        return redirect(url_for('setup'))
    ahp = AxiomHarmonyProtocol(birth_timestamp)
    user_data = request.form.get('user_data')
    if not user_data:
        flash('Please enter the required information.', 'danger')
        return redirect(url_for('dashboard'))

    culture = CulturalDetector().detect_ethnicity(user_data)
    records = {"user_input": user_data, "culture_detected": culture}
    encrypted_records = ahp.encrypt_records(records)
    encrypted_record_store[_context_id()] = encrypted_records
    logs.append({"timestamp": time.strftime("%Y-%m-%d %H:%M:%S"), "event": "Encryption", "status": "Success"})
    BlockchainLogger("https://mainnet.infura.io/v3/YOUR_INFURA_PROJECT_ID").log_event("Encryption", f"User data encrypted: {list(records.keys())}")
    flash('Data encrypted successfully!', 'success')
    return redirect(url_for('dashboard'))

@app.route('/share_data', methods=['POST'])
def share_data():
    birth_timestamp = _birth_timestamp()
    if not birth_timestamp:
        return redirect(url_for('setup'))
    sharer = AxiomHarmonySharing(birth_timestamp)
    recipient_id = request.form.get('recipient_id')
    categories = request.form.getlist('categories')
    stored_records = encrypted_record_store.get(_context_id(), {})
    if not stored_records:
        flash('No encrypted records are available to share yet.', 'warning')
        return redirect(url_for('dashboard'))
    records = AxiomHarmonyProtocol(birth_timestamp).decrypt_records(stored_records)
    package = sharer.create_shareable_package(records, categories, recipient_id)
    logs.append({"timestamp": time.strftime("%Y-%m-%d %H:%M:%S"), "event": "Sharing", "status": "Success"})
    BlockchainLogger("https://mainnet.infura.io/v3/YOUR_INFURA_PROJECT_ID").log_event("Sharing", f"Data shared with {recipient_id}: {categories}")
    flash(f'Data shared with {recipient_id}!', 'success')
    return redirect(url_for('dashboard'))

@app.route('/start_therapy', methods=['POST'])
def start_therapy():
    if not _birth_timestamp():
        return redirect(url_for('setup'))
    genre = request.form.get('genre', 'ambient')
    voice_engine = ZenisysVoiceEngine()
    asyncio.run(voice_engine.therapy_session(genre=genre, duration=5))
    logs.append({"timestamp": time.strftime("%Y-%m-%d %H:%M:%S"), "event": "Therapy Session", "status": "Success"})
    BlockchainLogger("https://mainnet.infura.io/v3/YOUR_INFURA_PROJECT_ID").log_event("Therapy", f"Session started with genre: {genre}")
    flash('Therapy session completed!', 'success')
    return redirect(url_for('dashboard'))

@app.route('/eden', methods=['GET', 'POST'])
def eden():
    birth_timestamp = _birth_timestamp()
    if not birth_timestamp:
        return redirect(url_for('setup'))
    eden = EdenModule(birth_timestamp)
    
    if request.method == 'POST':
        user_input = request.form.get('user_input')
        # Assess mental health
        assessment = asyncio.run(eden.assess_mental_health(user_input=user_input))
        distress_level = assessment['distress_level']
        # Pair with a professional
        provider_id, provider_info = eden.pair_with_professional(distress_level)
        # Conduct a therapy session
        session_log = asyncio.run(eden.conduct_therapy_session(genre="nature", duration=5))
        # Share the session with the provider
        share_result = eden.share_session_with_provider(provider_id)
        # Log the Eden session
        logs.append({"timestamp": time.strftime("%Y-%m-%d %H:%M:%S"), "event": "Eden Session", "status": "Success"})
        BlockchainLogger("https://mainnet.infura.io/v3/YOUR_INFURA_PROJECT_ID").log_event("Eden", f"Session conducted and shared with {provider_id}")
        flash(f"Session completed! Paired with {provider_info['name']} ({provider_info['specialty']}).", 'success')
        return redirect(url_for('eden'))
    
    # Display session history
    history = eden.get_session_history()
    return render_template("eden.html", user_name=session.get('user_name', 'User'), history=history)

@app.route('/logs')
def get_logs():
    logs.append(generate_random_log())
    event_counts = pd.DataFrame(logs).groupby("event").size().values
    detector = AIAnomalyDetector()
    detector.train(event_counts)
    latest_count = len([log for log in logs if log["event"] == logs[-1]["event"]])
    anomaly_result = detector.detect_anomaly([latest_count])
    if "Anomaly" in anomaly_result:
        logs[-1]["status"] = "Anomaly"
    return jsonify(logs[-50:])

@app.route('/graph')
def generate_graph():
    df = pd.DataFrame(logs)
    if df.empty:
        return "No logs available"
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    plt.figure(figsize=(10, 5))
    df.groupby("event").count()["timestamp"].plot(kind="bar", color=['blue', 'green', 'red', 'orange', 'purple'])
    plt.title("Event Frequency")
    plt.xlabel("Event Type")
    plt.ylabel("Count")
    plt.xticks(rotation=45)
    plt.grid(axis='y', linestyle='--', alpha=0.7)
    plt.savefig("static/log_chart.png", bbox_inches='tight')
    return "Graph Updated"

@app.route('/profile')
def profile():
    if not _birth_timestamp():
        return redirect(url_for('setup'))
    return render_template("profile.html", user_name=session.get('user_name'))

if __name__ == "__main__":
    for _ in range(10):
        logs.append(generate_random_log())
    app.run(debug=True)
