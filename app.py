from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import re
import sqlite3
import os
import random
import string
from datetime import datetime, timedelta

app = Flask(__name__)
app.secret_key = 'your-secret-key-here'  # Change this in production

def get_db():
    db_path = os.path.join(os.path.dirname(__file__), "hospital_management.db")
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()
    
    # Create tables
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS departments (
            department_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            location TEXT NOT NULL
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS doctors (
            doctor_id INTEGER PRIMARY KEY AUTOINCREMENT,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            name TEXT NOT NULL,
            specialty TEXT NOT NULL,
            department_id INTEGER,
            phone TEXT,
            availability TEXT,
            consultation_fee REAL NOT NULL,
            FOREIGN KEY(department_id) REFERENCES departments(department_id)
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS patients (
            patient_id INTEGER PRIMARY KEY AUTOINCREMENT,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            dob TEXT NOT NULL,
            gender TEXT NOT NULL,
            phone TEXT NOT NULL,
            email TEXT NOT NULL,
            blood_type TEXT
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password_plain TEXT NOT NULL,
            role TEXT NOT NULL,
            patient_id INTEGER,
            is_active INTEGER NOT NULL DEFAULT 1,
            FOREIGN KEY(patient_id) REFERENCES patients(patient_id)
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS appointments (
            appointment_id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER NOT NULL,
            doctor_id INTEGER NOT NULL,
            appt_datetime TEXT NOT NULL,
            status TEXT NOT NULL,
            reason TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY(patient_id) REFERENCES patients(patient_id),
            FOREIGN KEY(doctor_id) REFERENCES doctors(doctor_id)
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS visits (
            visit_id INTEGER PRIMARY KEY AUTOINCREMENT,
            appointment_id INTEGER NOT NULL,
            visit_datetime TEXT NOT NULL,
            notes TEXT,
            diagnosis TEXT,
            FOREIGN KEY(appointment_id) REFERENCES appointments(appointment_id)
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS billing_claims (
            billing_id INTEGER PRIMARY KEY AUTOINCREMENT,
            visit_id INTEGER,
            appointment_id INTEGER,
            patient_id INTEGER NOT NULL,
            total_cost REAL NOT NULL,
            net_payable REAL NOT NULL,
            status TEXT NOT NULL,
            created_at TEXT NOT NULL,
            paid_at TEXT,
            FOREIGN KEY(visit_id) REFERENCES visits(visit_id),
            FOREIGN KEY(appointment_id) REFERENCES appointments(appointment_id),
            FOREIGN KEY(patient_id) REFERENCES patients(patient_id)
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS payments (
            payment_id INTEGER PRIMARY KEY AUTOINCREMENT,
            billing_id INTEGER NOT NULL,
            amount_paid REAL NOT NULL,
            payment_method TEXT NOT NULL,
            card_holder TEXT NOT NULL,
            card_last4 TEXT NOT NULL,
            reference_no TEXT NOT NULL,
            status TEXT NOT NULL,
            paid_at TEXT NOT NULL,
            FOREIGN KEY(billing_id) REFERENCES billing_claims(billing_id)
        )
    """)
    
    conn.commit()
    conn.close()

def insert_sample_data():
    conn = get_db()
    cursor = conn.cursor()
    
    # Departments
    if not cursor.execute("SELECT 1 FROM departments LIMIT 1").fetchone():
        departments = [
            ("Cardiology", "Block A"),
            ("Pediatrics", "Block B"),
            ("Orthopedics", "Block C"),
        ]
        cursor.executemany("INSERT INTO departments (name, location) VALUES (?, ?)", departments)
    
    # Doctors
    if not cursor.execute("SELECT 1 FROM doctors LIMIT 1").fetchone():
        cardiology_id = cursor.execute("SELECT department_id FROM departments WHERE name = ?", ("Cardiology",)).fetchone()["department_id"]
        pediatrics_id = cursor.execute("SELECT department_id FROM departments WHERE name = ?", ("Pediatrics",)).fetchone()["department_id"]
        orthopedics_id = cursor.execute("SELECT department_id FROM departments WHERE name = ?", ("Orthopedics",)).fetchone()["department_id"]
        
        doctors = [
            ("Amina", "Khan", "Dr. Amina Khan", "Cardiology", cardiology_id, "+973 398123456", "Weekdays", 120.00),
            ("Hassan", "Ali", "Dr. Hassan Ali", "Pediatrics", pediatrics_id, "+973 398654321", "Weekdays", 95.00),
            ("Mona", "Ibrahim", "Dr. Mona Ibrahim", "Orthopedics", orthopedics_id, "+973 398987654", "Weekdays", 110.00),
        ]
        cursor.executemany("INSERT INTO doctors (first_name, last_name, name, specialty, department_id, phone, availability, consultation_fee) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", doctors)
    
    # Sample patients
    if not cursor.execute("SELECT 1 FROM patients LIMIT 1").fetchone():
        sample_patients = [
            ("Mohammed", "Al-Haddad", "1987-02-11", "M", random_bahrain_phone(), "mohammed.alhaddad@example.com", "O+"),
            ("Layla", "Al-Mansoori", "1990-07-22", "F", random_bahrain_phone(), "layla.almansoori@example.com", "A+"),
            ("Omar", "Al-Faraj", "1985-11-30", "M", random_bahrain_phone(), "omar.alfaraj@example.com", "B+"),
            ("Sara", "Al-Najjar", "1994-04-15", "F", random_bahrain_phone(), "sara.alnajjar@example.com", "AB+"),
        ]
        
        cursor.executemany("INSERT INTO patients (first_name, last_name, dob, gender, phone, email, blood_type) VALUES (?, ?, ?, ?, ?, ?, ?)", sample_patients)
    
    # Admin user
    if not cursor.execute("SELECT 1 FROM users WHERE role = 'ADMIN' LIMIT 1").fetchone():
        cursor.execute("INSERT OR IGNORE INTO users (username, password_plain, role, patient_id, is_active) VALUES (?, ?, ?, ?, 1)", ("admin1", "admin123", "ADMIN", None))
    
    # Patient accounts
    if not cursor.execute("SELECT 1 FROM users WHERE role = 'PATIENT' LIMIT 1").fetchone():
        patient_accounts = [
            ("mohammed.alhaddad@example.com", "mohammed", "mohammed123"),
            ("layla.almansoori@example.com", "layla", "layla123"),
            ("omar.alfaraj@example.com", "omar", "omar123"),
            ("sara.alnajjar@example.com", "sara", "sara123"),
        ]
        
        for email, username, password in patient_accounts:
            patient = cursor.execute("SELECT patient_id FROM patients WHERE email = ?", (email,)).fetchone()
            if patient:
                cursor.execute("INSERT INTO users (username, password_plain, role, patient_id, is_active) VALUES (?, ?, ?, ?, 1)", (username, password, "PATIENT", patient["patient_id"]))
    
    # Sample appointments
    if not cursor.execute("SELECT 1 FROM appointments LIMIT 1").fetchone():
        doctor_map = {row["specialty"]: row["doctor_id"] for row in cursor.execute("SELECT doctor_id, specialty FROM doctors").fetchall()}
        sample_appointments = [
            ("mohammed.alhaddad@example.com", "Cardiology", datetime.now() - timedelta(days=10), "Completed", "Routine follow-up"),
            ("layla.almansoori@example.com", "Pediatrics", datetime.now() - timedelta(days=8), "Completed", "Child wellness"),
            ("omar.alfaraj@example.com", "Orthopedics", datetime.now() - timedelta(days=6), "Completed", "Knee pain consultation"),
            ("sara.alnajjar@example.com", "Cardiology", datetime.now() - timedelta(days=4), "Completed", "Blood pressure check"),
        ]
        
        for email, specialty, appt_date, status, reason in sample_appointments:
            patient = cursor.execute("SELECT patient_id, first_name, last_name FROM patients WHERE email = ?", (email,)).fetchone()
            doctor_id = doctor_map.get(specialty)
            if patient and doctor_id:
                appt_datetime = appt_date.strftime("%Y-%m-%d %H:%M")
                cursor.execute("INSERT INTO appointments (patient_id, doctor_id, appt_datetime, status, reason, created_at) VALUES (?, ?, ?, ?, ?, ?)", (patient["patient_id"], doctor_id, appt_datetime, status, reason, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
                
                appointment_id = cursor.lastrowid
                fee = cursor.execute("SELECT consultation_fee FROM doctors WHERE doctor_id = ?", (doctor_id,)).fetchone()["consultation_fee"]
                paid_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                cursor.execute("INSERT INTO billing_claims (appointment_id, patient_id, total_cost, net_payable, status, created_at, paid_at) VALUES (?, ?, ?, ?, ?, ?, ?)", (appointment_id, patient["patient_id"], fee, fee, "Paid", paid_at, paid_at))
                
                card_last4 = "".join(random.choice("0123456789") for _ in range(4))
                cursor.execute("INSERT INTO payments (billing_id, amount_paid, payment_method, card_holder, card_last4, reference_no, status, paid_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (cursor.lastrowid, fee, "Credit Card", f"{patient['first_name']} {patient['last_name']}", card_last4, generate_reference(), "Paid", paid_at))
    
    conn.commit()
    conn.close()

def generate_reference():
    prefix = "HC"
    token = "".join(random.choices(string.ascii_uppercase + string.digits, k=8))
    return f"{prefix}-{token}"

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/login/<role>', methods=['GET', 'POST'])
def login(role):
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password'].strip()
        
        if not username or not password:
            flash('Please enter username and password.', 'error')
            return redirect(url_for('login', role=role))
        
        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE username = ? AND password_plain = ? AND role = ? AND is_active = 1", (username, password, role.upper())).fetchone()
        conn.close()
        
        if user:
            session['user_id'] = user['user_id']
            session['role'] = user['role']
            session['username'] = user['username']
            if user['role'] == 'PATIENT':
                session['patient_id'] = user['patient_id']
            
            if role.upper() == 'ADMIN':
                return redirect(url_for('admin_dashboard'))
            else:
                return redirect(url_for('patient_dashboard'))
        else:
            flash('Invalid credentials.', 'error')
            return redirect(url_for('login', role=role))
    
    return render_template('login.html', role=role)

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        first_name = request.form['first_name'].strip()
        last_name = request.form['last_name'].strip()
        gender = request.form['gender'].strip()
        dob = request.form['dob'].strip()
        phone = request.form['phone'].strip()
        email = request.form['email'].strip()
        username = request.form['username'].strip()
        password = request.form['password'].strip()
        
        if not all([first_name, last_name, gender, dob, phone, email, username, password]):
            flash('All fields are required.', 'error')
            return redirect(url_for('signup'))
        
        if gender not in ('Male', 'Female'):
            flash('Please select Male or Female.', 'error')
            return redirect(url_for('signup'))
        
        if not re.fullmatch(r"\+(973|974|965|966|968|971)\s?[0-9]{6,10}", phone):
            flash('Please enter a valid Gulf phone number like +97312345678 or +966512345678.', 'error')
            return redirect(url_for('signup'))
        
        try:
            datetime.strptime(dob, "%Y-%m-%d")
        except ValueError:
            flash('Please enter Date of Birth in YYYY-MM-DD format.', 'error')
            return redirect(url_for('signup'))
        
        conn = get_db()
        if conn.execute("SELECT 1 FROM users WHERE username = ?", (username,)).fetchone():
            conn.close()
            flash('Username already exists. Please choose another.', 'error')
            return redirect(url_for('signup'))
        
        gender_value = "M" if gender == "Male" else "F"
        
        conn.execute("INSERT INTO patients (first_name, last_name, dob, gender, phone, email, blood_type) VALUES (?, ?, ?, ?, ?, ?, ?)", (first_name, last_name, dob, gender_value, phone, email, "Unknown"))
        patient_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
        
        conn.execute("INSERT INTO users (username, password_plain, role, patient_id, is_active) VALUES (?, ?, ?, ?, 1)", (username, password, "PATIENT", patient_id))
        
        conn.commit()
        conn.close()
        
        flash('Account created successfully. You can now log in and book an appointment.', 'success')
        return redirect(url_for('index'))
    
    return render_template('signup.html')

@app.route('/admin/dashboard')
def admin_dashboard():
    if 'user_id' not in session or session.get('role') != 'ADMIN':
        return redirect(url_for('index'))
    
    return render_template('admin_dashboard.html')

@app.route('/admin/patients')
def admin_patients():
    if 'user_id' not in session or session.get('role') != 'ADMIN':
        return redirect(url_for('index'))
    
    conn = get_db()
    patients = conn.execute("""
        SELECT patient_id, first_name, last_name, gender, phone, email
        FROM patients
        ORDER BY patient_id
    """).fetchall()
    conn.close()
    
    return render_template('admin_patients.html', patients=patients)

@app.route('/admin/appointments')
def admin_appointments():
    if 'user_id' not in session or session.get('role') != 'ADMIN':
        return redirect(url_for('index'))
    
    conn = get_db()
    appointments = conn.execute("""
        SELECT a.appointment_id, a.patient_id, p.first_name || ' ' || p.last_name AS patient_name,
               d.name AS doctor_name, a.appt_datetime, a.status, a.reason
        FROM appointments a
        JOIN patients p ON a.patient_id = p.patient_id
        JOIN doctors d ON a.doctor_id = d.doctor_id
        ORDER BY a.appt_datetime DESC
    """).fetchall()
    conn.close()
    
    return render_template('admin_appointments.html', appointments=appointments)

@app.route('/admin/bills')
def admin_bills():
    if 'user_id' not in session or session.get('role') != 'ADMIN':
        return redirect(url_for('index'))
    
    conn = get_db()
    bills = conn.execute("""
        SELECT b.billing_id, p.first_name || ' ' || p.last_name AS patient_name,
               b.total_cost, b.net_payable, b.status, b.created_at
        FROM billing_claims b
        JOIN patients p ON b.patient_id = p.patient_id
        ORDER BY b.created_at DESC
    """).fetchall()
    conn.close()
    
    return render_template('admin_bills.html', bills=bills)

@app.route('/admin/mark_paid/<int:bill_id>', methods=['POST'])
def admin_mark_paid(bill_id):
    if 'user_id' not in session or session.get('role') != 'ADMIN':
        return redirect(url_for('index'))
    
    conn = get_db()
    bill = conn.execute("SELECT status FROM billing_claims WHERE billing_id = ?", (bill_id,)).fetchone()
    
    if bill and bill['status'] != 'Paid':
        paid_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        conn.execute("UPDATE billing_claims SET status = 'Paid', paid_at = ? WHERE billing_id = ?", (paid_at, bill_id))
        conn.execute("INSERT INTO payments (billing_id, amount_paid, payment_method, card_holder, card_last4, reference_no, status, paid_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (bill_id, 0.0, "Admin Update", "Admin", "0000", generate_reference(), "Paid", paid_at))
        conn.commit()
    
    conn.close()
    return redirect(url_for('admin_bills'))

@app.route('/patient/dashboard')
def patient_dashboard():
    if 'user_id' not in session or session.get('role') != 'PATIENT':
        return redirect(url_for('index'))
    
    return render_template('patient_dashboard.html')

@app.route('/patient/profile')
def patient_profile():
    if 'user_id' not in session or session.get('role') != 'PATIENT':
        return redirect(url_for('index'))
    
    conn = get_db()
    patient = conn.execute("SELECT first_name, last_name, dob, gender, phone, email FROM patients WHERE patient_id = ?", (session['patient_id'],)).fetchone()
    conn.close()
    
    return render_template('patient_profile.html', patient=patient)

@app.route('/patient/appointments')
def patient_appointments():
    if 'user_id' not in session or session.get('role') != 'PATIENT':
        return redirect(url_for('index'))
    
    conn = get_db()
    appointments = conn.execute("""
        SELECT a.appointment_id, d.name AS doctor_name, a.appt_datetime, a.status, a.reason
        FROM appointments a
        JOIN doctors d ON a.doctor_id = d.doctor_id
        WHERE a.patient_id = ?
        ORDER BY a.appt_datetime DESC
    """, (session['patient_id'],)).fetchall()
    conn.close()
    
    return render_template('patient_appointments.html', appointments=appointments)

@app.route('/patient/book', methods=['GET', 'POST'])
def book_appointment():
    if 'user_id' not in session or session.get('role') != 'PATIENT':
        return redirect(url_for('index'))
    
    conn = get_db()
    
    if request.method == 'POST':
        doctor_id = request.form.get('doctor_id')
        day = request.form.get('day')
        time_slot = request.form.get('time_slot')
        reason = request.form.get('reason').strip()
        
        if not all([doctor_id, day, time_slot, reason]):
            flash('Please complete all booking fields.', 'error')
            return redirect(url_for('book_appointment'))
        
        appt_datetime = f"{day} {time_slot}"
        
        # Check if slot is available
        existing = conn.execute("SELECT 1 FROM appointments WHERE doctor_id = ? AND appt_datetime = ?", (doctor_id, appt_datetime)).fetchone()
        if existing:
            flash('This slot is already booked.', 'error')
            return redirect(url_for('book_appointment'))
        
        # Create appointment
        conn.execute("INSERT INTO appointments (patient_id, doctor_id, appt_datetime, status, reason, created_at) VALUES (?, ?, ?, ?, ?, ?)", (session['patient_id'], doctor_id, appt_datetime, "Scheduled", reason, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
        appointment_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
        
        # Create billing
        fee = conn.execute("SELECT consultation_fee FROM doctors WHERE doctor_id = ?", (doctor_id,)).fetchone()['consultation_fee']
        conn.execute("INSERT INTO billing_claims (appointment_id, patient_id, total_cost, net_payable, status, created_at) VALUES (?, ?, ?, ?, ?, ?)", (appointment_id, session['patient_id'], fee, fee, "Pending", datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
        
        conn.commit()
        flash('Appointment booked successfully.', 'success')
        return redirect(url_for('patient_appointments'))
    
    # GET request - show booking form
    doctors = conn.execute("SELECT doctor_id, name, specialty, consultation_fee FROM doctors ORDER BY name").fetchall()
    days = [(datetime.now() + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(1, 15)]
    conn.close()
    
    return render_template('book_appointment.html', doctors=doctors, days=days)

@app.route('/api/available_slots')
def available_slots():
    doctor_id = request.args.get('doctor_id')
    day = request.args.get('day')
    
    if not doctor_id or not day:
        return jsonify([])
    
    conn = get_db()
    all_slots = ["09:00", "10:00", "11:00", "12:00", "13:00", "14:00", "15:00"]
    booked = conn.execute("SELECT appt_datetime FROM appointments WHERE doctor_id = ? AND substr(appt_datetime, 1, 10) = ?", (doctor_id, day)).fetchall()
    booked_times = [datetime.strptime(row['appt_datetime'], "%Y-%m-%d %H:%M").strftime("%H:%M") for row in booked]
    conn.close()
    
    available = [slot for slot in all_slots if slot not in booked_times]
    return jsonify(available)

@app.route('/patient/bills')
def patient_bills():
    if 'user_id' not in session or session.get('role') != 'PATIENT':
        return redirect(url_for('index'))
    
    conn = get_db()
    bills = conn.execute("""
        SELECT b.billing_id,
               COALESCE(v.visit_datetime, appt.appt_datetime) AS visit_date,
               d.name AS doctor_name,
               b.total_cost,
               b.net_payable,
               b.status
        FROM billing_claims b
        LEFT JOIN visits v ON b.visit_id = v.visit_id
        LEFT JOIN appointments appt ON COALESCE(b.appointment_id, v.appointment_id) = appt.appointment_id
        LEFT JOIN doctors d ON appt.doctor_id = d.doctor_id
        WHERE b.patient_id = ?
        ORDER BY b.created_at DESC
    """, (session['patient_id'],)).fetchall()
    conn.close()
    
    return render_template('patient_bills.html', bills=bills)

@app.route('/patient/pay/<int:bill_id>', methods=['GET', 'POST'])
def pay_bill(bill_id):
    if 'user_id' not in session or session.get('role') != 'PATIENT':
        return redirect(url_for('index'))
    
    conn = get_db()
    bill = conn.execute("SELECT * FROM billing_claims WHERE billing_id = ? AND patient_id = ?", (bill_id, session['patient_id'])).fetchone()
    conn.close()
    
    if not bill:
        flash('Bill not found.', 'error')
        return redirect(url_for('patient_bills'))
    
    if bill['status'] == 'Paid':
        flash('This bill is already paid.', 'info')
        return redirect(url_for('patient_bills'))
    
    if request.method == 'POST':
        payment_method = request.form.get('payment_method')
        card_holder = request.form.get('card_holder').strip()
        card_number = request.form.get('card_number').strip()
        expiry = request.form.get('expiry').strip()
        cvv = request.form.get('cvv').strip()
        
        if not all([payment_method, card_holder, card_number, expiry, cvv]):
            flash('All fields are required for payment.', 'error')
            return redirect(url_for('pay_bill', bill_id=bill_id))
        
        if len(card_number) < 12:
            flash('Enter a valid card number.', 'error')
            return redirect(url_for('pay_bill', bill_id=bill_id))
        
        if len(cvv) < 3:
            flash('Enter a valid CVV.', 'error')
            return redirect(url_for('pay_bill', bill_id=bill_id))
        
        # Process payment
        last4 = card_number[-4:]
        reference_no = generate_reference()
        paid_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        conn = get_db()
        conn.execute("INSERT INTO payments (billing_id, amount_paid, payment_method, card_holder, card_last4, reference_no, status, paid_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (bill_id, bill['net_payable'], payment_method, card_holder, last4, reference_no, "Paid", paid_at))
        conn.execute("UPDATE billing_claims SET status = 'Paid', paid_at = ? WHERE billing_id = ?", (paid_at, bill_id))
        conn.commit()
        conn.close()
        
        flash('Payment successful!', 'success')
        return redirect(url_for('payment_receipt', billing_id=bill_id, amount=bill['net_payable'], method=payment_method, holder=card_holder, last4=last4, ref=reference_no, date=paid_at))
    
    return render_template('pay_bill.html', bill=bill)

@app.route('/payment_receipt')
def payment_receipt():
    if 'user_id' not in session or session.get('role') != 'PATIENT':
        return redirect(url_for('index'))
    
    billing_id = request.args.get('billing_id')
    amount = request.args.get('amount')
    method = request.args.get('method')
    holder = request.args.get('holder')
    last4 = request.args.get('last4')
    ref = request.args.get('ref')
    date = request.args.get('date')
    
    try:
        amount = float(amount) if amount is not None else 0.0
    except (ValueError, TypeError):
        amount = 0.0
    
    return render_template('payment_receipt.html', 
                         billing_id=billing_id, 
                         amount=amount, 
                         method=method, 
                         holder=holder, 
                         last4=last4, 
                         ref=ref, 
                         date=date)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

if __name__ == '__main__':
    init_db()
    insert_sample_data()
    app.run(debug=True)