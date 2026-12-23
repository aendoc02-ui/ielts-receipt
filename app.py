import sqlite3, qrcode, io, base64, socket, os
from qrcode.constants import ERROR_CORRECT_M
from datetime import datetime
from flask import Flask, request, redirect, url_for, abort, render_template, Response, session

app = Flask(__name__)
app.secret_key = "access_education_secret_key_2026"
DB = "receipts.db"
ADMIN_PASS = "admin123"
CONTACT = "+977-9800000000"

def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

LOCAL_IP = get_local_ip()

def init_db():
    conn = sqlite3.connect(DB)
    conn.execute("""CREATE TABLE IF NOT EXISTS receipts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        date TEXT, student_name TEXT, phone TEXT, email TEXT,
        total_amount REAL, payment_method TEXT, paid_by TEXT,
        received_by TEXT, receipt_no TEXT UNIQUE, created_at TEXT)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS attendance (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER,
        date TEXT,
        status TEXT,
        remark TEXT,
        FOREIGN KEY(student_id) REFERENCES receipts(id))""")
    conn.commit(); conn.close()

init_db()

def get_db():
    conn = sqlite3.connect(DB); conn.row_factory = sqlite3.Row; return conn

def make_qr(url):
    qr = qrcode.QRCode(version=1, error_correction=ERROR_CORRECT_M, box_size=10, border=2)
    qr.add_data(url); qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buf = io.BytesIO(); img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()

def gen_receipt_no(conn):
    year = datetime.now().strftime("%Y")
    cnt = conn.execute("SELECT COUNT(*) FROM receipts WHERE receipt_no LIKE ?", (f"IELTS-{year}-%",)).fetchone()[0] + 1
    return f"IELTS-{year}-{cnt:03d}"

def login_required(f):
    from functools import wraps
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not session.get("admin"):
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper

