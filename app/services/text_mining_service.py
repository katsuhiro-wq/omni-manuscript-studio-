"""Text Mining and Manuscript Quality Audit Service for OmniManuscript Studio."""

import re
import math
from collections import Counter
from typing import Dict, List, Any

# Standard academic English stopwords
ACADEMIC_STOPWORDS = {
    "a", "about", "above", "after", "again", "against", "all", "am", "an", "and", "any", "are", "aren't",
    "as", "at", "be", "because", "been", "before", "being", "below", "between", "both", "but", "by",
    "can", "can't", "cannot", "could", "couldn't", "did", "didn't", "do", "does", "doesn't", "doing",
    "don't", "down", "during", "each", "few", "for", "from", "further", "had", "hadn't", "has", "hasn't",
    "have", "haven't", "having", "he", "he'd", "he'll", "he's", "her", "here", "here's", "hers", "herself",
    "him", "himself", "his", "how", "how's", "i", "i'd", "i'll", "i'm", "i've", "if", "in", "into", "is",
    "isn't", "it", "it's", "its", "itself", "let's", "me", "more", "most", "mustn't", "my", "myself", "no",
    "nor", "not", "of", "off", "on", "once", "only", "or", "other", "ought", "our", "ours", "ourselves",
    "out", "over", "own", "same", "shan't", "she", "she'd", "she'll", "she's", "should", "shouldn't", "so",
    "some", "such", "than", "that", "that's", "the", "their", "theirs", "them", "themselves", "then", "there",
    "there's", "these", "they", "they'd", "they'll", "they're", "they've", "this", "those", "through", "to",
    "too", "under", "until", "up", "very", "was", "wasn't", "we", "we'd", "we'll", "we're", "we've", "were",
    "weren't", "what", "what's", "when", "when's", "where", "where's", "which", "while", "who", "who's",
    "whom", "why", "why's", "with", "won't", "would", "wouldn't", "you", "you'd", "you'll", "you're",
    "you've", "your", "yours", "yourself", "yourselves", "also", "using", "used", "study", "results", "table", "figure"
}

# Modality & Tone Patterns
OVERCLAIMING_PATTERNS = [
    (r"\bdefinitely\b", "definitely"),
    (r"\bproves?\b", "proves/proven"),
    (r"\bundeniabl[ey]\b", "undeniable/undeniably"),
    (r"\bobviously\b", "obviously"),
    (r"\bclearly shows?\b", "clearly shows"),
    (r"\bindisputable\b", "indisputable"),
    (r"\bguarantees?\b", "guarantees"),
    (r"\bflawless\b", "flawless"),
    (r"\bconclusively proves?\b", "conclusively proves")
]

HEDGING_WORDS = [
    "suggests", "indicates", "appears to", "consistent with", "observed",
    "corroborates", "may", "might", "potentially", "preliminary", "hypothesized"
]

