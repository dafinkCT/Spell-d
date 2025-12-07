# app/practice.py (ADD THESE IMPORTS AT TOP)
from fastapi import APIRouter, HTTPException, Depends
import json
from datetime import datetime
from typing import Dict

# add new imports
from .schemas import AttemptSubmission, AttemptResponse, WordResponse
from .database import get_db_connection
from .pattern_analyzer import PatternAnalyzer

router = APIRouter(prefix="/api/practice", tags=["practice"])


def get_db():
    return get_db_connection()

# Rest of your code stays the same...

@router.post("/submit")
async def submit_attempt(
    submission: AttemptSubmission,
    conn = Depends(get_db)
) -> AttemptResponse:
    """
    Process a spelling attempt
    
    CRITICAL DECISIONS HERE:
    1. When to analyze errors
    2. What feedback to provide
    3. How to update progress
    """
    
    cursor = conn.cursor()
    
    # Get session and word info
    session = cursor.execute("""
        SELECT word_sequence, current_index, correct_count, user_identifier
        FROM sessions WHERE id = ?
    """, (submission.session_id,)).fetchone()
    
    if not session:
        raise HTTPException(404, "Session not found")
    
    word = cursor.execute("""
        SELECT word, pattern_types FROM words WHERE id = ?
    """, (submission.word_id,)).fetchone()
    
    if not word:
        raise HTTPException(404, "Word not found")
    
    # Case-insensitive comparison
    correct_word = word['word']
    is_correct = submission.user_input.lower().strip() == correct_word.lower()
    
    # Analyze error if wrong
    error_analysis = None
    if not is_correct:
        error_analysis = PatternAnalyzer.analyze_error(
            correct_word,
            submission.user_input
        )
        
        #
        if error_analysis['patterns']:
            for pattern in error_analysis['patterns']:
                cursor.execute("""
                    INSERT INTO error_analytics 
                    (user_identifier, pattern_type, occurrence_count)
                    VALUES (?, ?, 1)
                    ON CONFLICT(user_identifier, pattern_type) DO UPDATE SET
                    occurrence_count = occurrence_count + 1,
                    last_seen = ?
                """, (
                    session['user_identifier'] or 'anonymous',
                    pattern['type'],
                    datetime.now().isoformat()
                ))
    
    # Log attempt
    cursor.execute("""
        INSERT INTO attempts 
        (session_id, word_id, word_position, user_input, is_correct, 
         time_taken_ms, error_patterns)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        submission.session_id,
        submission.word_id,
        session['current_index'] + 1,
        submission.user_input,
        is_correct,
        submission.time_taken_ms,
        json.dumps(error_analysis) if error_analysis else None
    ))
    
    # Update session progress
    new_correct_count = session['correct_count'] + (1 if is_correct else 0)
    new_index = session['current_index'] + 1
    
    cursor.execute("""
        UPDATE sessions 
        SET current_index = ?, correct_count = ?
        WHERE id = ?
    """, (new_index, new_correct_count, submission.session_id))
    
    # Determine next word
    word_sequence = json.loads(session['word_sequence'])
    next_word = None
    session_summary = None
    
    if new_index < len(word_sequence):
        # Get next word
        next_word_id = word_sequence[new_index]
        next_word_data = cursor.execute("""
            SELECT id, word FROM words WHERE id = ?
        """, (next_word_id,)).fetchone()
        
        next_word = WordResponse(
            word_id=next_word_data['id'],
            word=next_word_data['word'],
            position=new_index + 1
        )
    else:
        # Session complete - generate summary
        session_summary = generate_session_summary(
            conn, 
            submission.session_id
        )
        
        # Mark session as complete
        cursor.execute("""
            UPDATE sessions 
            SET completed_at = ?
            WHERE id = ?
        """, (datetime.now().isoformat(), submission.session_id))
    
    conn.commit()
    
    return AttemptResponse(
        is_correct=is_correct,
        correct_spelling=correct_word,
        user_input=submission.user_input,
        error_analysis=error_analysis,
        next_word=next_word,
        session_complete=next_word is None,
        session_summary=session_summary
    )

def generate_session_summary(conn, session_id: str) -> Dict:
    """Generate comprehensive session summary"""
    cursor = conn.cursor()
    
    # Get overall stats
    stats = cursor.execute("""
        SELECT 
            COUNT(*) as total_words,
            SUM(CASE WHEN is_correct THEN 1 ELSE 0 END) as correct,
            AVG(time_taken_ms) as avg_time,
            MIN(time_taken_ms) as fastest,
            MAX(time_taken_ms) as slowest
        FROM attempts
        WHERE session_id = ?
    """, (session_id,)).fetchone()
    
    # Get error patterns
    errors = cursor.execute("""
        SELECT error_patterns
        FROM attempts
        WHERE session_id = ? AND is_correct = 0
    """, (session_id,)).fetchall()
    
    # Aggregate error patterns
    pattern_counts = {}
    for error in errors:
        if error['error_patterns']:
            patterns = json.loads(error['error_patterns'])
            for pattern in patterns.get('patterns', []):
                pattern_type = pattern['type']
                pattern_counts[pattern_type] = pattern_counts.get(pattern_type, 0) + 1
    
    return {
        'score': f"{stats['correct']}/{stats['total_words']}",
        'accuracy_percentage': round((stats['correct'] / stats['total_words']) * 100, 1),
        'timing': {
            'average_seconds': round(stats['avg_time'] / 1000, 1),
            'fastest_seconds': round(stats['fastest'] / 1000, 1),
            'slowest_seconds': round(stats['slowest'] / 1000, 1)
        },
        'problem_areas': pattern_counts,
        'improvement_suggestion': get_improvement_suggestion(pattern_counts)
    }

def get_improvement_suggestion(pattern_counts: Dict) -> str:
    """Generate personalized improvement tip"""
    if not pattern_counts:
        return "Great job! Keep practicing to maintain your skills."
    
    top_issue = max(pattern_counts, key=pattern_counts.get)
    
    suggestions = {
        'ie_ei_confusion': "Focus on the 'I before E' rule and its exceptions.",
        'double_letter_error': "Pay attention to doubled consonants in words.",
        'phonetic_spelling': "English spelling often differs from pronunciation.",
        'missing_letters': "Try sounding out each syllable carefully.",
    }
    
    return suggestions.get(top_issue, "Keep practicing challenging words!")