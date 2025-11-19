import tkinter as tk
from PIL import Image, ImageTk

class Votify:
    def __init__(self, root):
        self.root = root
        self.root.title("Votify")
        self.root.resizable(False, False)
        
        self.center_window(self.root, 1280, 720)

        self.load_assets()
        self.setup_ui()

    # i utilized this function in order to center my window, source:https://www.geeksforgeeks.org/python/how-to-center-a-window-on-the-screen-in-tkinter/
    # i also used the tk.Toplevel function and grab_set in order to have modals
    def center_window(self, window, w, h):
        x = int((self.root.winfo_screenwidth() / 2) - (w / 2))
        y = int((self.root.winfo_screenheight() / 2) - (h / 2))
        window.geometry(f"{w}x{h}+{x}+{y}")

    # i created this function coz i'm lazy to recreate every single data fields
    def create_input(self, window, label, is_password=False):
        tk.Label(
            window, 
            text=label, 
            font=("Arial", 10, "bold"), 
            bg="white", 
            fg="#333"
        ).pack(anchor="w", padx=50)

        entry = tk.Entry(window, font=("Arial", 12), bg="#f0f0f0", relief="sunken", show="*" if is_password else "")
        entry.pack(fill="x", padx=50, pady=(5, 15), ipady=5)
        return entry

    # I used the pillow (PIL) library because standard tkinter has limited image support (mostly just GIFs and PNGs) 
    # and cannot resize images dynamically. This function loads the raw image, resizes it to fit my layout, 
    # and then converts it into a format that tkinter can display.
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

        # for assets attributes
        if hasattr(self, 'bg_img'): self.canvas.create_image(0, 0, image=self.bg_img, anchor="nw")
        if hasattr(self, 'logo_img'): self.canvas.create_image(640, 230, image=self.logo_img, anchor="center")
        if hasattr(self, 'footer_img'): self.canvas.create_image(640, 655, image=self.footer_img, anchor="center")

        # buttons schema
        style = {"font": ("Montserrat", 12, "bold"), "fg": "white", "bd": 0, "relief": "solid", "width": 20, "height": 2, "cursor": "hand2"}

        self.btn_admin = tk.Button(self.root, text="ACES COMELEC", bg="#333", activebackground="#444", command=self.open_admin_login, **style)
        self.btn_member = tk.Button(self.root, text="ACES MEMBER", bg="#771E1E", activebackground="#B42424", command=self.open_member_login, **style)

        self.canvas.create_window(520, 420, window=self.btn_admin)
        self.canvas.create_window(760, 420, window=self.btn_member)

# ACES COMELEC panel
    def open_admin_login(self):
        self.login_win = tk.Toplevel(self.root)
        self.login_win.configure(bg="white"); self.login_win.grab_set()
        self.center_window(self.login_win, 400, 450)

        tk.Label(self.login_win, text="COMELEC LOGIN", font=("Montserrat", 20, "bold"), bg="white", fg="#333").pack(pady=(40, 10))
        tk.Label(self.login_win, text="Log in to manage elections", font=("Arial", 10), bg="white", fg="#777").pack(pady=(0, 30))

        # input fields using my create_input function
        self.entry_user = self.create_input(self.login_win, "Username")
        self.entry_pass = self.create_input(self.login_win, "Password", is_password=True)

        tk.Button(self.login_win, text="LOGIN", font=("Montserrat", 11, "bold"), bg="#771E1E", fg="white",
                  relief="flat", cursor="hand2", command=self.validate_admin_login).pack(fill="x", padx=50, ipady=5)

    def validate_admin_login(self):
        if self.entry_user.get() == "1" and self.entry_pass.get() == "1":
            self.login_win.destroy()
            self.open_admin_dashboard()
        else:
            tk.Label(self.login_win, text="Invalid Credentials", fg="red", bg="white").pack(pady=10)

