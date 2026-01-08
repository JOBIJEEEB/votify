import sqlite3
import random
import hashlib

DB_FILE = "votify_polling.db"

# --- CONFIGURATION ---
SURVEY_TITLE = "2026 Student Council Election"
SECTIONS = ["BSCpE 4-1", "BSCpE 4-2", "BSIT 3-1", "BSIT 3-2", "CS 1-1"]
CANDIDATES = {
    "President": ["Juan Dela Cruz (Independent)", "Maria Clara (Makabayan)", "Jose Rizal (Reformist)"],
    "Vice President": ["Andres Bonifacio (Makabayan)", "Emilio Aguinaldo (Reformist)"],
    "Secretary": ["Apolinario Mabini", "Gabriela Silang", "Melchora Aquino"],
    "Treasurer": ["Antonio Luna", "Gregorio del Pilar"]
}
TOTAL_VOTERS = 50

def get_hash(text):
    return hashlib.sha256(text.encode()).hexdigest()

def wipe_and_init_db():
    """Clears old data to prevent duplicates for the simulation."""
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    
    # Clear tables
    cur.execute("DELETE FROM responses")
    cur.execute("DELETE FROM options")
    cur.execute("DELETE FROM questions")
    cur.execute("DELETE FROM surveys")
    cur.execute("DELETE FROM users")
    
    # Re-create Admin
    admin_pass = get_hash("admin")
    cur.execute("INSERT INTO users (student_id, name, section, password_hash, is_approved) VALUES (?, ?, ?, ?, 1)",
                ("admin", "System Administrator", "Staff", admin_pass))
    
    conn.commit()
    return conn

def run_simulation():
    print("--- STARTING ELECTION SIMULATION ---")
    conn = wipe_and_init_db()
    cur = conn.cursor()

    # 1. Create Survey
    print(f"Creating Survey: {SURVEY_TITLE}...")
    cur.execute("INSERT INTO surveys (title, description, is_active) VALUES (?, ?, 1)", 
                (SURVEY_TITLE, "Official ballot for the Student Council."))
    survey_id = cur.lastrowid

    # 2. Create Questions & Options
    question_map = {} # Stores {question_id: [option_ids...]}
    
    for position, names in CANDIDATES.items():
        print(f"  -> Adding Position: {position}")
        # Add Question
        cur.execute("INSERT INTO questions (survey_id, question_text, question_type) VALUES (?, ?, 'radio')", 
                    (survey_id, f"Who is your choice for {position}?"))
        q_id = cur.lastrowid
        
        # Add Options
        opt_ids = []
        for name in names:
            cur.execute("INSERT INTO options (question_id, option_text) VALUES (?, ?)", (q_id, name))
            opt_ids.append(cur.lastrowid)
        
        question_map[q_id] = opt_ids

    # 3. Create Dummy Voters
    print(f"Registering {TOTAL_VOTERS} students...")
    voter_ids = []
    first_names = ["John", "Jane", "Mark", "Sarah", "Mike", "Emily", "Chris", "Anna", "David", "Lisa"]
    last_names = ["Doe", "Smith", "Johnson", "Lee", "Santos", "Reyes", "Cruz", "Bautista", "Garcia", "Tan"]

    for i in range(1, TOTAL_VOTERS + 1):
        fname = random.choice(first_names)
        lname = random.choice(last_names)
        full_name = f"{fname} {lname}"
        sid = f"2026-{1000+i}"
        section = random.choice(SECTIONS)
        pwd = get_hash("123")
        
        # Insert User (Auto Approved)
        cur.execute("INSERT INTO users (name, student_id, section, password_hash, is_approved) VALUES (?, ?, ?, ?, 1)",
                    (full_name, sid, section, pwd))
        voter_ids.append(cur.lastrowid)

    # 4. Cast Random Votes
    print("Casting votes...")
    conn.commit() # Save users/questions first
    
    for uid in voter_ids:
        # Simulate that not everyone votes (90% turnout)
        if random.random() > 0.10: 
            for q_id, opts in question_map.items():
                # Randomly pick a candidate
                selected_opt = random.choice(opts)
                cur.execute("INSERT INTO responses (user_id, survey_id, question_id, option_id) VALUES (?, ?, ?, ?)",
                            (uid, survey_id, q_id, selected_opt))

    conn.commit()
    conn.close()
    print("--- SIMULATION COMPLETE ---")
    print("1. Run your main app.")
    print("2. Login as Admin (admin/admin).")
    print("3. Go to Analytics to see the data.")

if __name__ == "__main__":
    run_simulation()