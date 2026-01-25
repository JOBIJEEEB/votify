import tkinter as tk
from tkinter import messagebox, ttk, filedialog, simpledialog
from PIL import Image, ImageTk
import sqlite3
import hashlib
import time
import threading
import os
import re
import sys
import cv2
import qrcode
import smtplib
from datetime import datetime, timedelta
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.colors as mcolors
from pyzbar.pyzbar import decode
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders

class EmailService:

    SENDER_EMAIL = "votify.updates@gmail.com"
    SENDER_PASSWORD = "cusj rvyh jvwb yfbj"     
    SMTP_SERVER = "smtp.gmail.com"
    SMTP_PORT = 587

    @staticmethod
    def send(to_email, subject, body_content, attachment_path=None):
        def _send_task():
            if "your_app_password" in EmailService.SENDER_PASSWORD:
                print(f"Email Simulation: To {to_email}")
                return
            try:
                msg = MIMEMultipart()
                msg['From'] = f"Votify<{EmailService.SENDER_EMAIL}>"
                msg['To'] = to_email
                msg['Subject'] = subject

                html_body = f"""
                <html>
                  <body style="font-family: 'Segoe UI', sans-serif; background-color: #f4f6f8; padding: 20px;">
                    <div style="max-width: 600px; margin: 0 auto; background-color: #ffffff; border-radius: 8px; box-shadow: 0 4px 6px rgba(0,0,0,0.1);">
                      <div style="background-color: #771E1E; padding: 20px; text-align: center;">
                        <h1 style="color: #ffffff; margin: 0; letter-spacing: 2px;">VOTIFY</h1>
                      </div>
                      <div style="padding: 40px 30px; color: #333;">
                        <h2 style="color: #771E1E; border-bottom: 2px solid #eee; padding-bottom: 10px;">{subject}</h2>
                        <p style="font-size: 16px; line-height: 1.6;">{body_content}</p>
                        <div style="margin-top: 30px; padding: 15px; background-color: #f9f9f9; border-left: 4px solid #771E1E;">
                          <p style="margin: 0; font-size: 13px; color: #666; font-style: italic;">Automated Notification.</p>
                        </div>
                      </div>
                      <div style="background-color: #24292e; padding: 20px; text-align: center; color: #888; font-size: 12px;">
                        <p>&copy; 2026 Votify. John Benedict G. Hernandez - DBMS Finals</p>
                      </div>
                    </div>
                  </body>
                </html>
                """
                msg.attach(MIMEText(html_body, 'html'))

                if attachment_path and os.path.exists(attachment_path):
                    with open(attachment_path, "rb") as f:
                        part = MIMEBase("application", "octet-stream")
                        part.set_payload(f.read())
                    encoders.encode_base64(part)
                    part.add_header("Content-Disposition", f"attachment; filename= {os.path.basename(attachment_path)}")
                    msg.attach(part)

                server = smtplib.SMTP(EmailService.SMTP_SERVER, EmailService.SMTP_PORT)
                server.starttls()
                server.login(EmailService.SENDER_EMAIL, EmailService.SENDER_PASSWORD)
                server.send_message(msg)
                server.quit()
                print(f"Email sent to {to_email}")
            except Exception as e:
                print(f"Email Error: {e}")

        threading.Thread(target=_send_task, daemon=True).start()

    
    
DB_FILE = "votify_system.db"

