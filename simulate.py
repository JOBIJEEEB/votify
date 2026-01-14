import sqlite3
import random
import hashlib
import time

DB_FILE = "votify_system.db"

# --- CONFIGURATION ---
SECTIONS_CONFIG = {
    "BSCpE 1-1": 30,
    "BSCpE 1-2": 40,
    "BSCpE 2-1": 50,
    "BSCpE 3-1": 50,
    "BSCpE 4-1": 60
}

GENDERS = ["Male", "Female", "Non-binary", "Prefer not to say"]
FIRST_NAMES = ["James", "John", "Robert", "Michael", "William", "David", "Richard", "Joseph", "Mary", "Patricia", "Jennifer", "Linda", "Elizabeth", "Barbara", "Susan", "Jessica", "Sarah", "Karen", "Lisa", "Nancy"]
LAST_NAMES = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis", "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez", "Wilson", "Anderson", "Thomas", "Taylor", "Moore", "Jackson", "Martin"]

def get_hash(text):
    return hashlib.sha256(text.encode()).hexdigest()

def create_connection():
    return sqlite3.connect(DB_FILE)

def wipe_and_init():
    print("🧹 Wiping database...")
    conn = create_connection()
    cur = conn.cursor()
    
    # Drop old tables to ensure schema is fresh
    tables = ["responses", "options", "questions", "surveys", "users"]
    for t in tables:
        cur.execute(f"DROP TABLE IF EXISTS {t}")

    # Re-create Tables with V7 Schema
    # Users
    cur.execute("""
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id TEXT UNIQUE,
            first_name TEXT, middle_name TEXT, last_name TEXT,
            email TEXT, section TEXT, gender TEXT, password_hash TEXT,
            is_approved INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    # Surveys
    cur.execute("""
        CREATE TABLE surveys (
            id INTEGER PRIMARY KEY AUTOINCREMENT, 
            title TEXT, 
            description TEXT, 
            target_sections TEXT, 
            target_gender TEXT, 
            is_active INTEGER DEFAULT 1
        )
    """)
    # Questions
    cur.execute("""CREATE TABLE questions (id INTEGER PRIMARY KEY AUTOINCREMENT, survey_id INTEGER, text TEXT, type TEXT)""")
    # Options
    cur.execute("""CREATE TABLE options (id INTEGER PRIMARY KEY AUTOINCREMENT, question_id INTEGER, text TEXT)""")
    # Responses
    cur.execute("""CREATE TABLE responses (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, survey_id INTEGER, question_id INTEGER, option_id INTEGER, response_text TEXT, tx_hash TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""")

    # Re-create Admin
    admin_pass = get_hash("admin")
    cur.execute("""INSERT INTO users (student_id, first_name, last_name, email, password_hash, is_approved) 
                   VALUES (?, ?, ?, ?, ?, 1)""",
                ("admin", "System", "Admin", "admin@votify.com", admin_pass))
    
    conn.commit()
    return conn

def generate_users(conn):
    print("👥 Generating students...")
    cur = conn.cursor()
    student_list = []
    
    id_counter = 1000
    
    for section, count in SECTIONS_CONFIG.items():
        print(f"   -> Enrolling {count} students in {section}...")
        for _ in range(count):
            id_counter += 1
            sid = f"2026-{id_counter}"
            fname = random.choice(FIRST_NAMES)
            lname = random.choice(LAST_NAMES)
            email = f"{fname.lower()}.{lname.lower()}@votify.edu"
            gender = random.choices(GENDERS, weights=[45, 45, 5, 5], k=1)[0]
            pw = get_hash("1234")
            
            cur.execute("""INSERT INTO users (student_id, first_name, middle_name, last_name, email, section, gender, password_hash, is_approved)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1)""",
                        (sid, fname, "X.", lname, email, section, gender, pw))
            
            student_list.append({
                "id": cur.lastrowid, 
                "section": section, 
                "gender": gender
            })
            
    conn.commit()
    return student_list

def create_surveys(conn):
    print("📝 Creating surveys...")
    cur = conn.cursor()
    surveys = []

    # --- SURVEY 1: ACES ELECTIONS (ALL) ---
    cur.execute("INSERT INTO surveys (title, description, target_sections, target_gender) VALUES (?, ?, ?, ?)",
                ("ACES Elections 2027", "Official Student Council Vote", "All", "All"))
    s1_id = cur.lastrowid
    
    # Q1: President (Radio)
    cur.execute("INSERT INTO questions (survey_id, text, type) VALUES (?, ?, ?)", (s1_id, "Who is your choice for President?", "radio"))
    q1 = cur.lastrowid
    for opt in ["Sarah Tech (Innovator)", "Mike Code (Legacy)", "Jen Logic (Reform)"]:
        cur.execute("INSERT INTO options (question_id, text) VALUES (?, ?)", (q1, opt))
        
    # Q2: Rating (Rating)
    cur.execute("INSERT INTO questions (survey_id, text, type) VALUES (?, ?, ?)", (s1_id, "Rate the current administration's performance:", "rating"))
    
    surveys.append({"id": s1_id, "targets": "All", "gender": "All"})

    # --- SURVEY 2: FRESHMEN FEEDBACK (1st Year Only) ---
    targets = "BSCpE 1-1,BSCpE 1-2"
    cur.execute("INSERT INTO surveys (title, description, target_sections, target_gender) VALUES (?, ?, ?, ?)",
                ("Freshmen Orientation Feedback", "How was your first week?", targets, "All"))
    s2_id = cur.lastrowid
    
    # Q1: Experience (Radio)
    cur.execute("INSERT INTO questions (survey_id, text, type) VALUES (?, ?, ?)", (s2_id, "How would you describe the orientation?", "radio"))
    q2 = cur.lastrowid
    for opt in ["Excellent", "Good", "Boring", "Confusing"]:
        cur.execute("INSERT INTO options (question_id, text) VALUES (?, ?)", (q2, opt))
        
    surveys.append({"id": s2_id, "targets": targets, "gender": "All"})

    # --- SURVEY 3: WOMEN'S MONTH (Women Only) ---
    cur.execute("INSERT INTO surveys (title, description, target_sections, target_gender) VALUES (?, ?, ?, ?)",
                ("Women's Month Celebration", "Empowerment Survey", "All", "Female"))
    s3_id = cur.lastrowid
    
    # Q1: Activity Preference (Checkbox)
    cur.execute("INSERT INTO questions (survey_id, text, type) VALUES (?, ?, ?)", (s3_id, "Preferred activity for March:", "checkbox"))
    q3 = cur.lastrowid
    for opt in ["Self-defense Workshop", "Tech Seminar", "Art Exhibit", "Community Outreach"]:
        cur.execute("INSERT INTO options (question_id, text) VALUES (?, ?)", (q3, opt))

    surveys.append({"id": s3_id, "targets": "All", "gender": "Female"})

    conn.commit()
    return surveys

def simulate_votes(conn, students, surveys):
    print("🗳️  Casting votes...")
    cur = conn.cursor()
    vote_count = 0
    
    for s in surveys:
        # Get questions for this survey
        cur.execute("SELECT * FROM questions WHERE survey_id=?", (s['id'],))
        questions = cur.fetchall()
        
        for student in students:
            # CHECK FILTERS
            # 1. Section Filter
            if s['targets'] != "All" and student['section'] not in s['targets']:
                continue
            
            # 2. Gender Filter
            if s['gender'] != "All" and student['gender'] != s['gender']:
                continue
                
            # 3. Random Participation (90% chance to vote)
            if random.random() > 0.9: continue 
            
            # Cast Vote
            tx_hash = hashlib.sha256(str(time.time()).encode()).hexdigest()[:12]
            
            for q in questions:
                # Get options for this question
                cur.execute("SELECT * FROM options WHERE question_id=?", (q[0],)) # q[0] is id
                options = cur.fetchall()
                
                if q[3] == 'radio': # q[3] is type
                    selected = random.choice(options)
                    cur.execute("INSERT INTO responses (user_id, survey_id, question_id, option_id, tx_hash) VALUES (?,?,?,?,?)",
                                (student['id'], s['id'], q[0], selected[0], tx_hash))
                
                elif q[3] == 'rating':
                    # Store rating as option_id directly for simplicity in simulation (or response_text if schema dictates)
                    # V7 uses option_id for discrete values usually
                    val = random.choices([1,2,3,4,5], weights=[5,5,15,35,40], k=1)[0]
                    cur.execute("INSERT INTO responses (user_id, survey_id, question_id, option_id, tx_hash) VALUES (?,?,?,?,?)",
                                (student['id'], s['id'], q[0], val, tx_hash))
                                
                elif q[3] == 'checkbox':
                    # Pick 1 to 3 options
                    picks = random.sample(options, k=random.randint(1, min(3, len(options))))
                    for p in picks:
                        cur.execute("INSERT INTO responses (user_id, survey_id, question_id, option_id, tx_hash) VALUES (?,?,?,?,?)",
                                    (student['id'], s['id'], q[0], p[0], tx_hash))
            
            vote_count += 1
            
    conn.commit()
    print(f"✅ Simulation Complete! {vote_count} votes cast.")

if __name__ == "__main__":
    connection = wipe_and_init()
    student_data = generate_users(connection)
    survey_data = create_surveys(connection)
    simulate_votes(connection, student_data, survey_data)
    connection.close()
    print("Run 'python votify_system.py' to see the results.")