# ACES MEMBER panel
    def open_member_login(self):
        self.member_win = tk.Toplevel(self.root)
        self.member_win.configure(bg="white"); self.member_win.grab_set()
        self.center_window(self.member_win, 400, 450)

        tk.Label(self.member_win, text="ACES MEMBER LOGIN", font=("Montserrat", 20, "bold"), bg="white", fg="#333").pack(pady=(30, 10))
        tk.Label(self.member_win, text="Enter your credentials", font=("Arial", 10), bg="white", fg="#777").pack(pady=(0, 30))

        self.entry_voter_id = self.create_input(self.member_win, "Student Number")
        self.entry_voter_pass = self.create_input(self.member_win, "Password", is_password=True)

        tk.Button(self.member_win, text="LOGIN", font=("Montserrat", 11, "bold"), bg="#771E1E", fg="white",
                  relief="flat", command=self.validate_member_login).pack(fill="x", padx=50, ipady=5)
        
        tk.Button(self.member_win, text="REGISTER", font=("Montserrat", 11, "bold"), bg="#202020", fg="white",
                  relief="flat", command=self.open_register_window).pack(fill="x", padx=50, ipady=5, pady=10)

    def validate_member_login(self):
        if self.entry_voter_id.get() == "1" and self.entry_voter_pass.get() == "1":
            self.member_win.destroy()
            self.open_voting_dashboard()
        else:
            tk.Label(self.member_win, text="Invalid Credentials", fg="red", bg="white").pack(pady=10)

    # register
    def open_register_window(self):
        self.member_win.destroy() 
        self.reg_win = tk.Toplevel(self.root)
        self.reg_win.configure(bg="white"); self.reg_win.grab_set()
        self.center_window(self.reg_win, 400, 600)

        tk.Label(self.reg_win, text="CREATE ACCOUNT", font=("Montserrat", 18, "bold"), bg="white", fg="#333").pack(pady=(30, 5))
        
        self.reg_name = self.create_input(self.reg_win, "Full Name")
        self.reg_id = self.create_input(self.reg_win, "Student ID")
        self.reg_year = self.create_input(self.reg_win, "Year & Section")
        self.reg_pass = self.create_input(self.reg_win, "Password", True)
        self.reg_confirm_pass = self.create_input(self.reg_win, "Confirm Password", True)

        tk.Button(self.reg_win, text="REGISTER", font=("Montserrat", 11, "bold"), bg="#771E1E", fg="white",
                  relief="flat", command=self.submit_registration).pack(fill="x", padx=40, pady=20, ipady=5)
        
        tk.Button(self.reg_win, text="Already a member? Return to Login", bg="white", fg="#555", bd=0, command=self.return_to_login).pack()

    def return_to_login(self):
        self.reg_win.destroy()
        self.open_member_login()

    def submit_registration(self):
        if self.reg_pass.get() != self.reg_confirm_pass.get():
            print("Error: Passwords do not match")
            return
        print(f"Registering: {self.reg_name.get()}")
        self.return_to_login()

# ACES COMELEC Dashboard
    def open_admin_dashboard(self):
        self.dash = tk.Toplevel(self.root)
        self.dash.title("Votify - ACES COMELEC")
        self.dash.configure(bg="white")
        self.center_window(self.dash, 780, 520)

        tk.Label(self.dash, text="ACES COMELEC Dashboard", font=("Arial", 20, "bold"), bg="#111010", fg="white", pady=10).pack(fill="x")

        nav = tk.Frame(self.dash, bg="#333"); nav.pack(fill="x")
        
        # i created another function for the navbar buttons for cleaner code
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

    def view_candidates(self):
        self.clear_frame()

        frame = tk.Frame(self.main_frame, bg="#ddeeff", pady=15, padx=20); frame.pack(fill="x")
        
        tk.Label(frame, text="Name:", bg="#ddeeff").pack(side="left")
        self.ent_c_name = tk.Entry(frame, width=20); self.ent_c_name.pack(side="left", padx=5)
        
        tk.Label(frame, text="Position:", bg="#ddeeff").pack(side="left")
        self.var_pos = tk.StringVar(self.dash, "President")
        tk.OptionMenu(frame, self.var_pos, "President", "VP-Internal", "Secretary").pack(side="left", padx=5)
        
        tk.Label(frame, text="Year Lvl:", bg="#ddeeff").pack(side="left")
        self.ent_c_party = tk.Entry(frame, width=15); self.ent_c_party.pack(side="left", padx=5)

        btn_frame = tk.Frame(self.main_frame, bg="white", pady=10, padx=20); btn_frame.pack(fill="x")
        tk.Button(btn_frame, text="Add Candidate", bg="#128b6d", fg="white", command=self.add_cand).pack(side="left")
        tk.Button(btn_frame, text="Remove Selected", bg="#861a0e", fg="white", command=self.del_cand).pack(side="left", padx=10)

        # for table listing
        list_f = tk.Frame(self.main_frame, padx=20, pady=10); list_f.pack(fill="both", expand=True)
        self.cand_list = tk.Listbox(list_f, font=("Arial", 10)); self.cand_list.pack(fill="both", expand=True)

    def view_voters(self):
        self.clear_frame()

        frame = tk.Frame(self.main_frame, bg="#ddeeff", pady=15, padx=20); frame.pack(fill="x")
        tk.Label(frame, text="Student Number:", bg="#ddeeff").pack(side="left")
        self.ent_v_id = tk.Entry(frame, width=25); self.ent_v_id.pack(side="left", padx=5)

        btn_frame = tk.Frame(self.main_frame, bg="white", pady=10, padx=20); btn_frame.pack(fill="x")
        tk.Button(btn_frame, text="Register Voter", bg="#128b6d", fg="white", command=self.add_voter).pack(side="left")
        tk.Button(btn_frame, text="Delete Selected", bg="#861a0e", fg="white", command=self.del_voter).pack(side="left", padx=10)

        # for table listing
        list_f = tk.Frame(self.main_frame, padx=20, pady=10); list_f.pack(fill="both", expand=True)
        self.voter_list = tk.Listbox(list_f, font=("Arial", 10)); self.voter_list.pack(fill="both", expand=True)
        self.voter_list.insert(tk.END, f"{'ID':<5} | {'STUDENT NUMBER':<20} | {'STATUS'}")
        self.voter_list.insert(tk.END, "-"*60)

    def view_results(self):
        self.clear_frame()
        tk.Label(self.main_frame, text="ELECTION TALLY", font=("Arial", 16, "bold"), pady=20).pack()

    # logic functions to i can simulate even without db implementation
    def add_cand(self):
        if self.ent_c_name.get(): self.cand_list.insert(tk.END, f"{'001':<5} | {self.ent_c_name.get():<20} | {self.var_pos.get()}")

    def del_cand(self):
        if self.cand_list.curselection(): self.cand_list.delete(self.cand_list.curselection())

    def add_voter(self):
        if self.ent_v_id.get(): self.voter_list.insert(tk.END, f"{'001':<5} | {self.ent_v_id.get():<20} | {'registered'}")

    def del_voter(self):
        if self.voter_list.curselection(): self.voter_list.delete(self.voter_list.curselection())