class TextMiningService:
    @classmethod
    def count_syllables(cls, word: str) -> int:
        """Heuristic syllable counter for English words."""
        w = word.lower().strip(".:;,?!\"'()[]")
        if not w:
            return 1
        if len(w) <= 3:
            return 1
        w = re.sub(r'(?:[^laeiouy]|ed|es|e)$', '', w)
        w = re.sub(r'^y', '', w)
        sylls = len(re.findall(r'[aeiouy]{1,2}', w))
        return max(1, sylls)

    @classmethod
    def analyze_manuscript(cls, manuscript: Dict[str, Any]) -> Dict[str, Any]:
        """Runs comprehensive text mining & readability diagnostics across manuscript sections."""
        sections = manuscript.get("sections", [])
        
        all_sentences = []
        section_analyses = []
        all_words = []
        
        total_word_count = 0
        total_syllable_count = 0
        
        ungrounded_claims = []
        long_sentences = []
        overclaims = []
        hedges_count = 0

        # Empirical quantitative pattern (% or numbers with units or p/AUC values)
        numeric_claim_regex = re.compile(
            r'(\b\d+(\.\d+)?\s*%\b|\bp\s*[<>=]\s*0?\.\d+|\bAUC\s*[=:]\s*0?\.\d+|\b\d+(\.\d+)?\s*(?:Hz|kHz|MHz|dB|mm|cm|ms|mmHg|patients?|cases?)\b)',
            re.IGNORECASE
        )
        citation_bracket_regex = re.compile(r'\[\s*\d+[\d\s,\-]*\]')
        figure_ref_regex = re.compile(r'\b(?:Figure|Fig\.|Table)\s*\d+', re.IGNORECASE)

        for sec in sections:
            sec_id = sec.get("id", "section")
            sec_heading = sec.get("heading", sec_id)
            sec_text = sec.get("text", "")
            
            # Split into sentences
            raw_sentences = re.split(r'(?<=[.!?])\s+(?=[A-Z0-9])', sec_text.strip())
            sec_sentences = [s.strip() for s in raw_sentences if s.strip() and len(s.strip()) > 5]

            sec_words = []
            sec_sylls = 0

            for s in sec_sentences:
                words = re.findall(r'\b[a-zA-Z0-9\-]+\b', s)
                word_count = len(words)
                if word_count == 0:
                    continue

                total_word_count += word_count
                sec_words.extend([w.lower() for w in words])
                all_words.extend([w.lower() for w in words])

                s_sylls = sum(cls.count_syllables(w) for w in words)
                total_syllable_count += s_sylls
                sec_sylls += s_sylls

                # 1. Check for Long / Complex sentences (35+ words)
                if word_count >= 35:
                    long_sentences.append({
                        "section": sec_heading,
                        "word_count": word_count,
                        "sentence": s,
                        "recommendation": "一文が35語を超えており難解です。主語・述語を整理して2つの文に分割することを推奨します。"
                    })

                # 2. Check for Overclaiming tone
                for pat, label in OVERCLAIMING_PATTERNS:
                    if re.search(pat, s, re.IGNORECASE):
                        overclaims.append({
                            "section": sec_heading,
                            "trigger": label,
                            "sentence": s,
                            "recommendation": f"『{label}』は過度な断定と受け取られるリスクがあります。『suggests』『demonstrated』など慎重な学術表現への置換を検討してください。"
                        })

                # Count hedges
                for h in HEDGING_WORDS:
                    if re.search(r'\b' + re.escape(h) + r'\b', s, re.IGNORECASE):
                        hedges_count += 1

                # 3. Check for Ungrounded Empirical Claims (Contains stats but no citation and no figure reference)
                has_numeric = bool(numeric_claim_regex.search(s))
                has_citation = bool(citation_bracket_regex.search(s))
                has_figure = bool(figure_ref_regex.search(s))

                # Note: In Methods and Results, author's own numbers are referenced via figures/tables.
                # If neither citation nor figure reference is present, flag as potential ungrounded claim.
                if has_numeric and not has_citation and not has_figure:
                    # Extract matched numeric snippets
                    matches = [m[0] for m in numeric_claim_regex.findall(s)]
                    ungrounded_claims.append({
                        "section": sec_heading,
                        "sentence": s,
                        "detected_metrics": list(set(matches)),
                        "recommendation": "具体的な数値指標を含んでいますが、引用文献 [X] や図表参照 (Figure X) の根拠アンカーがありません。"
                    })

                all_sentences.append(s)

            # Section summary
            sec_sentence_count = max(1, len(sec_sentences))
            sec_word_count = len(sec_words)
            sec_avg_len = round(sec_word_count / sec_sentence_count, 1)

            section_analyses.append({
                "id": sec_id,
                "heading": sec_heading,
                "sentence_count": len(sec_sentences),
                "word_count": sec_word_count,
                "avg_sentence_length": sec_avg_len
            })

        # Global Readability Metrics
        total_sentences = max(1, len(all_sentences))
        avg_sentence_length = round(total_word_count / total_sentences, 1) if total_sentences else 0
        avg_syllables_per_word = round(total_syllable_count / max(1, total_word_count), 2)

        # Flesch-Kincaid Grade Level: 0.39 * (words/sentences) + 11.8 * (syllables/words) - 15.59
        fk_grade = round(0.39 * (total_word_count / total_sentences) + 11.8 * (total_syllable_count / max(1, total_word_count)) - 15.59, 1)
        fk_grade = max(1.0, min(24.0, fk_grade))

        # Flesch Reading Ease: 206.835 - 1.015 * (words/sentences) - 84.6 * (syllables/words)
        fre_score = round(206.835 - 1.015 * (total_word_count / total_sentences) - 84.6 * (total_syllable_count / max(1, total_word_count)), 1)
        fre_score = max(0.0, min(100.0, fre_score))

        # Academic Level Assessment
        if 12.0 <= fk_grade <= 16.5:
            readability_eval = "最適 (学術ジャーナル基準に適合・大学院レベル)"
            readability_status = "success"
        elif fk_grade > 16.5:
            readability_eval = "極めて難解 (文や語彙が長大すぎる可能性があります)"
            readability_status = "warning"
        else:
            readability_eval = "平易 (一般的な学術論文より文章が短く簡潔です)"
            readability_status = "info"

        # Keywords / Terminology Frequency
        content_words = [w for w in all_words if len(w) >= 3 and w not in ACADEMIC_STOPWORDS and not w.isdigit()]
        top_keywords = [{"word": w, "count": c} for w, c in Counter(content_words).most_common(12)]

        return {
            "metrics": {
                "total_words": total_word_count,
                "total_sentences": total_sentences,
                "avg_sentence_length": avg_sentence_length,
                "fk_grade_level": fk_grade,
                "flesch_reading_ease": fre_score,
                "readability_eval": readability_eval,
                "readability_status": readability_status,
                "hedges_count": hedges_count
            },
            "ungrounded_claims": ungrounded_claims,
            "long_sentences": long_sentences,
            "overclaims": overclaims,
            "top_keywords": top_keywords,
            "section_breakdown": section_analyses
        }
