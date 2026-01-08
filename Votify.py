import tkinter as tk
from tkinter import messagebox, ttk, filedialog
from PIL import Image, ImageTk
import sqlite3
import hashlib
import csv
import datetime

try:
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas as pdf_canvas
    HAS_PDF = True
except ImportError:
    HAS_PDF = False

DB_FILE = "votify_polling.db"

class Votify:
    def __init__(self, root):
        self.root = root
        self.root.title("Votify Enterprise")
        self.root.geometry("1280x720") 
        self.root.resizable(False, False)
        
        self.current_user = None 
        
        self.colors = {
            "primary": "#771E1E",       
            "secondary": "#333333",     
            "bg": "#f4f4f9",
            "surface": "#ffffff",
            "text": "#333333",
            "success": "#27ae60",
            "danger": "#c0392b",
            "charts": ["#3498db", "#e67e22", "#9b59b6", "#2ecc71", "#f1c40f"]
        }
        
        self.fonts = {
            "h1": ("Montserrat", 24, "bold"),
            "h2": ("Montserrat", 18, "bold"),
            "h3": ("Montserrat", 12, "bold"),
            "body": ("Arial", 10),
            "small": ("Arial", 9)
        }

        self.style = ttk.Style()
        self.style.theme_use("clam")
        self.style.configure("Treeview", font=self.fonts["body"], rowheight=30)
        self.style.configure("Treeview.Heading", font=self.fonts["h3"], background="#eeeeee")

        self.load_assets()
        self.initialize_database()
        self.setup_landing_ui()

    def create_input(self, parent, label_text, is_password=False):
        tk.Label(parent, text=label_text, font=("Arial", 10, "bold"), bg="white", fg="#333").pack(anchor="w", padx=40, pady=(10, 5))
        entry = tk.Entry(parent, font=("Arial", 11), bg="#f0f0f0", relief="sunken")
        if is_password: entry.config(show="•")
        entry.pack(fill="x", padx=40, ipady=5)
        return entry

    def create_btn(self, parent, text, cmd, bg=None, fg="white"):
        if not bg: bg = self.colors["primary"]
        btn = tk.Button(parent, text=text, font=("Montserrat", 11, "bold"), bg=bg, fg=fg, 
                        relief="flat", cursor="hand2", command=cmd)
        btn.pack(fill="x", padx=40, pady=15, ipady=5)
        return btn

    def hash_password(self, password):
        return hashlib.sha256(password.encode()).hexdigest()

    def create_connection(self):
        try:
            conn = sqlite3.connect(DB_FILE)
            conn.row_factory = sqlite3.Row
            return conn
        except sqlite3.Error: return None

    def initialize_database(self):
        conn = self.create_connection()
        if not conn: return
        try:
            cur = conn.cursor()
            cur.execute("""CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, student_id TEXT UNIQUE, name TEXT, section TEXT, password_hash TEXT, is_approved INTEGER DEFAULT 0, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""")
            cur.execute("""CREATE TABLE IF NOT EXISTS surveys (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, description TEXT, is_active INTEGER DEFAULT 1, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""")
            cur.execute("""CREATE TABLE IF NOT EXISTS questions (id INTEGER PRIMARY KEY AUTOINCREMENT, survey_id INTEGER, question_text TEXT, question_type TEXT, FOREIGN KEY(survey_id) REFERENCES surveys(id) ON DELETE CASCADE)""")
            cur.execute("""CREATE TABLE IF NOT EXISTS options (id INTEGER PRIMARY KEY AUTOINCREMENT, question_id INTEGER, option_text TEXT, FOREIGN KEY(question_id) REFERENCES questions(id) ON DELETE CASCADE)""")
            cur.execute("""CREATE TABLE IF NOT EXISTS responses (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, survey_id INTEGER, question_id INTEGER, option_id INTEGER, response_text TEXT, FOREIGN KEY(user_id) REFERENCES users(id), FOREIGN KEY(survey_id) REFERENCES surveys(id), FOREIGN KEY(question_id) REFERENCES questions(id))""")
            conn.commit()
        finally: conn.close()

    def load_assets(self):
        try:
            self.bg_img = ImageTk.PhotoImage(Image.open("static/bg.png").resize((1280, 720), Image.Resampling.LANCZOS))
            self.logo_img = ImageTk.PhotoImage(Image.open("static/Title.png").resize((610, 280)))
            self.footer_img = ImageTk.PhotoImage(Image.open("static/footer.png").resize((1580, 130)))
        except: pass

    def setup_landing_ui(self):
        self.canvas = tk.Canvas(self.root, width=1280, height=720, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)


        if hasattr(self, 'bg_img'): self.canvas.create_image(0, 0, image=self.bg_img, anchor="nw")
        if hasattr(self, 'logo_img'): self.canvas.create_image(640, 230, image=self.logo_img, anchor="center")
        if hasattr(self, 'footer_img'): self.canvas.create_image(640, 655, image=self.footer_img, anchor="center")


        style = {"font": ("Montserrat", 12, "bold"), "fg": "white", "bd": 0, "relief": "solid", "width": 20, "height": 2, "cursor": "hand2"}
        
        self.btn_admin = tk.Button(self.root, text="ACES COMELEC", bg="#333", activebackground="#444", 
                                   command=lambda: self.login_modal("admin"), **style)
        
        self.btn_member = tk.Button(self.root, text="ACES MEMBER", bg="#771E1E", activebackground="#B42424", 
                                    command=lambda: self.login_modal("member"), **style)


        self.canvas.create_window(520, 420, window=self.btn_admin)
        self.canvas.create_window(760, 420, window=self.btn_member)

    def login_modal(self, role):
        mod = tk.Toplevel(self.root); mod.configure(bg="white"); mod.grab_set()
        self.center_window(mod, 400, 500)
        
        title = "COMELEC LOGIN" if role == "admin" else "MEMBER LOGIN"
        tk.Label(mod, text=title, font=self.fonts["h1"], bg="white", fg="#333").pack(pady=(40, 10))
        
        u_ent = self.create_input(mod, "Username / Student ID")
        p_ent = self.create_input(mod, "Password", True)
        u_ent.focus_set()

        def sub(e=None):
            u, p = u_ent.get().strip(), p_ent.get().strip()
            if role == "admin" and u=="admin" and p=="admin":
                mod.destroy(); self.launch_dash("admin")
            else:
                conn=self.create_connection(); res=conn.cursor().execute("SELECT * FROM users WHERE student_id=? AND password_hash=?", (u, self.hash_password(p))).fetchone()
                conn.close()
                if res and res['is_approved']: 
                    self.current_user=dict(res); mod.destroy(); self.launch_dash("member")
                elif res: messagebox.showwarning("Pending", "Account pending admin approval.")
                else: messagebox.showerror("Error", "Invalid credentials")

        col = self.colors["secondary"] if role == "admin" else self.colors["primary"]
        self.create_btn(mod, "LOGIN", sub, col)
        mod.bind('<Return>', sub)
        if role == "member": tk.Button(mod, text="Create Account", bg="white", fg="#555", bd=0, cursor="hand2", command=lambda: [mod.destroy(), self.register_modal()]).pack()

    def register_modal(self):
        mod = tk.Toplevel(self.root); mod.configure(bg="white"); mod.grab_set()
        self.center_window(mod, 400, 600)
        
        tk.Label(mod, text="CREATE ACCOUNT", font=self.fonts["h1"], bg="white").pack(pady=20)
        
        ents = {}
        for x in ["Full Name", "Student ID", "Section", "Password", "Confirm"]:
            ents[x] = self.create_input(mod, x, "Password" in x or "Confirm" in x)

        def save():
            if ents["Password"].get() != ents["Confirm"].get(): return messagebox.showerror("Error", "Passwords do not match")
            try:
                conn=self.create_connection()
                conn.cursor().execute("INSERT INTO users (name, student_id, section, password_hash) VALUES (?,?,?,?)", 
                    (ents["Full Name"].get(), ents["Student ID"].get(), ents["Section"].get(), self.hash_password(ents["Password"].get())))
                conn.commit(); conn.close(); mod.destroy(); messagebox.showinfo("Success", "Registered! Please wait for approval.")
            except: messagebox.showerror("Error", "ID already exists")

        self.create_btn(mod, "REGISTER", save, self.colors["primary"])

    def launch_dash(self, role):
        self.root.withdraw()
        self.dash = tk.Toplevel(self.root)
        self.dash.protocol("WM_DELETE_WINDOW", lambda: (self.dash.destroy(), self.root.deiconify()))
        self.center_window(self.dash, 1280, 720)
        self.dash.title("Votify Dashboard")
        
        side = tk.Frame(self.dash, bg=self.colors["secondary"], width=250); side.pack(side="left", fill="y"); side.pack_propagate(False)
        tk.Label(side, text="VOTIFY", font=("Montserrat", 20, "bold"), bg=self.colors["secondary"], fg="white").pack(pady=30)
        
        content = tk.Frame(self.dash, bg="white"); content.pack(side="right", fill="both", expand=True)

        def nav(txt, cmd):
            tk.Button(side, text=f"  {txt}", font=("Arial", 11), bg=self.colors["secondary"], fg="#ddd", 
                      activebackground="#444", activeforeground="white", bd=0, anchor="w", padx=20, command=cmd).pack(fill="x", pady=2, ipady=10)

        if role == "admin":
            nav("Survey Manager", lambda: self.admin_surveys(content))
            nav("User Verification", lambda: self.admin_users(content))
            nav("Analytics", lambda: self.admin_analytics(content))
            self.admin_surveys(content)
        else:
            nav("Active Surveys", lambda: self.mem_lobby(content))
            nav("History", lambda: self.mem_history(content))
            self.mem_lobby(content)

        tk.Button(side, text="LOGOUT", bg=self.colors["danger"], fg="white", bd=0, font=("Arial", 11, "bold"), 
                  command=lambda: (self.dash.destroy(), self.root.deiconify())).pack(side="bottom", fill="x", ipady=15)

    def clear(self, f):
        for w in f.winfo_children(): w.destroy()

    def center_window(self, win, w, h):
        x = (self.root.winfo_screenwidth()//2) - (w//2)
        y = (self.root.winfo_screenheight()//2) - (h//2)
        win.geometry(f"{w}x{h}+{x}+{y}")

    def scroll_area(self, parent):
        canvas = tk.Canvas(parent, bg="white", highlightthickness=0)
        scroll = tk.Scrollbar(parent, command=canvas.yview)
        frame = tk.Frame(canvas, bg="white")
        canvas.configure(yscrollcommand=scroll.set)
        canvas.pack(side="left", fill="both", expand=True); scroll.pack(side="right", fill="y")
        window = canvas.create_window((0,0), window=frame, anchor="nw")
        
        def rs(e): canvas.itemconfig(window, width=e.width)
        def cf(e): canvas.configure(scrollregion=canvas.bbox("all"))
        canvas.bind("<Configure>", rs); frame.bind("<Configure>", cf)
        
        def wheel(e): canvas.yview_scroll(int(-1*(e.delta/120)), "units")
        canvas.bind('<Enter>', lambda e: canvas.bind_all("<MouseWheel>", wheel))
        canvas.bind('<Leave>', lambda e: canvas.unbind_all("<MouseWheel>"))
        return frame

    def admin_surveys(self, parent):
        self.clear(parent)
        tk.Label(parent, text="Survey Manager", font=self.fonts["h1"], bg="white").pack(pady=20, padx=30, anchor="w")
        
        bar = tk.Frame(parent, bg="#f9f9f9", padx=20, pady=10); bar.pack(fill="x", padx=30)
        tk.Button(bar, text="+ Create New Survey", bg=self.colors["success"], fg="white", font=("bold"), bd=0, padx=15, pady=5,
                  command=lambda: self.create_survey_mod(parent)).pack(side="left")

        scroll = self.scroll_area(parent)
        conn = self.create_connection(); rows = conn.cursor().execute("SELECT * FROM surveys ORDER BY id DESC").fetchall(); conn.close()

        for s in rows:
            card = tk.Frame(scroll, bg="#f9f9f9", padx=20, pady=15, relief="solid", bd=1)
            card.pack(fill="x", padx=30, pady=10)
            
            tk.Label(card, text=s['title'], font=self.fonts["h3"], bg="#f9f9f9").pack(side="left")
            status = "🟢 Active" if s['is_active'] else "⚫ Closed"
            tk.Label(card, text=status, font=self.fonts["small"], fg="#555", bg="#f9f9f9").pack(side="left", padx=20)
            
            tk.Button(card, text="Edit Questions", bg=self.colors["secondary"], fg="white", bd=0, padx=10,
                      command=lambda sid=s['id']: self.admin_edit_qs(parent, sid)).pack(side="right")
            
            def toggle(sid=s['id']):
                c=self.create_connection(); c.cursor().execute("UPDATE surveys SET is_active = NOT is_active WHERE id=?", (sid,)); c.commit(); c.close()
                self.admin_surveys(parent)
            tk.Button(card, text="Toggle", bg="#ddd", bd=0, padx=10, command=toggle).pack(side="right", padx=5)

    def create_survey_mod(self, parent):
        mod = tk.Toplevel(self.root); mod.configure(bg="white"); mod.grab_set()
        self.center_window(mod, 400, 200)
        tk.Label(mod, text="New Survey Title", font=self.fonts["h3"], bg="white").pack(pady=20)
        e = tk.Entry(mod, font=self.fonts["body"], relief="solid", bd=1); e.pack(ipadx=10, ipady=5, fill="x", padx=30)
        def save(x=None):
            if e.get(): 
                conn=self.create_connection(); conn.cursor().execute("INSERT INTO surveys (title) VALUES (?)", (e.get(),)); conn.commit(); conn.close(); mod.destroy(); self.admin_surveys(parent)
        tk.Button(mod, text="Create", bg=self.colors["success"], fg="white", bd=0, command=save).pack(pady=15, ipadx=20, ipady=5)

    def admin_edit_qs(self, parent, sid):
        self.clear(parent)
        tk.Button(parent, text="← Back to Surveys", bg="#eee", bd=0, command=lambda: self.admin_surveys(parent)).pack(anchor="w", padx=30, pady=10)
        
        conn = self.create_connection(); t = conn.cursor().execute("SELECT title FROM surveys WHERE id=?", (sid,)).fetchone()[0]
        tk.Label(parent, text=f"Edit: {t}", font=self.fonts["h2"], bg="white").pack(padx=30, anchor="w")
        
        tk.Button(parent, text="+ Add Question", bg=self.colors["primary"], fg="white", font=("bold"), bd=0, padx=15, pady=5, 
                  command=lambda: self.qs_modal(sid, None, parent)).pack(padx=30, anchor="w", pady=10)

        scroll = self.scroll_area(parent)
        qs = conn.cursor().execute("SELECT * FROM questions WHERE survey_id=?", (sid,)).fetchall(); conn.close()
        
        for i, q in enumerate(qs, 1):
            c = tk.Frame(scroll, bg="white", padx=20, pady=15, relief="solid", bd=1); c.pack(fill="x", padx=30, pady=10)
            tk.Label(c, text=f"Q{i}. {q['question_text']} ({q['question_type']})", font=self.fonts["h3"], bg="white").pack(side="left")
            tk.Button(c, text="Delete", fg="red", bg="white", bd=0, command=lambda qid=q['id']: self.del_q(qid, sid, parent)).pack(side="right")

    def del_q(self, qid, sid, parent):
        if messagebox.askyesno("Confirm", "Delete?"):
            conn=self.create_connection(); conn.cursor().execute("DELETE FROM questions WHERE id=?", (qid,)); conn.commit(); conn.close()
            self.admin_edit_qs(parent, sid)

    def qs_modal(self, sid, qd, p_ui):
        mod = tk.Toplevel(self.root); mod.grab_set(); self.center_window(mod, 500, 600)
        tk.Label(mod, text="Add Question", font=self.fonts["h2"]).pack(pady=15)
        
        f = tk.Frame(mod, padx=30); f.pack(fill="both", expand=True)
        tk.Label(f, text="Question Text:", font=("bold")).pack(anchor="w")
        q_ent = tk.Entry(f, width=50); q_ent.pack(pady=5)
        
        tk.Label(f, text="Type:", font=("bold")).pack(anchor="w")
        tv = tk.StringVar(value="radio"); tk.OptionMenu(f, tv, "radio", "checkbox", "text").pack(anchor="w", pady=5)

        opt_f = tk.Frame(f); opt_f.pack(fill="both", expand=True)
        opts = []

        def add(v=""):
            r = tk.Frame(opt_f); r.pack(fill="x", pady=2)
            e = tk.Entry(r, relief="solid", bd=1); e.pack(side="left", fill="x", expand=True, ipady=3); e.insert(0, v)
            tk.Button(r, text="x", fg="red", bd=0, command=lambda: (r.destroy(), opts.remove(e))).pack(side="right")
            opts.append(e)

        tk.Button(f, text="+ Option", command=lambda: add("")).pack(anchor="w")
        add()

        def save():
            if not q_ent.get(): return
            conn=self.create_connection(); cur=conn.cursor()
            cur.execute("INSERT INTO questions (survey_id, question_text, question_type) VALUES (?,?,?)", (sid, q_ent.get(), tv.get()))
            qid = cur.lastrowid
            if tv.get() != 'text':
                for e in opts:
                    if e.get(): cur.execute("INSERT INTO options (question_id, option_text) VALUES (?,?)", (qid, e.get()))
            conn.commit(); conn.close(); mod.destroy(); self.admin_edit_qs(p_ui, sid)

        tk.Button(mod, text="SAVE", bg=self.colors["primary"], fg="white", width=20, command=save).pack(pady=20)

    def admin_users(self, parent):
        self.clear(parent)
        tk.Label(parent, text="User Management", font=self.fonts["h1"], bg="white").pack(pady=20, padx=30, anchor="w")
        
        bar = tk.Frame(parent, bg="white", padx=30); bar.pack(fill="x", pady=10)
        def act(a):
            sel = tree.selection()
            if not sel: return
            uid = tree.item(sel[0])['values'][0]
            conn=self.create_connection()
            if a=="app": conn.cursor().execute("UPDATE users SET is_approved=1 WHERE id=?", (uid,))
            else: conn.cursor().execute("DELETE FROM users WHERE id=?", (uid,))
            conn.commit(); conn.close(); load()

        tk.Button(bar, text="✅ Approve", bg=self.colors["success"], fg="white", font=("bold"), bd=0, padx=15, command=lambda: act("app")).pack(side="left", padx=5)
        tk.Button(bar, text="❌ Delete/Reject", bg=self.colors["danger"], fg="white", font=("bold"), bd=0, padx=15, command=lambda: act("del")).pack(side="left", padx=5)

        f = tk.Frame(parent, padx=30); f.pack(fill="both", expand=True)
        tree = ttk.Treeview(f, columns=("ID", "Name", "ID No", "Section", "Status"), show="headings")
        for c in ("ID", "Name", "ID No", "Section", "Status"): tree.heading(c, text=c)
        tree.column("ID", width=50); tree.pack(fill="both", expand=True)

        def load():
            for i in tree.get_children(): tree.delete(i)
            conn=self.create_connection(); cur=conn.cursor()
            for u in cur.execute("SELECT * FROM users"):
                s = "✅ Active" if u['is_approved'] else "⏳ Pending"
                tree.insert("", "end", values=(u['id'], u['name'], u['student_id'], u['section'], s))
            conn.close()
        load()

    def admin_analytics(self, parent):
        self.clear(parent)
        tk.Label(parent, text="Analytics Dashboard", font=self.fonts["h1"], bg="white").pack(pady=20, padx=30, anchor="w")
        scroll = self.scroll_area(parent)
        conn=self.create_connection(); rows=conn.cursor().execute("SELECT * FROM surveys").fetchall(); conn.close()
        for s in rows:
            c = tk.Frame(scroll, bg="#f9f9f9", padx=20, pady=15, relief="solid", bd=1); c.pack(fill="x", padx=30, pady=10)
            tk.Label(c, text=s['title'], font=self.fonts["h3"], bg="#f9f9f9").pack(side="left")
            tk.Button(c, text="View Report", bg=self.colors["secondary"], fg="white", bd=0, padx=15,
                      command=lambda sid=s['id']: self.show_report(parent, sid)).pack(side="right")

    def show_report(self, parent, sid):
        self.clear(parent)
        top = tk.Frame(parent, bg="white", height=60, padx=30); top.pack(fill="x")
        tk.Button(top, text="← Back", bg="#eee", bd=0, command=lambda: self.admin_analytics(parent)).pack(side="left", pady=15)
        
        def export(fmt):
            ext = ".pdf" if fmt=="pdf" else ".csv"
            f = filedialog.asksaveasfilename(defaultextension=ext)
            if not f: return
            conn=self.create_connection(); cur=conn.cursor()
            d = cur.execute("SELECT u.student_id, u.section, q.question_text, COALESCE(o.option_text, 'Text'), COALESCE(r.response_text, '') FROM responses r JOIN users u ON r.user_id=u.id JOIN questions q ON r.question_id=q.id LEFT JOIN options o ON r.option_id=o.id WHERE r.survey_id=?", (sid,)).fetchall()
            conn.close()
            if fmt=="csv":
                with open(f, 'w', newline='', encoding='utf-8') as cf:
                    w = csv.writer(cf); w.writerow(["ID", "Section", "Question", "Choice", "Text"]); w.writerows(d)
            elif fmt=="pdf" and HAS_PDF:
                c = pdf_canvas.Canvas(f, pagesize=letter); y=750
                c.setFont("Helvetica-Bold", 16); c.drawString(50, y, "Report"); y-=40; c.setFont("Helvetica", 10)
                for r in d:
                    if y<50: c.showPage(); y=750
                    c.drawString(50, y, f"{r[0]} | {r[2]} -> {r[3]} {r[4]}"); y-=15
                c.save()
            messagebox.showinfo("Export", "Saved!")

        tk.Button(top, text="PDF Export", bg="#e74c3c", fg="white", command=lambda: export("pdf")).pack(side="right", padx=5)
        tk.Button(top, text="CSV Export", bg="#27ae60", fg="white", command=lambda: export("csv")).pack(side="right", padx=5)

        nb = ttk.Notebook(parent); nb.pack(fill="both", expand=True, padx=30, pady=20)
        t1 = tk.Frame(nb, bg="white"); nb.add(t1, text="Overall")
        
        scroll = self.scroll_area(t1)
        conn=self.create_connection(); cur=conn.cursor()
        qs = cur.execute("SELECT * FROM questions WHERE survey_id=?", (sid,)).fetchall()
        
        for q in qs:
            f = tk.LabelFrame(scroll, text=q['question_text'], font=self.fonts["h3"], bg="white", padx=20, pady=15)
            f.pack(fill="x", padx=20, pady=10)
            if q['question_type'] != 'text':
                opts = cur.execute("SELECT * FROM options WHERE question_id=?", (q['id'],)).fetchall()
                total = cur.execute("SELECT COUNT(*) FROM responses WHERE question_id=?", (q['id'],)).fetchone()[0]
                for idx, o in enumerate(opts):
                    c = cur.execute("SELECT COUNT(*) FROM responses WHERE option_id=?", (o['id'],)).fetchone()[0]
                    pct = (c/total*100) if total else 0
                    r = tk.Frame(f, bg="white"); r.pack(fill="x", pady=5)
                    tk.Label(r, text=o['option_text'], width=20, anchor="w", bg="white").pack(side="left")
                    can = tk.Canvas(r, height=15, bg="#eee", highlightthickness=0); can.pack(side="left", fill="x", expand=True, padx=10)
                    if pct>0: can.create_rectangle(0,0, pct*5, 15, fill=self.colors["charts"][idx%5], width=0)
                    tk.Label(r, text=f"{int(pct)}%", bg="white").pack(side="right")
        conn.close()

    def mem_lobby(self, parent):
        self.clear(parent)
        tk.Label(parent, text="Surveys", font=self.fonts["h1"], bg="white").pack(pady=20, padx=30, anchor="w")
        scroll = self.scroll_area(parent)
        conn=self.create_connection(); rows=conn.cursor().execute("SELECT * FROM surveys WHERE is_active=1").fetchall(); conn.close()
        for s in rows:
            c = tk.Frame(scroll, bg="#f9f9f9", padx=20, pady=20, relief="solid", bd=1); c.pack(fill="x", padx=30, pady=10)
            tk.Label(c, text=s['title'], font=self.fonts["h2"], bg="#f9f9f9").pack(side="left")
            taken = self.create_connection().cursor().execute("SELECT id FROM responses WHERE user_id=? AND survey_id=?", (self.current_user['id'], s['id'])).fetchone()
            if taken: tk.Label(c, text="Done ✅", fg="green", bg="#f9f9f9", font=("bold")).pack(side="right")
            else: tk.Button(c, text="Start", bg=self.colors["primary"], fg="white", bd=0, padx=15, command=lambda sid=s['id']: self.mem_take(parent, sid)).pack(side="right")

    def mem_take(self, parent, sid):
        self.clear(parent)
        conn=self.create_connection(); cur=conn.cursor()
        t = cur.execute("SELECT title FROM surveys WHERE id=?", (sid,)).fetchone()[0]
        qs = cur.execute("SELECT * FROM questions WHERE survey_id=?", (sid,)).fetchall()
        tk.Label(parent, text=t, font=self.fonts["h1"], bg="white", fg=self.colors["primary"]).pack(pady=20)
        scroll = self.scroll_area(parent)
        ans = {}
        for i, q in enumerate(qs, 1):
            f = tk.Frame(scroll, bg="white", pady=15); f.pack(fill="x", padx=50)
            tk.Label(f, text=f"{i}. {q['question_text']}", font=self.fonts["h3"], bg="white").pack(anchor="w")
            if q['question_type']=='text':
                e=tk.Entry(f, bg="#fcfcfc", relief="solid", bd=1); e.pack(anchor="w", pady=5, fill="x", ipady=5); ans[q['id']]={'type':'t','w':e}
            elif q['question_type']=='radio':
                v=tk.IntVar(); opts=cur.execute("SELECT * FROM options WHERE question_id=?", (q['id'],)).fetchall()
                for o in opts: tk.Radiobutton(f, text=o['option_text'], variable=v, value=o['id'], bg="white").pack(anchor="w")
                ans[q['id']]={'type':'r','v':v}
            elif q['question_type']=='checkbox':
                c_vars=[]; opts=cur.execute("SELECT * FROM options WHERE question_id=?", (q['id'],)).fetchall()
                for o in opts:
                    cv=tk.IntVar(); tk.Checkbutton(f, text=o['option_text'], variable=cv, bg="white").pack(anchor="w")
                    c_vars.append((o['id'],cv))
                ans[q['id']]={'type':'c','v':c_vars}

        def sub():
            for qid, d in ans.items():
                if d['type']=='t' and d['w'].get(): cur.execute("INSERT INTO responses (user_id, survey_id, question_id, response_text) VALUES (?,?,?,?)", (self.current_user['id'], sid, qid, d['w'].get()))
                elif d['type']=='r' and d['v'].get(): cur.execute("INSERT INTO responses (user_id, survey_id, question_id, option_id) VALUES (?,?,?,?)", (self.current_user['id'], sid, qid, d['v'].get()))
                elif d['type']=='c':
                    for oid, cv in d['v']: 
                        if cv.get(): cur.execute("INSERT INTO responses (user_id, survey_id, question_id, option_id) VALUES (?,?,?,?)", (self.current_user['id'], sid, qid, oid))
            conn.commit(); conn.close(); messagebox.showinfo("Success", "Submitted!"); self.mem_lobby(parent)
        self.create_btn(parent, "SUBMIT", sub, self.colors["success"])

    def mem_history(self, parent):
        self.clear(parent)
        tk.Label(parent, text="History", font=self.fonts["h1"], bg="white").pack(pady=20, padx=30, anchor="w")
        scroll = self.scroll_area(parent)
        conn=self.create_connection()
        rows = conn.cursor().execute("SELECT DISTINCT s.title FROM surveys s JOIN responses r ON s.id=r.survey_id WHERE r.user_id=?", (self.current_user['id'],)).fetchall()
        for r in rows:
            c = tk.Frame(scroll, bg="#f9f9f9", padx=20, pady=15, relief="solid", bd=1); c.pack(fill="x", padx=30, pady=5)
            tk.Label(c, text=r['title'], font=self.fonts["h3"], bg="#f9f9f9").pack(side="left")
            tk.Label(c, text="Completed", fg="green", bg="#f9f9f9").pack(side="right")

if __name__ == "__main__":
    root = tk.Tk()
    app = Votify(root)
    root.mainloop()