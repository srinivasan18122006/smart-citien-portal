# app.py
import os, json, sqlite3
from flask import Flask, render_template, request, redirect, url_for, session, flash, send_from_directory
from werkzeug.security import check_password_hash, generate_password_hash
from datetime import datetime
from pathlib import Path

APP_DIR = Path(__file__).parent
DB = str(APP_DIR / "smart_citizen.db")
UPLOAD_FOLDER = str(APP_DIR / "static" / "uploads")

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "change_this_secret")
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
ALLOWED_EXT = {'png','jpg','jpeg','gif','webp'}

def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def allowed_filename(fname):
    return "." in fname and fname.rsplit(".",1)[1].lower() in ALLOWED_EXT

# --------------- Public pages (USER) ----------------
@app.route('/')
def index():
    return render_template("index.html")

@app.route('/submit', methods=['GET'])
def submit_form():
    # show the submit page; district list included
    districts = get_districts_list()
    return render_template("submit.html", districts=districts)

@app.route('/submit', methods=['POST'])
def submit_report():
    name = request.form.get('name','').strip()
    district = request.form.get('district','').strip()
    location = request.form.get('location','').strip()
    description = request.form.get('description','').strip()
    email = request.form.get('email','').strip()

    lat = request.form.get('latitude','').strip()
    lon = request.form.get('longitude','').strip()
    lat_value = float(lat) if lat else None
    lon_value = float(lon) if lon else None

    # handle multiple images
    files = request.files.getlist('images')
    saved_paths = []
    for f in files:
        if f and f.filename and allowed_filename(f.filename):
            timestamp = datetime.now().strftime("%Y%m%d%H%M%S%f")
            safe_name = f"{timestamp}_{f.filename}"
            dest = os.path.join(app.config['UPLOAD_FOLDER'], safe_name)
            f.save(dest)
            saved_paths.append(f"uploads/{safe_name}")

    conn = get_db()
    conn.execute("""
      INSERT INTO reports (name, email, district, location, latitude, longitude, description, image_paths, status, issued_at)
      VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (name, email, district, location, lat_value, lon_value, description, json.dumps(saved_paths), "Pending",
          datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    conn.commit()
    conn.close()

    flash("Thank you — your report was submitted successfully.", "success")
    return redirect(url_for('submit_form'))

@app.route('/reports')
def view_reports_public():
    # simple public report listing (optional): show latest 50
    conn = get_db()
    rows = conn.execute("SELECT id, name, district, location, status, issued_at FROM reports ORDER BY issued_at DESC LIMIT 50").fetchall()
    conn.close()
    return render_template("reports_public.html", reports=rows)

# --------------- Admin ----------------
@app.route('/admin/login', methods=['GET','POST'])
def admin_login():
    if request.method == 'POST':
        admin_id = request.form.get('admin_id','').strip()
        password = request.form.get('password','').strip()
        conn = get_db()
        row = conn.execute("SELECT * FROM admins WHERE admin_id = ?", (admin_id,)).fetchone()
        conn.close()
        if row and check_password_hash(row['password_hash'], password):
            session['admin_id'] = admin_id
            session['district'] = row['district']
            flash("Login successful.", "success")
            return redirect(url_for('admin_dashboard'))
        else:
            flash("Invalid admin ID or password.", "danger")
    return render_template("admin_login.html")

@app.route('/admin/logout')
def admin_logout():
    session.clear()
    flash("Logged out.", "info")
    return redirect(url_for('admin_login'))

@app.route('/admin/dashboard')
def admin_dashboard():
    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))
    district = session.get('district')

    conn = get_db()
    reports = conn.execute("SELECT * FROM reports WHERE district = ? ORDER BY issued_at DESC", (district,)).fetchall()
    # analytics simple counts
    counts = conn.execute("SELECT status, COUNT(*) as cnt FROM reports WHERE district = ? GROUP BY status", (district,)).fetchall()
    conn.close()
    counts_map = {r['status']: r['cnt'] for r in counts}
    return render_template("admin_dashboard.html", reports=reports, district=district, counts=counts_map)

@app.route('/admin/report/<int:report_id>', methods=['GET','POST'])
def admin_view_report(report_id):
    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))
    conn = get_db()
    if request.method == 'POST':
        # update editable fields: status and description (admin notes)
        status = request.form.get('status')
        description = request.form.get('description','')
        resolved_at = None
        if status == "Resolved":
            resolved_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        conn.execute("UPDATE reports SET status = ?, description = ?, resolved_at = ? WHERE id = ?",
                     (status, description, resolved_at, report_id))
        conn.commit()
        flash("Report updated.", "success")
        conn.close()
        return redirect(url_for('admin_view_report', report_id=report_id))

    report = conn.execute("SELECT * FROM reports WHERE id = ?", (report_id,)).fetchone()
    conn.close()
    if not report:
        flash("Report not found.", "danger")
        return redirect(url_for('admin_dashboard'))
    images = []
    if report['image_paths']:
        try:
            images = json.loads(report['image_paths'])
        except:
            images = []
    return render_template("admin_report.html", report=report, images=images)

@app.route('/admin/change_password', methods=['GET','POST'])
def admin_change_password():
    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))
    if request.method == 'POST':
        old = request.form.get('old_password','').strip()
        new = request.form.get('new_password','').strip()
        confirm = request.form.get('confirm_password','').strip()
        if new != confirm:
            flash("New password and confirm do not match.", "danger")
            return redirect(url_for('admin_change_password'))
        conn = get_db()
        admin = conn.execute("SELECT * FROM admins WHERE admin_id = ?", (session['admin_id'],)).fetchone()
        if not admin or not check_password_hash(admin['password_hash'], old):
            flash("Old password is incorrect.", "danger")
            conn.close()
            return redirect(url_for('admin_change_password'))
        new_hash = generate_password_hash(new)
        conn.execute("UPDATE admins SET password_hash = ? WHERE admin_id = ?", (new_hash, session['admin_id']))
        conn.commit()
        conn.close()
        flash("Password changed successfully.", "success")
        return redirect(url_for('admin_dashboard'))
    return render_template("admin_change_password.html")

# --------------- Utilities ---------------
def get_districts_list():
    # full 38 TN districts
    return [
    "Ariyalur","Chengalpattu","Chennai","Coimbatore","Cuddalore","Dharmapuri","Dindigul","Erode",
    "Kallakurichi","Kancheepuram","Kanniyakumari","Karur","Krishnagiri","Madurai","Mayiladuthurai",
    "Nagapattinam","Namakkal","Perambalur","Pudukkottai","Ramanathapuram","Ranipet","Salem",
    "Sivaganga","Tenkasi","Thanjavur","Theni","Thiruvallur","Thiruvarur","Thoothukudi","Tiruchirappalli",
    "Tirunelveli","Tirupathur","Tiruppur","Tiruvannamalai","Vellore","Viluppuram","Virudhunagar"
    ]

# static files serving for uploads (flask send_from_directory)
@app.route('/static/uploads/<path:filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

# run
if __name__ == "__main__":
    app.run(debug=True)
