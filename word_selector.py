# app/word_selector.py
import random
from typing import List, Optional

class WordSelector:
    @staticmethod
    def select_words(
        conn, 
        count: int = 10, 
        user_identifier: Optional[str] = None,
        difficulty: int = 3
    ) -> List[dict]:
        """
        Robust selection algorithm that handles both new and existing users.
        """
        cursor = conn.cursor()
        words = []
        
 
        if user_identifier:
            try:
                # Get user's problem patterns
                problem_patterns = cursor.execute("""
                    SELECT pattern_type 
                    FROM error_analytics 
                    WHERE user_identifier = ?
                    ORDER BY (occurrence_count - success_count) DESC
                    LIMIT 3
                """, (user_identifier,)).fetchall()
                
                if problem_patterns:
                    # Get words matching problem patterns
                    for pattern in problem_patterns[:2]:
                        pattern_words = cursor.execute("""
                            SELECT * FROM words 
                            WHERE json_extract(pattern_types, '$') LIKE ?
                            AND difficulty_level <= ?
                            ORDER BY RANDOM() LIMIT 2
                        """, (f'%{pattern[0]}%', difficulty)).fetchall()
                        words.extend(pattern_words)
            except Exception:
                # Fallback if table doesn't exist or other DB issue
                print("Warning: Could not fetch personalized stats")

        
        remaining = count - len(words)
        
        if remaining > 0:
            # Distribution: 30% Easy, 50% Medium, 20% Hard
            n_easy = int(remaining * 0.3)
            n_medium = int(remaining * 0.5)
            n_hard = remaining - n_easy - n_medium
            
            # Easy words (difficulty 1-2)
            if n_easy > 0:
                easy = cursor.execute("""
                    SELECT * FROM words 
                    WHERE difficulty_level <= 2 
                    ORDER BY RANDOM() LIMIT ?
                """, (n_easy,)).fetchall()
                words.extend(easy)
            
            # Medium words (difficulty 3)
            if n_medium > 0:
                medium = cursor.execute("""
                    SELECT * FROM words 
                    WHERE difficulty_level = 3 
                    ORDER BY RANDOM() LIMIT ?
                """, (n_medium,)).fetchall()
                words.extend(medium)
            
            # Harder words (difficulty 4-5)
            if n_hard > 0:
                hard = cursor.execute("""
                    SELECT * FROM words 
                    WHERE difficulty_level >= 4 
                    ORDER BY RANDOM() LIMIT ?
                """, (n_hard,)).fetchall()
                words.extend(hard)
        
        # 3. Finalize
        # Remove duplicates 
        unique_words = {w['id']: w for w in words}
        final_list = list(unique_words.values())
        
        # Shuffle so patterns aren't all at the start
        random.shuffle(final_list)
        
        # Ensure we return dicts, not sqlite Rows
        return [dict(w) for w in final_list[:count]]