# ACES MEMBER Dashboard
    def open_voting_dashboard(self):
        self.dash = tk.Toplevel(self.root)
        self.dash.title("ACES MEMBER DASHBOARD")
        self.dash.configure(bg="white")
        self.center_window(self.dash, 900, 600)

        tk.Label(self.dash, text="ACES MEMBER PORTAL", font=("Montserrat", 18, "bold"), 
                 bg="#771E1E", fg="white", pady=15).pack(fill="x")

        nav = tk.Frame(self.dash, bg="#333")
        nav.pack(fill="x")

        def nav_btn(txt, cmd):
            tk.Button(nav, text=txt, command=cmd, bg="#333", fg="white", bd=0, 
                      font=("Arial", 10, "bold"), padx=30, pady=10, activebackground="#555").pack(side="left")

        nav_btn("VIEW MY PROFILE", self.view_profile)
        nav_btn("CAST VOTE", self.view_vote)

        self.main_frame = tk.Frame(self.dash, bg="white")
        self.main_frame.pack(fill="both", expand=True, padx=20, pady=20)


        self.view_profile()

    # view profile
    def view_profile(self):
        self.clear_frame()

        tk.Label(self.main_frame, text="STUDENT PROFILE", font=("Arial", 16, "bold"), 
                 fg="#771E1E", bg="white").pack(anchor="w", pady=(0, 20))

        # i used cards for cleaner display of student details
        card = tk.Frame(self.main_frame, bg="#f9f9f9", bd=1, relief="solid", padx=20, pady=20)
        card.pack(fill="x")

        # sample data only
        details = [
            ("Name:", "John Benedict G. Hernandez"),
            ("Student ID:", "2022-00218-BN-0"),
            ("Course/Section:", "BSCpE 4-1"),
            ("Voting Status:", "NOT VOTED")
        ]

        # card
        for label, value in details:
            row = tk.Frame(card, bg="#f9f9f9")
            row.pack(fill="x", pady=5)
            tk.Label(row, text=label, font=("Arial", 10, "bold"), width=15, anchor="w", bg="#f9f9f9").pack(side="left")
            tk.Label(row, text=value, font=("Arial", 10), bg="#f9f9f9", fg="#333").pack(side="left")

    # cast vote
    def view_vote(self):
        self.clear_frame()

        tk.Label(self.main_frame, text="OFFICIAL BALLOT", font=("Arial", 16, "bold"), 
                 fg="#771E1E", bg="white").pack(anchor="w", pady=(0, 10))

        # filter position
        bar = tk.Frame(self.main_frame, bg="#ffdddd", pady=15, padx=15)
        bar.pack(fill="x")

        tk.Label(bar, text="Select Position:", bg="#ffdddd", font=("Arial", 10, "bold")).pack(side="left")
        
        self.var_vote_pos = tk.StringVar(self.dash, "President")
        tk.OptionMenu(bar, self.var_vote_pos, "President", "VP-Internal", "VP-External").pack(side="left", padx=15)

        tk.Button(bar, text="VOTE FOR SELECTED", bg="#128b6d", fg="white", font=("Arial", 10, "bold"),
                  command=self.cast_vote).pack(side="right")

        tk.Label(self.main_frame, text="Available Candidates:", font=("Arial", 10, "bold"), 
                 bg="white", pady=10).pack(anchor="w")
        
        list_f = tk.Frame(self.main_frame, bd=1, relief="solid")
        list_f.pack(fill="both", expand=True)
        
        self.vote_list = tk.Listbox(list_f, font=("Courier", 11), borderwidth=0)
        self.vote_list.pack(side="left", fill="both", expand=True)
        
        # mock data Header
        self.vote_list.insert(tk.END, f"{'CANDIDATE NAME':<30} | {'Year Level'}")
        self.vote_list.insert(tk.END, "-"*60)
        # mock candidate
        self.vote_list.insert(tk.END, f"{'Sierra Mother':<30} | {'4-1'}")

    # sample casting only, i will change it once we have the db 
    def cast_vote(self):
        selection = self.vote_list.curselection()
        if not selection or selection[0] < 2:
            print("Select a valid candidate")
        else:
            print("Vote Cast!")

if __name__ == "__main__":
    root = tk.Tk()
    app = Votify(root)
    root.mainloop()