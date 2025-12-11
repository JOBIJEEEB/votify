import tkinter as tk
from tkinter import messagebox
from PIL import Image, ImageTk
import sqlite3

DB_FILE = "votify.db"

class Votify:
    def __init__(self, root):
        self.root = root
        self.root.title("Votify")
        self.root.resizable(False, False)
        
        self.current_voter_id = None
        self.current_voter_name = None

        self.center_window(self.root, 1280, 720)
        self.load_assets()
        
        self.initialize_database()
        
        self.setup_ui()

    def create_connection(self):
        """Create database connection"""
        try:
            conn = sqlite3.connect(DB_FILE)
            conn.row_factory = sqlite3.Row
            return conn
        except sqlite3.Error as e:
            messagebox.showerror("Database Error", f"Failed to connect:\n{e}")
            return None

    def initialize_database(self):
        """Initialize tables"""
        conn = self.create_connection()
        if not conn: return

        try:
            cursor = conn.cursor()
            
            # voters
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS voters (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    student_id TEXT UNIQUE NOT NULL,
                    name TEXT NOT NULL,
                    section TEXT NOT NULL,
                    password TEXT NOT NULL,
                    has_voted INTEGER DEFAULT 0
                )
            """)

            # candidates
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS candidates (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    position TEXT NOT NULL,
                    year_level TEXT NOT NULL
                )
            """)

            # votes
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS votes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    voter_id INTEGER,
                    candidate_id INTEGER,
                    position TEXT,
                    FOREIGN KEY(voter_id) REFERENCES voters(id),
                    FOREIGN KEY(candidate_id) REFERENCES candidates(id)
                )
            """)
            
            conn.commit()
        except sqlite3.Error as e:
            messagebox.showerror("Database Error", f"Failed to init DB:\n{e}")
        finally:
            conn.close()

    def center_window(self, window, w, h):
        x = int((self.root.winfo_screenwidth() / 2) - (w / 2))
        y = int((self.root.winfo_screenheight() / 2) - (h / 2))
        window.geometry(f"{w}x{h}+{x}+{y}")

    def create_input(self, window, label, is_password=False):
        tk.Label(window, text=label, font=("Arial", 10, "bold"), bg="white", fg="#333").pack(anchor="w", padx=50)
        entry = tk.Entry(window, font=("Arial", 12), bg="#f0f0f0", relief="sunken", show="*" if is_password else "")
        entry.pack(fill="x", padx=50, pady=(5, 15), ipady=5)
        return entry

    def load_assets(self):
        try:
            self.bg_img = ImageTk.PhotoImage(Image.open("static/bg.png").resize((1280, 720), Image.Resampling.LANCZOS))
            self.logo_img = ImageTk.PhotoImage(Image.open("static/Title.png").resize((610, 280)))
            self.footer_img = ImageTk.PhotoImage(Image.open("static/footer.png").resize((1580, 130)))
        except Exception as e:
            print(f"Error loading images: {e}")

    def setup_ui(self):
        self.canvas = tk.Canvas(self.root, width=1280, height=720, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)

        if hasattr(self, 'bg_img'): self.canvas.create_image(0, 0, image=self.bg_img, anchor="nw")
        if hasattr(self, 'logo_img'): self.canvas.create_image(640, 230, image=self.logo_img, anchor="center")
        if hasattr(self, 'footer_img'): self.canvas.create_image(640, 655, image=self.footer_img, anchor="center")

        style = {"font": ("Montserrat", 12, "bold"), "fg": "white", "bd": 0, "relief": "solid", "width": 20, "height": 2, "cursor": "hand2"}
        self.btn_admin = tk.Button(self.root, text="ACES COMELEC", bg="#333", activebackground="#444", command=self.open_admin_login, **style)
        self.btn_member = tk.Button(self.root, text="ACES MEMBER", bg="#771E1E", activebackground="#B42424", command=self.open_member_login, **style)

        self.canvas.create_window(520, 420, window=self.btn_admin)
        self.canvas.create_window(760, 420, window=self.btn_member)

    # --- ADMIN LOGIN ---
    def open_admin_login(self):
        self.login_win = tk.Toplevel(self.root)
        self.login_win.configure(bg="white"); self.login_win.grab_set()
        self.center_window(self.login_win, 400, 450)

        tk.Label(self.login_win, text="COMELEC LOGIN", font=("Montserrat", 20, "bold"), bg="white", fg="#333").pack(pady=(40, 10))
        self.entry_user = self.create_input(self.login_win, "Username")
        self.entry_pass = self.create_input(self.login_win, "Password", is_password=True)
        tk.Button(self.login_win, text="LOGIN", font=("Montserrat", 11, "bold"), bg="#771E1E", fg="white", relief="flat", command=self.validate_admin_login).pack(fill="x", padx=50, ipady=5)

    def validate_admin_login(self):
        # ADMIN
        if self.entry_user.get() == "jbh" and self.entry_pass.get() == "admin$2025":
            self.login_win.destroy()
            self.open_admin_dashboard()
        else:
            messagebox.showerror("Error", "Invalid Admin Credentials")

    # MEMBER
    def open_member_login(self):
        self.member_win = tk.Toplevel(self.root)
        self.member_win.configure(bg="white"); self.member_win.grab_set()
        self.center_window(self.member_win, 400, 450)

        tk.Label(self.member_win, text="ACES MEMBER LOGIN", font=("Montserrat", 20, "bold"), bg="white", fg="#333").pack(pady=(30, 10))
        self.entry_voter_id = self.create_input(self.member_win, "Student Number")
        self.entry_voter_pass = self.create_input(self.member_win, "Password", is_password=True)

        tk.Button(self.member_win, text="LOGIN", font=("Montserrat", 11, "bold"), bg="#771E1E", fg="white", relief="flat", command=self.validate_member_login).pack(fill="x", padx=50, ipady=5)
        tk.Button(self.member_win, text="REGISTER", font=("Montserrat", 11, "bold"), bg="#202020", fg="white", relief="flat", command=self.open_register_window).pack(fill="x", padx=50, ipady=5, pady=10)

    def validate_member_login(self):
        student_id = self.entry_voter_id.get().strip()
        password = self.entry_voter_pass.get().strip()

        conn = self.create_connection()
        if not conn: return

        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM voters WHERE student_id=? AND password=?", (student_id, password))
            user = cursor.fetchone()

            if user:
                self.current_voter_id = user['id']
                self.current_voter_name = user['name']
                self.member_win.destroy()
                self.open_voting_dashboard()
            else:
                messagebox.showerror("Login Failed", "Invalid Student ID or Password")
        except sqlite3.Error as e:
            messagebox.showerror("Error", str(e))
        finally:
            conn.close()

    # REGISTRAION
    def open_register_window(self):
        try: self.member_win.destroy()
        except: pass
        
        self.reg_win = tk.Toplevel(self.root)
        self.reg_win.configure(bg="white"); self.reg_win.grab_set()
        self.center_window(self.reg_win, 400, 600)

        tk.Label(self.reg_win, text="CREATE ACCOUNT", font=("Montserrat", 18, "bold"), bg="white", fg="#333").pack(pady=(30, 5))
        
        self.reg_name = self.create_input(self.reg_win, "Full Name")
        self.reg_id = self.create_input(self.reg_win, "Student ID")
        self.reg_year = self.create_input(self.reg_win, "Year & Section")
        self.reg_pass = self.create_input(self.reg_win, "Password", True)
        self.reg_confirm_pass = self.create_input(self.reg_win, "Confirm Password", True)

        tk.Button(self.reg_win, text="REGISTER", font=("Montserrat", 11, "bold"), bg="#771E1E", fg="white", relief="flat", command=self.submit_registration).pack(fill="x", padx=40, pady=20, ipady=5)
        tk.Button(self.reg_win, text="Return to Login", bg="white", fg="#555", bd=0, command=self.return_to_login).pack()

    def return_to_login(self):
        self.reg_win.destroy()
        self.open_member_login()

    def submit_registration(self):
        name = self.reg_name.get()
        sid = self.reg_id.get()
        sec = self.reg_year.get()
        pwd = self.reg_pass.get()
        confirm = self.reg_confirm_pass.get()

        if not all([name, sid, sec, pwd]):
            messagebox.showwarning("Error", "All fields are required")
            return
        if pwd != confirm:
            messagebox.showwarning("Error", "Passwords do not match")
            return

        conn = self.create_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("INSERT INTO voters (student_id, name, section, password) VALUES (?, ?, ?, ?)", 
                           (sid, name, sec, pwd))
            conn.commit()
            messagebox.showinfo("Success", "Account Created Successfully!")
            self.return_to_login()
        except sqlite3.IntegrityError:
            messagebox.showerror("Error", "Student ID already exists!")
        finally:
            conn.close()

    # ADMIN
    def open_admin_dashboard(self):
        self.dash = tk.Toplevel(self.root)
        self.dash.title("Votify - ACES COMELEC")
        self.dash.configure(bg="white")
        self.center_window(self.dash, 780, 520)

        tk.Label(self.dash, text="ACES COMELEC Dashboard", font=("Arial", 20, "bold"), bg="#111010", fg="white", pady=10).pack(fill="x")
        nav = tk.Frame(self.dash, bg="#333"); nav.pack(fill="x")
        
        def nav_btn(txt, cmd, bg, active):
            tk.Button(nav, text=txt, command=cmd, bg=bg, activebackground=active, fg="white", bd=0, font=("Arial", 10, "bold"), padx=20, pady=10).pack(side="left")
            
        nav_btn("MANAGE CANDIDATES", self.view_candidates, "#7a0505", "#b62f2f")
        nav_btn("MANAGE VOTERS", self.view_voters, "#b83434", "#945A5A")
        nav_btn("VIEW RESULTS", self.view_results, "#6B6B6B", "#B9B9B9")

        self.main_frame = tk.Frame(self.dash)
        self.main_frame.pack(fill="both", expand=True)
        self.view_candidates()

    def clear_frame(self):
        for w in self.main_frame.winfo_children(): w.destroy()

    # ADMIN PANEL-CANDIATE CRUD 
    def view_candidates(self):
        self.clear_frame()
        frame = tk.Frame(self.main_frame, bg="#ddeeff", pady=15, padx=20); frame.pack(fill="x")
        
        tk.Label(frame, text="Name:", bg="#ddeeff").pack(side="left")
        self.ent_c_name = tk.Entry(frame, width=20); self.ent_c_name.pack(side="left", padx=5)
        
        #positions1
        tk.Label(frame, text="Position:", bg="#ddeeff").pack(side="left")
        self.var_pos = tk.StringVar(self.dash, "President")
        tk.OptionMenu(frame, self.var_pos, 
                      "President", 
                      "VP-Internal", 
                      "VP-External",
                      "Secretary", 
                      "Finance Executive", 
                      "Auditor"
        ).pack(side="left", padx=5)
        
        tk.Label(frame, text="Year Lvl:", bg="#ddeeff").pack(side="left")
        self.ent_c_party = tk.Entry(frame, width=15); self.ent_c_party.pack(side="left", padx=5)

        btn_frame = tk.Frame(self.main_frame, bg="white", pady=10, padx=20); btn_frame.pack(fill="x")
        tk.Button(btn_frame, text="Add Candidate", bg="#128b6d", fg="white", command=self.add_cand).pack(side="left")
        tk.Button(btn_frame, text="Remove Selected", bg="#861a0e", fg="white", command=self.del_cand).pack(side="left", padx=10)

        # tAable
        list_f = tk.Frame(self.main_frame, padx=20, pady=10); list_f.pack(fill="both", expand=True)
        self.cand_list = tk.Listbox(list_f, font=("Courier", 10)); self.cand_list.pack(fill="both", expand=True)
        self.refresh_candidate_list()

    def refresh_candidate_list(self):
        self.cand_list.delete(0, tk.END)
        self.cand_list.insert(tk.END, f"{'ID':<5} | {'NAME':<25} | {'POSITION':<15} | {'YEAR'}")
        self.cand_list.insert(tk.END, "-"*60)
        
        conn = self.create_connection()
        if not conn: return
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM candidates")
        for row in cursor.fetchall():
            self.cand_list.insert(tk.END, f"{row['id']:<5} | {row['name']:<25} | {row['position']:<15} | {row['year_level']}")
        conn.close()

    def add_cand(self):
        name = self.ent_c_name.get()
        pos = self.var_pos.get()
        year = self.ent_c_party.get()

        if name and year:
            conn = self.create_connection()
            cursor = conn.cursor()
            cursor.execute("INSERT INTO candidates (name, position, year_level) VALUES (?, ?, ?)", (name, pos, year))
            conn.commit()
            conn.close()
            self.refresh_candidate_list()
            self.ent_c_name.delete(0, tk.END)
            self.ent_c_party.delete(0, tk.END)

    def del_cand(self):
        selection = self.cand_list.curselection()
        if not selection or selection[0] < 2: return
        
        row_text = self.cand_list.get(selection[0])
        cand_id = row_text.split('|')[0].strip()
        
        conn = self.create_connection()
        conn.cursor().execute("DELETE FROM candidates WHERE id=?", (cand_id,))
        conn.commit()
        conn.close()
        self.refresh_candidate_list()

    # ADMIN PANEL VOTER CRUD
    def view_voters(self):
        self.clear_frame()
        frame = tk.Frame(self.main_frame, bg="#ddeeff", pady=15, padx=20); frame.pack(fill="x")
        tk.Label(frame, text="Student Number:", bg="#ddeeff").pack(side="left")
        self.ent_v_id_admin = tk.Entry(frame, width=25); self.ent_v_id_admin.pack(side="left", padx=5)

        btn_frame = tk.Frame(self.main_frame, bg="white", pady=10, padx=20); btn_frame.pack(fill="x")
        tk.Button(btn_frame, text="Register Voter", bg="#128b6d", fg="white", command=self.open_register_window).pack(side="left")
        tk.Button(btn_frame, text="Delete Selected", bg="#861a0e", fg="white", command=self.del_voter).pack(side="left", padx=10)

        list_f = tk.Frame(self.main_frame, padx=20, pady=10); list_f.pack(fill="both", expand=True)
        self.voter_list = tk.Listbox(list_f, font=("Courier", 10)); self.voter_list.pack(fill="both", expand=True)
        self.refresh_voter_list()

    def refresh_voter_list(self):
        self.voter_list.delete(0, tk.END)
        self.voter_list.insert(tk.END, f"{'ID':<5} | {'STUDENT ID':<20} | {'NAME':<20} | {'STATUS'}")
        self.voter_list.insert(tk.END, "-"*70)
        
        conn = self.create_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM voters")
        for row in cursor.fetchall():
            status = "VOTED" if row['has_voted'] else "Not Voted"
            self.voter_list.insert(tk.END, f"{row['id']:<5} | {row['student_id']:<20} | {row['name']:<20} | {status}")
        conn.close()

    def del_voter(self):
        selection = self.voter_list.curselection()
        if not selection or selection[0] < 2: return
        
        row_text = self.voter_list.get(selection[0])
        voter_db_id = row_text.split('|')[0].strip()
        
        conn = self.create_connection()
        conn.cursor().execute("DELETE FROM voters WHERE id=?", (voter_db_id,))
        conn.commit()
        conn.close()
        self.refresh_voter_list()

    def view_results(self):
        self.clear_frame()
        tk.Label(self.main_frame, text="ELECTION TALLY", font=("Arial", 16, "bold"), pady=20).pack()
        
        list_f = tk.Frame(self.main_frame, padx=50); list_f.pack(fill="both", expand=True)
        res_list = tk.Listbox(list_f, font=("Courier", 12))
        res_list.pack(fill="both", expand=True)
        
        conn = self.create_connection()
        cursor = conn.cursor()
        
        # QUERY FOR COUNTING
        cursor.execute("SELECT candidates.name, candidates.position, COUNT(votes.id) as count FROM candidates LEFT JOIN votes ON candidates.id = votes.candidate_id GROUP BY candidates.id")
        
        for row in cursor.fetchall():
            res_list.insert(tk.END, f"{row['position']}: {row['name']} - {row['count']} Votes")
        conn.close()


    # MEMBER DASHBOARD
    def open_voting_dashboard(self):
        self.dash = tk.Toplevel(self.root)
        self.dash.title("ACES MEMBER DASHBOARD")
        self.dash.configure(bg="white")
        self.center_window(self.dash, 900, 600)

        tk.Label(self.dash, text="ACES MEMBER PORTAL", font=("Montserrat", 18, "bold"), bg="#771E1E", fg="white", pady=15).pack(fill="x")
        nav = tk.Frame(self.dash, bg="#333"); nav.pack(fill="x")

        def nav_btn(txt, cmd):
            tk.Button(nav, text=txt, command=cmd, bg="#333", fg="white", bd=0, font=("Arial", 10, "bold"), padx=30, pady=10, activebackground="#555").pack(side="left")

        nav_btn("VIEW MY PROFILE", self.view_profile)
        nav_btn("CAST VOTE", self.view_vote)

        self.main_frame = tk.Frame(self.dash, bg="white")
        self.main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        self.view_profile()

    def view_profile(self):
        self.clear_frame()
        tk.Label(self.main_frame, text="STUDENT PROFILE", font=("Arial", 16, "bold"), fg="#771E1E", bg="white").pack(anchor="w", pady=(0, 20))

        conn = self.create_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM voters WHERE id=?", (self.current_voter_id,))
        user = cursor.fetchone()
        conn.close()

        status = "VOTED" if user['has_voted'] else "NOT VOTED"

        card = tk.Frame(self.main_frame, bg="#f9f9f9", bd=1, relief="solid", padx=20, pady=20)
        card.pack(fill="x")

        details = [
            ("Name:", user['name']),
            ("Student ID:", user['student_id']),
            ("Section:", user['section']),
            ("Voting Status:", status)
        ]

        for label, value in details:
            row = tk.Frame(card, bg="#f9f9f9")
            row.pack(fill="x", pady=5)
            tk.Label(row, text=label, font=("Arial", 10, "bold"), width=15, anchor="w", bg="#f9f9f9").pack(side="left")
            tk.Label(row, text=value, font=("Arial", 10), bg="#f9f9f9", fg="#333").pack(side="left")

    def view_vote(self):
        self.clear_frame()
        tk.Label(self.main_frame, text="OFFICIAL BALLOT", font=("Arial", 16, "bold"), fg="#771E1E", bg="white").pack(anchor="w", pady=(0, 10))

        bar = tk.Frame(self.main_frame, bg="#ffdddd", pady=15, padx=15)
        bar.pack(fill="x")

        tk.Label(bar, text="Select Position:", bg="#ffdddd", font=("Arial", 10, "bold")).pack(side="left")
        
        #positions2
        self.var_vote_pos = tk.StringVar(self.dash, "President")
        opt = tk.OptionMenu(bar, self.var_vote_pos, 
                            "President", 
                            "VP-Internal", 
                            "VP-External", 
                            "Secretary",
                            "Finance Executive",
                            "Auditor"
                            )
        opt.pack(side="left", padx=15)
        
        self.var_vote_pos.trace("w", self.refresh_ballot_list)

        tk.Button(bar, text="VOTE FOR SELECTED", bg="#128b6d", fg="white", font=("Arial", 10, "bold"), command=self.cast_vote).pack(side="right")

        tk.Label(self.main_frame, text="Available Candidates:", font=("Arial", 10, "bold"), bg="white", pady=10).pack(anchor="w")
        
        list_f = tk.Frame(self.main_frame, bd=1, relief="solid")
        list_f.pack(fill="both", expand=True)
        
        self.vote_list = tk.Listbox(list_f, font=("Courier", 11), borderwidth=0)
        self.vote_list.pack(side="left", fill="both", expand=True)
        
        self.refresh_ballot_list()

    def refresh_ballot_list(self, *args):
        self.vote_list.delete(0, tk.END)
        self.vote_list.insert(tk.END, f"{'CANDIDATE NAME':<30} | {'Year Level'}")
        self.vote_list.insert(tk.END, "-"*60)
        
        position = self.var_vote_pos.get()
        
        conn = self.create_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM candidates WHERE position=?", (position,))
        for row in cursor.fetchall():
            self.vote_list.insert(tk.END, f"{row['name']:<30} | {row['year_level']}")
        conn.close()

    #Vote Casting
    def cast_vote(self):
        selection = self.vote_list.curselection()
        if not selection or selection[0] < 2:
            messagebox.showwarning("Error", "Select a valid candidate")
            return

        # get candidate name
        row_text = self.vote_list.get(selection[0])
        cand_name = row_text.split('|')[0].strip()
        position = self.var_vote_pos.get()

        conn = self.create_connection()
        cursor = conn.cursor()
        
        # get cand id
        cursor.execute("SELECT id FROM candidates WHERE name=? AND position=?", (cand_name, position))
        cand_data = cursor.fetchone()
        
        if not cand_data: return

        # verification for duplicates
        cursor.execute("SELECT id FROM votes WHERE voter_id=? AND position=?", (self.current_voter_id, position))
        if cursor.fetchone():
            messagebox.showerror("Error", f"You have already voted for {position}!")
            conn.close()
            return

        # cast
        try:
            cursor.execute("INSERT INTO votes (voter_id, candidate_id, position) VALUES (?, ?, ?)", 
                           (self.current_voter_id, cand_data['id'], position))

            cursor.execute("UPDATE voters SET has_voted=1 WHERE id=?", (self.current_voter_id,))
            conn.commit()
            messagebox.showinfo("Success", f"Vote cast for {cand_name}!")
        except Exception as e:
            messagebox.showerror("Error", str(e))
        finally:
            conn.close()

if __name__ == "__main__":
    root = tk.Tk()
    app = Votify(root)
    root.mainloop()