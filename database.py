import sqlite3
import json
import os

# Put database in same directory as this file
DB_FILE = os.path.join(os.path.dirname(__file__), "spelling_app.db")

# DATABASE SETUP
def init_db():
    """Initialize all tables for FastAPI spelling app"""
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    
    # Words
    cur.execute("""
        CREATE TABLE IF NOT EXISTS words (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            word TEXT UNIQUE NOT NULL,
            difficulty_level INTEGER DEFAULT 1,
            pattern_types TEXT
        );
    """)
    
    # Sessions
    cur.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            id TEXT PRIMARY KEY,
            user_identifier TEXT,
            word_sequence TEXT,
            current_index INTEGER DEFAULT 0,
            correct_count INTEGER DEFAULT 0,
            started_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            completed_at DATETIME
        );
    """)
    
    # Attempts
    cur.execute("""
        CREATE TABLE IF NOT EXISTS attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT,
            word_id INTEGER,
            word_position INTEGER,
            user_input TEXT,
            is_correct INTEGER,
            time_taken_ms INTEGER,
            error_patterns TEXT,
            FOREIGN KEY(session_id) REFERENCES sessions(id),
            FOREIGN KEY(word_id) REFERENCES words(id)
        );
    """)
    
    # Error 
    cur.execute("""
        CREATE TABLE IF NOT EXISTS error_analytics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_identifier TEXT,
            pattern_type TEXT,
            occurrence_count INTEGER DEFAULT 0,
            success_count INTEGER DEFAULT 0,
            last_seen DATETIME DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(user_identifier, pattern_type)
        );
    """)
    
    conn.commit()
    conn.close()
    print(" Database initialized")



WORD_DATA = {

    
    
    "achieve": (2, ["ie_ei_confusion"]),
    "believe": (2, ["ie_ei_confusion"]),
    "finally": (1, ["double_letter"]),
    "maybe": (1, ["phonetic"]),
    "truly": (2, ["missing_letter"]),
    "forty": (2, ["phonetic"]),
    "until": (1, ["double_letter"]),
    "whether": (2, ["phonetic"]),
    "weird": (2, ["ie_ei_confusion"]),
    "writing": (2, ["silent_letter"]),
    
    
    "accommodate": (3, ["double_letter", "missing_letter"]),
    "argument": (3, ["missing_letter"]),
    "business": (3, ["phonetic"]),
    "calendar": (3, ["vowel_confusion"]),
    "category": (3, ["vowel_confusion"]),
    "cemetery": (3, ["vowel_confusion"]),
    "completely": (3, ["missing_letter"]),
    "disappear": (3, ["double_letter"]),
    "embarrass": (3, ["double_letter"]),
    "grammar": (3, ["vowel_confusion"]),
    "grateful": (3, ["phonetic"]),
    "height": (3, ["ie_ei_confusion", "silent_letter"]),
    "immediately": (3, ["double_letter"]),
    "library": (3, ["missing_letter"]),
    "marriage": (3, ["vowel_confusion"]),
    "necessary": (3, ["double_letter"]),
    "occasion": (3, ["double_letter"]),
    "separate": (3, ["vowel_confusion"]),
    "similar": (3, ["vowel_confusion"]),
    "tomorrow": (3, ["double_letter"]),
    "twelfth": (3, ["missing_letter", "consonant_cluster"]),
    "vegetable": (3, ["missing_letter"]),
    "weather": (3, ["phonetic"]),
    
    
    "acknowledge": (4, ["silent_letter", "consonant_cluster"]),
    "acquaintance": (4, ["vowel_confusion", "silent_letter"]),
    "acquire": (4, ["vowel_confusion"]),
    "aggressive": (4, ["double_letter"]),
    "amateur": (4, ["vowel_confusion"]),
    "apparent": (4, ["double_letter"]),
    "attendance": (4, ["vowel_confusion"]),
    "beginning": (4, ["double_letter"]),
    "colleague": (4, ["silent_letter", "vowel_confusion"]),
    "commitment": (4, ["double_letter"]),
    "comparison": (4, ["vowel_confusion"]),
    "conscious": (4, ["phonetic", "silent_letter"]),
    "consensus": (4, ["vowel_confusion"]),
    "convenience": (4, ["vowel_confusion"]),
    "criticize": (4, ["suffix_confusion"]),
    "definitely": (4, ["vowel_confusion"]),
    "discipline": (4, ["phonetic"]),
    "disappoint": (4, ["double_letter"]),
    "environment": (4, ["missing_letter"]),
    "existence": (4, ["vowel_confusion"]),
    "experience": (4, ["vowel_confusion"]),
    "familiar": (4, ["vowel_confusion"]),
    "fascinate": (4, ["phonetic"]),
    "foreign": (4, ["ie_ei_confusion", "silent_letter"]),
    "government": (4, ["missing_letter"]),
    "guarantee": (4, ["vowel_confusion"]),
    "harass": (4, ["double_letter"]),
    "humorous": (4, ["vowel_confusion"]),
    "independent": (4, ["vowel_confusion"]),
    "interrupt": (4, ["double_letter"]),
    "knowledge": (4, ["silent_letter"]),
    "leisure": (4, ["ie_ei_confusion"]),
    "maintenance": (4, ["vowel_confusion"]),
    "occasionally": (4, ["double_letter"]),
    "occurrence": (4, ["double_letter"]),
    "official": (4, ["double_letter"]),
    "preferred": (4, ["double_letter"]),
    "receive": (4, ["ie_ei_confusion"]),
    "recommend": (4, ["double_letter"]),
    "reference": (4, ["vowel_confusion"]),
    "relevant": (4, ["vowel_confusion"]),
    "religious": (4, ["vowel_confusion"]),
    "restaurant": (4, ["vowel_confusion"]),
    "schedule": (4, ["silent_letter", "phonetic"]),
    "successful": (4, ["double_letter"]),
    "tendency": (4, ["vowel_confusion"]),
    "vacuum": (4, ["double_letter"]),
    
    
    "bureaucracy": (5, ["vowel_confusion", "consonant_cluster"]),
    "exaggerate": (5, ["double_letter", "vowel_confusion"]),
    "parallel": (5, ["double_letter", "vowel_confusion"]),
    "perseverance": (5, ["vowel_confusion", "suffix_confusion"]),
    "personnel": (5, ["double_letter"]),
    "possession": (5, ["double_letter"]),
    "privilege": (5, ["vowel_confusion"]),
    "questionnaire": (5, ["double_letter", "silent_letter"]),
    "rhythm": (5, ["missing_vowel", "silent_letter"]),
    "tyranny": (5, ["double_letter", "vowel_confusion"]),
    "unfortunately": (5, ["missing_letter"]),
}


def load_dataset():
    """Load words into database with difficulty and patterns"""
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    
    # Check if already loaded
    cur.execute("SELECT COUNT(*) FROM words;")
    if cur.fetchone()[0] > 0:
        print(" Words already loaded")
        conn.close()
        return
    
    # Insert all words
    for word, (difficulty, patterns) in WORD_DATA.items():
        pattern_json = json.dumps(patterns)
        try:
            cur.execute("""
                INSERT INTO words (word, difficulty_level, pattern_types)
                VALUES (?, ?, ?)
            """, (word, difficulty, pattern_json))
        except sqlite3.IntegrityError:
            print(f" Skipping duplicate: {word}")
            continue
    
    conn.commit()
    conn.close()
    print(f" Loaded {len(WORD_DATA)} words into database")





def get_db_connection():
    """Get database connection for FastAPI"""
    # DECISION: Disable thread check for FastAPI
    conn = sqlite3.connect(DB_FILE, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn



# Initialization

if __name__ == "__main__":
    # Can be run standalone to initialize database
    print("Initializing database...")
    init_db()
    load_dataset()
    print(" Database ready!")