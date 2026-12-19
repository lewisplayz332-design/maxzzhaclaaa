# language: Python, file: app.py, runtime: Python 3.10+
import os
import time
import threading
import random
import requests
from flask import Flask, request, jsonify, render_template_string, session, redirect, url_for
from instagrapi import Client

app = Flask(__name__)
app.secret_key = os.urandom(24)

# --- PASSKEY SYSTEM ---
VALID_PASSKEYS = [
    "LEWIS-X7K2-9A", "LEWIS-B4M8-2C", "LEWIS-Q9L5-7B", "LEWIS-Z3N6-1D",
    "LEWIS-V8P4-5F", "LEWIS-M2R7-3G", "LEWIS-K9S1-6H", "LEWIS-W5T3-4J",
    "LEWIS-Y1U9-8L", "LEWIS-C6V2-7P", "LEWIS-H3X8-9Q", "LEWIS-F7A4-1R",
    "LEWIS-D9B5-6S", "LEWIS-G2C1-3T", "LEWIS-J4D7-8U", "LEWIS-L8E3-5V",
    "LEWIS-N1F6-2W", "LEWIS-P5G9-4X", "LEWIS-R2H4-7Y", "LEWIS-T6J8-1Z"
]

STATE = {
    "total_sent": 0,
    "live_accounts": 0,
    "sessions": [],
    "target": "",
    "gc_link": "",
    "delay": 0,
    "locker_delay": 5,
    "locker_running": False,
    "is_running": False,
    "logs": []
}

try:
    with open("index.html", "r", encoding="utf-8") as f:
        HTML_TEMPLATE = f.read()
except Exception:
    HTML_TEMPLATE = "<h1>index.html missing</h1>"

