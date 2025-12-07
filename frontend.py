import time
from typing import Optional, Dict, Any

import requests
import streamlit as st

# configuration
API_BASE = "http://localhost:8000"

st.set_page_config(
    page_title="Spell'd",
    page_icon="📝",
    layout="centered",
)

# Global Style (branding)


CUSTOM_CSS = """
<style>
/* Import a soft, modern font */
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@300;400;500;600&display=swap');

html, body, [class*="css"]  {
    font-family: 'Poppins', sans-serif;
    background-color: #000000;
    color: #FFFFFF;
}

/* Page background */
.stApp {
    background-color: #000000;
}

/* Main app background & padding */
section.main > div {
    padding-top: 2rem;
    padding-bottom: 3rem;
}

/* Hide Streamlit's default menu & footer to keep it clean */
#MainMenu {visibility: hidden;}
footer {visibility: hidden;}

/* Centered hero text (home page) */
.spelld-hero-title {
    font-size: 4rem;
    font-weight: 400;
    color: #FFFFFF;
    text-align: center;
    letter-spacing: 0.05em;
    margin-bottom: 0.3rem;
}

.spelld-hero-subtitle {
    font-size: 1.5rem;
    color: #FFFFFF;
    text-align: center;
    font-weight: 400;
    margin-bottom: 2rem;
}

/* Gentle "squiggle" feel using soft shapes for containers */
.spelld-card {
    background: #1a1a1a;
    border-radius: 24px;
    padding: 1.75rem 2rem;
    border: 1px solid rgba(255, 255, 255, 0.1);
    box-shadow: 0 10px 30px rgba(0,0,0,0.3);
    margin-bottom: 1rem;
    color: #FFFFFF;
}

/* Buttons in Spell'd palette */
div.stButton > button {
    background: #1e3a8a;
    color: #FFFFFF;
    border-radius: 999px;
    border: none;
    padding: 0.5rem 1.5rem;
    font-weight: 500;
    letter-spacing: 0.03em;
    box-shadow: 0 4px 10px rgba(30, 58, 138, 0.4);
}

div.stButton > button:hover {
    background: #15266b;
    color: #FFFFFF;
}

/* Input fields */
input {
    border-radius: 999px !important;
    background-color: #2a2a2a !important;
    border: 1px solid #444444 !important;
    color: #FFFFFF !important;
}
</style>
"""

# State Helpers 