@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        if request.form.get("password") == ADMIN_PASS:
            session["admin"] = True
            session["device"] = request.headers.get("User-Agent", "Unknown")
            session["ip"] = request.remote_addr
            session["login_time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            return redirect(url_for("index"))
        error = "Galat password! Feri try gara."
    return f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <title>Admin Login — Access Education Network</title>
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <link rel="icon" type="image/png" href="/static/logo.png">
  <style>
    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
    body {{
      font-family: 'Segoe UI', Arial, sans-serif;
      min-height: 100vh;
      display: flex; align-items: center; justify-content: center;
      background: linear-gradient(-45deg, #0f172a, #1e3a8a, #7f1d3a, #0f172a);
      background-size: 400% 400%;
      animation: gradientBG 15s ease infinite;
      overflow: hidden;
    }}
    @keyframes gradientBG {{
      0% {{ background-position: 0% 50%; }}
      50% {{ background-position: 100% 50%; }}
      100% {{ background-position: 0% 50%; }}
    }}
    /* ===== SANTA CLAUS ANIMATION ===== */
    .santa-scene {{
      position: fixed; top: 0; left: 0; width: 100%; height: 100%;
      pointer-events: none; z-index: 0; overflow: hidden;
    }}
    .santa-sleigh {{
      position: absolute; top: 20%; left: -300px;
      font-size: 70px;
      animation: santaMove 18s linear infinite;
      filter: drop-shadow(0 8px 12px rgba(0,0,0,0.5));
    }}
    .santa-sleigh2 {{
      position: absolute; top: 55%; left: -300px;
      font-size: 50px;
      animation: santaMove 25s linear infinite;
      animation-delay: 3s;
      opacity: 0.8;
    }}
    @keyframes santaMove {{
      0% {{ left: -300px; transform: translateY(0) scaleX(1); }}
      50% {{ transform: translateY(-20px) scaleX(1); }}
      100% {{ left: 110%; transform: translateY(0) scaleX(1); }}
    }}
    .snow {{
      position: fixed; top: -10px; color: #fff; font-size: 20px;
      animation: snowFall 6s linear infinite; pointer-events: none; z-index: 1; opacity: 0.8;
    }}
    @keyframes snowFall {{
      0% {{ transform: translateY(-10px) rotate(0deg); opacity: 1; }}
      100% {{ transform: translateY(105vh) rotate(360deg); opacity: 0; }}
    }}
    .login-card {{
      background: rgba(255,255,255,0.95);
      padding: 40px 36px;
      border-radius: 20px;
      box-shadow: 0 25px 60px rgba(0,0,0,0.4);
      width: 100%; max-width: 380px;
      animation: slideUp 0.7s cubic-bezier(0.16, 1, 0.3, 1);
      backdrop-filter: blur(10px);
      z-index: 2; position: relative;
    }}
    @keyframes slideUp {{
      from {{ opacity: 0; transform: translateY(40px) scale(0.95); }}
      to {{ opacity: 1; transform: translateY(0) scale(1); }}
    }}
    .logo-area {{ text-align: center; margin-bottom: 24px; }}
    .logo-area img {{ height: 60px; animation: float 3s ease-in-out infinite; }}
    @keyframes float {{
      0%, 100% {{ transform: translateY(0); }}
      50% {{ transform: translateY(-6px); }}
    }}
    h2 {{ text-align: center; color: #1e293b; margin-bottom: 6px; font-size: 22px; }}
    .sub {{ text-align: center; color: #64748b; font-size: 13px; margin-bottom: 22px; }}
    .input-group {{ position: relative; margin-bottom: 18px; }}
    .input-group input {{
      width: 100%; padding: 14px 44px 14px 14px;
      border: 2px solid #e2e8f0; border-radius: 10px;
      font-size: 15px; transition: all 0.3s; outline: none; background: #f8fafc;
    }}
    .input-group input:focus {{
      border-color: #2563eb; background: #fff;
      box-shadow: 0 0 0 4px rgba(37,99,235,0.15);
    }}
    .toggle-eye {{
      position: absolute; right: 14px; top: 50%;
      transform: translateY(-50%); cursor: pointer; font-size: 18px; user-select: none;
    }}
    button {{
      width: 100%; padding: 14px;
      background: linear-gradient(135deg, #dc2626, #16a34a);
      color: #fff; border: 0; border-radius: 10px;
      font-size: 15px; font-weight: bold; cursor: pointer;
      transition: all 0.3s; position: relative; overflow: hidden;
    }}
    button:hover {{ transform: translateY(-2px); box-shadow: 0 10px 25px rgba(220,38,38,0.4); }}
    button:active {{ transform: translateY(0); }}
    .err {{
      color: #dc2626; font-size: 13px; text-align: center;
      margin-bottom: 14px; padding: 8px; background: #fef2f2;
      border-radius: 8px; animation: shake 0.4s;
    }}
    @keyframes shake {{
      0%, 100% {{ transform: translateX(0); }}
      25% {{ transform: translateX(-6px); }}
      75% {{ transform: translateX(6px); }}
    }}
  </style>
</head>
<body>
  <div class="santa-scene">
    <div class="santa-sleigh">🎅🛷🦌🦌</div>
    <div class="santa-sleigh2">🎅🛷🦌</div>
  </div>
  <div id="snowContainer"></div>
  <div class="login-card">
    <div class="logo-area"><img src="/static/logo.png" alt="Logo"></div>
    <h2>Admin Login</h2>
    <div class="sub">🎄 Merry Christmas 🎄 Access Education Network</div>
    {'<div class="err">'+error+'</div>' if error else ''}
    <form method="POST">
      <div class="input-group">
        <input type="password" id="pw" name="password" placeholder="Password" required autofocus>
        <span class="toggle-eye" onclick="togglePw()">👁️</span>
      </div>
      <button type="submit">Login</button>
    </form>
    <p style="text-align:center;font-size:11px;color:#94a3b8;margin-top:16px;">Contact: {CONTACT}</p>
  </div>
  <script>
    function togglePw() {{
      const pw = document.getElementById('pw');
      pw.type = pw.type === 'password' ? 'text' : 'password';
    }}
    // Snow
    setInterval(function() {{
      const s = document.createElement('div');
      s.className = 'snow';
      s.innerHTML = '❄';
      s.style.left = Math.random() * 100 + 'vw';
      s.style.animationDuration = (Math.random() * 4 + 4) + 's';
      s.style.fontSize = (Math.random() * 15 + 10) + 'px';
      document.body.appendChild(s);
      setTimeout(() => s.remove(), 9000);
    }}, 500);
  </script>
</body>
</html>"""

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/")
@login_required
def index():
    conn = get_db()
    q = request.args.get("q", "").strip()
    if q:
        receipts = conn.execute("SELECT * FROM receipts WHERE student_name LIKE ? OR phone LIKE ? OR receipt_no LIKE ? ORDER BY id DESC", (f"%{q}%", f"%{q}%", f"%{q}%")).fetchall()
    else:
        receipts = conn.execute("SELECT * FROM receipts ORDER BY id DESC").fetchall()

    total_all = conn.execute("SELECT COALESCE(SUM(total_amount),0) FROM receipts").fetchone()[0]
    today = datetime.now().strftime("%Y-%m-%d")
    total_today = conn.execute("SELECT COALESCE(SUM(total_amount),0) FROM receipts WHERE date=?", (today,)).fetchone()[0]
    count_all = conn.execute("SELECT COUNT(*) FROM receipts").fetchone()[0]

    # Attendance stats
    total_att = conn.execute("SELECT COUNT(*) FROM attendance").fetchone()[0]
    present = conn.execute("SELECT COUNT(*) FROM attendance WHERE status='Present'").fetchone()[0]
    absent = conn.execute("SELECT COUNT(*) FROM attendance WHERE status='Absent'").fetchone()[0]
    late = conn.execute("SELECT COUNT(*) FROM attendance WHERE status='Late'").fetchone()[0]

    view_id = request.args.get("view")
    active = conn.execute("SELECT * FROM receipts WHERE id=?", (view_id,)).fetchone() if view_id else (receipts[0] if receipts else None)
    qr_student = None
    if active:
        host = request.host
        scheme = "https" if "onrender.com" in host else "http"
        student_url = f"{scheme}://{host}/student/{active['id']}"
        qr_student = make_qr(student_url)
    conn.close()
    device = session.get("device", "Unknown")
    ip = session.get("ip", "Unknown")
    login_time = session.get("login_time", "Unknown")
    return render_template("dashboard.html", receipts=receipts, active=active, qr_student=qr_student,
                           today=today, q=q, total_all=total_all, total_today=total_today, count_all=count_all,
                           total_att=total_att, present=present, absent=absent, late=late,
                           device=device, ip=ip, login_time=login_time, contact=CONTACT)

@app.route("/save", methods=["POST"])
@login_required
def save():
    f = request.form
    conn = get_db()
    rno = gen_receipt_no(conn)
    conn.execute("INSERT INTO receipts (date,student_name,phone,email,total_amount,payment_method,paid_by,received_by,receipt_no,created_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
        (f.get("date"),f.get("student_name"),f.get("phone"),f.get("email"),f.get("total_amount"),f.get("payment_method"),f.get("paid_by"),f.get("received_by"),rno,datetime.now().isoformat()))
    conn.commit(); sid = conn.execute("SELECT last_insert_rowid()").fetchone()[0]; conn.close()
    return redirect(url_for("index", view=sid))

@app.route("/edit/<int:rid>", methods=["GET", "POST"])
@login_required
def edit(rid):
    conn = get_db()
    r = conn.execute("SELECT * FROM receipts WHERE id=?", (rid,)).fetchone()
    if not r: conn.close(); abort(404)
    if request.method == "POST":
        f = request.form
        conn.execute("UPDATE receipts SET date=?, student_name=?, phone=?, email=?, total_amount=?, payment_method=?, paid_by=?, received_by=? WHERE id=?",
            (f.get("date"),f.get("student_name"),f.get("phone"),f.get("email"),f.get("total_amount"),f.get("payment_method"),f.get("paid_by"),f.get("received_by"),rid))
        conn.commit(); conn.close()
        return redirect(url_for("index", view=rid))
    conn.close()
    return render_template("edit.html", r=r)

@app.route("/delete/<int:rid>")
@login_required
def delete(rid):
    conn = get_db()
    conn.execute("DELETE FROM receipts WHERE id=?", (rid,))
    conn.commit(); conn.close()
    return redirect(url_for("index"))

@app.route("/export")
@login_required
def export_csv():
    conn = get_db()
    rows = conn.execute("SELECT * FROM receipts ORDER BY id DESC").fetchall()
    conn.close()
    def generate():
        yield "Receipt No,Date,Student Name,Phone,Email,Amount,Payment Method,Paid By,Received By\n"
        for r in rows:
            yield f"{r['receipt_no']},{r['date']},{r['student_name']},{r['phone']},{r['email']},{r['total_amount']},{r['payment_method']},{r['paid_by']},{r['received_by']}\n"
    return Response(generate(), mimetype="text/csv", headers={"Content-Disposition": "attachment;filename=receipts.csv"})

@app.route("/student/<int:sid>")
def student_view(sid):
    conn = get_db()
    student = conn.execute("SELECT * FROM receipts WHERE id=?", (sid,)).fetchone()
    att = conn.execute("SELECT * FROM attendance WHERE student_id=? ORDER BY date DESC", (sid,)).fetchall()
    conn.close()
    if not student: abort(404)
    att_rows = ""
    for a in att:
        color = "#16a34a" if a["status"] == "Present" else ("#dc2626" if a["status"] == "Absent" else "#f59e0b")
        att_rows += f"<tr><td>{a['date']}</td><td style='color:{color};font-weight:bold'>{a['status']}</td><td>{a['remark'] or '-'}</td></tr>"
    if not att_rows:
        att_rows = "<tr><td colspan='3' style='text-align:center;color:#64748b'>No attendance records yet.</td></tr>"
    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="icon" type="image/png" href="/static/logo.png">
<title>Student Dashboard — {student['student_name']}</title>
<style>
  body{{font-family:'Segoe UI',Arial;margin:0;background:#eef2f7}}
  .top{{background:linear-gradient(135deg,#1e293b,#7f1d3a);color:#fff;padding:20px;text-align:center;font-weight:bold;font-size:16px}}
  .container{{max-width:700px;margin:20px auto;padding:0 16px}}
  .card{{background:#fff;padding:24px;border-radius:14px;box-shadow:0 4px 18px rgba(0,0,0,.08);margin-bottom:18px;animation:fadeInUp .5s ease}}
  @keyframes fadeInUp{{from{{opacity:0;transform:translateY(20px)}}to{{opacity:1;transform:translateY(0)}}}}
  .info{{font-size:15px;line-height:1.8}}
  table{{width:100%;border-collapse:collapse;margin-top:14px;font-size:14px}}
  th,td{{border:1px solid #e2e8f0;padding:10px;text-align:left}}
  th{{background:#1e88e5;color:#fff}}
</style></head><body>
<div class="top">Access Education Network, Maharajgunj — Student Dashboard</div>
<div class="container">
  <div class="card">
    <h2>Student Info</h2>
    <div class="info">
      <b>Name:</b> {student['student_name']}<br>
      <b>Phone:</b> {student['phone']}<br>
      <b>Email:</b> {student['email']}<br>
      <b>Receipt No:</b> {student['receipt_no']}
    </div>
  </div>
  <div class="card">
    <h2>Attendance Sheet</h2>
    <table><tr><th>Date</th><th>Status</th><th>Remark</th></tr>{att_rows}</table>
  </div>
  <p style="text-align:center;font-size:12px;color:#64748b">Contact: {CONTACT}</p>
</div></body></html>"""

@app.route("/payment/<int:sid>")
def payment_view(sid):
    return student_view(sid)

@app.route("/attendance", methods=["GET", "POST"])
@login_required
def attendance_all():
    conn = get_db()
    if request.method == "POST":
        f = request.form
        conn.execute("INSERT INTO attendance (student_id,date,status,remark) VALUES (?,?,?,?)",
            (f.get("student_id"), f.get("date"), f.get("status"), f.get("remark")))
        conn.commit(); conn.close()
        return redirect(url_for("attendance_all"))
    students = conn.execute("SELECT * FROM receipts ORDER BY student_name").fetchall()
    records = conn.execute("""SELECT a.*, r.student_name FROM attendance a
        JOIN receipts r ON a.student_id = r.id ORDER BY a.date DESC, r.student_name""").fetchall()
    conn.close()
    student_opts = "".join([f"<option value='{s['id']}'>{s['student_name']} ({s['receipt_no']})</option>" for s in students])
    rows = ""
    for r in records:
        color = "#16a34a" if r["status"] == "Present" else ("#dc2626" if r["status"] == "Absent" else "#f59e0b")
        rows += f"<tr><td>{r['student_name']}</td><td>{r['date']}</td><td style='color:{color};font-weight:bold'>{r['status']}</td><td>{r['remark'] or '-'}</td><td><a href='/attendance/delete/{r['id']}' onclick=\"return confirm('Delete?')\" style='color:#dc2626'>Delete</a></td></tr>"
    if not rows:
        rows = "<tr><td colspan='5' style='text-align:center;color:#64748b'>No attendance records yet.</td></tr>"
    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="icon" type="image/png" href="/static/logo.png">
<title>Attendance Sheet — Admin</title>
<style>
  body{{font-family:'Segoe UI',Arial;margin:0;background:#eef2f7}}
  .navbar{{background:#1e293b;color:#fff;padding:12px 24px;display:flex;justify-content:space-between}}
  .navbar a{{color:#cbd5e1;text-decoration:none;font-weight:bold;margin-left:16px}}
  .container{{max-width:1000px;margin:24px auto;padding:0 16px}}
  .card{{background:#fff;padding:24px;border-radius:14px;box-shadow:0 4px 18px rgba(0,0,0,.08);margin-bottom:18px;animation:fadeInUp .5s ease}}
  @keyframes fadeInUp{{from{{opacity:0;transform:translateY(20px)}}to{{opacity:1;transform:translateY(0)}}}}
  h2{{margin-top:0}}
  table{{width:100%;border-collapse:collapse;margin-top:14px;font-size:14px}}
  th,td{{border:1px solid #e2e8f0;padding:10px;text-align:left}}
  th{{background:#1e293b;color:#fff}}
  tbody tr:hover{{background:#f1f5f9}}
  form{{display:flex;flex-wrap:wrap;gap:10px;margin-top:16px;padding:16px;background:#f8fafc;border-radius:10px}}
  input,select{{padding:8px;border:1px solid #cbd5e1;border-radius:6px}}
  button{{padding:10px 18px;background:#2563eb;color:#fff;border:0;border-radius:6px;cursor:pointer;font-weight:bold;transition:all .3s}}
  button:hover{{transform:translateY(-2px);box-shadow:0 6px 16px rgba(37,99,235,.35)}}
</style></head><body>
<div class="navbar">
  <b>Access Education Network — Attendance Sheet</b>
  <div><a href="/">Dashboard</a></div>
</div>
<div class="container">
  <div class="card">
    <h2>Add Attendance</h2>
    <form method="POST">
      <select name="student_id" required>{student_opts}</select>
      <input type="date" name="date" required>
      <select name="status"><option>Present</option><option>Absent</option><option>Late</option></select>
      <input type="text" name="remark" placeholder="Remark">
      <button type="submit">Add</button>
    </form>
  </div>
  <div class="card">
    <h2>Attendance Records</h2>
    <table>
      <tr><th>Student</th><th>Date</th><th>Status</th><th>Remark</th><th>Action</th></tr>
      {rows}
    </table>
  </div>
</div></body></html>"""

@app.route("/attendance/delete/<int:aid>")
@login_required
def attendance_delete(aid):
    conn = get_db()
    conn.execute("DELETE FROM attendance WHERE id=?", (aid,))
    conn.commit(); conn.close()
    return redirect(url_for("attendance_all"))

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)