# app/schemas.py
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any  # ← Add 'Any' here
from datetime import datetime



class WordResponse(BaseModel):
    word_id: int
    word: str
    position: int  # 1-10 in sequence
    
class SessionStartRequest(BaseModel):
    user_identifier: Optional[str] = Field(None, description="Optional user ID")
    difficulty_preference: Optional[int] = Field(3, ge=1, le=5)
    
    
    word_count: int = Field(10, ge=5, le=20)

class SessionStartResponse(BaseModel):
    session_id: str
    total_words: int
    first_word: WordResponse
    
class AttemptSubmission(BaseModel):
    session_id: str
    word_id: int
    user_input: str
    time_taken_ms: int = Field(..., gt=0, lt=60000)  # Max 1 minute
    
class AttemptResponse(BaseModel):
    is_correct: bool
    correct_spelling: str
    user_input: str
    
   
    error_analysis: Optional[Dict[str, Any]]
    
    # Next word or completion
    next_word: Optional[WordResponse]
    session_complete: bool
    session_summary: Optional[Dict[str, Any]]