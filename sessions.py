# app/sessions.py (ADD THESE IMPORTS AT TOP)
from fastapi import APIRouter, HTTPException, Depends
from typing import Dict
import uuid
import json
from datetime import datetime

# ADD THESE NEW IMPORTS:
from .schemas import SessionStartRequest, SessionStartResponse, WordResponse
from .database import get_db_connection
from .word_selector import WordSelector

router = APIRouter(prefix="/api/sessions", tags=["sessions"])

# Change get_db dependency
def get_db():
    return get_db_connection()



@router.post("/start")
async def start_session(
    request: SessionStartRequest,
    conn = Depends(get_db)
) -> SessionStartResponse:
    """
    Start a new practice session
    
    DECISIONS:
    1. UUID for session_id (universally unique)
    2. Pre-select all words (better than selecting on-the-fly)
    3. Store word order (reproducible sessions)
    """
    
    try:
        cursor = conn.cursor()
        session_id = str(uuid.uuid4())
        
        # Select words using our algorithm
        words = WordSelector.select_words(
            conn,
            count=request.word_count,
            user_identifier=request.user_identifier,
            difficulty=request.difficulty_preference
        )
        
        if not words:
            raise HTTPException(400, "No words available")
        
       
        word_sequence = [w['id'] for w in words]
        
        # Create session
        cursor.execute("""
            INSERT INTO sessions 
            (id, user_identifier, word_sequence, started_at)
            VALUES (?, ?, ?, ?)
        """, (
            session_id,
            request.user_identifier or 'anonymous',
            json.dumps(word_sequence),
            datetime.now().isoformat()
        ))
        
        conn.commit()
        
        # Return first word
        return SessionStartResponse(
            session_id=session_id,
            total_words=len(words),
            first_word=WordResponse(
                word_id=words[0]['id'],
                word=words[0]['word'],
                position=1
            )
        )
        
    except Exception as e:
        conn.rollback()
        raise HTTPException(500, f"Failed to start session: {str(e)}")
    finally:
        conn.close()

@router.get("/{session_id}/status")
async def get_session_status(
    session_id: str,
    conn = Depends(get_db)
) -> Dict:
    """
    Get current session progress
    
    DECISION: Separate endpoint for status
    Why: Frontend can poll or check progress
    """
    cursor = conn.cursor()
    
    session = cursor.execute("""
        SELECT 
            word_sequence,
            current_index,
            correct_count,
            (SELECT COUNT(*) FROM attempts WHERE session_id = ?) as attempts_made
        FROM sessions
        WHERE id = ?
    """, (session_id, session_id)).fetchone()
    
    if not session:
        raise HTTPException(404, "Session not found")
    
    word_sequence = json.loads(session['word_sequence'])
    
    return {
        'session_id': session_id,
        'progress': {
            'current': session['current_index'] + 1,
            'total': len(word_sequence),
            'percentage': round((session['current_index'] / len(word_sequence)) * 100)
        },
        'correct_count': session['correct_count'],
        'is_complete': session['current_index'] >= len(word_sequence)
    }