def init_state():
    defaults = {
        "view": "home",             
        "session_id": None,
        "total_words": 0,
        "current_word": None,       
        "input_value": "",
        "feedback": None,
        "pending_next": None,
        "session_summary": None,    
        "stats": None,              
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

def set_view(name: str):
    st.session_state.view = name

init_state()

st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

# Backend

def api_start_session(
    user_identifier: Optional[str] = None,
    difficulty: int = 3,
    word_count: int = 10,
) -> Dict[str, Any]:
    """Call POST /api/sessions/start"""
    payload = {
        "user_identifier": user_identifier,
        "difficulty_preference": difficulty,
        "word_count": word_count,
    }
    resp = requests.post(f"{API_BASE}/api/sessions/start", json=payload)
    resp.raise_for_status()
    return resp.json()

def api_submit_attempt(
    session_id: str,
    word_id: int,
    user_input: str,
    time_taken_ms: int,
) -> Dict[str, Any]:
    """Call POST /api/practice/submit"""
    payload = {
        "session_id": session_id,
        "word_id": word_id,
        "user_input": user_input,
        "time_taken_ms": time_taken_ms,
    }
    resp = requests.post(f"{API_BASE}/api/practice/submit", json=payload)
    resp.raise_for_status()
    return resp.json()

def api_fetch_stats() -> Dict[str, Any]:
    """Call GET /api/stats/overview"""
    resp = requests.get(f"{API_BASE}/api/stats/overview")
    resp.raise_for_status()
    return resp.json()

#Flow actions

def start_practice_flow():
    """HOMEPAGE -> CREATE SESSION -> PRACTICE SCREEN"""
    try:
        data = api_start_session(
            user_identifier="demo-user",
            difficulty=3,
            word_count=10,
        )
    except Exception as e:
        st.error(f"Failed to start session: {e}")
        return

    st.session_state.session_id = data["session_id"]
    st.session_state.total_words = data["total_words"]
    st.session_state.current_word = data["first_word"]
    st.session_state.input_value = ""
    st.session_state.feedback = None
    st.session_state.pending_next = None
    st.session_state.session_summary = None
    set_view("practice")

def submit_attempt_flow():
    """
    USER SUBMITS -> BACKEND -> STORE RESULT
    """
    word = st.session_state.current_word
    session_id = st.session_state.session_id
    # Get input from the specific widget key
    user_input = st.session_state.get("word_input_widget", "").strip()

    if not (word and session_id and user_input):
        st.warning("Please type a word first.")
        return

    time_taken_ms = 2000 # Placeholder for timing

    try:
        data = api_submit_attempt(
            session_id=session_id,
            word_id=word["word_id"],
            user_input=user_input,
            time_taken_ms=time_taken_ms,
        )
    except Exception as e:
        st.error(f"Failed to submit attempt: {e}")
        return

    # Store feedback
    st.session_state.feedback = {
        "is_correct": data["is_correct"],
        "correct_spelling": data["correct_spelling"],
        "user_input": data["user_input"],
        "error_analysis": data.get("error_analysis")
    }

    # Store next steps
    st.session_state.pending_next = {
        "next_word": data.get("next_word"),
        "session_complete": data.get("session_complete"),
        "session_summary": data.get("session_summary")
    }
    

def advance_to_next_flow():
    """
    CALLED WHEN USER CLICKS 'NEXT QUESTION'
    """
    pending = st.session_state.pending_next
    
    if not pending:
        return

    # Check completion
    if pending["session_complete"]:
        st.session_state.session_summary = pending["session_summary"]
        set_view("summary")
    else:
        # Move to next word
        st.session_state.current_word = pending["next_word"]
        set_view("practice")

    # CLEANUP for next round
    st.session_state.feedback = None
    st.session_state.pending_next = None
    st.session_state.input_value = "" 
    
    # Clear the widget specific key
    if "word_input_widget" in st.session_state:
        st.session_state["word_input_widget"] = ""
    
    # Automatic Rerun happens after this function exits!

def load_stats_flow():
    try:
        stats = api_fetch_stats()
        st.session_state.stats = stats
    except Exception as e:
        st.error(f"Failed to load stats: {e}")
        return
    set_view("stats")

#  Render Helps

def render_feedback():
    fb = st.session_state.feedback
    if not fb:
        return
        
    st.markdown('<div class="spelld-card">', unsafe_allow_html=True)
    
    # 1. Main Status
    if fb["is_correct"]:
        st.success("✓ Correct! Well done.")
    else:
        st.error("✗ Not quite.")
        
        # 2. Comparison
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**You wrote:**")
            st.markdown(f"<p style='font-size: 1.2rem; color: #FFFFFF;'>{fb['user_input']}</p>", unsafe_allow_html=True)
        with col2:
            st.markdown("**Correct spelling:**")
            st.markdown(f"<p style='font-size: 1.2rem; color: #FFFFFF;'>{fb['correct_spelling']}</p>", unsafe_allow_html=True)
            
        # 3. Detailed Error Analysis
        analysis = fb.get("error_analysis")
        if analysis and analysis.get("patterns"):
            st.info("💡 **Feedback:**")
            for pattern in analysis["patterns"]:
                p_type = pattern.get("type", "").replace("_", " ").title()
                hint = pattern.get("hint", "")
                
                msg = f"- **{p_type}**"
                if hint:
                    msg += f": {hint}"
                st.write(msg)
                
    st.markdown('</div>', unsafe_allow_html=True)


def render_home():
    # Use branding classes
    st.markdown("<h1 class='spelld-hero-title'>Spell'd</h1>", unsafe_allow_html=True)
    st.markdown("<p class='spelld-hero-subtitle'>Master spelling with confidence.</p>", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        if st.button("Start Practice", use_container_width=True):
            start_practice_flow()
            st.rerun() 
        
        st.markdown("<div style='height: 10px'></div>", unsafe_allow_html=True)
        
        if st.button("Check Stats", use_container_width=True):
            load_stats_flow()
            st.rerun()


def render_practice():
    word = st.session_state.current_word
    total = st.session_state.total_words

    if not word:
        st.write("No active word. Go back home and start a session.")
        if st.button("Back to Home"):
            set_view("home")
            st.rerun()
        return

    st.markdown(f"<h3 style='text-align: center; color: #FFFFFF;'>Word {word['position']} / {total}</h3>", unsafe_allow_html=True)
    st.progress(word['position'] / total)
    st.markdown("<br>", unsafe_allow_html=True)

    # Waiting for input
    if st.session_state.feedback is None:
        if st.button("🔊 Play Audio (debug mode)"):
            st.info(f"(TTS placeholder) Word is: **{word['word']}**")

        st.markdown('<div class="spelld-card">', unsafe_allow_html=True)
        # Input box with on_change callback (Handles Enter Key)
        st.text_input(
            "Type what you heard:",
            key="word_input_widget",
            on_change=submit_attempt_flow 
        )
        st.markdown('</div>', unsafe_allow_html=True)

        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            st.button("Submit Answer", type="primary", on_click=submit_attempt_flow, use_container_width=True)

    # Showing feedback
    else:
        st.markdown('<div class="spelld-card">', unsafe_allow_html=True)
        # Show input disabled
        st.text_input(
            "Type what you heard:",
            value=st.session_state.feedback['user_input'],
            disabled=True,
            key="disabled_input"
        )
        st.markdown('</div>', unsafe_allow_html=True)
        
        render_feedback()
        
        st.markdown("<br>", unsafe_allow_html=True)
        
        # Next Button
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            st.button(
                "Next Question ➡", 
                type="primary", 
                on_click=advance_to_next_flow,
                use_container_width=True
            )

    st.markdown("<br><br>", unsafe_allow_html=True)
    if st.button("End Session & Return Home"):
        set_view("home")
        st.rerun()


def render_summary():
    st.markdown("<h2 style='text-align: center;'>Session Complete! 🎉</h2>", unsafe_allow_html=True)

    summary = st.session_state.session_summary
    if not summary:
        st.write("Summary not available.")
    else:
        score = summary.get("score", "N/A")
        accuracy = summary.get("accuracy_percentage")
        timing = summary.get("timing", {})
        patterns = summary.get("problem_areas", {})
        suggestion = summary.get("improvement_suggestion", "")

        st.markdown('<div class="spelld-card">', unsafe_allow_html=True)
        col1, col2 = st.columns(2)
        with col1:
            st.subheader("Score")
            st.metric("Correct", score)
            if accuracy is not None:
                st.write(f"Accuracy: **{accuracy:.1f}%**")

        with col2:
            st.subheader("Timing")
            st.write(f"Avg: {timing.get('average_seconds', 0):.1f}s")
            st.write(f"Fastest: {timing.get('fastest_seconds', 0):.1f}s")
        st.markdown('</div>', unsafe_allow_html=True)

        if patterns:
            st.markdown('<div class="spelld-card">', unsafe_allow_html=True)
            st.subheader("Areas for Improvement")
            for pattern, count in patterns.items():
                st.write(f"• **{pattern}**: {count} times")
            
            if suggestion:
                st.info(f"💡 Tip: {suggestion}")
            st.markdown('</div>', unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    with c1:
        if st.button("Practice Again"):
            start_practice_flow()
            st.rerun()
    with c2:
        if st.button("View Stats"):
            load_stats_flow()
            st.rerun()
    with c3:
        if st.button("Back to Home"):
            set_view("home")
            st.rerun()


def render_stats():
    st.markdown("<h2 style='text-align: center;'>Your Progress</h2>", unsafe_allow_html=True)
    stats = st.session_state.stats

    if stats is None:
        st.write("No stats loaded.")
        if st.button("Back to Home"):
            set_view("home")
            st.rerun()
        return

    st.markdown('<div class="spelld-card">', unsafe_allow_html=True)
    # OVERALL PERFORMANCE
    st.subheader("Overall Performance")
    c1, c2, c3 = st.columns(3)
    c1.metric("Accuracy", f"{stats['lifetime_accuracy']:.1f}%")
    c2.metric("Total Words", stats["total_words"])
    c3.metric("Streak", stats["current_streak"])
    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="spelld-card">', unsafe_allow_html=True)
    # TRENDING CORRECTNESS
    st.subheader("Recent Trend")
    trend = stats.get("trend_accuracy_last_5", [])
    if trend:
        st.line_chart(trend)
    else:
        st.write("No trend data yet.")
    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="spelld-card">', unsafe_allow_html=True)
    # MOST COMMON ERRORS
    st.subheader("Common Mistakes")
    errors = stats.get("common_errors", [])
    if errors:
        labels = [e["label"] for e in errors]
        vals = [e["value"] for e in errors]
        
        chart_data = {
            "Error Type": labels,
            "Count": vals
        }
        
        st.bar_chart(chart_data, x="Error Type", y="Count")
    else:
        st.write("No error patterns found yet! Keep practicing.")
    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("Back to Home"):
        set_view("home")
        st.rerun()

#  MAIN RENDER SWITCH 

def main():
    view = st.session_state.view

    with st.sidebar:
        st.markdown("<h3 style='color: #FFFFFF;'>Spell'd</h3>", unsafe_allow_html=True)
        if st.button("🏠 Home"):
            set_view("home")
            st.rerun()
        if st.button("📊 Stats"):
            load_stats_flow()
            st.rerun()

    if view == "home":
        render_home()
    elif view == "practice":
        render_practice()
    elif view == "summary":
        render_summary()
    elif view == "stats":
        render_stats()
    else:
        set_view("home")
        render_home()


if __name__ == "__main__":
    main()