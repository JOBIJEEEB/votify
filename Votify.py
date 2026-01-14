import tkinter as tk
from tkinter import messagebox, ttk, filedialog, simpledialog
from PIL import Image, ImageTk
import sqlite3
import hashlib
import time
import threading
import os
import re
import cv2
from pyzbar.pyzbar import decode
import barcode
from barcode.writer import ImageWriter

# Analytics
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import matplotlib.dates as mdates
from datetime import datetime, timedelta
import matplotlib.colors as mcolors

# --- MOCK EMAIL SERVICE ---
class EmailService:
    @staticmethod
    def send(to_email, subject, body, attachment=None):
        print(f"\n[EMAIL SENT] To: {to_email} | Subject: {subject}")
        if attachment: print(f"Attachment: {attachment}")

# --- DATABASE ---
DB_FILE = "votify_system.db"

class VotifySystem:
    def __init__(self, root):
        self.root = root
        self.root.withdraw()
        self.root.title("Votify System v18.1")
        self.root.geometry("1280x720")
        
        self.current_user = None
        self.nav_buttons = {}
        self.sections_list = ["BSCpE 1-1", "BSCpE 1-2", "BSCpE 2-1", "BSCpE 3-1", "BSCpE 4-1"]
        self.gender_list = ["Male", "Female", "Non-binary", "Prefer not to say"]
        self.q_types = ["Radio (Single Choice)", "Checkbox (Multiple)", "Text Input", "Rating (1-5)"]
        
        self.colors = {
            "brand": "#771E1E", "brand_dark": "#5a1515", "dark": "#1a1a1a",
            "light": "#f4f6f8", "white": "#ffffff", "accent": "#2ecc71",
            "success": "#2ea44f", "danger": "#cb2431", "text": "#24292e", 
            "border": "#e1e4e8", "badge_bg": "#f6f8fa", "badge_fg": "#24292e",
            "trend_green": "#2ecc71"
        }
        self.fonts = {
            "h1": ("Segoe UI", 24, "bold"), "h2": ("Segoe UI", 18, "bold"),
            "h3": ("Segoe UI", 12, "bold"), "body": ("Segoe UI", 10),
            "small": ("Segoe UI", 9), "bold": ("Segoe UI", 10, "bold"),
            "kpi_val": ("Segoe UI", 24, "bold"), "kpi_lbl": ("Segoe UI", 9, "normal")
        }

        self.style = ttk.Style()
        self.style.theme_use('clam')
        self.style.configure("Treeview", font=self.fonts["small"], rowheight=30, background="white", borderwidth=0)
        self.style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"), background="#e0e0e0", relief="flat")
        self.style.map("Treeview", background=[("selected", self.colors["brand"])], foreground=[("selected", "white")])
        self.style.configure("TNotebook", background=self.colors["light"], borderwidth=0)
        self.style.configure("TNotebook.Tab", font=self.fonts["bold"], padding=[15, 5], background="#ddd", borderwidth=0)
        self.style.map("TNotebook.Tab", background=[("selected", self.colors["brand"])], foreground=[("selected", "white")])

        self.init_db()
        self.show_splash_screen()

    def init_db(self):
        conn = sqlite3.connect(DB_FILE); cur = conn.cursor()
        conn.row_factory = sqlite3.Row
        cur.execute("""CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, student_id TEXT UNIQUE, first_name TEXT, middle_name TEXT, last_name TEXT, email TEXT, section TEXT, gender TEXT, password_hash TEXT, is_approved INTEGER DEFAULT 0, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""")
        cur.execute("""CREATE TABLE IF NOT EXISTS surveys (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, description TEXT, target_sections TEXT, target_gender TEXT, is_active INTEGER DEFAULT 1)""")
        cur.execute("""CREATE TABLE IF NOT EXISTS questions (id INTEGER PRIMARY KEY AUTOINCREMENT, survey_id INTEGER, text TEXT, type TEXT)""")
        cur.execute("""CREATE TABLE IF NOT EXISTS options (id INTEGER PRIMARY KEY AUTOINCREMENT, question_id INTEGER, text TEXT)""")
        cur.execute("""CREATE TABLE IF NOT EXISTS responses (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, survey_id INTEGER, question_id INTEGER, option_id INTEGER, response_text TEXT, tx_hash TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""")
        try:
            apass = hashlib.sha256("admin".encode()).hexdigest()
            cur.execute("INSERT INTO users (student_id, first_name, last_name, email, password_hash, is_approved) VALUES (?,?,?,?,?,?)", ("admin", "System", "Admin", "admin@votify.com", apass, 1))
            conn.commit()
        except: pass
        conn.close()

    # --- UTILS ---
    def center_window(self, win, w, h):
        win.update_idletasks()
        x = (win.winfo_screenwidth() // 2) - (w // 2)
        y = (win.winfo_screenheight() // 2) - (h // 2)
        win.geometry(f'{w}x{h}+{int(x)}+{int(y)}')

    def show_loading(self, task, callback):
        ov = tk.Toplevel(self.root); ov.overrideredirect(True)
        ov.configure(bg="white", highlightthickness=1, highlightbackground="#ccc")
        self.center_window(ov, 300, 150)
        tk.Label(ov, text="Please Wait...", font=self.fonts["h3"], bg="white", fg=self.colors["brand"]).pack(pady=(20, 5))
        tk.Label(ov, text=task, font=self.fonts["small"], bg="white").pack(pady=5)
        pb = ttk.Progressbar(ov, mode="indeterminate"); pb.pack(fill="x", padx=30, pady=10); pb.start()
        def run():
            time.sleep(0.5); self.root.after(0, lambda: [ov.destroy(), callback()])
        threading.Thread(target=run).start()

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

    # --- SPLASH & AUTH ---
    def show_splash_screen(self):
        splash = tk.Toplevel(self.root); splash.overrideredirect(True)
        splash.configure(bg=self.colors["brand"])
        self.center_window(splash, 600, 350)
        tk.Label(splash, text="VOTIFY", font=("Segoe UI", 48, "bold"), fg="white", bg=self.colors["brand"]).pack(pady=(100, 10))
        pb = ttk.Progressbar(splash, length=400); pb.pack(pady=40)
        def load():
            for i in range(20): pb['value']=(i/20)*100; splash.update(); time.sleep(0.02)
            splash.destroy(); self.root.deiconify(); self.setup_landing()
        self.root.after(200, load)

    def setup_landing(self):
        for w in self.root.winfo_children(): w.destroy()
        self.nav_buttons = {} 
        bg = tk.Frame(self.root, bg=self.colors["brand"]); bg.pack(fill="both", expand=True)
        card = tk.Frame(bg, bg="white", padx=50, pady=50); card.place(relx=0.5, rely=0.5, anchor="center")
        tk.Label(card, text="VOTIFY", font=("Segoe UI", 32, "bold"), fg=self.colors["brand"], bg="white").pack()
        tk.Label(card, text="Select Portal", font=self.fonts["body"], fg="#777", bg="white").pack(pady=(0, 30))
        tk.Button(card, text="ADMINISTRATOR", bg=self.colors["dark"], fg="white", font=self.fonts["bold"], width=25, pady=10, relief="flat", command=lambda: self.login_modal("admin")).pack(pady=10)
        tk.Button(card, text="STUDENT MEMBER", bg=self.colors["brand"], fg="white", font=self.fonts["bold"], width=25, pady=10, relief="flat", command=lambda: self.login_modal("member")).pack(pady=10)

    def login_modal(self, role):
        mod = tk.Toplevel(self.root); mod.grab_set(); mod.configure(bg="white")
        self.center_window(mod, 400, 550)
        tk.Label(mod, text=f"{role.upper()} LOGIN", font=self.fonts["h2"], bg="white", fg=self.colors["brand"]).pack(pady=(30, 5))
        def ent(lbl, show=None):
            tk.Label(mod, text=lbl, bg="white", font=self.fonts["bold"]).pack(anchor="w", padx=40)
            e = tk.Entry(mod, bg="#f0f0f0", relief="flat", font=self.fonts["body"], show=show)
            e.pack(fill="x", padx=40, ipady=8, pady=(5, 15)); return e
        u_ent = ent("Username / ID"); p_ent = ent("Password", "*")
        def submit(e=None):
            self.show_loading("Verifying...", lambda: self.verify_login(u_ent.get(), p_ent.get(), role, mod))
        tk.Button(mod, text="LOGIN", bg=self.colors["brand"], fg="white", font=self.fonts["bold"], command=submit).pack(fill="x", padx=40, pady=10, ipady=5)
        mod.bind('<Return>', submit)
        if role == "member":
            tk.Button(mod, text="📷 SCAN ID", bg=self.colors["dark"], fg="white", font=self.fonts["bold"], command=lambda: self.scanner(mod)).pack(fill="x", padx=40, pady=5)
            tk.Button(mod, text="Create Account", bg="white", fg="#555", font=self.fonts["body"], bd=0, command=lambda: [mod.destroy(), self.register_modal()]).pack(pady=10)

    def verify_login(self, uid, pwd, role, mod):
        conn=sqlite3.connect(DB_FILE); conn.row_factory=sqlite3.Row; cur=conn.cursor()
        h = hashlib.sha256(pwd.encode()).hexdigest()
        u = cur.execute("SELECT * FROM users WHERE student_id=? AND password_hash=?", (uid, h)).fetchone()
        conn.close()
        if u:
            if role=="member":
                if u['is_approved'] == 0: return messagebox.showwarning("Pending", "Your registration is still pending approval.")
                if u['is_approved'] == -1: return messagebox.showerror("Rejected", "Your registration was REJECTED by Admin.")
            self.current_user = dict(u); mod.destroy(); self.dashboard("admin" if uid=="admin" else "member")
        else: messagebox.showerror("Error", "Invalid Credentials")

    def register_modal(self):
        mod = tk.Toplevel(self.root); mod.grab_set(); mod.configure(bg="white")
        self.center_window(mod, 600, 700)
        header = tk.Frame(mod, bg=self.colors["brand"], height=60); header.pack(fill="x"); header.pack_propagate(False)
        tk.Label(header, text="New Account Registration", font=("Segoe UI", 14, "bold"), fg="white", bg=self.colors["brand"]).pack(side="left", padx=20)
        content = tk.Frame(mod, bg="white", padx=30, pady=20); content.pack(fill="both", expand=True)
        def make_field(parent, label):
            f=tk.Frame(parent, bg="white"); f.pack(side="left", fill="x", expand=True, padx=5)
            tk.Label(f, text=label, bg="white", font=self.fonts["bold"]).pack(anchor="w")
            e=tk.Entry(f, bg="#f9f9f9", relief="solid", bd=1, font=("Segoe UI", 10)); e.pack(fill="x", ipady=6, pady=(2, 10))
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
                bc = barcode.get('code128', d['id'], writer=ImageWriter())
                if not os.path.exists("barcodes"): os.makedirs("barcodes")
                bc.save(f"barcodes/{d['id']}")
                conn=sqlite3.connect(DB_FILE)
                conn.cursor().execute("INSERT INTO users (student_id, first_name, middle_name, last_name, email, section, gender, password_hash) VALUES (?,?,?,?,?,?,?,?)",
                                      (d['id'], d['f'], d['m'], d['l'], d['em'], d['sec'], d['gen'], hashlib.sha256(d['p'].encode()).hexdigest()))
                conn.commit(); conn.close(); mod.destroy(); messagebox.showinfo("Success", "Account Created! Wait for approval.")
                EmailService.send(d['em'], "Pending", "Account waiting for admin.")
            except Exception as ex: messagebox.showerror("Error", str(ex))
        tk.Button(content, text="REGISTER", bg=self.colors["brand"], fg="white", font=self.fonts["bold"], command=save).pack(fill="x", pady=20, ipady=8)

    # --- SCANNER ---
    def scanner(self, p_mod):
        win = tk.Toplevel(self.root); win.title("Scan ID"); self.center_window(win, 660, 520)
        scanning = True; cap = cv2.VideoCapture(0); lbl = tk.Label(win); lbl.pack()
        def on_close(): nonlocal scanning; scanning = False; cap.release() if cap.isOpened() else None; win.destroy()
        win.protocol("WM_DELETE_WINDOW", on_close)
        def loop():
            if not scanning: return
            ret, frame = cap.read()
            if ret:
                decoded = decode(frame)
                if decoded:
                    data = decoded[0].data.decode("utf-8")
                    conn=sqlite3.connect(DB_FILE); conn.row_factory=sqlite3.Row
                    u = conn.cursor().execute("SELECT * FROM users WHERE student_id=?", (data,)).fetchone(); conn.close()
                    if u:
                        on_close()
                        if u['is_approved'] != 1: return messagebox.showerror("Error", "Account not active/approved.")
                        p_mod.destroy(); self.current_user=dict(u); self.dashboard("member"); return
                disp = cv2.resize(frame, (640, 480))
                img = ImageTk.PhotoImage(image=Image.fromarray(cv2.cvtColor(disp, cv2.COLOR_BGR2RGB)))
                lbl.img = img; lbl.configure(image=img)
            if scanning: win.after(10, loop)
        loop()

    # --- DASHBOARD ---
    def dashboard(self, role):
        for w in self.root.winfo_children(): w.destroy()
        side = tk.Frame(self.root, bg=self.colors["dark"], width=260); side.pack(side="left", fill="y"); side.pack_propagate(False)
        tk.Label(side, text="VOTIFY", font=("Segoe UI", 24, "bold"), bg=self.colors["dark"], fg="white").pack(pady=40)
        if self.current_user: tk.Label(side, text=f"Hi, {self.current_user['first_name']}", bg=self.colors["dark"], fg="#aaa").pack()
        content = tk.Frame(self.root, bg=self.colors["light"]); content.pack(side="right", fill="both", expand=True)
        
        self.nav_buttons = {}

        def nav(t, c):
            btn = tk.Button(side, text=t, bg=self.colors["dark"], fg="white", bd=0, anchor="w", padx=20, pady=12, font=self.fonts["body"],
                            activebackground=self.colors["brand"], command=lambda: [self.set_active(btn), c()])
            btn.pack(fill="x"); self.nav_buttons[t] = btn; return btn
        
        if role == "admin":
            nav("📊 Survey Manager", lambda: self.admin_survey_mgr(content))
            nav("👥 User Verification", lambda: self.admin_users(content))
            nav("📈 Analytics", lambda: self.admin_analytics(content))
            self.admin_analytics(content) 
        else:
            nav("📝 Active Surveys", lambda: self.mem_surveys(content))
            nav("👤 My Profile", lambda: self.mem_profile(content))
            nav("🕒 History", lambda: self.mem_history(content))
            self.mem_surveys(content)
        tk.Button(side, text="LOGOUT", bg=self.colors["brand"], fg="white", bd=0, font=self.fonts["bold"], command=lambda: self.setup_landing()).pack(side="bottom", fill="x", ipady=15)

    def set_active(self, btn):
        for b in self.nav_buttons.values():
            try: b.config(bg=self.colors["dark"])
            except tk.TclError: pass 
        try: btn.config(bg=self.colors["brand"])
        except tk.TclError: pass

    def clear(self, f):
        for w in f.winfo_children(): w.destroy()

    # --- ADMIN: SURVEY MANAGER (WITH BADGES) ---
    def admin_survey_mgr(self, p):
        self.clear(p)
        header = tk.Frame(p, bg=self.colors["light"], padx=30, pady=20); header.pack(fill="x")
        tk.Label(header, text="Survey Manager", font=self.fonts["h2"], bg=self.colors["light"]).pack(side="left")
        tk.Button(header, text="+ Create Survey", bg=self.colors["brand"], fg="white", font=self.fonts["bold"], command=lambda: self.survey_builder(p)).pack(side="right")
        
        list_frame = self.create_scrollable_area(p)
        conn=sqlite3.connect(DB_FILE); conn.row_factory=sqlite3.Row
        surveys = conn.cursor().execute("SELECT * FROM surveys ORDER BY id DESC").fetchall(); conn.close()
        
        for s in surveys:
            # Card Container
            card = tk.Frame(list_frame, bg="white", padx=20, pady=15, relief="solid", bd=1) 
            card.pack(fill="x", padx=30, pady=8)

            # Left Content (Title + Badges)
            left_content = tk.Frame(card, bg="white")
            left_content.pack(side="left", fill="both", expand=True)
            
            tk.Label(left_content, text=s['title'], font=self.fonts["h3"], bg="white", fg=self.colors["text"]).pack(anchor="w")
            badge_row = tk.Frame(left_content, bg="white"); badge_row.pack(anchor="w", pady=(8, 0)) 

            def add_badge(parent, text, bg, fg="white"):
                lbl = tk.Label(parent, text=text, bg=bg, fg=fg, font=("Segoe UI", 8, "bold"), padx=8, pady=2)
                lbl.pack(side="left", padx=(0, 6))
            
            if s['is_active']: add_badge(badge_row, "Active", self.colors["success"]) 
            else: add_badge(badge_row, "Closed", self.colors["danger"]) 
            
            t_sec = s['target_sections']
            if len(t_sec) > 30: t_sec = f"{len(t_sec.split(','))} Sections"
            elif t_sec == "All": t_sec = "All Sections"
            
            add_badge(badge_row, t_sec, self.colors["badge_bg"], self.colors["badge_fg"])
            add_badge(badge_row, s['target_gender'], self.colors["badge_bg"], self.colors["badge_fg"])

            fr = tk.Frame(card, bg="white"); fr.pack(side="right")
            
            # --- FEATURE ADDED: VIEW RESULTS ---
            # Allows drill-down to specific survey charts
            tk.Button(fr, text="📊 Results", bg=self.colors["accent"], fg="white", bd=0, padx=12, pady=2, 
                      command=lambda sid=s['id']: self.survey_dashboard_view(p, sid)).pack(side="left", padx=5)

            def toggle(sid=s['id'], curr=s['is_active']):
                conn=sqlite3.connect(DB_FILE); conn.cursor().execute("UPDATE surveys SET is_active=? WHERE id=?", (0 if curr else 1, sid)); conn.commit(); conn.close()
                self.admin_survey_mgr(p)
                
            tk.Button(fr, text="Edit", bg=self.colors["dark"], fg="white", bd=0, padx=12, pady=2, command=lambda d=s: self.survey_builder(p, d)).pack(side="left", padx=5)
            tk.Button(fr, text="Close" if s['is_active'] else "Open", bg="#e1e4e8", fg="#24292e", bd=0, padx=12, pady=2, command=toggle).pack(side="left", padx=5)

    def survey_builder(self, p, edit_data=None):
        build = tk.Toplevel(self.root); build.grab_set(); self.center_window(build, 900, 750); build.configure(bg=self.colors["light"])
        top = tk.Frame(build, bg="white", padx=20, pady=20); top.pack(fill="x")
        tk.Label(top, text="Survey Configuration", font=self.fonts["bold"], bg="white").pack(anchor="w")
        title_ent = tk.Entry(top, font=("Segoe UI", 14), bg="#f9f9f9", relief="solid", bd=1); title_ent.pack(fill="x", pady=5)
        tf = tk.Frame(top, bg="white"); tf.pack(fill="x", pady=10)
        f_sec = tk.Frame(tf, bg="white"); f_sec.pack(side="left", fill="y")
        tk.Label(f_sec, text="Target Sections:", bg="white", font=self.fonts["bold"]).pack(anchor="w")
        sec_vars = {s: tk.BooleanVar(value=True) for s in self.sections_list}
        for s, v in sec_vars.items(): tk.Checkbutton(f_sec, text=s, variable=v, bg="white").pack(anchor="w")
        f_gen = tk.Frame(tf, bg="white", padx=20); f_gen.pack(side="left", fill="y")
        tk.Label(f_gen, text="Target Gender:", bg="white", font=self.fonts["bold"]).pack(anchor="w")
        gen_vars = {g: tk.BooleanVar(value=True) for g in self.gender_list}
        for g, v in gen_vars.items(): tk.Checkbutton(f_gen, text=g, variable=v, bg="white").pack(anchor="w")
        q_canvas = self.create_scrollable_area(build); questions_ui = [] 
        def add_q_ui(existing_q=None, existing_opts=None):
            idx = len(questions_ui)+1; cf = tk.Frame(q_canvas, bg="white", padx=15, pady=15, relief="solid", bd=1); cf.pack(fill="x", padx=20, pady=10)
            head_row = tk.Frame(cf, bg="white"); head_row.pack(fill="x")
            tk.Label(head_row, text=f"Question {idx}", font=self.fonts["bold"], bg="white").pack(side="left")
            type_var = tk.StringVar(value=self.q_types[0])
            type_cb = ttk.Combobox(head_row, textvariable=type_var, values=self.q_types, state="readonly", width=25); type_cb.pack(side="right")
            q_txt = tk.Entry(cf, bg="#f9f9f9", width=60); q_txt.pack(fill="x", pady=5)
            opt_frame = tk.Frame(cf, bg="white"); opt_frame.pack(fill="x")
            opts_entries = []
            def refresh_opts(event=None):
                for w in opt_frame.winfo_children(): w.destroy()
                opts_entries.clear()
                if "Radio" in type_var.get() or "Checkbox" in type_var.get():
                    btn_add = tk.Button(opt_frame, text="+ Add Option", bg="#eee", bd=0, command=lambda: add_opt_field())
                    btn_add.pack(anchor="w", pady=5); add_opt_field()
            def add_opt_field(val=""):
                row = tk.Frame(opt_frame, bg="white"); row.pack(fill="x", pady=2)
                oe = tk.Entry(row, bg="#f9f9f9"); oe.pack(side="left", fill="x", expand=True)
                if val: oe.insert(0, val)
                tk.Button(row, text="x", fg="red", bd=0, command=lambda: [row.destroy(), opts_entries.remove(oe)]).pack(side="right")
                opts_entries.append(oe)
            type_cb.bind("<<ComboboxSelected>>", refresh_opts)
            if existing_q:
                q_txt.insert(0, existing_q['text'])
                t_map = {"radio": 0, "checkbox": 1, "text": 2, "rating": 3}
                type_cb.current(t_map.get(existing_q['type'], 0))
                refresh_opts()
                if existing_opts:
                    for w in opt_frame.winfo_children(): 
                        if w.winfo_class() == "Frame": w.destroy() 
                    opts_entries.clear()
                    tk.Button(opt_frame, text="+ Add Option", bg="#eee", bd=0, command=lambda: add_opt_field()).pack(anchor="w", pady=5)
                    for o in existing_opts: add_opt_field(o['text'])
            else: refresh_opts()
            questions_ui.append({"q": q_txt, "type": type_var, "opts": opts_entries})
        if edit_data:
            title_ent.insert(0, edit_data['title'])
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
        else: add_q_ui()
        tk.Button(build, text="+ New Question", command=add_q_ui).pack(pady=10)
        def save():
            t = title_ent.get(); t_sec = ",".join([s for s, v in sec_vars.items() if v.get()]) or "All"; t_gen = ",".join([g for g, v in gen_vars.items() if v.get()]) or "All"
            conn=sqlite3.connect(DB_FILE); cur=conn.cursor()
            sid = None
            if edit_data:
                sid = edit_data['id']
                cur.execute("UPDATE surveys SET title=?, target_sections=?, target_gender=? WHERE id=?", (t, t_sec, t_gen, sid))
                cur.execute("DELETE FROM questions WHERE survey_id=?", (sid,)) 
            else:
                cur.execute("INSERT INTO surveys (title, target_sections, target_gender) VALUES (?,?,?)", (t, t_sec, t_gen)); sid = cur.lastrowid
            for q in questions_ui:
                q_text = q['q'].get()
                if q_text:
                    t_raw = q['type'].get()
                    if "Radio" in t_raw: t_code = "radio"
                    elif "Checkbox" in t_raw: t_code = "checkbox"
                    elif "Rating" in t_raw: t_code = "rating"
                    else: t_code = "text"
                    cur.execute("INSERT INTO questions (survey_id, text, type) VALUES (?,?,?)", (sid, q_text, t_code)); qid = cur.lastrowid
                    if t_code in ["radio", "checkbox"]:
                        for o in q['opts']:
                            if o.get(): cur.execute("INSERT INTO options (question_id, text) VALUES (?,?)", (qid, o.get()))
            conn.commit(); conn.close(); build.destroy(); self.admin_survey_mgr(p)
            if not edit_data: EmailService.send("TARGETS", "New Survey", f"Survey '{t}' is live!")
        tk.Button(build, text="SAVE SURVEY", bg=self.colors["brand"], fg="white", font=self.fonts["bold"], command=save).pack(fill="x", pady=10)

    # --- ADMIN USERS (SMART FILTER + TABS) ---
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
        tk.Label(filter_f, text="Sort By:", bg=self.colors["light"]).pack(side="left", padx=(10, 5))
        sort_var = tk.StringVar(value="Name A-Z")
        sort_filter = ttk.Combobox(filter_f, textvariable=sort_var, values=["Name A-Z", "Name Z-A", "ID Asc", "ID Desc"], state="readonly", width=12); sort_filter.pack(side="left")

        def apply_filter(): refresh_all_tabs()
        def reset_filter(): search_ent.delete(0, tk.END); sec_var.set("All"); sort_var.set("Name A-Z"); refresh_all_tabs()
        tk.Button(filter_f, text="GO", bg=self.colors["dark"], fg="white", bd=0, padx=10, command=apply_filter).pack(side="left", padx=5)
        tk.Button(filter_f, text="RESET", bg="#999", fg="white", bd=0, padx=10, command=reset_filter).pack(side="left")

        nb = ttk.Notebook(p); nb.pack(fill="both", expand=True, padx=30, pady=10)
        
        def build_tab(status, parent, is_pending=False, can_reapprove=False):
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
                    conn.commit(); conn.close(); refresh_all_tabs(); EmailService.send(email, f"{action}d", "Status updated.")
                
                if can_reapprove: tk.Button(bf, text="RE-APPROVE", bg=self.colors["accent"], fg="white", command=lambda: act("Approve")).pack(side="right", padx=5)
                else:
                    tk.Button(bf, text="REJECT", bg=self.colors["danger"], fg="white", command=lambda: act("Reject")).pack(side="right", padx=5)
                    tk.Button(bf, text="APPROVE", bg=self.colors["accent"], fg="white", command=lambda: act("Approve")).pack(side="right", padx=5)
            return tv

        t1 = tk.Frame(nb, bg="white"); nb.add(t1, text="⏳ Pending")
        t2 = tk.Frame(nb, bg="white"); nb.add(t2, text="✅ Active")
        t3 = tk.Frame(nb, bg="white"); nb.add(t3, text="❌ Rejected")
        
        tv_pend = build_tab(0, t1, is_pending=True)
        tv_act = build_tab(1, t2)
        tv_rej = build_tab(-1, t3, can_reapprove=True)

        def refresh_all_tabs():
            conn=sqlite3.connect(DB_FILE); conn.row_factory=sqlite3.Row
            rows = conn.cursor().execute("SELECT * FROM users").fetchall(); conn.close()
            term = search_ent.get().strip().lower()
            sec = sec_var.get()
            filtered = []
            for u in rows:
                if term and (term not in u['first_name'].lower() and term not in u['last_name'].lower() and term not in u['student_id'].lower()): continue
                if sec != "All" and u['section'] != sec: continue
                filtered.append(u)
            sval = sort_var.get()
            if "Name" in sval: filtered.sort(key=lambda x: x['first_name'], reverse=("Z-A" in sval))
            elif "ID" in sval: filtered.sort(key=lambda x: x['student_id'], reverse=("Desc" in sval))

            for t in [tv_pend, tv_act, tv_rej]:
                for i in t.get_children(): t.delete(i)
            
            for u in filtered:
                vals = (u['student_id'], f"{u['first_name']} {u['last_name']}", u['email'], u['section'])
                if u['is_approved'] == 0: tv_pend.insert("", "end", values=vals)
                elif u['is_approved'] == 1: tv_act.insert("", "end", values=vals)
                elif u['is_approved'] == -1: tv_rej.insert("", "end", values=vals)

        refresh_all_tabs()
        search_ent.bind('<Return>', lambda e: refresh_all_tabs())

    # ==========================
    #  MODERN ANALYTICS OVERVIEW
    # ==========================
    def admin_analytics(self, p):
        self.clear(p)
        header = tk.Frame(p, bg=self.colors["light"], padx=30, pady=20); header.pack(fill="x")
        
        # Navigation / Title
        tk.Label(header, text="Analytics Overview", font=self.fonts["h2"], bg=self.colors["light"]).pack(side="left")
        
        # Content Scroll
        scroll_area = self.create_scrollable_area(p)
        
        # Data Logic
        conn = sqlite3.connect(DB_FILE); conn.row_factory = sqlite3.Row; cur = conn.cursor()
        
        # 1. Top Row KPIs
        total_users = cur.execute("SELECT COUNT(*) FROM users WHERE is_approved=1").fetchone()[0]
        active_surveys = cur.execute("SELECT COUNT(*) FROM surveys WHERE is_active=1").fetchone()[0]
        closed_surveys = cur.execute("SELECT COUNT(*) FROM surveys WHERE is_active=0").fetchone()[0]
        total_votes = cur.execute("SELECT COUNT(*) FROM responses").fetchone()[0]
        
        # KPI Container
        kpi_row = tk.Frame(scroll_area, bg=self.colors["light"]); kpi_row.pack(fill="x", padx=20, pady=(10, 20))
        
        def draw_modern_card(parent, title, value, icon_char, trend_text, trend_color):
            card = tk.Frame(parent, bg="white", padx=20, pady=20, relief="flat", bd=0)
            card.pack(side="left", fill="x", expand=True, padx=10)
            h_frame = tk.Frame(card, bg="white"); h_frame.pack(fill="x")
            tk.Label(h_frame, text=value, font=self.fonts["kpi_val"], bg="white", fg=self.colors["text"]).pack(side="left")
            tk.Label(h_frame, text=icon_char, font=("Segoe UI", 16), bg="white", fg="#999").pack(side="right")
            tk.Label(card, text=title, font=self.fonts["kpi_lbl"], bg="white", fg="#555").pack(anchor="w", pady=(5, 10))
            tk.Label(card, text=trend_text, font=("Segoe UI", 8), bg="white", fg=trend_color).pack(anchor="w")

        draw_modern_card(kpi_row, "Total Users", str(total_users), "👥", "↗ 12% from last week", self.colors["success"])
        draw_modern_card(kpi_row, "Active Surveys", str(active_surveys), "🎒", "↗ 2 New", self.colors["success"])
        draw_modern_card(kpi_row, "Completed Surveys", str(closed_surveys), "✅", "↘ 1 Closed", self.colors["danger"])
        draw_modern_card(kpi_row, "Total Votes", str(total_votes), "🗳️", "↗ High Engagement", self.colors["success"])

        # 2. Charts & Lists Row (Grid Layout)
        chart_row = tk.Frame(scroll_area, bg=self.colors["light"])
        chart_row.pack(fill="both", expand=True, padx=30, pady=10)
        
        # LEFT COLUMN: Survey Lists (Open/Closed) - 40% Width
        list_frame = tk.Frame(chart_row, bg=self.colors["light"], width=400)
        list_frame.pack(side="left", fill="both", expand=True, padx=(0, 10))
        
        def draw_mini_list(parent, title, items, color):
            f = tk.Frame(parent, bg="white", padx=15, pady=15); f.pack(fill="x", pady=5)
            tk.Label(f, text=title, font=("Segoe UI", 11, "bold"), fg=color, bg="white").pack(anchor="w", pady=(0, 5))
            if not items:
                tk.Label(f, text="No surveys", font=self.fonts["small"], bg="white", fg="#999").pack(anchor="w")
            for s in items:
                # Clickable Row
                row = tk.Frame(f, bg="white", cursor="hand2"); row.pack(fill="x", pady=2)
                tk.Label(row, text=f"• {s['title']}", font=self.fonts["body"], bg="white", cursor="hand2").pack(side="left")
                # Bind click
                row.bind("<Button-1>", lambda e, sid=s['id']: self.survey_dashboard_view(p, sid))
                
        surveys = conn.cursor().execute("SELECT * FROM surveys ORDER BY id DESC").fetchall()
        open_s = [s for s in surveys if s['is_active']]
        closed_s = [s for s in surveys if not s['is_active']]
        
        draw_mini_list(list_frame, "OPEN SURVEYS", open_s, self.colors["success"])
        draw_mini_list(list_frame, "CLOSED SURVEYS", closed_s, self.colors["danger"])

        # RIGHT COLUMN: System Health (Donut) - 60% Width
        status_frame = tk.Frame(chart_row, bg="white", padx=20, pady=20)
        status_frame.pack(side="right", fill="both", expand=True, padx=(10, 0))
        tk.Label(status_frame, text="System Health: Survey Status", font=self.fonts["h3"], bg="white").pack(anchor="w", pady=(0, 10))
        
        status_counts = [active_surveys, closed_surveys]
        fig2 = Figure(figsize=(4, 3), dpi=100)
        ax2 = fig2.add_subplot(111)
        if sum(status_counts) > 0:
            ax2.pie(status_counts, labels=["Active", "Closed"], autopct='%1.1f%%', colors=["#2980b9", "#e74c3c"], startangle=90, pctdistance=0.85)
            ax2.add_artist(plt.Circle((0,0),0.70,fc='white'))
            ax2.text(0, 0, f"{sum(status_counts)}\nTotal", ha='center', va='center', fontweight='bold')
        canvas2 = FigureCanvasTkAgg(fig2, master=status_frame)
        canvas2.draw()
        canvas2.get_tk_widget().pack(fill="both", expand=True)

        conn.close()

    # --- DRILL-DOWN DASHBOARD (STACKED CHARTS) ---
    def survey_dashboard_view(self, p, sid):
        self.clear(p)
        header = tk.Frame(p, bg=self.colors["light"], padx=30, pady=20); header.pack(fill="x")
        tk.Button(header, text="← Back to Overview", bg="#ddd", bd=0, padx=10, command=lambda: self.admin_analytics(p)).pack(side="left", padx=(0, 20))
        
        conn = sqlite3.connect(DB_FILE); conn.row_factory = sqlite3.Row; cur = conn.cursor()
        title = cur.execute("SELECT title FROM surveys WHERE id=?", (sid,)).fetchone()['title']
        tk.Label(header, text=f"Results: {title}", font=self.fonts["h2"], bg=self.colors["light"]).pack(side="left")
        
        content_area = self.create_scrollable_area(p)
        
        # Chart Logic
        questions = cur.execute("SELECT * FROM questions WHERE survey_id=?", (sid,)).fetchall()
        sections = self.sections_list
        colors = list(mcolors.TABLEAU_COLORS.values())
        sec_color_map = {sec: colors[i % len(colors)] for i, sec in enumerate(sections)}

        for q in questions:
            if q['type'] not in ['radio', 'checkbox', 'rating']: continue

            q_frame = tk.Frame(content_area, bg="white", padx=20, pady=20); q_frame.pack(fill="x", padx=30, pady=10)
            tk.Label(q_frame, text=f"Q: {q['text']}", font=self.fonts["h3"], bg="white", fg=self.colors["text"]).pack(anchor="w", pady=(0, 10))
            
            # Fetch Data: Option -> Section -> Count
            opts = cur.execute("SELECT id, text FROM options WHERE question_id=?", (q['id'],)).fetchall()
            opt_names = [o['text'] for o in opts]
            
            data = {} 
            for o in opt_names:
                data[o] = {s: 0 for s in sections}

            raw_votes = cur.execute("""
                SELECT o.text, u.section, COUNT(r.id)
                FROM responses r
                JOIN users u ON r.user_id = u.id
                JOIN options o ON r.option_id = o.id
                WHERE r.question_id=?
                GROUP BY o.text, u.section
            """, (q['id'],)).fetchall()

            for row in raw_votes:
                if row[0] in data and row[1] in data[row[0]]:
                    data[row[0]][row[1]] = row[2]
            
            fig = plt.Figure(figsize=(8, 4), dpi=100)
            ax = fig.add_subplot(111)
            bottoms = [0] * len(opt_names)
            
            for sec in sections:
                values = [data[opt][sec] for opt in opt_names]
                ax.barh(opt_names, values, left=bottoms, label=sec, color=sec_color_map.get(sec, "#333"))
                bottoms = [sum(x) for x in zip(bottoms, values)]

            ax.set_xlabel("Vote Count")
            ax.legend(title="Section", bbox_to_anchor=(1.05, 1), loc='upper left')
            fig.tight_layout()

            canvas = FigureCanvasTkAgg(fig, master=q_frame)
            canvas.draw()
            canvas.get_tk_widget().pack(fill="both", expand=True)

        conn.close()

    def create_kpi_card(self, parent, title, value, color):
        card = tk.Frame(parent, bg="white", padx=20, pady=15, highlightthickness=1, highlightbackground="#ddd")
        card.pack(side="left", fill="x", expand=True, padx=10)
        strip = tk.Frame(card, bg=color, height=40, width=5); strip.place(x=0, y=0, relheight=1.0)
        tk.Label(card, text=title, font=("Segoe UI", 9, "bold"), fg="#777", bg="white").pack(anchor="w", padx=10)
        tk.Label(card, text=value, font=("Segoe UI", 20, "bold"), fg=self.colors["text"], bg="white").pack(anchor="w", padx=10)

    # --- STUDENT ---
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
            bc = barcode.get('code128', tx, writer=ImageWriter())
            if not os.path.exists("receipts"): os.makedirs("receipts")
            bc.save(f"receipts/{tx}")
            EmailService.send(self.current_user['email'], "Vote Receipt", f"Ref: {tx}", f"receipts/{tx}.png")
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