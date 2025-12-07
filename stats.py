# app/stats.py
from fastapi import APIRouter, Depends
from .database import get_db_connection
import json

router = APIRouter(prefix="/api/stats", tags=["stats"])

def get_db():
    return get_db_connection()

@router.get("/overview")
async def get_stats_overview(conn = Depends(get_db)):
    cursor = conn.cursor()
    
    # 1. Lifetime Stats
    basic_stats = cursor.execute("""
        SELECT 
            COUNT(*) as total_attempts,
            SUM(is_correct) as correct_count,
            AVG(time_taken_ms) as avg_time,
            MIN(time_taken_ms) as fastest_time
        FROM attempts
    """).fetchone()

    total_attempts = basic_stats['total_attempts'] or 0
    correct_count = basic_stats['correct_count'] or 0
    
    lifetime_accuracy = 0.0
    if total_attempts > 0:
        lifetime_accuracy = (correct_count / total_attempts) * 100

    # 2. Current Streak (Python calculation)
    recent_attempts = cursor.execute("""
        SELECT is_correct FROM attempts 
        ORDER BY id DESC LIMIT 50
    """).fetchall()
    
    streak = 0
    for attempt in recent_attempts:
        if attempt['is_correct']:
            streak += 1
        else:
            break

    # 3. Last 5 Sessions Trend
    trend_data = []
    
    last_5_sessions = cursor.execute("""
        SELECT correct_count, word_sequence 
        FROM sessions 
        WHERE completed_at IS NOT NULL 
        ORDER BY completed_at DESC LIMIT 5
    """).fetchall()
    
    for s in last_5_sessions:
        total_words = len(json.loads(s['word_sequence']))
        acc = (s['correct_count'] / total_words) * 100 if total_words else 0
        trend_data.append(acc)
    
    trend_data.reverse() # Oldest to newest

    # 4. Common Errors
    errors = cursor.execute("""
        SELECT pattern_type, occurrence_count 
        FROM error_analytics 
        ORDER BY occurrence_count DESC LIMIT 4
    """).fetchall()
    
    common_errors = [
        {"label": e['pattern_type'], "value": e['occurrence_count']} 
        for e in errors
    ]

    return {
        "lifetime_accuracy": round(lifetime_accuracy, 1),
        "total_words": total_attempts,
        "current_streak": streak,
        "avg_time_per_word_seconds": round((basic_stats['avg_time'] or 0) / 1000, 1),
        "fastest_time_seconds": round((basic_stats['fastest_time'] or 0) / 1000, 1),
        "trend_accuracy_last_5": trend_data,
        "common_errors": common_errors
    }