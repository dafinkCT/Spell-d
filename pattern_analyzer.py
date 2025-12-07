# app/services/pattern_analyzer.py
from difflib import SequenceMatcher
from typing import List, Dict

class PatternAnalyzer:
    
    
    @staticmethod
    def analyze_error(correct: str, attempted: str) -> Dict:
        """
        Identify WHY the user got it wrong
        """
        correct = correct.lower().strip()
        attempted = attempted.lower().strip()
        
        patterns = []
        
      
        
        # 1. check for ei vs ie mistake
        if ('ie' in correct and 'ei' in attempted) or \
           ('ei' in correct and 'ie' in attempted):
            patterns.append({
                'type': 'ie_ei_confusion',
                'severity': 'high',
                'hint': 'Remember: I before E except after C'
            })
        
        # 2. Check for doubled letter errors
        correct_doubles = PatternAnalyzer._find_doubles(correct)
        attempted_doubles = PatternAnalyzer._find_doubles(attempted)
        
        if correct_doubles != attempted_doubles:
            patterns.append({
                'type': 'double_letter_error',
                'severity': 'medium',
                'missed_doubles': list(correct_doubles - attempted_doubles),
                'extra_doubles': list(attempted_doubles - correct_doubles)
            })
        
        # 3. Check for phonetic spelling
        if PatternAnalyzer._is_phonetic_attempt(correct, attempted):
            patterns.append({
                'type': 'phonetic_spelling',
                'severity': 'low',
                'hint': 'Spelled like it sounds, but English is tricky!'
            })
        
        # 4. Missing/extra letters
        if len(attempted) < len(correct):
            patterns.append({
                'type': 'missing_letters',
                'count': len(correct) - len(attempted)
            })
        elif len(attempted) > len(correct):
            patterns.append({
                'type': 'extra_letters', 
                'count': len(attempted) - len(correct)
            })
        
        # 5. Calculate similarity score
        similarity = SequenceMatcher(None, correct, attempted).ratio()
        
        return {
            'patterns': patterns,
            'similarity_score': round(similarity, 2),
            'was_close': similarity > 0.8
        }
    
    @staticmethod
    def _find_doubles(word: str) -> set:
        """Find positions of doubled letters"""
        doubles = set()
        for i in range(len(word) - 1):
            if word[i] == word[i + 1]:
                doubles.add(i)
        return doubles
    
    @staticmethod
    def _is_phonetic_attempt(correct: str, attempted: str) -> bool:
        """Check if user spelled phonetically"""
        phonetic_patterns = [
            ('ph', 'f'),  # phone -> fone
            ('gh', 'f'),  # laugh -> lauf  
            ('tion', 'shun'),  # station -> stashun
            ('ture', 'cher'),  # nature -> nacher
        ]
        
        for pattern, phonetic in phonetic_patterns:
            if pattern in correct and phonetic in attempted:
                return True
        return False