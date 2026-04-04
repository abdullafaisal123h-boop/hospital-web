import os
import random
import sqlite3
import string
import tkinter as tk
from datetime import datetime, timedelta
from tkinter import filedialog, messagebox, ttk


class HospitalApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Horizon Care")
        self.root.geometry("1280x760")
        self.root.configure(background="#eef3ff")
        self.root.resizable(False, False)

        self.colors = {
            "page_bg": "#eaf4ff",
            "card_bg": "#ffffff",
            "title_fg": "#1b2c61",
            "subtitle_fg": "#4c5d8f",
            "text_fg": "#333333",
            "button_bg": "#3366ff",
            "button_hover": "#2549d6",
            "button_fg": "#ffffff",
            "border": "#d7e2ff",
            "panel_bg": "#f4f7ff",
            "accent_primary": "#84b7ff",
            "accent_secondary": "#76e2ff",
            "accent_tertiary": "#ffd18d",
            "accent_light": "#dbe9ff",
        }

        self.font_title = ("Segoe UI", 36, "bold")
        self.font_subtitle = ("Segoe UI", 18)
        self.font_text = ("Segoe UI", 12)
        self.font_input = ("Segoe UI", 12, "bold")
        self.font_button = ("Segoe UI", 13, "bold")
        self.font_label = ("Segoe UI", 12)

        self.connect_db()
        self.init_db()
        self.insert_sample_data()
        self.setup_styles()
        self.build_home()

    def connect_db(self) -> None:
        database_path = os.path.join(os.path.dirname(__file__), "hospital_management.db")
        self.conn = sqlite3.connect(database_path)
        self.conn.row_factory = sqlite3.Row
        self.cursor = self.conn.cursor()
        self.cursor.execute("PRAGMA foreign_keys = ON")
        self.conn.commit()

    def init_db(self) -> None:
        self.cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS departments (
                department_id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                location TEXT NOT NULL
            )
            """
        )
        self.cursor.execute(
            """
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
            """
        )
        self.cursor.execute(
            """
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
            """
        )
        self.cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password_plain TEXT NOT NULL,
                role TEXT NOT NULL,
                patient_id INTEGER,
                is_active INTEGER NOT NULL DEFAULT 1,
                FOREIGN KEY(patient_id) REFERENCES patients(patient_id)
            )
            """
        )
        self.cursor.execute(
            """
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
            """
        )
        self.cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS visits (
                visit_id INTEGER PRIMARY KEY AUTOINCREMENT,
                appointment_id INTEGER NOT NULL,
                visit_datetime TEXT NOT NULL,
                notes TEXT,
                diagnosis TEXT,
                FOREIGN KEY(appointment_id) REFERENCES appointments(appointment_id)
            )
            """
        )
        self.cursor.execute(
            """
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
            """
        )
        self.cursor.execute(
            """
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
            """
        )
        self.conn.commit()
        self.ensure_billing_schema()

    def ensure_billing_schema(self) -> None:
        self.cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='billing_claims'")
        if not self.cursor.fetchone():
            return

        columns = [row["name"] for row in self.fetchall("PRAGMA table_info(billing_claims)")]
        need_rebuild = "appointment_id" not in columns
        if need_rebuild:
            self.cursor.execute("PRAGMA foreign_keys=off")
            self.cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS billing_claims_new (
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
                """
            )
            self.cursor.execute(
                "INSERT INTO billing_claims_new (billing_id, visit_id, patient_id, total_cost, net_payable, status, created_at, paid_at) "
                "SELECT billing_id, visit_id, patient_id, total_cost, net_payable, status, created_at, paid_at FROM billing_claims"
            )
            self.cursor.execute("DROP TABLE billing_claims")
            self.cursor.execute("ALTER TABLE billing_claims_new RENAME TO billing_claims")
            self.cursor.execute("PRAGMA foreign_keys=on")
            self.conn.commit()

    def insert_sample_data(self) -> None:
        if not self.fetchone("SELECT 1 FROM departments LIMIT 1"):
            departments = [
                ("Cardiology", "Block A"),
                ("Pediatrics", "Block B"),
                ("Orthopedics", "Block C"),
            ]
            self.cursor.executemany(
                "INSERT INTO departments (name, location) VALUES (?, ?)", departments
            )

        if not self.fetchone("SELECT 1 FROM doctors LIMIT 1"):
            cardiology_id = self.fetchone("SELECT department_id FROM departments WHERE name = ?", ("Cardiology",))["department_id"]
            pediatrics_id = self.fetchone("SELECT department_id FROM departments WHERE name = ?", ("Pediatrics",))["department_id"]
            orthopedics_id = self.fetchone("SELECT department_id FROM departments WHERE name = ?", ("Orthopedics",))["department_id"]
            doctors = [
                ("Amina", "Khan", "Dr. Amina Khan", "Cardiology", cardiology_id, "+973 398123456", "Weekdays", 120.00),
                ("Hassan", "Ali", "Dr. Hassan Ali", "Pediatrics", pediatrics_id, "+973 398654321", "Weekdays", 95.00),
                ("Mona", "Ibrahim", "Dr. Mona Ibrahim", "Orthopedics", orthopedics_id, "+973 398987654", "Weekdays", 110.00),
            ]
            self.cursor.executemany(
                "INSERT INTO doctors (first_name, last_name, name, specialty, department_id, phone, availability, consultation_fee) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                doctors,
            )

        def random_bahrain_phone() -> str:
            return "+973 3" + "".join(random.choice("0123456789") for _ in range(7))

        sample_patients = [
            ("Mohammed", "Al-Haddad", "1987-02-11", "M", random_bahrain_phone(), "mohammed.alhaddad@example.com", "O+"),
            ("Layla", "Al-Mansoori", "1990-07-22", "F", random_bahrain_phone(), "layla.almansoori@example.com", "A+"),
            ("Omar", "Al-Faraj", "1985-11-30", "M", random_bahrain_phone(), "omar.alfaraj@example.com", "B+"),
            ("Sara", "Al-Najjar", "1994-04-15", "F", random_bahrain_phone(), "sara.alnajjar@example.com", "AB+"),
        ]
        for patient in sample_patients:
            if not self.fetchone("SELECT 1 FROM patients WHERE email = ?", (patient[5],)):
                self.cursor.execute(
                    "INSERT INTO patients (first_name, last_name, dob, gender, phone, email, blood_type) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    patient,
                )

        if not self.fetchone("SELECT 1 FROM users WHERE role = 'ADMIN' LIMIT 1"):
            self.cursor.execute(
                "INSERT OR IGNORE INTO users (username, password_plain, role, patient_id, is_active) VALUES (?, ?, ?, ?, 1)",
                ("admin1", "admin123", "ADMIN", None),
            )

        patient_accounts = [
            ("mohammed.alhaddad@example.com", "mohammed", "mohammed123"),
            ("layla.almansoori@example.com", "layla", "layla123"),
            ("omar.alfaraj@example.com", "omar", "omar123"),
            ("sara.alnajjar@example.com", "sara", "sara123"),
        ]
        for email, username, password in patient_accounts:
            patient = self.fetchone("SELECT patient_id FROM patients WHERE email = ?", (email,))
            if patient and not self.fetchone("SELECT 1 FROM users WHERE username = ?", (username,)):
                self.cursor.execute(
                    "INSERT INTO users (username, password_plain, role, patient_id, is_active) VALUES (?, ?, ?, ?, 1)",
                    (username, password, "PATIENT", patient["patient_id"]),
                )

        doctor_map = {row["specialty"]: row["doctor_id"] for row in self.fetchall("SELECT doctor_id, specialty FROM doctors")}
        sample_appointments = [
            ("mohammed.alhaddad@example.com", "Cardiology", datetime.now() - timedelta(days=10), "Completed", "Routine follow-up"),
            ("layla.almansoori@example.com", "Pediatrics", datetime.now() - timedelta(days=8), "Completed", "Child wellness"),
            ("omar.alfaraj@example.com", "Orthopedics", datetime.now() - timedelta(days=6), "Completed", "Knee pain consultation"),
            ("sara.alnajjar@example.com", "Cardiology", datetime.now() - timedelta(days=4), "Completed", "Blood pressure check"),
        ]
        for email, specialty, appt_date, status, reason in sample_appointments:
            patient = self.fetchone("SELECT patient_id, first_name, last_name FROM patients WHERE email = ?", (email,))
            doctor_id = doctor_map.get(specialty)
            if not patient or not doctor_id:
                continue
            if self.fetchone("SELECT 1 FROM appointments WHERE patient_id = ? AND appt_datetime = ?", (patient["patient_id"], appt_date.strftime("%Y-%m-%d %H:%M"))):
                continue
            appt_datetime = appt_date.strftime("%Y-%m-%d %H:%M")
            self.cursor.execute(
                "INSERT INTO appointments (patient_id, doctor_id, appt_datetime, status, reason, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (
                    patient["patient_id"],
                    doctor_id,
                    appt_datetime,
                    status,
                    reason,
                    datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                ),
            )
            appointment_id = self.cursor.lastrowid
            fee = self.fetchone("SELECT consultation_fee FROM doctors WHERE doctor_id = ?", (doctor_id,))["consultation_fee"]
            paid_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            self.cursor.execute(
                "INSERT INTO billing_claims (appointment_id, patient_id, total_cost, net_payable, status, created_at, paid_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (appointment_id, patient["patient_id"], fee, fee, "Paid", paid_at, paid_at),
            )
            billing_id = self.cursor.lastrowid
            card_last4 = "".join(random.choice("0123456789") for _ in range(4))
            self.cursor.execute(
                "INSERT INTO payments (billing_id, amount_paid, payment_method, card_holder, card_last4, reference_no, status, paid_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    billing_id,
                    fee,
                    "Credit Card",
                    f"{patient['first_name']} {patient['last_name']}",
                    card_last4,
                    self.generate_reference(),
                    "Paid",
                    paid_at,
                ),
            )

        self.conn.commit()

    def remove_default_demo_patients(self) -> None:
        sample_emails = ["ahmed@example.com", "fatima@example.com", "omar@example.com", "sara@example.com"]
        rows = self.fetchall(
            "SELECT patient_id FROM patients WHERE email IN (?, ?, ?, ?)",
            tuple(sample_emails),
        )
        if not rows:
            return

        for row in rows:
            patient_id = row["patient_id"]
            billing_rows = self.fetchall(
                "SELECT billing_id FROM billing_claims WHERE patient_id = ?",
                (patient_id,),
            )
            for billing_row in billing_rows:
                self.cursor.execute(
                    "DELETE FROM payments WHERE billing_id = ?",
                    (billing_row["billing_id"],),
                )
            self.cursor.execute(
                "DELETE FROM billing_claims WHERE patient_id = ?",
                (patient_id,),
            )
            self.cursor.execute(
                "DELETE FROM appointments WHERE patient_id = ?",
                (patient_id,),
            )
            self.cursor.execute(
                "DELETE FROM users WHERE patient_id = ?",
                (patient_id,),
            )
            self.cursor.execute(
                "DELETE FROM patients WHERE patient_id = ?",
                (patient_id,),
            )
        self.conn.commit()

    def setup_styles(self) -> None:
        self.style = ttk.Style(self.root)
        self.style.theme_use("clam")
        self.style.configure(
            "Card.TFrame",
            background=self.colors["card_bg"],
            relief="flat",
            borderwidth=0,
        )
        self.style.configure(
            "Panel.TFrame",
            background=self.colors["panel_bg"],
            relief="flat",
            borderwidth=0,
        )
        self.style.configure(
            "Title.TLabel",
            background=self.colors["card_bg"],
            foreground=self.colors["title_fg"],
            font=self.font_title,
        )
        self.style.configure(
            "Subtitle.TLabel",
            background=self.colors["card_bg"],
            foreground=self.colors["subtitle_fg"],
            font=self.font_subtitle,
        )
        self.style.configure(
            "Accent.TLabel",
            background=self.colors["card_bg"],
            foreground=self.colors["button_bg"],
            font=("Segoe UI", 12, "bold"),
        )
        self.style.configure(
            "Signup.TCombobox",
            fieldbackground="#ffffff",
            background="#ffffff",
            foreground=self.colors["text_fg"],
            padding=4,
        )
        self.style.configure(
            "Section.TLabel",
            background=self.colors["panel_bg"],
            foreground=self.colors["text_fg"],
            font=self.font_subtitle,
        )
        self.style.configure(
            "TNotebook",
            background=self.colors["page_bg"],
            tabmargins=[10, 10, 10, 0],
        )
        self.style.configure(
            "TNotebook.Tab",
            background=self.colors["card_bg"],
            foreground=self.colors["text_fg"],
            font=self.font_label,
            padding=[12, 8],
        )
        self.style.map(
            "TNotebook.Tab",
            background=[("selected", self.colors["button_bg"])],
            foreground=[("selected", self.colors["button_fg"])],
        )

    def build_home(self) -> None:
        self.clear_root()
        self.root.configure(background=self.colors["page_bg"])

        background_canvas = tk.Canvas(self.root, bg=self.colors["page_bg"], highlightthickness=0)
        background_canvas.place(relx=0, rely=0, relwidth=1, relheight=1)
        background_canvas.lower("all")
        background_canvas.create_oval(80, 50, 260, 230, fill=self.colors["accent_primary"], outline="")
        background_canvas.create_oval(930, 70, 1130, 270, fill=self.colors["accent_secondary"], outline="")
        background_canvas.create_oval(520, 520, 700, 700, fill=self.colors["accent_tertiary"], outline="")
        background_canvas.create_polygon(450, 60, 520, 10, 590, 60, 620, 50, 550, 0, 480, 50, fill=self.colors["button_bg"], outline="")

        hero_frame = ttk.Frame(self.root, style="Card.TFrame")
        hero_frame.place(relx=0.5, rely=0.5, anchor="center")
        hero_frame.lift()

        card = ttk.Frame(hero_frame, style="Card.TFrame")
        card.configure(padding=(48, 42, 48, 48))
        card.grid(row=0, column=0, sticky="nsew")
        card.columnconfigure(0, weight=1)

        header_frame = ttk.Frame(card, style="Card.TFrame")
        header_frame.grid(row=0, column=0, sticky="ew", pady=(0, 16))
        header_frame.columnconfigure(1, weight=1)

        icon_canvas = self.create_home_icon(header_frame)
        icon_canvas.grid(row=0, column=0, sticky="w")

        text_frame = ttk.Frame(header_frame, style="Card.TFrame")
        text_frame.grid(row=0, column=1, sticky="ew", padx=(18, 0))

        title = ttk.Label(text_frame, text="Horizon Care", style="Title.TLabel")
        title.grid(row=0, column=0, sticky="w")
        subtitle = ttk.Label(text_frame, text="Hospital Management System", style="Subtitle.TLabel")
        subtitle.grid(row=1, column=0, pady=(8, 0), sticky="w")
        accent = ttk.Label(text_frame, text="A vibrant system for patients and staff", style="Accent.TLabel")
        accent.grid(row=2, column=0, pady=(12, 0), sticky="w")

        divider = ttk.Separator(card, orient="horizontal")
        divider.grid(row=1, column=0, sticky="ew", pady=(20, 22))

        button_frame = ttk.Frame(card, style="Card.TFrame")
        button_frame.grid(row=2, column=0, sticky="ew")
        button_frame.columnconfigure((0, 1, 2), weight=1)

        admin_button = self.create_button(button_frame, "Admin Login", self.open_admin_login)
        admin_button.grid(row=0, column=0, padx=8, sticky="ew")
        patient_button = self.create_button(button_frame, "Patient Login", self.open_patient_login)
        patient_button.grid(row=0, column=1, padx=8, sticky="ew")
        signup_button = self.create_button(button_frame, "New Patient Sign Up", self.open_signup)
        signup_button.grid(row=0, column=2, padx=8, sticky="ew")

    def create_home_icon(self, parent) -> tk.Canvas:
        canvas = tk.Canvas(parent, width=72, height=72, bg=self.colors["card_bg"], highlightthickness=0)
        canvas.create_oval(2, 2, 70, 70, fill=self.colors["accent_primary"], outline="")
        canvas.create_rectangle(28, 18, 44, 54, fill=self.colors["button_fg"], outline="")
        canvas.create_rectangle(18, 28, 54, 44, fill=self.colors["button_fg"], outline="")
        canvas.create_oval(18, 18, 54, 54, outline=self.colors["button_fg"], width=2)
        return canvas

    def clear_root(self) -> None:
        for widget in self.root.winfo_children():
            widget.destroy()

    def create_button(self, parent, text, command, *args) -> tk.Button:
        button = tk.Button(
            parent,
            text=text,
            command=command,
            font=self.font_button,
            bg=self.colors["button_bg"],
            fg=self.colors["button_fg"],
            activebackground=self.colors["button_hover"],
            activeforeground=self.colors["button_fg"],
            relief="flat",
            bd=0,
            highlightthickness=0,
            padx=24,
            pady=18,
            cursor="hand2",
        )
        button.bind("<Enter>", lambda event, btn=button: btn.configure(bg=self.colors["button_hover"]))
        button.bind("<Leave>", lambda event, btn=button: btn.configure(bg=self.colors["button_bg"]))
        return button

    def show_login_window(self, role: str) -> None:
        login_window = tk.Toplevel(self.root)
        login_window.title(f"{role.title()} Login")
        login_window.configure(bg=self.colors["page_bg"])
        login_window.resizable(False, False)
        width, height = 420, 360
        self.center_window(login_window, width, height)

        frame = ttk.Frame(login_window, style="Card.TFrame")
        frame.place(relx=0.5, rely=0.5, anchor="center")
        frame.configure(padding=(30, 30, 30, 30))
        frame.lift()

        header = ttk.Label(frame, text=f"{role.title()} Login", style="Title.TLabel")
        header.configure(font=("Segoe UI", 22, "bold"))
        header.grid(row=0, column=0, columnspan=2, pady=(0, 20), sticky="w")

        ttk.Label(frame, text="Username", font=self.font_label, background=self.colors["card_bg"]).grid(row=1, column=0, sticky="w", pady=(0, 6))
        username = tk.Entry(frame, font=self.font_input, bd=2, relief="solid", highlightthickness=1, highlightbackground="#d7e2ff", highlightcolor=self.colors["button_bg"], bg="#ffffff")
        username.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(0, 15))

        ttk.Label(frame, text="Password", font=self.font_label, background=self.colors["card_bg"]).grid(row=3, column=0, sticky="w", pady=(0, 6))
        password = tk.Entry(frame, font=self.font_input, show="*", bd=2, relief="solid", highlightthickness=1, highlightbackground="#d7e2ff", highlightcolor=self.colors["button_bg"], bg="#ffffff")
        password.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(0, 20))

        login_button = self.create_button(frame, "Login", lambda: self.perform_login(username.get().strip(), password.get().strip(), role, login_window))
        login_button.grid(row=5, column=0, columnspan=2, sticky="ew")

    def open_admin_login(self) -> None:
        self.show_login_window("ADMIN")

    def open_patient_login(self) -> None:
        self.show_login_window("PATIENT")

    def open_signup(self) -> None:
        signup_window = tk.Toplevel(self.root)
        signup_window.title("Patient Sign Up")
        signup_window.configure(bg=self.colors["page_bg"])
        signup_window.resizable(False, False)
        width, height = 540, 720
        self.center_window(signup_window, width, height)
        signup_window.grab_set()

        frame = ttk.Frame(signup_window, style="Card.TFrame")
        frame.place(relx=0.5, rely=0.5, anchor="center")
        frame.configure(padding=(30, 30, 30, 30))
        frame.lift()
        frame.columnconfigure(0, weight=1)

        title = ttk.Label(frame, text="New Patient Sign Up", style="Title.TLabel")
        title.configure(font=("Segoe UI", 22, "bold"))
        title.grid(row=0, column=0, columnspan=2, pady=(0, 20), sticky="w")

        first_name_entry = tk.Entry(frame, font=self.font_input, bd=2, relief="solid", highlightthickness=1, highlightbackground="#d7e2ff", highlightcolor=self.colors["button_bg"], bg="#ffffff")
        last_name_entry = tk.Entry(frame, font=self.font_input, bd=2, relief="solid", highlightthickness=1, highlightbackground="#d7e2ff", highlightcolor=self.colors["button_bg"], bg="#ffffff")
        gender_combobox = ttk.Combobox(frame, values=["Female", "Male"], state="readonly", font=self.font_input, width=35, style="Signup.TCombobox")
        gender_combobox.set("Female")
        dob_entry = tk.Entry(frame, font=self.font_input, bd=2, relief="solid", highlightthickness=1, highlightbackground="#d7e2ff", highlightcolor=self.colors["button_bg"], bg="#ffffff")
        phone_entry = tk.Entry(frame, font=self.font_input, bd=2, relief="solid", highlightthickness=1, highlightbackground="#d7e2ff", highlightcolor=self.colors["button_bg"], bg="#ffffff")
        email_entry = tk.Entry(frame, font=self.font_input, bd=2, relief="solid", highlightthickness=1, highlightbackground="#d7e2ff", highlightcolor=self.colors["button_bg"], bg="#ffffff")
        username_entry = tk.Entry(frame, font=self.font_input, bd=2, relief="solid", highlightthickness=1, highlightbackground="#d7e2ff", highlightcolor=self.colors["button_bg"], bg="#ffffff")
        password_entry = tk.Entry(frame, font=self.font_input, bd=2, relief="solid", show="*", highlightthickness=1, highlightbackground="#d7e2ff", highlightcolor=self.colors["button_bg"], bg="#ffffff")

        row = 1
        for label_text, widget in [
            ("First Name", first_name_entry),
            ("Last Name", last_name_entry),
            ("Gender", gender_combobox),
        ]:
            ttk.Label(frame, text=label_text, font=self.font_label, background=self.colors["card_bg"]).grid(row=row, column=0, sticky="w", pady=(0, 6))
            row += 1
            widget.grid(row=row, column=0, sticky="ew", pady=(0, 14))
            row += 1

        dob_row = ttk.Frame(frame, style="Card.TFrame")
        dob_row.grid(row=row, column=0, sticky="ew", pady=(0, 6))
        dob_row.columnconfigure(0, weight=1)
        dob_row.columnconfigure(1, weight=0)
        ttk.Label(dob_row, text="Date of Birth", font=self.font_label, background=self.colors["card_bg"]).grid(row=0, column=0, sticky="w")
        ttk.Label(dob_row, text="Format: YYYY-MM-DD", font=("Segoe UI", 10), foreground="#6e7a99", background=self.colors["card_bg"]).grid(row=0, column=1, sticky="e", padx=(10, 0))
        row += 1
        dob_entry.grid(row=row, column=0, sticky="ew", pady=(0, 14))
        row += 1

        for label_text, widget in [
            ("Phone", phone_entry),
            ("Email", email_entry),
            ("Username", username_entry),
            ("Password", password_entry),
        ]:
            ttk.Label(frame, text=label_text, font=self.font_label, background=self.colors["card_bg"]).grid(row=row, column=0, sticky="w", pady=(0, 6))
            row += 1
            widget.grid(row=row, column=0, sticky="ew", pady=(0, 14))
            row += 1

        submit_button = self.create_button(
            frame,
            "Create Account",
            lambda: self.perform_signup(
                first_name_entry.get().strip(),
                last_name_entry.get().strip(),
                gender_combobox.get().strip(),
                dob_entry.get().strip(),
                phone_entry.get().strip(),
                email_entry.get().strip(),
                username_entry.get().strip(),
                password_entry.get().strip(),
                signup_window,
            ),
        )
        submit_button.grid(row=row, column=0, pady=(10, 0), sticky="ew")

    def perform_login(self, username: str, password: str, role: str, window: tk.Toplevel) -> None:
        if not username or not password:
            messagebox.showwarning("Validation Error", "Please enter username and password.")
            return

        user = self.fetchone(
            "SELECT * FROM users WHERE username = ? AND password_plain = ? AND role = ? AND is_active = 1",
            (username, password, role),
        )
        if not user:
            messagebox.showerror("Login Failed", "Invalid credentials or role.")
            return

        self.current_user = user
        window.destroy()
        if role == "ADMIN":
            self.build_admin_dashboard()
        else:
            self.build_patient_dashboard(user["patient_id"])

    def perform_signup(
        self,
        first_name: str,
        last_name: str,
        gender: str,
        dob: str,
        phone: str,
        email: str,
        username: str,
        password: str,
        window: tk.Toplevel,
    ) -> None:
        if not all([first_name, last_name, gender, dob, phone, email, username, password]):
            messagebox.showwarning("Validation Error", "All fields are required.")
            return

        if gender not in ("Male", "Female"):
            messagebox.showwarning("Validation Error", "Please select Male or Female.")
            return

        try:
            datetime.strptime(dob, "%Y-%m-%d")
        except ValueError:
            messagebox.showwarning("Validation Error", "Please enter Date of Birth in YYYY-MM-DD format.")
            return

        gender_value = "M" if gender == "Male" else "F"

        if self.fetchone("SELECT 1 FROM users WHERE username = ?", (username,)):
            messagebox.showerror("Duplicate User", "Username already exists. Please choose another.")
            return

        self.cursor.execute(
            "INSERT INTO patients (first_name, last_name, dob, gender, phone, email, blood_type) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (first_name, last_name, dob, gender_value, phone, email, "Unknown"),
        )
        patient_id = self.cursor.lastrowid

        self.cursor.execute(
            "INSERT INTO users (username, password_plain, role, patient_id, is_active) VALUES (?, ?, ?, ?, 1)",
            (username, password, "PATIENT", patient_id),
        )
        self.conn.commit()
        messagebox.showinfo("Success", "Account created successfully. You can now log in.")
        window.destroy()

    def build_admin_dashboard(self) -> None:
        self.clear_root()
        self.root.configure(background=self.colors["page_bg"])

        header_frame = ttk.Frame(self.root, style="Panel.TFrame")
        header_frame.pack(fill="x", padx=20, pady=18)
        header_frame.configure(padding=(18, 14, 18, 14))

        title = ttk.Label(header_frame, text="Horizon Care Admin Dashboard", style="Section.TLabel")
        title.grid(row=0, column=0, sticky="w")

        logout_button = self.create_button(header_frame, "Log Out", self.build_home, 1)
        logout_button.grid(row=0, column=1, sticky="e")

        notebook = ttk.Notebook(self.root)
        notebook.pack(fill="both", expand=True, padx=20, pady=(0, 20))

        patients_tab = ttk.Frame(notebook, style="Panel.TFrame")
        appointments_tab = ttk.Frame(notebook, style="Panel.TFrame")
        bills_tab = ttk.Frame(notebook, style="Panel.TFrame")

        notebook.add(patients_tab, text="Patients")
        notebook.add(appointments_tab, text="Appointments")
        notebook.add(bills_tab, text="Bills")

        self.build_admin_patients_tab(patients_tab)
        self.build_admin_appointments_tab(appointments_tab)
        self.build_admin_bills_tab(bills_tab)

    def build_admin_patients_tab(self, parent: ttk.Frame) -> None:
        refresh_button = self.create_button(parent, "Refresh", self.load_patients)
        refresh_button.pack(anchor="e", padx=20, pady=(20, 10))

        columns = ("patient_id", "full_name", "gender", "phone", "email")
        self.patients_tree = ttk.Treeview(parent, columns=columns, show="headings", height=14)
        for column, title in zip(columns, ["ID", "Patient", "Gender", "Phone", "Email"]):
            self.patients_tree.heading(column, text=title)
            self.patients_tree.column(column, anchor="center", width=150)

        self.patients_tree.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        self.load_patients()

    def build_admin_appointments_tab(self, parent: ttk.Frame) -> None:
        refresh_button = self.create_button(parent, "Refresh", self.load_all_appointments)
        refresh_button.pack(anchor="e", padx=20, pady=(20, 10))

        columns = ("appointment_id", "patient_name", "doctor_name", "appt_datetime", "status", "reason")
        self.appointments_tree = ttk.Treeview(parent, columns=columns, show="headings", height=14)
        headings = ["ID", "Patient", "Doctor", "Date / Time", "Status", "Reason"]
        widths = [80, 200, 200, 200, 120, 220]
        for column, heading, width in zip(columns, headings, widths):
            self.appointments_tree.heading(column, text=heading)
            self.appointments_tree.column(column, anchor="center", width=width)

        self.appointments_tree.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        self.load_all_appointments()

    def build_admin_bills_tab(self, parent: ttk.Frame) -> None:
        button_frame = ttk.Frame(parent, style="Panel.TFrame")
        button_frame.pack(fill="x", padx=20, pady=(20, 10))
        refresh_button = self.create_button(button_frame, "Refresh", self.load_outstanding_bills)
        refresh_button.pack(side="right", padx=(0, 10))
        mark_paid_button = self.create_button(button_frame, "Mark as Paid", self.mark_bill_paid)
        mark_paid_button.pack(side="right")

        columns = ("billing_id", "patient_name", "total_cost", "net_payable", "status", "created_at")
        self.bills_tree = ttk.Treeview(parent, columns=columns, show="headings", height=14)
        headings = ["Billing ID", "Patient", "Total", "Net Payable", "Status", "Created At"]
        widths = [100, 220, 120, 130, 120, 170]
        for column, heading, width in zip(columns, headings, widths):
            self.bills_tree.heading(column, text=heading)
            self.bills_tree.column(column, anchor="center", width=width)

        self.bills_tree.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        self.load_outstanding_bills()

    def build_admin_visit_tab(self, parent: ttk.Frame) -> None:
        form_frame = ttk.Frame(parent, style="Panel.TFrame")
        form_frame.pack(fill="x", padx=20, pady=20)

        ttk.Label(form_frame, text="Scheduled Appointment", font=self.font_label, background=self.colors["panel_bg"]).grid(row=0, column=0, sticky="w", pady=(0, 10))
        self.visit_appointments = ttk.Combobox(form_frame, state="readonly", font=self.font_text, width=56)
        self.visit_appointments.grid(row=1, column=0, columnspan=2, sticky="w")

        ttk.Label(form_frame, text="Visit Notes", font=self.font_label, background=self.colors["panel_bg"]).grid(row=2, column=0, sticky="w", pady=(20, 8))
        self.visit_notes = tk.Text(form_frame, height=5, font=self.font_text, wrap="word")
        self.visit_notes.grid(row=3, column=0, columnspan=2, sticky="ew")

        ttk.Label(form_frame, text="Diagnosis", font=self.font_label, background=self.colors["panel_bg"]).grid(row=4, column=0, sticky="w", pady=(20, 8))
        self.visit_diagnosis = tk.Text(form_frame, height=4, font=self.font_text, wrap="word")
        self.visit_diagnosis.grid(row=5, column=0, columnspan=2, sticky="ew")

        create_button = self.create_button(parent, "Create Visit", self.create_visit, 0)
        create_button.pack(anchor="e", padx=20, pady=(10, 0))
        self.populate_visit_options()

    def build_patient_dashboard(self, patient_id: int) -> None:
        self.current_patient_id = patient_id
        self.clear_root()
        self.root.configure(background=self.colors["page_bg"])

        header_frame = ttk.Frame(self.root, style="Panel.TFrame")
        header_frame.pack(fill="x", padx=20, pady=18)
        header_frame.configure(padding=(18, 14, 18, 14))

        patient = self.fetchone("SELECT first_name, last_name FROM patients WHERE patient_id = ?", (patient_id,))
        patient_name = f"{patient['first_name']} {patient['last_name']}"
        title = ttk.Label(header_frame, text=f"Welcome, {patient_name}", style="Section.TLabel")
        title.grid(row=0, column=0, sticky="w")

        logout_button = self.create_button(header_frame, "Log Out", self.build_home, 1)
        logout_button.grid(row=0, column=1, sticky="e")

        notebook = ttk.Notebook(self.root)
        notebook.pack(fill="both", expand=True, padx=20, pady=(0, 20))

        profile_tab = ttk.Frame(notebook, style="Panel.TFrame")
        appointments_tab = ttk.Frame(notebook, style="Panel.TFrame")
        book_tab = ttk.Frame(notebook, style="Panel.TFrame")
        bills_tab = ttk.Frame(notebook, style="Panel.TFrame")

        notebook.add(profile_tab, text="My Profile")
        notebook.add(appointments_tab, text="My Appointments")
        notebook.add(book_tab, text="Book Appointment")
        notebook.add(bills_tab, text="My Bills & Payments")

        self.build_patient_profile_tab(profile_tab)
        self.build_patient_appointments_tab(appointments_tab)
        self.build_patient_booking_tab(book_tab)
        self.build_patient_bills_tab(bills_tab)

    def build_patient_profile_tab(self, parent: ttk.Frame) -> None:
        profile_card = ttk.Frame(parent, style="Card.TFrame")
        profile_card.pack(fill="both", expand=True, padx=20, pady=20)
        profile_card.configure(padding=(28, 28, 28, 28))
        profile_card.columnconfigure(0, weight=1)

        header = ttk.Label(profile_card, text="Patient Profile", style="Title.TLabel")
        header.grid(row=0, column=0, sticky="w", pady=(0, 12))

        subheader = ttk.Label(profile_card, text="A clean summary of your personal details.", font=("Segoe UI", 11), foreground="#5f6d8f", background=self.colors["card_bg"])
        subheader.grid(row=1, column=0, sticky="w", pady=(0, 22))

        info_frame = ttk.Frame(profile_card, style="Card.TFrame")
        info_frame.grid(row=2, column=0, sticky="nsew")
        info_frame.columnconfigure(0, weight=1)

        info_fields = [
            ("Patient Name", "name"),
            ("Date of Birth", "dob"),
            ("Gender", "gender"),
            ("Phone", "phone"),
            ("Email", "email"),
        ]

        self.profile_labels = {}
        for row, (label_text, key) in enumerate(info_fields, start=0):
            item_card = tk.Frame(info_frame, bg=self.colors["card_bg"], bd=1, relief="solid", highlightbackground=self.colors["border"], highlightthickness=1)
            item_card.grid(row=row, column=0, sticky="ew", pady=(0, 12))
            item_card.columnconfigure(0, weight=1)

            ttk.Label(item_card, text=label_text, font=("Segoe UI", 10), foreground="#6e7a99", background=self.colors["card_bg"]).grid(row=0, column=0, sticky="w", padx=12, pady=(12, 6))
            self.profile_labels[key] = ttk.Label(item_card, font=self.font_text, background=self.colors["card_bg"], foreground=self.colors["text_fg"])
            self.profile_labels[key].grid(row=1, column=0, sticky="w", padx=12, pady=(0, 12))

        self.load_patient_profile()

    def build_patient_appointments_tab(self, parent: ttk.Frame) -> None:
        refresh_button = self.create_button(parent, "Refresh", self.load_patient_appointments)
        refresh_button.pack(anchor="e", padx=20, pady=(20, 10))

        columns = ("appointment_id", "doctor_name", "appt_datetime", "status", "reason")
        self.patient_appointments_tree = ttk.Treeview(parent, columns=columns, show="headings", height=14)
        headings = ["ID", "Doctor", "Date / Time", "Status", "Reason"]
        widths = [80, 220, 200, 120, 240]
        for column, heading, width in zip(columns, headings, widths):
            self.patient_appointments_tree.heading(column, text=heading)
            self.patient_appointments_tree.column(column, anchor="center", width=width)

        self.patient_appointments_tree.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        self.load_patient_appointments()

    def build_patient_booking_tab(self, parent: ttk.Frame) -> None:
        frame = ttk.Frame(parent, style="Panel.TFrame")
        frame.pack(fill="both", expand=True, padx=20, pady=20)
        frame.configure(padding=(20, 20, 20, 20))
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(8, weight=1)

        ttk.Label(frame, text="Doctor", font=self.font_label, background=self.colors["panel_bg"]).grid(row=0, column=0, sticky="w", pady=(0, 8))
        self.doctor_combobox = ttk.Combobox(frame, state="readonly", font=self.font_text, width=37)
        self.doctor_combobox.grid(row=1, column=0, sticky="ew")
        self.doctor_combobox.bind("<<ComboboxSelected>>", lambda _: self.update_booking_options())

        ttk.Label(frame, text="Day", font=self.font_label, background=self.colors["panel_bg"]).grid(row=2, column=0, sticky="w", pady=(20, 8))
        self.day_combobox = ttk.Combobox(frame, state="readonly", font=self.font_text, width=37)
        self.day_combobox.grid(row=3, column=0, sticky="ew")
        self.day_combobox.bind("<<ComboboxSelected>>", lambda _: self.update_booking_options())

        ttk.Label(frame, text="Time Slot", font=self.font_label, background=self.colors["panel_bg"]).grid(row=4, column=0, sticky="w", pady=(20, 8))
        self.time_combobox = ttk.Combobox(frame, state="readonly", font=self.font_text, width=37)
        self.time_combobox.grid(row=5, column=0, sticky="ew")

        self.fee_label = ttk.Label(frame, text="Consultation fee: ", font=self.font_label, background=self.colors["panel_bg"])
        self.fee_label.grid(row=6, column=0, sticky="w", pady=(20, 8))

        ttk.Label(frame, text="Reason / Notes", font=self.font_label, background=self.colors["panel_bg"]).grid(row=7, column=0, sticky="w", pady=(20, 8))
        self.reason_text = tk.Text(frame, height=6, font=self.font_text, wrap="word", bd=2, relief="solid", padx=10, pady=10, bg="#ffffff")
        self.reason_text.grid(row=8, column=0, sticky="nsew")

        book_button = self.create_button(frame, "Book Appointment", self.book_appointment)
        book_button.grid(row=9, column=0, sticky="e", pady=(16, 0))

        self.populate_doctors()
        self.populate_days()
        self.update_booking_options()

    def build_patient_bills_tab(self, parent: ttk.Frame) -> None:
        button_frame = ttk.Frame(parent, style="Panel.TFrame")
        button_frame.pack(fill="x", padx=20, pady=(20, 10))
        refresh_button = self.create_button(button_frame, "Refresh", self.load_patient_bills)
        refresh_button.pack(side="right", padx=(0, 10))
        pay_button = self.create_button(button_frame, "Pay Selected Bill", self.pay_selected_bill)
        pay_button.pack(side="right")

        columns = ("billing_id", "visit_date", "doctor_name", "total_cost", "net_payable", "status")
        self.patient_bills_tree = ttk.Treeview(parent, columns=columns, show="headings", height=14)
        headings = ["Bill ID", "Visit Date", "Doctor", "Total", "Net", "Status"]
        widths = [90, 160, 200, 120, 120, 120]
        for column, heading, width in zip(columns, headings, widths):
            self.patient_bills_tree.heading(column, text=heading)
            self.patient_bills_tree.column(column, anchor="center", width=width)

        self.patient_bills_tree.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        self.load_patient_bills()

    def center_window(self, window: tk.Toplevel | tk.Tk, width: int, height: int) -> None:
        window.update_idletasks()
        screen_width = window.winfo_screenwidth()
        screen_height = window.winfo_screenheight()
        x = int((screen_width - width) / 2)
        y = int((screen_height - height) / 2 - 20)
        window.geometry(f"{width}x{height}+{x}+{y}")

    def fetchone(self, query: str, params=()):
        self.cursor.execute(query, params)
        return self.cursor.fetchone()

    def fetchall(self, query: str, params=()):
        self.cursor.execute(query, params)
        return self.cursor.fetchall()

    def load_patients(self) -> None:
        self.clear_tree(self.patients_tree)
        rows = self.fetchall(
            """
            SELECT MIN(patient_id) AS patient_id, first_name, last_name, gender, phone, email
            FROM patients
            GROUP BY first_name, last_name, gender, phone, email
            ORDER BY patient_id
            """
        )
        for row in rows:
            self.patients_tree.insert(
                "",
                "end",
                values=(row["patient_id"], f"{row['first_name']} {row['last_name']}", row["gender"], row["phone"], row["email"]),
            )

    def load_all_appointments(self) -> None:
        self.clear_tree(self.appointments_tree)
        query = """
            SELECT a.appointment_id, p.first_name || ' ' || p.last_name AS patient_name,
                   d.name AS doctor_name, a.appt_datetime, a.status, a.reason
            FROM appointments a
            JOIN patients p ON a.patient_id = p.patient_id
            JOIN doctors d ON a.doctor_id = d.doctor_id
            ORDER BY a.appt_datetime DESC
        """
        rows = self.fetchall(query)
        for row in rows:
            self.appointments_tree.insert(
                "",
                "end",
                values=(row["appointment_id"], row["patient_name"], row["doctor_name"], row["appt_datetime"], row["status"], row["reason"]),
            )

    def load_outstanding_bills(self) -> None:
        self.clear_tree(self.bills_tree)
        query = """
            SELECT b.billing_id, p.first_name || ' ' || p.last_name AS patient_name,
                   b.total_cost, b.net_payable, b.status, b.created_at
            FROM billing_claims b
            JOIN patients p ON b.patient_id = p.patient_id
            ORDER BY b.created_at DESC
        """
        rows = self.fetchall(query)
        for row in rows:
            self.bills_tree.insert(
                "",
                "end",
                values=(row["billing_id"], row["patient_name"], f"${row['total_cost']:.2f}", f"${row['net_payable']:.2f}", row["status"], row["created_at"]),
            )

    def load_patient_profile(self) -> None:
        patient = self.fetchone(
            "SELECT first_name, last_name, dob, gender, phone, email FROM patients WHERE patient_id = ?",
            (self.current_patient_id,),
        )
        if not patient:
            return

        self.profile_labels["name"].configure(text=f"{patient['first_name']} {patient['last_name']}")
        self.profile_labels["dob"].configure(text=f"Date of Birth: {patient['dob']}")
        self.profile_labels["gender"].configure(text=f"Gender: {'Male' if patient['gender'] == 'M' else 'Female'}")
        self.profile_labels["phone"].configure(text=f"Phone: {patient['phone']}")
        self.profile_labels["email"].configure(text=f"Email: {patient['email']}")

    def load_patient_appointments(self) -> None:
        self.clear_tree(self.patient_appointments_tree)
        query = """
            SELECT a.appointment_id, d.name AS doctor_name, a.appt_datetime, a.status, a.reason
            FROM appointments a
            JOIN doctors d ON a.doctor_id = d.doctor_id
            WHERE a.patient_id = ?
            ORDER BY a.appt_datetime DESC
        """
        rows = self.fetchall(query, (self.current_patient_id,))
        for row in rows:
            self.patient_appointments_tree.insert(
                "",
                "end",
                values=(row["appointment_id"], row["doctor_name"], row["appt_datetime"], row["status"], row["reason"]),
            )

    def load_patient_bills(self) -> None:
        self.clear_tree(self.patient_bills_tree)
        query = """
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
        """
        rows = self.fetchall(query, (self.current_patient_id,))
        for row in rows:
            self.patient_bills_tree.insert(
                "",
                "end",
                values=(row["billing_id"], row["visit_date"], row["doctor_name"], f"${row['total_cost']:.2f}", f"${row['net_payable']:.2f}", row["status"]),
            )

    def populate_visit_options(self) -> None:
        rows = self.fetchall(
            """
            SELECT a.appointment_id, p.first_name || ' ' || p.last_name AS patient_name,
                   d.name AS doctor_name, a.appt_datetime, a.status
            FROM appointments a
            JOIN patients p ON a.patient_id = p.patient_id
            JOIN doctors d ON a.doctor_id = d.doctor_id
            WHERE a.status = 'Scheduled'
            ORDER BY a.appt_datetime
            """
        )
        options = []
        self.visit_mapping = {}
        for row in rows:
            label = f"#{row['appointment_id']} - {row['patient_name']} with {row['doctor_name']} at {row['appt_datetime']}"
            options.append(label)
            self.visit_mapping[label] = row["appointment_id"]
        self.visit_appointments["values"] = options
        self.visit_appointments.set(options[0] if options else "")

    def create_visit(self) -> None:
        selection = self.visit_appointments.get()
        if not selection:
            messagebox.showwarning("Validation Error", "Select a scheduled appointment first.")
            return

        appointment_id = self.visit_mapping.get(selection)
        if not appointment_id:
            messagebox.showerror("Error", "Unable to determine selected appointment.")
            return

        notes = self.visit_notes.get("1.0", tk.END).strip()
        diagnosis = self.visit_diagnosis.get("1.0", tk.END).strip()
        if not notes or not diagnosis:
            messagebox.showwarning("Validation Error", "Please enter visit notes and diagnosis.")
            return

        appointment = self.fetchone(
            "SELECT doctor_id, patient_id FROM appointments WHERE appointment_id = ?", (appointment_id,)
        )
        if not appointment:
            messagebox.showerror("Error", "Appointment not found.")
            return

        visit_datetime = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.cursor.execute(
            "INSERT INTO visits (appointment_id, visit_datetime, notes, diagnosis) VALUES (?, ?, ?, ?)",
            (appointment_id, visit_datetime, notes, diagnosis),
        )
        visit_id = self.cursor.lastrowid

        doctor = self.fetchone("SELECT consultation_fee FROM doctors WHERE doctor_id = ?", (appointment["doctor_id"],))
        fee = doctor["consultation_fee"] if doctor else 0.0
        existing_bill = self.fetchone(
            "SELECT billing_id FROM billing_claims WHERE appointment_id = ? AND status != 'Paid'",
            (appointment_id,),
        )
        if existing_bill:
            self.cursor.execute(
                "UPDATE billing_claims SET visit_id = ?, status = 'Pending' WHERE billing_id = ?",
                (visit_id, existing_bill["billing_id"]),
            )
        else:
            created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            self.cursor.execute(
                "INSERT INTO billing_claims (visit_id, patient_id, total_cost, net_payable, status, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (visit_id, appointment["patient_id"], fee, fee, "Pending", created_at),
            )
        self.cursor.execute(
            "UPDATE appointments SET status = 'Completed' WHERE appointment_id = ?", (appointment_id,)
        )
        self.conn.commit()
        messagebox.showinfo("Success", "Visit created and billing claim generated.")
        self.visit_notes.delete("1.0", tk.END)
        self.visit_diagnosis.delete("1.0", tk.END)
        self.populate_visit_options()
        self.load_all_appointments()
        self.load_outstanding_bills()

    def populate_doctors(self) -> None:
        doctors = self.fetchall("SELECT doctor_id, name, specialty, consultation_fee FROM doctors ORDER BY name")
        self.doctor_options = {}
        options = []
        for row in doctors:
            label = f"{row['name']} - {row['specialty']}"
            options.append(label)
            self.doctor_options[label] = {
                "doctor_id": row["doctor_id"],
                "fee": row["consultation_fee"],
            }
        self.doctor_combobox["values"] = options
        if options:
            self.doctor_combobox.set(options[0])

    def populate_days(self) -> None:
        days = [
            (datetime.now() + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(1, 15)
        ]
        self.day_combobox["values"] = days
        if days:
            self.day_combobox.set(days[0])
        self.update_booking_options()

    def update_booking_options(self) -> None:
        self.time_combobox.set("")
        self.fee_label.configure(text="Consultation fee: ")
        doctor_label = self.doctor_combobox.get()
        day_value = self.day_combobox.get()
        doctor_data = self.doctor_options.get(doctor_label)
        if doctor_data:
            self.fee_label.configure(text=f"Consultation fee: ${doctor_data['fee']:.2f}")
        if doctor_data and day_value:
            available = self.get_available_time_slots(doctor_data["doctor_id"], day_value)
            self.time_combobox["values"] = available
            if available:
                self.time_combobox.set(available[0])
            else:
                self.time_combobox.set("")

    def get_available_time_slots(self, doctor_id: int, day_value: str) -> list[str]:
        all_slots = ["09:00", "10:00", "11:00", "12:00", "13:00", "14:00", "15:00"]
        query = "SELECT appt_datetime FROM appointments WHERE doctor_id = ? AND substr(appt_datetime, 1, 10) = ?"
        rows = self.fetchall(query, (doctor_id, day_value))
        booked = [datetime.strptime(row["appt_datetime"], "%Y-%m-%d %H:%M").strftime("%H:%M") for row in rows]
        return [slot for slot in all_slots if slot not in booked]

    def book_appointment(self) -> None:
        doctor_label = self.doctor_combobox.get()
        day_value = self.day_combobox.get()
        time_value = self.time_combobox.get()
        reason = self.reason_text.get("1.0", tk.END).strip()

        if not doctor_label or not day_value or not time_value or not reason:
            messagebox.showwarning("Validation Error", "Please complete all booking fields.")
            return

        doctor_data = self.doctor_options.get(doctor_label)
        if not doctor_data:
            messagebox.showerror("Error", "Selected doctor is not available.")
            return

        appt_datetime = f"{day_value} {time_value}"
        if self.fetchone(
            "SELECT 1 FROM appointments WHERE doctor_id = ? AND appt_datetime = ?",
            (doctor_data["doctor_id"], appt_datetime),
        ):
            messagebox.showerror("Unavailable", "This slot is already booked.")
            self.update_booking_options()
            return

        self.cursor.execute(
            "INSERT INTO appointments (patient_id, doctor_id, appt_datetime, status, reason, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (
                self.current_patient_id,
                doctor_data["doctor_id"],
                appt_datetime,
                "Scheduled",
                reason,
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            ),
        )
        appointment_id = self.cursor.lastrowid
        self.cursor.execute(
            "INSERT INTO billing_claims (appointment_id, patient_id, total_cost, net_payable, status, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (
                appointment_id,
                self.current_patient_id,
                doctor_data["fee"],
                doctor_data["fee"],
                "Pending",
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            ),
        )
        self.conn.commit()
        messagebox.showinfo("Success", "Appointment booked successfully.")
        self.reason_text.delete("1.0", tk.END)
        self.populate_days()
        self.update_booking_options()
        self.load_patient_appointments()

    def pay_selected_bill(self) -> None:
        selected = self.patient_bills_tree.selection()
        if not selected:
            messagebox.showwarning("Validation Error", "Select a bill to pay.")
            return

        bill_id = self.patient_bills_tree.item(selected[0])["values"][0]
        if bill_id == "-" or bill_id is None:
            messagebox.showinfo("Info", "This is a scheduled appointment, not a bill. Please wait until the visit is completed and a bill is generated.")
            return

        bill = self.fetchone("SELECT billing_id, net_payable, status FROM billing_claims WHERE billing_id = ?", (bill_id,))
        if not bill:
            messagebox.showerror("Error", "Bill not found.")
            return

        if bill["status"] == "Paid":
            messagebox.showinfo("Info", "This bill is already paid.")
            return

        payment_window = tk.Toplevel(self.root)
        payment_window.title("Pay Bill")
        payment_window.configure(bg=self.colors["page_bg"])
        payment_window.resizable(False, False)
        width, height = 560, 700
        self.center_window(payment_window, width, height)

        container = ttk.Frame(payment_window, style="Card.TFrame")
        container.pack(fill="both", expand=True, padx=18, pady=18)
        container.configure(padding=(24, 24, 24, 24))
        container.columnconfigure(0, weight=1)

        ttk.Label(container, text="Pay Bill", style="Title.TLabel").grid(row=0, column=0, pady=(0, 18), sticky="w")
        ttk.Label(container, text=f"Amount: ${bill['net_payable']:.2f}", font=self.font_subtitle, background=self.colors["card_bg"]).grid(row=1, column=0, sticky="w", pady=(0, 16))

        ttk.Label(container, text="Payment Method", font=self.font_label, background=self.colors["card_bg"]).grid(row=2, column=0, sticky="w", pady=(0, 6))
        payment_method = ttk.Combobox(container, values=["Credit Card", "Debit Card"], state="readonly", font=self.font_text)
        payment_method.set("Credit Card")
        payment_method.grid(row=3, column=0, sticky="ew", pady=(0, 14))

        ttk.Label(container, text="Card Holder Name", font=self.font_label, background=self.colors["card_bg"]).grid(row=4, column=0, sticky="w", pady=(0, 6))
        card_holder_entry = tk.Entry(container, font=self.font_text, bd=2, relief="solid", highlightthickness=1, highlightbackground=self.colors["border"], highlightcolor=self.colors["button_bg"], bg="#ffffff")
        card_holder_entry.grid(row=5, column=0, sticky="ew", pady=(0, 14))

        ttk.Label(container, text="Card Number", font=self.font_label, background=self.colors["card_bg"]).grid(row=6, column=0, sticky="w", pady=(0, 6))
        card_number_entry = tk.Entry(container, font=self.font_text, bd=2, relief="solid", highlightthickness=1, highlightbackground=self.colors["border"], highlightcolor=self.colors["button_bg"], bg="#ffffff")
        card_number_entry.grid(row=7, column=0, sticky="ew", pady=(0, 14))

        ttk.Label(container, text="Expiry", font=self.font_label, background=self.colors["card_bg"]).grid(row=8, column=0, sticky="w", pady=(0, 6))
        expiry_entry = tk.Entry(container, font=self.font_text, bd=2, relief="solid", highlightthickness=1, highlightbackground=self.colors["border"], highlightcolor=self.colors["button_bg"], bg="#ffffff")
        expiry_entry.grid(row=9, column=0, sticky="ew", pady=(0, 14))

        ttk.Label(container, text="CVV", font=self.font_label, background=self.colors["card_bg"]).grid(row=10, column=0, sticky="w", pady=(0, 6))
        cvv_entry = tk.Entry(container, font=self.font_text, show="*", bd=2, relief="solid", highlightthickness=1, highlightbackground=self.colors["border"], highlightcolor=self.colors["button_bg"], bg="#ffffff")
        cvv_entry.grid(row=11, column=0, sticky="ew", pady=(0, 24))

        pay_button = self.create_button(
            container,
            "Confirm Payment",
            lambda: self.complete_payment(
                bill["billing_id"],
                bill["net_payable"],
                payment_method.get().strip(),
                card_holder_entry.get().strip(),
                card_number_entry.get().strip(),
                expiry_entry.get().strip(),
                cvv_entry.get().strip(),
                payment_window,
            ),
            0,
        )
        pay_button.configure(font=("Segoe UI", 14, "bold"), padx=24, pady=16)
        pay_button.grid(row=12, column=0, sticky="ew")

    def complete_payment(
        self,
        billing_id: int,
        amount_paid: float,
        payment_method: str,
        card_holder: str,
        card_number: str,
        expiry: str,
        cvv: str,
        window: tk.Toplevel,
    ) -> None:
        if not payment_method or not card_holder or not card_number or not expiry or not cvv:
            messagebox.showwarning("Validation Error", "All fields are required for payment.")
            return

        if len(card_number) < 12:
            messagebox.showwarning("Validation Error", "Enter a valid card number.")
            return

        if len(cvv) < 3:
            messagebox.showwarning("Validation Error", "Enter a valid CVV.")
            return

        if not expiry:
            messagebox.showwarning("Validation Error", "Enter the card expiry.")
            return

        bill = self.fetchone("SELECT status FROM billing_claims WHERE billing_id = ?", (billing_id,))
        if not bill or bill["status"] == "Paid":
            messagebox.showerror("Error", "This bill cannot be paid.")
            window.destroy()
            return

        last4 = card_number[-4:]
        reference_no = self.generate_reference()
        paid_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.cursor.execute(
            "INSERT INTO payments (billing_id, amount_paid, payment_method, card_holder, card_last4, reference_no, status, paid_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (billing_id, amount_paid, payment_method, card_holder, last4, reference_no, "Paid", paid_at),
        )
        self.cursor.execute(
            "UPDATE billing_claims SET status = 'Paid', paid_at = ? WHERE billing_id = ?",
            (paid_at, billing_id),
        )
        self.conn.commit()
        window.destroy()
        self.load_patient_bills()
        self.load_outstanding_bills()
        self.show_payment_receipt(
            billing_id,
            amount_paid,
            payment_method,
            card_holder,
            last4,
            reference_no,
            paid_at,
        )

    def show_payment_receipt(
        self,
        billing_id: int,
        amount_paid: float,
        payment_method: str,
        card_holder: str,
        card_last4: str,
        reference_no: str,
        paid_at: str,
    ) -> None:
        receipt_window = tk.Toplevel(self.root)
        receipt_window.title("Payment Receipt")
        receipt_window.configure(bg=self.colors["page_bg"])
        receipt_window.resizable(False, False)
        width, height = 560, 700
        self.center_window(receipt_window, width, height)

        container = ttk.Frame(receipt_window, style="Card.TFrame")
        container.pack(fill="both", expand=True, padx=18, pady=18)
        container.configure(padding=(24, 24, 24, 24))
        container.columnconfigure(0, weight=1)

        ttk.Label(container, text="Payment Receipt", style="Title.TLabel").grid(row=0, column=0, pady=(0, 18), sticky="w")

        details = (
            f"Receipt No: {reference_no}\n"
            f"Billing ID: {billing_id}\n"
            f"Date: {paid_at}\n"
            f"Payment Method: {payment_method}\n"
            f"Card Holder: {card_holder}\n"
            f"Card Last 4: ****{card_last4}\n"
            f"Amount Paid: ${amount_paid:.2f}\n"
            f"Status: Paid\n"
        )

        receipt_text = tk.Text(container, font=("Segoe UI", 11), wrap="word", height=18, bd=0, relief="flat")
        receipt_text.insert("1.0", "Horizon Care\n\n")
        receipt_text.insert("end", "123 Health Avenue\nHealthcare City, HC 45678\nPhone: +201234567890\n\n")
        receipt_text.insert("end", "Thank you for choosing Horizon Care. Below are the details of your transaction:\n\n")
        receipt_text.insert("end", details)
        receipt_text.configure(state="disabled")
        receipt_text.grid(row=1, column=0, sticky="nsew", pady=(0, 18))

        def save_receipt() -> None:
            file_path = filedialog.asksaveasfilename(
                defaultextension=".txt",
                filetypes=[("Text Files", "*.txt")],
                title="Save Receipt",
            )
            if file_path:
                with open(file_path, "w", encoding="utf-8") as file:
                    file.write(receipt_text.get("1.0", "end").strip())
                messagebox.showinfo("Saved", f"Receipt saved to {file_path}")

        def print_receipt() -> None:
            try:
                temp_path = os.path.join(os.path.expanduser("~"), "receipt_print.txt")
                with open(temp_path, "w", encoding="utf-8") as file:
                    file.write(receipt_text.get("1.0", "end").strip())
                if os.name == "nt":
                    os.startfile(temp_path, "print")
                else:
                    messagebox.showinfo("Print", "Receipt saved. Print it from your system file manager.")
            except Exception as err:
                messagebox.showerror("Print Error", f"Could not print receipt: {err}")

        button_frame = ttk.Frame(container, style="Card.TFrame")
        button_frame.grid(row=2, column=0, sticky="ew")
        button_frame.columnconfigure(0, weight=1)
        button_frame.columnconfigure(1, weight=1)

        self.create_button(button_frame, "Save Receipt", save_receipt, 0).grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.create_button(button_frame, "Print Receipt", print_receipt, 0).grid(row=0, column=1, sticky="ew")

    def mark_bill_paid(self) -> None:
        selected = self.bills_tree.selection()
        if not selected:
            messagebox.showwarning("Validation Error", "Select a bill to mark as paid.")
            return

        bill_id = self.bills_tree.item(selected[0])["values"][0]
        bill = self.fetchone("SELECT status FROM billing_claims WHERE billing_id = ?", (bill_id,))
        if not bill:
            messagebox.showerror("Error", "Bill not found.")
            return

        if bill["status"] == "Paid":
            messagebox.showinfo("Info", "This bill is already marked as paid.")
            return

        paid_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.cursor.execute(
            "UPDATE billing_claims SET status = 'Paid', paid_at = ? WHERE billing_id = ?",
            (paid_at, bill_id),
        )
        self.cursor.execute(
            "INSERT INTO payments (billing_id, amount_paid, payment_method, card_holder, card_last4, reference_no, status, paid_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (bill_id, 0.0, "Admin Update", "Admin", "0000", self.generate_reference(), "Paid", paid_at),
        )
        self.conn.commit()
        messagebox.showinfo("Success", "Bill marked as paid.")
        self.load_outstanding_bills()

    def generate_reference(self) -> str:
        prefix = "HC"
        token = "".join(random.choices(string.ascii_uppercase + string.digits, k=8))
        return f"{prefix}-{token}"

    def clear_tree(self, tree: ttk.Treeview) -> None:
        for row in tree.get_children():
            tree.delete(row)


def main() -> None:
    root = tk.Tk()
    app = HospitalApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