class VotifySystem:
    
    def __init__(self, root):
        self.root = root
        self.root.withdraw()
        self.root.title("Votify")
        self.root.geometry("1280x720")
        
        try:
            icon_path = "static/LOGO1.png" 
            if os.path.exists(icon_path):
                icon_img = tk.PhotoImage(file=icon_path)
                self.root.iconphoto(False, icon_img)
        except: pass

        self.current_user = None
        self.nav_buttons = {}
        self.sections_list = ["BSCpE 1-1", "BSCpE 1-2", "BSCpE 2-1", "BSCpE 3-1", "BSCpE 4-1"]
        self.gender_list = ["Male", "Female", "Non-binary"]
        self.q_types = ["Radio (Single Choice)", "Checkbox (Multiple)", "Text Input", "Rating (1-5)"]
        
        self.colors = {
            "brand": "#771E1E", "brand_dark": "#5a1515", "dark": "#1a1a1a",
            "light": "#f4f6f8", "white": "#ffffff", "accent": "#2ecc71",
            "success": "#2ea44f", "danger": "#cb2431", "text": "#24292e", 
            "blue": "#3498db", "orange": "#e67e22", "purple": "#9b59b6",
            "badge_bg": "#f6f8fa", "badge_fg": "#24292e", "border": "#e1e4e8"
        }
        self.fonts = {
            "h1": ("Poppins", 24, "bold"), "h2": ("Poppins", 18, "bold"),
            "h3": ("Poppins", 12, "bold"), "body": ("Poppins", 10),
            "small": ("Poppins", 9), "bold": ("Poppins", 10, "bold"),
            "kpi_val": ("Poppins", 26, "bold"), "kpi_sec": ("Poppins", 12, "bold"), "kpi_lbl": ("Poppins", 9, "normal")
        }

        self.style = ttk.Style()
        self.style.theme_use('clam')
        self.style.configure("Treeview", font=self.fonts["small"], rowheight=30, background="white", borderwidth=0)
        self.style.configure("Treeview.Heading", font=("Poppins", 10, "bold"), background="#e0e0e0", relief="flat")
        self.style.map("Treeview", background=[("selected", self.colors["brand"])], foreground=[("selected", "white")])
        self.style.configure("TNotebook", background=self.colors["light"], borderwidth=0)
        self.style.configure("TNotebook.Tab", font=self.fonts["bold"], padding=[15, 5], background="#ddd", borderwidth=0)
        self.style.map("TNotebook.Tab", background=[("selected", self.colors["brand"])], foreground=[("selected", "white")])
        self.style.configure("Green.Horizontal.TProgressbar", foreground=self.colors["success"], background=self.colors["success"])

        self.init_db()
        self.show_splash_screen()

    def init_db(self):
        conn = sqlite3.connect(DB_FILE); cur = conn.cursor()
        conn.row_factory = sqlite3.Row
        cur.execute("""CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, student_id TEXT UNIQUE, first_name TEXT, middle_name TEXT, last_name TEXT, email TEXT, section TEXT, gender TEXT, password_hash TEXT, is_approved INTEGER DEFAULT 0, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""")
        cur.execute("""CREATE TABLE IF NOT EXISTS surveys (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, description TEXT, target_sections TEXT, target_gender TEXT, start_date TEXT, end_date TEXT, is_active INTEGER DEFAULT 1)""")
        cur.execute("""CREATE TABLE IF NOT EXISTS questions (id INTEGER PRIMARY KEY AUTOINCREMENT, survey_id INTEGER, text TEXT, type TEXT)""")
        cur.execute("""CREATE TABLE IF NOT EXISTS options (id INTEGER PRIMARY KEY AUTOINCREMENT, question_id INTEGER, text TEXT)""")
        cur.execute("""CREATE TABLE IF NOT EXISTS responses (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, survey_id INTEGER, question_id INTEGER, option_id INTEGER, response_text TEXT, tx_hash TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""")
        cur.execute("""CREATE TABLE IF NOT EXISTS audit_logs (id INTEGER PRIMARY KEY AUTOINCREMENT, timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP, user_name TEXT, action TEXT, category TEXT, details TEXT)""")
        try:
            apass = hashlib.sha256("admin".encode()).hexdigest()
            cur.execute("INSERT INTO users (student_id, first_name, last_name, email, password_hash, is_approved) VALUES (?,?,?,?,?,?)", ("admin", "System", "Admin", "admin@votify.com", apass, 1))
            conn.commit()
        except: pass
        conn.close()

    def log_event(self, action, category, details):
        if not self.current_user: return
        try:
            u_name = f"{self.current_user['first_name']} {self.current_user['last_name']}"
            conn = sqlite3.connect(DB_FILE)
            conn.cursor().execute("INSERT INTO audit_logs (user_name, action, category, details) VALUES (?,?,?,?)", (u_name, action, category, details))
            conn.commit(); conn.close()
        except: pass


    def center_window(self, win, w, h):
        win.update_idletasks()
        x = (win.winfo_screenwidth() // 2) - (w // 2)
        y = (win.winfo_screenheight() // 2) - (h // 2)
        win.geometry(f'{w}x{h}+{int(x)}+{int(y)}')

    def create_scrollable_area(self, parent):
        canvas = tk.Canvas(parent, bg=self.colors["light"], highlightthickness=0)
        scrollbar = tk.Scrollbar(parent, command=canvas.yview)
        scroll_frame = tk.Frame(canvas, bg=self.colors["light"])
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True); scrollbar.pack(side="right", fill="y")
        window_id = canvas.create_window((0,0), window=scroll_frame, anchor="nw")
        def on_config(e): canvas.configure(scrollregion=canvas.bbox("all"))
        def on_resize(e): canvas.itemconfig(window_id, width=e.width)
        scroll_frame.bind("<Configure>", on_config); canvas.bind("<Configure>", on_resize)
        def _on_mousewheel(event): canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        canvas.bind('<Enter>', lambda e: canvas.bind_all("<MouseWheel>", _on_mousewheel))
        canvas.bind('<Leave>', lambda e: canvas.unbind_all("<MouseWheel>"))
        return scroll_frame

    def get_logo(self, width, height, bg_color):
        """Helper to load and resize the branded logo."""
        try:
            path = "static/Title.png"
            if os.path.exists(path):
                img = Image.open(path)
                img.thumbnail((width, height), Image.Resampling.LANCZOS)
                return ImageTk.PhotoImage(img)
        except Exception: pass
        return None

    def show_splash_screen(self):
        splash = tk.Toplevel(self.root); splash.overrideredirect(True)
        splash.configure(bg=self.colors["brand"])
        self.center_window(splash, 600, 350)
        
   
        logo = self.get_logo(400, 150, self.colors["brand"])
        if logo:
            lbl = tk.Label(splash, image=logo, bg=self.colors["brand"])
            lbl.image = logo 
            lbl.pack(pady=(80, 20))
        else:
            tk.Label(splash, text="VOTIFY", font=("Poppins", 48, "bold"), fg="white", bg=self.colors["brand"]).pack(pady=(100, 10))
            
        pb = ttk.Progressbar(splash, length=400); pb.pack(pady=40)
        def load():
            for i in range(20): pb['value']=(i/20)*100; splash.update(); time.sleep(0.02)
            splash.destroy(); self.root.deiconify(); self.setup_landing()
        self.root.after(200, load)

    def setup_landing(self):
        for w in self.root.winfo_children(): w.destroy()

   
        canvas = tk.Canvas(self.root, width=1280, height=720, highlightthickness=0)
        canvas.pack(fill="both", expand=True)

       
        try:
            bg_raw = Image.open("static/bg.png")
            
            bg_raw = bg_raw.resize((1280, 720), Image.Resampling.LANCZOS)
            self.landing_bg = ImageTk.PhotoImage(bg_raw) 
            canvas.create_image(0, 0, image=self.landing_bg, anchor="nw")
        except Exception as e:
            print(f"⚠️ BG Error: {e}")
            canvas.configure(bg=self.colors["brand"]) 

        
        cx, cy = 640, 360

       
        try:
            logo_raw = Image.open("static/Title.png")
            logo_raw.thumbnail((350, 120), Image.Resampling.LANCZOS) 
            self.landing_logo = ImageTk.PhotoImage(logo_raw)
            
            canvas.create_image(cx, cy - 80, image=self.landing_logo)
        except:
            canvas.create_text(cx, cy - 80, text="VOTIFY", font=("Poppins", 48, "bold"), fill="white")
        canvas.create_text(cx, cy + 10, text="Select Portal", font=self.fonts["body"], fill="#eeeeee")
        btn_admin = tk.Button(canvas, text="ADMINISTRATOR", bg=self.colors["dark"], fg="white", 
                              font=self.fonts["bold"], width=25, pady=10, relief="flat", cursor="hand2",
                              command=lambda: self.login_modal("admin"))
        btn_student = tk.Button(canvas, text="STUDENT MEMBER", bg=self.colors["brand"], fg="white", 
                                font=self.fonts["bold"], width=25, pady=10, relief="flat", cursor="hand2",
                                command=lambda: self.login_modal("member"))
        canvas.create_window(cx, cy + 60, window=btn_admin)
        canvas.create_window(cx, cy + 130, window=btn_student)
    def login_modal(self, role):
        mod = tk.Toplevel(self.root); mod.grab_set(); mod.configure(bg="white")
        self.center_window(mod, 400, 430)
        header_text = "Admin Panel" if role == "admin" else "Student Panel"
       
        tk.Label(mod, text=header_text, font=self.fonts["h2"], bg="white", fg=self.colors["brand"]).pack(pady=(40, 20))
        def ent(lbl, show=None):
            tk.Label(mod, text=lbl, bg="white", font=self.fonts["bold"]).pack(anchor="w", padx=40)
            e = tk.Entry(mod, bg="#f0f0f0", relief="flat", font=self.fonts["body"], show=show)
            e.pack(fill="x", padx=40, ipady=8, pady=(5, 15)); return e
        u_ent = ent("Username / ID"); p_ent = ent("Password", "*")
        
        def submit(e=None):
            uid_val = u_ent.get()
            pwd_val = p_ent.get()
            conn=sqlite3.connect(DB_FILE); conn.row_factory=sqlite3.Row; cur=conn.cursor()
            h = hashlib.sha256(pwd_val.encode()).hexdigest()
            u = cur.execute("SELECT * FROM users WHERE student_id=? AND password_hash=?", (uid_val, h)).fetchone()
            conn.close()
            if u:
                if role=="member" and u['is_approved'] != 1: 
                    return messagebox.showwarning("Access Denied", "Registration pending or rejected.")
                self.current_user = dict(u); self.log_event("Login", "SECURITY", "User logged in")
                mod.destroy(); self.dashboard("admin" if uid_val=="admin" else "member")
            else: messagebox.showerror("Error", "Invalid Credentials")

        tk.Button(mod, text="LOGIN", bg=self.colors["brand"], fg="white", font=self.fonts["bold"], command=submit).pack(fill="x", padx=40, pady=10, ipady=5)
        mod.bind('<Return>', submit)
        u_ent.bind('<Return>', submit)
        p_ent.bind('<Return>', submit)

        if role == "member":
            tk.Button(mod, text="Create Account", bg="white", fg="#555", font=self.fonts["body"], bd=0, command=lambda: [mod.destroy(), self.register_modal()]).pack(pady=10)

    def register_modal(self):
        mod = tk.Toplevel(self.root); mod.grab_set(); mod.configure(bg="white")
        self.center_window(mod, 800, 600)
        header = tk.Frame(mod, bg=self.colors["brand"], height=50); header.pack(fill="x"); header.pack_propagate(False)
        tk.Label(header, text="New Account Registration", font=("Poppins", 14, "bold"), fg="white", bg=self.colors["brand"]).pack(side="left", padx=20)
        content = tk.Frame(mod, bg="white", padx=30, pady=20); content.pack(fill="both", expand=True)
        def make_field(parent, label):
            f=tk.Frame(parent, bg="white"); f.pack(side="left", fill="x", expand=True, padx=5)
            tk.Label(f, text=label, bg="white", font=self.fonts["bold"]).pack(anchor="w")
            e=tk.Entry(f, bg="#f9f9f9", relief="solid", bd=1, font=("Poppins", 10)); e.pack(fill="x", ipady=6, pady=(2, 10))
            return e
        r1 = tk.Frame(content, bg="white"); r1.pack(fill="x")
        fname = make_field(r1, "First Name"); mname = make_field(r1, "Middle"); lname = make_field(r1, "Last Name")
        r2 = tk.Frame(content, bg="white"); r2.pack(fill="x")
        sid = make_field(r2, "Student ID"); email = make_field(r2, "Email")
        r3 = tk.Frame(content, bg="white"); r3.pack(fill="x", pady=5)
        f_sec = tk.Frame(r3, bg="white"); f_sec.pack(side="left", fill="x", expand=True, padx=5)
        tk.Label(f_sec, text="Section", bg="white", font=self.fonts["bold"]).pack(anchor="w")
        sec_cb = ttk.Combobox(f_sec, values=self.sections_list, state="readonly"); sec_cb.pack(fill="x", ipady=6)
        f_gen = tk.Frame(r3, bg="white"); f_gen.pack(side="left", fill="x", expand=True, padx=5)
        tk.Label(f_gen, text="Gender", bg="white", font=self.fonts["bold"]).pack(anchor="w")
        gen_cb = ttk.Combobox(f_gen, values=self.gender_list, state="readonly"); gen_cb.pack(fill="x", ipady=6)
        r4 = tk.Frame(content, bg="white"); r4.pack(fill="x", pady=10)
        p1 = make_field(r4, "Password"); p1.config(show="*")
        p2 = make_field(r4, "Confirm"); p2.config(show="*")
        def save():
            d = {"f":fname.get(), "m":mname.get(), "l":lname.get(), "id":sid.get(), "em":email.get(), "p":p1.get(), "cp":p2.get(), "sec":sec_cb.get(), "gen":gen_cb.get()}
            if not all([d['f'], d['l'], d['id'], d['em'], d['p'], d['sec'], d['gen']]): return messagebox.showwarning("Error", "Fill required fields")
            if d['p'] != d['cp']: return messagebox.showwarning("Error", "Passwords mismatch")
            if not re.match(r"[^@]+@[^@]+\.[^@]+", d['em']): return messagebox.showwarning("Error", "Invalid Email")
            try:
                qr = qrcode.QRCode(box_size=10, border=4); qr.add_data(d['id']); qr.make(fit=True)
                img = qr.make_image(fill_color="black", back_color="white")
                if not os.path.exists("barcodes"): os.makedirs("barcodes")
                img.save(f"barcodes/{d['id']}.png")

                conn=sqlite3.connect(DB_FILE)
                conn.cursor().execute("INSERT INTO users (student_id, first_name, middle_name, last_name, email, section, gender, password_hash) VALUES (?,?,?,?,?,?,?,?)",
                                      (d['id'], d['f'], d['m'], d['l'], d['em'], d['sec'], d['gen'], hashlib.sha256(d['p'].encode()).hexdigest()))
                conn.commit(); conn.close(); mod.destroy(); messagebox.showinfo("Success", "Account Created! Wait for approval.")
                EmailService.send(d['em'], "Welcome to Votify!", f"Hello {d['f']},\n\nYour account has been created and is pending approval.")
            except Exception as ex: messagebox.showerror("Error", str(ex))
        tk.Button(content, text="REGISTER", bg=self.colors["brand"], fg="white", font=self.fonts["bold"], command=save).pack(fill="x", pady=20, ipady=8)

    
    def dashboard(self, role):
        for w in self.root.winfo_children(): w.destroy()
        side = tk.Frame(self.root, bg=self.colors["dark"], width=260); side.pack(side="left", fill="y"); side.pack_propagate(False)
        
       
        logo = self.get_logo(200, 70, self.colors["dark"])
        if logo:
            lbl = tk.Label(side, image=logo, bg=self.colors["dark"])
            lbl.image = logo
            lbl.pack(pady=40)
        else:
            tk.Label(side, text="VOTIFY", font=("Poppins", 24, "bold"), bg=self.colors["dark"], fg="white").pack(pady=40)
            
        if self.current_user: tk.Label(side, text=f"{self.current_user['first_name']}", bg=self.colors["dark"], fg="#aaa").pack()
        content = tk.Frame(self.root, bg=self.colors["light"]); content.pack(side="right", fill="both", expand=True)
        
        self.nav_buttons = {}
        def nav(t, c):
            btn = tk.Button(side, text=t, bg=self.colors["dark"], fg="white", bd=0, anchor="w", padx=20, pady=12, font=self.fonts["body"],
                            activebackground=self.colors["brand"], command=lambda: [self.set_active(btn), c()])
            btn.pack(fill="x"); self.nav_buttons[t] = btn; return btn
        
        if role == "admin":
            btn_sm = nav("📊 Survey Manager", lambda: self.admin_survey_mgr(content))
            nav("👥 User Verification", lambda: self.admin_users(content))
            nav("📈 Analytics", lambda: self.admin_analytics(content))
            nav("📜 Audit Logs", lambda: self.admin_audit_logs(content))
            self.set_active(btn_sm); self.admin_survey_mgr(content) 
        else:
            nav("📝 Active Surveys", lambda: self.mem_surveys(content))
            nav("👤 My Profile", lambda: self.mem_profile(content))
            nav("🕒 History", lambda: self.mem_history(content))
            self.mem_surveys(content)
        tk.Button(side, text="LOGOUT", bg=self.colors["brand"], fg="white", bd=0, font=self.fonts["bold"], command=lambda: [self.log_event("Logout", "SECURITY", "User logged out"), self.setup_landing()]).pack(side="bottom", fill="x", ipady=15)

    def set_active(self, btn):
        for b in self.nav_buttons.values():
            try: b.config(bg=self.colors["dark"])
            except: pass
        try: btn.config(bg=self.colors["brand"])
        except: pass

    def clear(self, f):
        for w in f.winfo_children(): w.destroy()

    def admin_audit_logs(self, p):
        self.clear(p)
        header = tk.Frame(p, bg=self.colors["light"], padx=30, pady=20); header.pack(fill="x")
        tk.Label(header, text="System Audit Logs", font=self.fonts["h2"], bg=self.colors["light"]).pack(side="left")
        
        verify_f = tk.Frame(header, bg=self.colors["light"]); verify_f.pack(side="right")
        tk.Label(verify_f, text="Verify Vote Receipt:", bg=self.colors["light"]).pack(side="left", padx=5)
        
        def verify_vote(h):
            if not h: return
            conn = sqlite3.connect(DB_FILE); conn.row_factory = sqlite3.Row
            res = conn.cursor().execute("SELECT r.*, q.text as qtext, o.text as otext, u.student_id FROM responses r JOIN questions q ON r.question_id=q.id LEFT JOIN options o ON r.option_id=o.id JOIN users u ON r.user_id=u.id WHERE r.tx_hash=?", (h,)).fetchall()
            conn.close()
            if res:
                msg = f"User ID: {res[0]['student_id']}\nTime: {res[0]['created_at']}\n\n"
                for r in res: msg += f"Q: {r['qtext']}\nA: {r['otext']}\n"
                messagebox.showinfo("Hash Verification", msg)
                self.log_event("Hash Verify", "SECURITY", f"Admin verified hash: {h}")
            else: messagebox.showerror("Error", "Hash not found in database.")

        def scan_qr_receipt():
            win = tk.Toplevel(self.root); win.title("Scan Receipt QR")
            self.center_window(win, 660, 520)
            lbl = tk.Label(win); lbl.pack()
            cap = cv2.VideoCapture(0)
            scanning = True
            
            def loop():
                nonlocal scanning
                if not scanning: return
                ret, frame = cap.read()
                if ret:
                    decoded = decode(frame)
                    if decoded:
                        scanning = False; cap.release(); win.destroy()
                        tx_hash = decoded[0].data.decode("utf-8")
                        verify_vote(tx_hash)
                        return
                    img = ImageTk.PhotoImage(image=Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)))
                    lbl.img = img; lbl.configure(image=img)
                win.after(10, loop)
            win.protocol("WM_DELETE_WINDOW", lambda: [cap.release(), win.destroy()])
            loop()

        tk.Button(verify_f, text="📷 SCAN & VERIFY", bg=self.colors["dark"], fg="white", font=self.fonts["bold"], command=scan_qr_receipt).pack(side="left", padx=5)

        list_frame = tk.Frame(p, bg="white"); list_frame.pack(fill="both", expand=True, padx=30, pady=10)
        cols = ("Timestamp", "User", "Category", "Action", "Details")
        tv = ttk.Treeview(list_frame, columns=cols, show="headings", selectmode="browse")
        for c in cols: tv.heading(c, text=c)
        tv.column("Timestamp", width=120); tv.column("User", width=100); tv.column("Category", width=80); tv.column("Action", width=150); tv.column("Details", width=300)
        sb = ttk.Scrollbar(list_frame, orient="vertical", command=tv.yview); tv.configure(yscrollcommand=sb.set)
        tv.pack(side="left", fill="both", expand=True); sb.pack(side="right", fill="y")
        
        tv.tag_configure("SECURITY", foreground="red"); tv.tag_configure("VOTING", foreground="green")
        tv.tag_configure("ADMIN", foreground="blue"); tv.tag_configure("SYSTEM", foreground="gray")

        conn = sqlite3.connect(DB_FILE)
        logs = conn.cursor().execute("SELECT timestamp, user_name, category, action, details FROM audit_logs ORDER BY id DESC").fetchall()
        conn.close()
        for l in logs: tv.insert("", "end", values=l, tags=(l[2],))

    def admin_survey_mgr(self, p):
        self.clear(p)
        header = tk.Frame(p, bg=self.colors["light"], padx=30, pady=20); header.pack(fill="x")
        tk.Label(header, text="Survey Manager", font=self.fonts["h2"], bg=self.colors["light"]).pack(side="left")
        tk.Button(header, text="+ Create Survey", bg=self.colors["brand"], fg="white", font=self.fonts["bold"], command=lambda: self.survey_builder(p)).pack(side="right")
        
        list_frame = self.create_scrollable_area(p)
        conn=sqlite3.connect(DB_FILE); conn.row_factory=sqlite3.Row
        surveys = conn.cursor().execute("SELECT * FROM surveys ORDER BY id DESC").fetchall(); conn.close()
        
        for s in surveys:
            card = tk.Frame(list_frame, bg="white", padx=20, pady=15, relief="solid", bd=1); card.pack(fill="x", padx=30, pady=8)
            left_content = tk.Frame(card, bg="white"); left_content.pack(side="left", fill="both", expand=True)
            tk.Label(left_content, text=s['title'], font=self.fonts["h3"], bg="white", fg=self.colors["text"]).pack(anchor="w")
            badge_row = tk.Frame(left_content, bg="white"); badge_row.pack(anchor="w", pady=(8, 0)) 

            def add_badge(parent, text, bg, fg="white"):
                lbl = tk.Label(parent, text=text, bg=bg, fg=fg, font=("Poppins", 8, "bold"), padx=8, pady=2)
                lbl.pack(side="left", padx=(0, 6))
            
            if s['is_active']: add_badge(badge_row, "Active", self.colors["success"]) 
            else: add_badge(badge_row, "Closed", self.colors["danger"]) 
            t_sec = s['target_sections']
            add_badge(badge_row, f"{len(t_sec.split(','))} Sections" if len(t_sec) > 30 else t_sec, self.colors["badge_bg"], self.colors["badge_fg"])
            add_badge(badge_row, f"{s['start_date']} - {s['end_date']}", "#e1e4e8", "#333")

            fr = tk.Frame(card, bg="white"); fr.pack(side="right")
            tk.Button(fr, text="📊 Results", bg=self.colors["accent"], fg="white", bd=0, padx=12, pady=2, 
                      command=lambda sid=s['id']: self.survey_report_card(p, sid, lambda: self.admin_survey_mgr(p))).pack(side="left", padx=5)

            def delete_s(sid=s['id']):
                if messagebox.askyesno("Delete", "Delete survey and ALL results?"):
                    conn=sqlite3.connect(DB_FILE)
                    conn.cursor().execute("DELETE FROM surveys WHERE id=?", (sid,))
                    conn.cursor().execute("DELETE FROM questions WHERE survey_id=?", (sid,))
                    conn.cursor().execute("DELETE FROM responses WHERE survey_id=?", (sid,))
                    conn.commit(); conn.close(); self.log_event("Delete Survey", "ADMIN", f"Deleted survey {sid}")
                    self.admin_survey_mgr(p)

            tk.Button(fr, text="🗑️", bg=self.colors["danger"], fg="white", bd=0, padx=10, pady=2, command=delete_s).pack(side="right", padx=5)
            def toggle(sid=s['id'], curr=s['is_active']):
                conn=sqlite3.connect(DB_FILE); conn.cursor().execute("UPDATE surveys SET is_active=? WHERE id=?", (0 if curr else 1, sid)); conn.commit(); conn.close()
                self.log_event("Toggle Survey", "ADMIN", f"Survey {sid} toggled")
                self.admin_survey_mgr(p)
            tk.Button(fr, text="Edit", bg=self.colors["dark"], fg="white", bd=0, padx=12, pady=2, command=lambda d=s: self.survey_builder(p, d)).pack(side="left", padx=5)
            tk.Button(fr, text="Close" if s['is_active'] else "Open", bg="#e1e4e8", fg="#24292e", bd=0, padx=12, pady=2, command=toggle).pack(side="left", padx=5)

    def survey_builder(self, p, edit_data=None):
        build = tk.Toplevel(self.root); build.grab_set(); self.center_window(build, 900, 750); build.configure(bg=self.colors["light"])
        top = tk.Frame(build, bg="white", padx=20, pady=20); top.pack(fill="x")
        tk.Label(top, text="Survey Configuration", font=self.fonts["bold"], bg="white").pack(anchor="w")
        
        has_votes = False
        if edit_data:
            conn = sqlite3.connect(DB_FILE)
            vote_count = conn.cursor().execute("SELECT COUNT(*) FROM responses WHERE survey_id=?", (edit_data['id'],)).fetchone()[0]
            conn.close()
            if vote_count > 0:
                has_votes = True
                tk.Label(top, text=f"⚠️ {vote_count} Votes Cast. Questions Locked.", fg="red", bg="#fff0f0", font=self.fonts["bold"], padx=10, pady=5).pack(fill="x", pady=5)

        title_ent = tk.Entry(top, font=("Poppins", 14), bg="#f9f9f9", relief="solid", bd=1); title_ent.pack(fill="x", pady=5)
        d_row = tk.Frame(top, bg="white"); d_row.pack(fill="x", pady=10)
        s_date = tk.Entry(d_row, width=15, bg="#f9f9f9"); s_date.pack(side="left", padx=5)
        e_date = tk.Entry(d_row, width=15, bg="#f9f9f9"); e_date.pack(side="left", padx=5)

        tf = tk.Frame(top, bg="white"); tf.pack(fill="x", pady=10)
        f_sec = tk.Frame(tf, bg="white"); f_sec.pack(side="left", fill="y")
        sec_vars = {s: tk.BooleanVar(value=True) for s in self.sections_list}
        for s, v in sec_vars.items(): tk.Checkbutton(f_sec, text=s, variable=v, bg="white").pack(anchor="w")
        
        f_gen = tk.Frame(tf, bg="white", padx=20); f_gen.pack(side="left", fill="y")
        gen_vars = {g: tk.BooleanVar(value=True) for g in self.gender_list}
        for g, v in gen_vars.items(): tk.Checkbutton(f_gen, text=g, variable=v, bg="white").pack(anchor="w")
        
        q_canvas = self.create_scrollable_area(build); questions_ui = [] 
        
        def add_q_ui(existing_q=None, existing_opts=None):
            idx = len(questions_ui)+1; cf = tk.Frame(q_canvas, bg="white", padx=15, pady=15, relief="solid", bd=1); cf.pack(fill="x", padx=20, pady=10)
            head_row = tk.Frame(cf, bg="white"); head_row.pack(fill="x")
            tk.Label(head_row, text=f"Question {idx}", font=self.fonts["bold"], bg="white").pack(side="left")
            type_var = tk.StringVar(value=self.q_types[0])
            state_setting = "disabled" if has_votes else "normal"
            type_cb = ttk.Combobox(head_row, textvariable=type_var, values=self.q_types, state="disabled" if has_votes else "readonly", width=25); type_cb.pack(side="right")
            q_txt = tk.Entry(cf, bg="#f9f9f9", width=60, state=state_setting); q_txt.pack(fill="x", pady=5)
            opt_frame = tk.Frame(cf, bg="white"); opt_frame.pack(fill="x")
            opts_entries = []
            def refresh_opts(event=None):
                for w in opt_frame.winfo_children(): w.destroy()
                opts_entries.clear()
                if "Radio" in type_var.get() or "Checkbox" in type_var.get():
                    if not has_votes:
                        btn_add = tk.Button(opt_frame, text="+ Add Option", bg="#eee", bd=0, command=lambda: add_opt_field())
                        btn_add.pack(anchor="w", pady=5); add_opt_field()
            def add_opt_field(val=""):
                row = tk.Frame(opt_frame, bg="white"); row.pack(fill="x", pady=2)
                oe = tk.Entry(row, bg="#f9f9f9", state=state_setting); oe.pack(side="left", fill="x", expand=True)
                if val: oe.insert(0, val)
                if not has_votes: tk.Button(row, text="x", fg="red", bd=0, command=lambda: [row.destroy(), opts_entries.remove(oe)]).pack(side="right")
                opts_entries.append(oe)
            type_cb.bind("<<ComboboxSelected>>", refresh_opts)
            if existing_q:
                q_txt.insert(0, existing_q['text'])
                t_map = {"radio": 0, "checkbox": 1, "text": 2, "rating": 3}
                type_cb.current(t_map.get(existing_q['type'], 0)); refresh_opts()
                if existing_opts:
                    for w in opt_frame.winfo_children(): 
                        if w.winfo_class() == "Frame": w.destroy() 
                    opts_entries.clear()
                    if not has_votes: tk.Button(opt_frame, text="+ Add Option", bg="#eee", bd=0, command=lambda: add_opt_field()).pack(anchor="w", pady=5)
                    for o in existing_opts: add_opt_field(o['text'])
            else: refresh_opts()
            questions_ui.append({"q": q_txt, "type": type_var, "opts": opts_entries})

        if edit_data:
            title_ent.insert(0, edit_data['title'])
            s_date.insert(0, edit_data['start_date']); e_date.insert(0, edit_data['end_date'])
            if edit_data['target_sections'] != "All":
                for s in sec_vars: sec_vars[s].set(s in edit_data['target_sections'])
            if edit_data['target_gender'] != "All":
                for g in gen_vars: gen_vars[g].set(g in edit_data['target_gender'])
            conn = sqlite3.connect(DB_FILE); conn.row_factory=sqlite3.Row
            qs = conn.cursor().execute("SELECT * FROM questions WHERE survey_id=?", (edit_data['id'],)).fetchall()
            for q in qs:
                opts = conn.cursor().execute("SELECT * FROM options WHERE question_id=?", (q['id'],)).fetchall()
                add_q_ui(q, opts)
            conn.close()
        else:
            title_ent.insert(0, "Survey Title")
            s_date.insert(0, datetime.now().strftime("%Y-%m-%d"))
            e_date.insert(0, (datetime.now() + timedelta(days=2)).strftime("%Y-%m-%d"))
            add_q_ui()

        if not has_votes: tk.Button(build, text="+ New Question", command=add_q_ui).pack(pady=10)
        
        def save():
            t = title_ent.get(); t_sec = ",".join([s for s, v in sec_vars.items() if v.get()]) or "All"; t_gen = ",".join([g for g, v in gen_vars.items() if v.get()]) or "All"
            conn=sqlite3.connect(DB_FILE); cur=conn.cursor()
            sid = None
            if edit_data:
                sid = edit_data['id']
                cur.execute("UPDATE surveys SET title=?, target_sections=?, target_gender=?, start_date=?, end_date=? WHERE id=?", (t, t_sec, t_gen, s_date.get(), e_date.get(), sid))
                if not has_votes: cur.execute("DELETE FROM questions WHERE survey_id=?", (sid,)) 
            else:
                cur.execute("INSERT INTO surveys (title, target_sections, target_gender, start_date, end_date) VALUES (?,?,?,?,?)", (t, t_sec, t_gen, s_date.get(), e_date.get())); sid = cur.lastrowid
            
            if not edit_data: EmailService.send("jbhernandez.contact@gmail.com", "New Survey Alert", f"Survey '{t}' is now live!")

            if not has_votes:
                for q in questions_ui:
                    q_text = q['q'].get()
                    if q_text:
                        t_raw = q['type'].get(); t_code = "radio" if "Radio" in t_raw else "checkbox" if "Checkbox" in t_raw else "rating" if "Rating" in t_raw else "text"
                        cur.execute("INSERT INTO questions (survey_id, text, type) VALUES (?,?,?)", (sid, q_text, t_code)); qid = cur.lastrowid
                        if t_code in ["radio", "checkbox"]:
                            for o in q['opts']:
                                if o.get(): cur.execute("INSERT INTO options (question_id, text) VALUES (?,?)", (qid, o.get()))
            conn.commit(); conn.close(); build.destroy(); self.admin_survey_mgr(p)

        tk.Button(build, text="SAVE SURVEY", bg=self.colors["brand"], fg="white", font=self.fonts["bold"], command=save).pack(fill="x", pady=10)


    def admin_users(self, p):
        self.clear(p)
        header = tk.Frame(p, bg=self.colors["light"], padx=30, pady=20); header.pack(fill="x")
        tk.Label(header, text="User Verification", font=self.fonts["h2"], bg=self.colors["light"]).pack(side="left")
        
        filter_f = tk.Frame(header, bg=self.colors["light"]); filter_f.pack(side="right")
        tk.Label(filter_f, text="Search:", bg=self.colors["light"]).pack(side="left", padx=5)
        search_ent = tk.Entry(filter_f, width=20, font=self.fonts["body"]); search_ent.pack(side="left")
        tk.Label(filter_f, text="Section:", bg=self.colors["light"]).pack(side="left", padx=(10, 5))
        sec_var = tk.StringVar(value="All")
        sec_filter = ttk.Combobox(filter_f, textvariable=sec_var, values=["All"] + self.sections_list, state="readonly", width=10); sec_filter.pack(side="left")
        
        def apply_filter(): refresh_all_tabs()
        def reset_filter(): search_ent.delete(0, tk.END); sec_var.set("All"); refresh_all_tabs()
        tk.Button(filter_f, text="GO", bg=self.colors["dark"], fg="white", bd=0, padx=10, command=apply_filter).pack(side="left", padx=5)
        tk.Button(filter_f, text="RESET", bg="#999", fg="white", bd=0, padx=10, command=reset_filter).pack(side="left")

        nb = ttk.Notebook(p); nb.pack(fill="both", expand=True, padx=30, pady=10)
        
        def build_tab(parent, is_pending=False, can_reapprove=False):
            f = tk.Frame(parent, bg="white"); f.pack(fill="both", expand=True, padx=10, pady=10)
            tv = ttk.Treeview(f, columns=("ID", "Name", "Email", "Section"), show="headings")
            for c in ("ID", "Name", "Email", "Section"): tv.heading(c, text=c)
            sb = ttk.Scrollbar(f, orient="vertical", command=tv.yview); tv.configure(yscrollcommand=sb.set)
            tv.pack(side="left", fill="both", expand=True); sb.pack(side="right", fill="y")
            
            if is_pending or can_reapprove:
                bf = tk.Frame(parent, bg="white", pady=5); bf.pack(fill="x", padx=10)
                def act(action):
                    sel = tv.selection()
                    if not sel: return
                    if not messagebox.askyesno("Confirm", f"{action} this user?"): return
                    sid = tv.item(sel[0])['values'][0]; email = tv.item(sel[0])['values'][2]
                    conn = sqlite3.connect(DB_FILE)
                    st = 1 if action=="Approve" else -1
                    conn.cursor().execute("UPDATE users SET is_approved=? WHERE student_id=?", (st, sid))
                    conn.commit(); conn.close(); refresh_all_tabs(); 
                    EmailService.send(email, f"Votify: Account {action}d", "Your account status has been updated.")
                    self.log_event(f"User {action}", "ADMIN", f"User {sid} was {action.lower()}d")
                if can_reapprove: tk.Button(bf, text="RE-APPROVE", bg=self.colors["accent"], fg="white", command=lambda: act("Approve")).pack(side="right", padx=5)
                else:
                    tk.Button(bf, text="REJECT", bg=self.colors["danger"], fg="white", command=lambda: act("Reject")).pack(side="right", padx=5)
                    tk.Button(bf, text="APPROVE", bg=self.colors["accent"], fg="white", command=lambda: act("Approve")).pack(side="right", padx=5)
            return tv

        t1 = tk.Frame(nb, bg="white"); t2 = tk.Frame(nb, bg="white"); t3 = tk.Frame(nb, bg="white")
        nb.add(t1, text="Pending"); nb.add(t2, text="Active"); nb.add(t3, text="Rejected")
        tv_pend = build_tab(t1, is_pending=True)
        tv_act = build_tab(t2)
        tv_rej = build_tab(t3, can_reapprove=True)

        def refresh_all_tabs():
            conn=sqlite3.connect(DB_FILE); conn.row_factory=sqlite3.Row
            rows = conn.cursor().execute("SELECT * FROM users").fetchall(); conn.close()
            term = search_ent.get().strip().lower(); sec = sec_var.get()
            filtered = [u for u in rows if (not term or term in u['first_name'].lower() or term in u['student_id'].lower()) and (sec == "All" or u['section'] == sec)]
            
            p_cnt = len([u for u in filtered if u['is_approved']==0])
            a_cnt = len([u for u in filtered if u['is_approved']==1])
            r_cnt = len([u for u in filtered if u['is_approved']==-1])
            nb.tab(0, text=f"⏳ Pending ({p_cnt})"); nb.tab(1, text=f"✅ Active ({a_cnt})"); nb.tab(2, text=f"❌ Rejected ({r_cnt})")

            for t in [tv_pend, tv_act, tv_rej]:
                for i in t.get_children(): t.delete(i)
            
            for u in filtered:
                vals = (u['student_id'], f"{u['first_name']} {u['last_name']}", u['email'], u['section'])
                if u['is_approved'] == 0: tv_pend.insert("", "end", values=vals)
                elif u['is_approved'] == 1: tv_act.insert("", "end", values=vals)
                elif u['is_approved'] == -1: tv_rej.insert("", "end", values=vals)

        refresh_all_tabs()

    def admin_analytics(self, p):
        self.clear(p)
        header = tk.Frame(p, bg=self.colors["light"], padx=30, pady=20); header.pack(fill="x")
        tk.Label(header, text="Analytics Overview", font=self.fonts["h2"], bg=self.colors["light"]).pack(side="left")
        
        scroll_area = self.create_scrollable_area(p)
        conn = sqlite3.connect(DB_FILE); conn.row_factory = sqlite3.Row; cur = conn.cursor()
        
        total_votes = cur.execute("""SELECT COUNT(*) FROM responses r JOIN surveys s ON r.survey_id = s.id WHERE s.is_active IN (0, 1)""").fetchone()[0]
        total_users = cur.execute("SELECT COUNT(*) FROM users WHERE is_approved=1 AND student_id != 'admin'").fetchone()[0]
        active_surveys = cur.execute("SELECT COUNT(*) FROM surveys WHERE is_active=1").fetchone()[0]
        closed_surveys = cur.execute("SELECT COUNT(*) FROM surveys WHERE is_active=0").fetchone()[0]
        
        kpi_row = tk.Frame(scroll_area, bg=self.colors["light"]); kpi_row.pack(fill="x", padx=20, pady=10)
        
        def draw_colored_card(parent, title, main_val, sub_val, icon, accent_color, desc):
            card = tk.Frame(parent, bg="white", padx=20, pady=20, relief="flat")
            card.pack(side="left", fill="x", expand=True, padx=10)
            strip = tk.Frame(card, bg=accent_color, width=5); strip.place(x=0, y=0, relheight=1.0)
            tk.Label(card, text=main_val, font=self.fonts["kpi_val"], bg="white", fg=self.colors["text"]).pack(anchor="w", padx=(10,0))
            if sub_val: tk.Label(card, text=sub_val, font=self.fonts["kpi_sec"], bg="white", fg=accent_color).pack(anchor="w", padx=(10,0))
            tk.Label(card, text=title, font=self.fonts["kpi_lbl"], bg="white", fg="#555").pack(anchor="w", padx=(10,0))
            tk.Label(card, text=desc, font=("Poppins", 8), bg="white", fg="#999").pack(anchor="w", padx=(10,0))
            tk.Label(card, text=icon, font=("Segoe UI", 16), bg="white", fg=accent_color).place(relx=0.85, rely=0.1)

        draw_colored_card(kpi_row, "Registered Users", str(total_users), None, "👥", self.colors["blue"], "Eligible students")
        draw_colored_card(kpi_row, "Active Surveys", str(active_surveys), None, "🔥", self.colors["orange"], "Currently voting")
        draw_colored_card(kpi_row, "Closed Surveys", str(closed_surveys), None, "✅", self.colors["purple"], "Historic data")
        draw_colored_card(kpi_row, "Total Votes Cast", str(total_votes), None, "🗳️", self.colors["success"], "All-time engagement")


        health_frame = tk.Frame(scroll_area, bg="white", padx=20, pady=20); health_frame.pack(fill="x", padx=30, pady=20)
        tk.Label(health_frame, text="System Dashboard", font=self.fonts["h3"], bg="white").pack(anchor="w", pady=(0, 20))
        grid_f = tk.Frame(health_frame, bg="white"); grid_f.pack(fill="x")
        grid_f.columnconfigure(0, weight=1); grid_f.columnconfigure(1, weight=1); grid_f.columnconfigure(2, weight=1)


        unique_voters = cur.execute("SELECT COUNT(DISTINCT user_id) FROM responses").fetchone()[0]
        voter_base_pct = (unique_voters / total_users * 100) if total_users > 0 else 0.0
        
        f1 = tk.Frame(grid_f, bg="white"); f1.grid(row=0, column=0, sticky="nsew", padx=10)
        tk.Label(f1, text="Active Voter Base", font=("Poppins", 10, "bold"), bg="white", fg="#777").pack(anchor="w")
        tk.Label(f1, text=f"{voter_base_pct:.1f}%", font=("Poppins", 20, "bold"), bg="white", fg=self.colors["brand"]).pack(anchor="w", pady=5)
        tk.Label(f1, text=f"({unique_voters} unique students voted)", font=("Poppins", 8), bg="white", fg="#999").pack(anchor="w")
        pb = ttk.Progressbar(f1, orient="horizontal", mode="determinate", length=200, style="Green.Horizontal.TProgressbar")
        pb['value'] = voter_base_pct; pb.pack(anchor="w", fill="x", pady=5)

 
        f2 = tk.Frame(grid_f, bg="white"); f2.grid(row=0, column=1, sticky="nsew", padx=10)
        top_sec_row = cur.execute("SELECT u.section, COUNT(DISTINCT r.user_id) as c FROM responses r JOIN users u ON r.user_id=u.id GROUP BY u.section ORDER BY c DESC LIMIT 1").fetchone()
        top_sec = top_sec_row[0] if top_sec_row else "N/A"
        tk.Label(f2, text="Most Active Section", font=("Poppins", 10, "bold"), bg="white", fg="#777").pack(anchor="w")
        tk.Label(f2, text=top_sec, font=("Poppins", 20, "bold"), bg="white", fg=self.colors["text"]).pack(anchor="w", pady=5)
        tk.Label(f2, text="🏆 Leading Engagement", font=("Poppins", 9), bg="white", fg=self.colors["orange"]).pack(anchor="w")


        f3 = tk.Frame(grid_f, bg="white"); f3.grid(row=0, column=2, sticky="nsew", padx=10)
        tk.Label(f3, text="Registered by Year", font=("Poppins", 10, "bold"), bg="white", fg="#777").pack(anchor="w", pady=(0,5))
        y_container = tk.Frame(f3, bg="white"); y_container.pack(fill="both", expand=True)
        
        for i in range(1, 5):
            c = cur.execute(f"SELECT COUNT(*) FROM users WHERE section LIKE '%{i}-%'").fetchone()[0]
            row = tk.Frame(y_container, bg="white"); row.pack(fill="x", pady=2)
            tk.Label(row, text=f"{i}st Year" if i==1 else f"{i}nd Year" if i==2 else f"{i}rd Year" if i==3 else f"{i}th Year", font=("Poppins", 9), bg="white", fg="#555").pack(side="left")
            tk.Label(row, text=str(c), font=("Poppins", 9, "bold"), bg="white", fg=self.colors["text"]).pack(side="right")

        list_row = tk.Frame(scroll_area, bg=self.colors["light"]); list_row.pack(fill="both", expand=True, padx=30, pady=20)
        list_left = tk.Frame(list_row, bg=self.colors["light"]); list_left.pack(side="left", fill="both", expand=True, padx=(0, 10))
        list_right = tk.Frame(list_row, bg=self.colors["light"]); list_right.pack(side="right", fill="both", expand=True, padx=(10, 0))
        
        def draw_mini_list(parent, title, items, color):
            f = tk.Frame(parent, bg="white", padx=15, pady=15); f.pack(fill="x", pady=5)
            tk.Label(f, text=title, font=("Poppins", 11, "bold"), fg=color, bg="white").pack(anchor="w", pady=(0, 5))
            if not items: tk.Label(f, text="No surveys", font=self.fonts["small"], bg="white", fg="#999").pack(anchor="w")
            for s in items:
                row = tk.Frame(f, bg="white", cursor="hand2"); row.pack(fill="x", pady=2)
                lbl = tk.Label(row, text=f"• {s['title']}", font=self.fonts["body"], bg="white", cursor="hand2")
                lbl.pack(side="left")
                cb = lambda e, sid=s['id']: self.survey_report_card(p, sid, lambda: self.admin_analytics(p))
                row.bind("<Button-1>", cb); lbl.bind("<Button-1>", cb)
        
        surveys = cur.execute("SELECT * FROM surveys ORDER BY id DESC").fetchall()
        draw_mini_list(list_left, "OPEN SURVEYS", [s for s in surveys if s['is_active']], self.colors["success"])
        draw_mini_list(list_right, "CLOSED SURVEYS", [s for s in surveys if not s['is_active']], self.colors["danger"])

        conn.close()
    def survey_report_card(self, p, sid, back_cmd):
        self.clear(p)
        
        root_frame = tk.Frame(p, bg=self.colors["light"]); root_frame.pack(fill="both", expand=True)
        sidebar = tk.Frame(root_frame, bg="white", width=200, padx=10, pady=20, relief="solid", bd=1)
        sidebar.pack(side="left", fill="y")
        content = tk.Frame(root_frame, bg=self.colors["light"]); content.pack(side="right", fill="both", expand=True)
        
        tk.Button(sidebar, text="← Back", bg="#eee", bd=0, command=back_cmd).pack(fill="x", pady=(0, 20))
        tk.Label(sidebar, text="FILTER VIEW", font=("Poppins", 10, "bold"), bg="white", fg="#999").pack(anchor="w")
        
        def load_view(year_filter=None):
            for w in content.winfo_children(): w.destroy()
            
            conn = sqlite3.connect(DB_FILE); conn.row_factory = sqlite3.Row; cur = conn.cursor()
            survey = cur.execute("SELECT * FROM surveys WHERE id=?", (sid,)).fetchone()
            
            h_frame = tk.Frame(content, bg="white", padx=20, pady=15); h_frame.pack(fill="x", padx=20, pady=10)
            tk.Label(h_frame, text=survey['title'], font=self.fonts["h2"], bg="white").pack(anchor="w")
            subtitle = f"View: {year_filter + ' Year' if year_filter else 'Overall Results'}"
            tk.Label(h_frame, text=subtitle, font=self.fonts["bold"], fg=self.colors["brand"], bg="white").pack(anchor="w")
            
            scroll = self.create_scrollable_area(content)
            
            questions = cur.execute("SELECT * FROM questions WHERE survey_id=?", (sid,)).fetchall()
            for q in questions:
                if q['type'] not in ['radio', 'rating']: continue
                
                q_box = tk.Frame(scroll, bg="white", padx=15, pady=10, relief="solid", bd=1)
                q_box.pack(fill="x", pady=5, padx=20)
                tk.Label(q_box, text=q['text'], font=("Poppins", 11, "bold"), bg="white").pack(anchor="w")
                
                opts = cur.execute("SELECT id, text FROM options WHERE question_id=?", (q['id'],)).fetchall()
                opt_names = [o['text'] for o in opts]
                counts = []
                
                for o in opts:
                    base_query = "SELECT COUNT(r.id) FROM responses r JOIN users u ON r.user_id=u.id WHERE r.question_id=? AND r.option_id=?"
                    q_params = [q['id'], o['id']]
                    if year_filter:
                        base_query += " AND u.section LIKE ?"
                        q_params.append(f"%{year_filter}-%")
                    cnt = cur.execute(base_query, q_params).fetchone()[0]
                    counts.append(cnt)
                
                if sum(counts) > 0:
                    fig = plt.Figure(figsize=(8, 3), dpi=100)
                    ax = fig.add_subplot(111)
                    bars = ax.barh(opt_names, counts, color="#3498db")
                    ax.set_xlabel("Votes")
                    ax.spines['top'].set_visible(False); ax.spines['right'].set_visible(False)
                    for bar, count in zip(bars, counts):
                        ax.text(bar.get_width(), bar.get_y() + bar.get_height()/2, f" {count}", ha='left', va='center', fontweight='bold')
                    fig.tight_layout()
                    FigureCanvasTkAgg(fig, master=q_box).get_tk_widget().pack(fill="both", expand=True)
                else:
                    tk.Label(q_box, text="No votes in this category.", bg="white", fg="#777").pack()
            conn.close()

        def side_btn(txt, yr):
            tk.Button(sidebar, text=txt, bg="white", bd=1, relief="solid", pady=5, command=lambda: load_view(yr)).pack(fill="x", pady=2)
        
        side_btn("Overall Results", None)
        side_btn("1st Year", "1")
        side_btn("2nd Year", "2")
        side_btn("3rd Year", "3")
        side_btn("4th Year", "4")
        load_view()

    def mem_surveys(self, p):
        self.clear(p)
        tk.Label(p, text="Active Surveys", font=self.fonts["h2"], bg=self.colors["light"]).pack(pady=20, padx=30, anchor="w")
        scroll = self.create_scrollable_area(p)
        conn=sqlite3.connect(DB_FILE); conn.row_factory=sqlite3.Row
        rows = conn.cursor().execute("SELECT * FROM surveys WHERE is_active=1").fetchall(); u = self.current_user
        for s in rows:
            if s['target_sections'] != "All" and u['section'] not in s['target_sections']: continue
            if s['target_gender'] != "All" and u['gender'] not in s['target_gender']: continue
            c = tk.Frame(scroll, bg="white", padx=20, pady=20); c.pack(fill="x", padx=30, pady=10)
            tk.Label(c, text=s['title'], font=self.fonts["h3"], bg="white").pack(side="left")
            taken = conn.cursor().execute("SELECT id FROM responses WHERE user_id=? AND survey_id=?", (u['id'], s['id'])).fetchone()
            if taken: tk.Label(c, text="Completed ✅", fg="green", bg="white", font=self.fonts["bold"]).pack(side="right")
            else: tk.Button(c, text="Start", bg=self.colors["brand"], fg="white", command=lambda sid=s['id']: self.mem_vote_form(p, sid)).pack(side="right")
        conn.close()

    def mem_vote_form(self, p, sid):
        self.clear(p)
        conn=sqlite3.connect(DB_FILE); conn.row_factory=sqlite3.Row; cur=conn.cursor()
        title = cur.execute("SELECT title FROM surveys WHERE id=?", (sid,)).fetchone()['title']
        qs = cur.execute("SELECT * FROM questions WHERE survey_id=?", (sid,)).fetchall()
        tk.Label(p, text=title, font=self.fonts["h1"], bg=self.colors["light"]).pack(pady=20)
        scroll = self.create_scrollable_area(p); answers = {} 
        for idx, q in enumerate(qs):
            card = tk.Frame(scroll, bg="white", padx=20, pady=20); card.pack(fill="x", padx=30, pady=10)
            tk.Label(card, text=f"{idx+1}. {q['text']}", font=self.fonts["h3"], bg="white").pack(anchor="w")
            if q['type'] == "radio":
                var = tk.IntVar(); answers[q['id']] = {"type": "r", "val": var}
                opts = cur.execute("SELECT * FROM options WHERE question_id=?", (q['id'],)).fetchall()
                for o in opts: tk.Radiobutton(card, text=o['text'], variable=var, value=o['id'], bg="white").pack(anchor="w", padx=10)
            elif q['type'] == "checkbox":
                opts = cur.execute("SELECT * FROM options WHERE question_id=?", (q['id'],)).fetchall()
                c_vars = []; answers[q['id']] = {"type": "c", "val": c_vars}
                for o in opts:
                    cv = tk.IntVar(); tk.Checkbutton(card, text=o['text'], variable=cv, bg="white").pack(anchor="w", padx=10)
                    c_vars.append((o['id'], cv))
            elif q['type'] == "text":
                e = tk.Text(card, height=3, bg="#f9f9f9"); e.pack(fill="x", padx=10); answers[q['id']] = {"type": "t", "val": e}
            elif q['type'] == "rating":
                var = tk.IntVar(); answers[q['id']] = {"type": "r", "val": var}
                tk.Scale(card, from_=1, to=5, orient="horizontal", variable=var, bg="white").pack(anchor="w", padx=10, fill="x")
        def submit():
            tx = hashlib.sha256(str(time.time()).encode()).hexdigest()[:12]
            for qid, data in answers.items():
                if data['type'] == 'r': 
                    val = data['val'].get()
                    if val: cur.execute("INSERT INTO responses (user_id, survey_id, question_id, option_id, tx_hash) VALUES (?,?,?,?,?)", (self.current_user['id'], sid, qid, val, tx))
                elif data['type'] == 't':
                    txt = data['val'].get("1.0", "end-1c")
                    if txt.strip(): cur.execute("INSERT INTO responses (user_id, survey_id, question_id, response_text, tx_hash) VALUES (?,?,?,?,?)", (self.current_user['id'], sid, qid, txt, tx))
                elif data['type'] == 'c':
                    for oid, cv in data['val']:
                        if cv.get(): cur.execute("INSERT INTO responses (user_id, survey_id, question_id, option_id, tx_hash) VALUES (?,?,?,?,?)", (self.current_user['id'], sid, qid, oid, tx))
            conn.commit(); conn.close()

            qr = qrcode.QRCode(box_size=10, border=4)
            qr.add_data(tx)
            qr.make(fit=True)
            img = qr.make_image(fill_color="black", back_color="white")
            if not os.path.exists("receipts"): os.makedirs("receipts")
            path = f"receipts/{tx}.png"
            img.save(path)
            
            EmailService.send(self.current_user['email'], "Vote Receipt", f"Ref: {tx}", path)
            messagebox.showinfo("Success", "Vote Cast!"); self.mem_surveys(p)
        tk.Button(p, text="SUBMIT VOTE", bg=self.colors["accent"], fg="white", font=self.fonts["bold"], command=submit).pack(pady=20)

    def mem_profile(self, p):
        self.clear(p); tk.Label(p, text="My Profile", font=self.fonts["h2"], bg=self.colors["light"]).pack(pady=20, padx=30, anchor="w")
        u = self.current_user; card = tk.Frame(p, bg="white", padx=30, pady=30); card.pack(fill="x", padx=30)
        def row(k, v):
            f = tk.Frame(card, bg="white"); f.pack(fill="x", pady=5)
            tk.Label(f, text=k, font=self.fonts["bold"], bg="white", width=15, anchor="w").pack(side="left")
            tk.Label(f, text=v, bg="white").pack(side="left")
        row("Name:", f"{u['first_name']} {u['middle_name']} {u['last_name']}"); row("Student ID:", u['student_id']); row("Section:", u['section']); row("Gender:", u['gender'])

    def mem_history(self, p):
        self.clear(p); tk.Label(p, text="Voting History", font=self.fonts["h2"], bg=self.colors["light"]).pack(pady=20, padx=30, anchor="w")
        scroll = self.create_scrollable_area(p)
        conn=sqlite3.connect(DB_FILE); conn.row_factory=sqlite3.Row
        rows = conn.cursor().execute("SELECT DISTINCT s.title, r.tx_hash FROM responses r JOIN surveys s ON r.survey_id=s.id WHERE r.user_id=?", (self.current_user['id'],)).fetchall()
        for r in rows:
            c = tk.Frame(scroll, bg="white", padx=20, pady=15); c.pack(fill="x", padx=30, pady=5)
            tk.Label(c, text=r['title'], font=self.fonts["h3"], bg="white").pack(side="left")
            def view_choices(h=r['tx_hash']):
                pwd = simpledialog.askstring("Security Check", "Enter password:", show='*')
                if not pwd: return
                if hashlib.sha256(pwd.encode()).hexdigest() == self.current_user['password_hash']:
                    res = conn.cursor().execute("SELECT q.text as qt, COALESCE(o.text, r.response_text) as ans FROM responses r JOIN questions q ON r.question_id=q.id LEFT JOIN options o ON r.option_id=o.id WHERE r.tx_hash=?", (h,)).fetchall()
                    msg = "\n".join([f"Q: {row['qt']}\nA: {row['ans']}" for row in res])
                    messagebox.showinfo("Choices", msg)
                else: messagebox.showerror("Error", "Incorrect Password")
            tk.Button(c, text="View Choices", bg="#ddd", bd=0, command=view_choices).pack(side="right", padx=10)
            tk.Label(c, text=f"Ref: {r['tx_hash']}", bg="white", fg="#777").pack(side="right")

    def clear(self, f):
        for w in f.winfo_children(): w.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = VotifySystem(root)
    root.mainloop()