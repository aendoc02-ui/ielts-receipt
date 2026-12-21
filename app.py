import sqlite3, qrcode, io, base64, socket
from qrcode.constants import ERROR_CORRECT_M
from datetime import datetime
from flask import Flask, request, redirect, url_for, abort, render_template, Response, session

app = Flask(__name__, static_folder=r"C:\Users\DELL\static", static_url_path="/static")
app.secret_key = "access_education_secret_key_2026"
DB = "receipts.db"
ADMIN_PASS = "admin123"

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
    conn.commit(); conn.close()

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
            return redirect(url_for("index"))
        error = "Galat password!"
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Admin Login</title>
    <style>body{{font-family:Arial;background:#eef2f7;display:flex;align-items:center;justify-content:center;height:100vh;margin:0}}
    .box{{background:#fff;padding:30px;border-radius:12px;box-shadow:0 2px 12px rgba(0,0,0,.1);width:320px}}
    input{{width:100%;padding:10px;margin-top:8px;box-sizing:border-box}}button{{width:100%;margin-top:14px;padding:10px;background:#2563eb;color:#fff;border:0;border-radius:6px;cursor:pointer}}
    .err{{color:red;margin-top:8px}}</style></head><body>
    <div class="box"><h2>Admin Login</h2><form method="POST">
    <label>Password</label><input type="password" name="password" required>
    <button type="submit">Login</button></form>{'<div class="err">'+error+'</div>' if error else ''}</div></body></html>"""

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

    view_id = request.args.get("view")
    active = conn.execute("SELECT * FROM receipts WHERE id=?", (view_id,)).fetchone() if view_id else (receipts[0] if receipts else None)
    qr_student = None
    if active:
        student_url = f"http://{LOCAL_IP}:5000/payment/{active['id']}"
        qr_student = make_qr(student_url)
    conn.close()
    return render_template("dashboard.html", receipts=receipts, active=active, qr_student=qr_student,
                           today=today, q=q, total_all=total_all, total_today=total_today, count_all=count_all)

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

@app.route("/payment/<int:sid>")
def payment_view(sid):
    conn = get_db()
    r = conn.execute("SELECT * FROM receipts WHERE id=?", (sid,)).fetchone()
    conn.close()
    if not r: abort(404)
    return render_template("payment.html", r=r)

if __name__ == "__main__":
    init_db()
    import os
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)