# --- LOGIN PAGE HTML (Retro) ---
LOGIN_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>LEWIS SECURE LOGIN</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <style>
        body { background-color: #0f1115; color: #e2e8f0; font-family: 'Courier New', Courier, monospace; display: grid; place-items: center; height: 100vh; margin: 0; }
        .card { background-color: #1a1d24; border: 2px solid #48bb78; border-radius: 8px; padding: 40px; width: 100%; max-width: 400px; text-align: center; box-shadow: 0 0 15px rgba(72, 187, 120, 0.2); }
        .input-field { background-color: #0f1115; border: 2px solid #2d3748; color: #48bb78; border-radius: 4px; padding: 12px; width: 100%; font-size: 16px; margin-bottom: 16px; text-align: center; font-family: 'Courier New', Courier, monospace; letter-spacing: 2px; }
        .input-field:focus { outline: none; border-color: #48bb78; }
        .btn-green { background-color: #48bb78; color: #0f1115; border-radius: 4px; padding: 12px; font-weight: bold; cursor: pointer; width: 100%; text-transform: uppercase; letter-spacing: 2px; transition: 0.2s; }
        .btn-green:hover { background-color: #38a169; }
    </style>
</head>
<body>
    <div class="card">
        <h1 class="text-2xl font-bold mb-6 tracking-wider text-green-500 uppercase">LEWIS PANEL</h1>
        <form method="POST" action="/login">
            <input type="text" name="passkey" placeholder="ENTER PASSKEY" class="input-field" required autocomplete="off">
            <button type="submit" class="btn-green">Unlock</button>
        </form>
        {% if error %}
        <p class="text-red-500 text-sm mt-4 uppercase">{{ error }}</p>
        {% endif %}
    </div>
</body>
</html>
"""

FLAG_POOL = [
    "🇺🇸", "🇬🇧", "🇨🇦", "🇦🇺", "🇩🇪", "🇫🇷", "🇮🇳", "🇵🇰", 
    "🇧🇷", "🇲🇽", "🇯🇵", "🇰🇷", "🇨🇳", "🇷🇺", "🇿🇦", "🇳🇬", 
    "🇪🇬", "🇸🇦", "🇦🇪", "🇹🇷", "🇮🇩", "🇵🇭", "🇻🇳", "🇹🇭", 
    "🇮🇹", "🇪🇸", "🇳🇱", "🇸🇪", "🇳🇴", "🇵🇱", "🇺🇦", "🏴‍☠️"
]

PAYLOAD_TEMPLATE = """{target} 𝐂ʜᴜᴘ 𝐓ᴍᴋᴄ  <flag>
























{target} 𝐂ʜᴜᴘ 𝐓ᴍᴋᴄ <flag>































{target} 𝐂ʜᴜᴘ 𝐓ᴍᴋᴄ <flag>
























{target} 𝐂ʜᴜᴘ 𝐓ᴍᴋᴄ <flag>"""

LOCKER_TEMPLATE = "<tARGET> 𝙇𝙀𝙒𝙄𝙎 🇧‌🇦‌🇦‌🇵‌ ᵇᵒˡ <emoji>"

def log_msg(msg):
    timestamp = time.strftime("%H:%M:%S")
    STATE["logs"].append(f"[{timestamp}] {msg}")
    if len(STATE["logs"]) > 100:
        STATE["logs"].pop(0)

def keep_alive():
    url = os.environ.get("RENDER_EXTERNAL_URL")
    if not url: return
    while True:
        time.sleep(300)
        try: requests.get(url, timeout=15)
        except: pass

if not any(t.name == "KeepAlive" for t in threading.enumerate()):
    threading.Thread(target=keep_alive, name="KeepAlive", daemon=True).start()

def authenticate_session(session_data):
    cl = Client()
    if session_data.get('proxy'):
        cl.set_proxy(session_data['proxy'])
    
    try:
        cl.login_by_sessionid(session_data["session_id"])
        session_data["username"] = cl.username
        session_data["status"] = "active"
        log_msg(f"✅ Authenticated: @{cl.username}")
    except Exception as e:
        session_data["status"] = "failed"
        log_msg(f"❌ Auth failed: {str(e)[:40]}")

def session_worker(session_data, thread_id):
    cl = Client()
    if session_data.get('proxy'):
        cl.set_proxy(session_data['proxy'])
    
    try:
        cl.login_by_sessionid(session_data["session_id"])
    except Exception:
        return

    uname = session_data['username']
    
    while STATE["is_running"]:
        random_flag = random.choice(FLAG_POOL)
        payload_text = PAYLOAD_TEMPLATE.format(target=STATE['target']).replace("<flag>", random_flag)
        
        try:
            cl.direct_send(payload_text, thread_ids=[thread_id])
            STATE["total_sent"] += 1
            current_delay = float(STATE.get("delay", 0))
            log_msg(f"📨 @{uname} sent payload.")
        except Exception as e:
            log_msg(f"❌ @{uname} failed: {str(e)[:40]}")
            if "login_required" in str(e).lower() or "challenge" in str(e).lower():
                log_msg(f"⚠️ @{uname} session invalid. Thread stopping.")
                break
        
        if current_delay > 0:
            time.sleep(current_delay)

def locker_worker():
    if not STATE["sessions"]:
        log_msg("❌ Locker needs at least 1 session.")
        STATE["locker_running"] = False
        return
        
    s = STATE["sessions"][0]
    cl = Client()
    if s.get('proxy'):
        cl.set_proxy(s['proxy'])
        
    try:
        cl.login_by_sessionid(s["session_id"])
        log_msg(f"🔒 Locker Authenticated: @{s['username']}")
    except Exception as e:
        log_msg(f"❌ Locker Auth failed: {str(e)[:30]}")
        STATE["locker_running"] = False
        return

    try:
        raw_id = STATE['gc_link'].split('/t/')[-1].replace('/', '').split('?')[0]
        thread_id = str(raw_id).strip()
    except:
        log_msg("❌ Locker: Invalid GC Link.")
        STATE["locker_running"] = False
        return

    log_msg("🔒 Locker Mode Started")
    
    while STATE["locker_running"]:
        try:
            target_name = STATE.get('target', 'UNKNOWN')
            random_flag = random.choice(FLAG_POOL)
            new_name = LOCKER_TEMPLATE.replace("<tARGET>", target_name).replace("<emoji>", random_flag)
            
            cl.direct_thread_update_title(thread_id, new_name)
            log_msg(f"🔒 Group name changed to: {new_name}")
        except Exception as e:
            log_msg(f"❌ Locker failed: {str(e)[:30]}")
            
        locker_delay = float(STATE.get("locker_delay", 5))
        time.sleep(locker_delay)
        
    log_msg("🛑 Locker Mode Stopped")

def spam_master():
    log_msg("🔥 Spam Engine Started")
    
    try:
        raw_id = STATE['gc_link'].split('/t/')[-1].replace('/', '').split('?')[0]
        thread_id = str(raw_id).strip()
    except:
        STATE['is_running'] = False
        return

    if not STATE["sessions"]:
        STATE['is_running'] = False
        return

    for s in STATE["sessions"]:
        t = threading.Thread(target=session_worker, args=(s, thread_id), daemon=True)
        t.start()

    while STATE["is_running"]:
        time.sleep(1)
    log_msg("🛑 Spam Engine Stopped")

# --- ROUTES ---
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        key = request.form.get('passkey', '').strip()
        if key in VALID_PASSKEYS:
            VALID_PASSKEYS.remove(key)
            session['authenticated'] = True
            return redirect(url_for('home'))
        else:
            return render_template_string(LOGIN_TEMPLATE, error="Invalid or already used passkey.")
    
    return render_template_string(LOGIN_TEMPLATE, error=None)

@app.route('/logout')
def logout():
    session.pop('authenticated', None)
    return redirect(url_for('login'))

@app.route('/')
def home(): 
    if not session.get('authenticated'):
        return redirect(url_for('login'))
    return render_template_string(HTML_TEMPLATE)

@app.route('/api/state', methods=['GET'])
def get_state():
    if not session.get('authenticated'): return jsonify({"error": "Unauthorized"}), 401
    STATE["live_accounts"] = len([s for s in STATE["sessions"] if s.get("status") == "active"])
    return jsonify(STATE)

@app.route('/api/session', methods=['POST'])
def add_session():
    if not session.get('authenticated'): return jsonify({"error": "Unauthorized"}), 401
    data = request.json
    sid = data.get('session_id', '').strip().replace('"', '').replace("'", "")
    proxy = data.get('proxy', '').strip()
    
    if sid.startswith("sessionid="):
        sid = sid.replace("sessionid=", "")
    
    if not sid: return jsonify({"error": "Empty session"}), 400
    if any(s["session_id"] == sid for s in STATE["sessions"]):
        return jsonify({"error": "Session already added"}), 400

    session_data = {"session_id": sid, "username": "Authenticating...", "proxy": proxy, "status": "pending"}
    STATE["sessions"].append(session_data)
    threading.Thread(target=authenticate_session, args=(session_data,), daemon=True).start()
    return jsonify({"status": "ok", "message": "Auth started"})

@app.route('/api/session/<sid>', methods=['DELETE'])
def remove_session(sid):
    if not session.get('authenticated'): return jsonify({"error": "Unauthorized"}), 401
    STATE['sessions'] = [s for s in STATE['sessions'] if s["session_id"] != sid]
    return jsonify({"status": "ok"})

@app.route('/api/config', methods=['POST'])
def update_config():
    if not session.get('authenticated'): return jsonify({"error": "Unauthorized"}), 401
    data = request.json
    STATE['target'] = data.get('target', STATE['target'])
    STATE['gc_link'] = data.get('gc_link', STATE['gc_link'])
    
    if 'delay' in data:
        try: STATE['delay'] = float(data['delay'])
        except: pass
        
    if 'locker_delay' in data:
        try: STATE['locker_delay'] = float(data['locker_delay'])
        except: pass
        
    return jsonify({"status": "ok"})

@app.route('/api/toggle', methods=['POST'])
def toggle_spam():
    if not session.get('authenticated'): return jsonify({"error": "Unauthorized"}), 401
    data = request.json
    if data.get('running') and not STATE['sessions']: return jsonify({"error": "No sessions"}), 400
    if data.get('running') and (not STATE['gc_link'] or not STATE['target']): return jsonify({"error": "Missing GC Link or Target"}), 400
        
    STATE['is_running'] = data.get('running', False)
    if STATE['is_running']:
        threading.Thread(target=spam_master, daemon=True).start()
    return jsonify({"status": "ok", "is_running": STATE['is_running']})

@app.route('/api/toggle_locker', methods=['POST'])
def toggle_locker():
    if not session.get('authenticated'): return jsonify({"error": "Unauthorized"}), 401
    data = request.json
    if data.get('running') and not STATE['sessions']: return jsonify({"error": "No sessions"}), 400
    if data.get('running') and not STATE['gc_link']: return jsonify({"error": "Missing GC Link"}), 400
        
    STATE['locker_running'] = data.get('running', False)
    if STATE['locker_running']:
        threading.Thread(target=locker_worker, daemon=True).start()
    return jsonify({"status": "ok", "locker_running": STATE['locker_running']})

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)