"""Academic Manuscript Proofreading and Polishing Service for OmniManuscript Studio."""

import re
import json
import html
import difflib
from typing import Dict, Any, List, Optional
from app.services.gemini_service import GeminiService


class ProofreadingService:
    """Provides advanced academic proofreading, style polishing, and visual diff analysis."""

    MODES = {
        "tone_precision": {
            "name": "✨ 学術トーン＆語彙向上",
            "en_name": "Academic Tone & Precision",
            "desc": "口語表現や稚拙な言い回しを排し、トップジャーナル水準の格調高く精緻な語彙に洗練します。",
            "system_instruction": (
                "You are an executive editor for a prestigious academic journal (e.g., Nature, NEJM, IEEE). "
                "Revise the provided manuscript text into sophisticated, precise, and formal academic English. "
                "Eliminate informal phrasings, casual idioms, and conversational transitions. "
                "CRITICAL: Keep all citation brackets [1], [2-4], and figure references intact. "
                "Output strictly in the specified JSON schema."
            )
        },
        "hedging_objective": {
            "name": "🛡️ 控えめ表現＆客観性",
            "en_name": "Hedging & Objective Stance",
            "desc": "査読者に反論されやすい過大主張・誇張（proves, undeniably等）を是正し、適切な学術的客観性を持たせます。",
            "system_instruction": (
                "You are a critical peer reviewer evaluating scientific claims. "
                "Detect and soften unsubstantiated absolute claims or overstatements (e.g., 'clearly proves', 'undeniably revolutionary', 'flawless'). "
                "Apply appropriate scientific hedging (e.g., 'these findings indicate', 'our results suggest', 'substantially improves'). "
                "CRITICAL: Preserve factual core and keep all citation brackets intact. "
                "Output strictly in the specified JSON schema."
            )
        },
        "conciseness": {
            "name": "✂️ 簡潔化＆文長圧縮",
            "en_name": "Conciseness & Word Reduction",
            "desc": "論旨やエビデンスを損なわずに贅肉・冗長な言い回しを削ぎ落とし、単語数を約15〜25%削減します。",
            "system_instruction": (
                "You are a master academic copyeditor specialized in high-density writing. "
                "Eliminate wordiness, redundant modifiers, and throat-clearing preambles without losing any technical or clinical substance. "
                "Aim for approximately 15% to 25% word count reduction. "
                "CRITICAL: Keep all numbers, metrics, and citation brackets [X] intact. "
                "Output strictly in the specified JSON schema."
            )
        },
        "clarity_active": {
            "name": "🔍 明確化＆能動態",
            "en_name": "Clarity & Active Voice",
            "desc": "主語が曖昧な受動態を著者主体の明瞭な能動態に転換し、長文を読みやすく論理的に再構築します。",
            "system_instruction": (
                "You are an academic writing coach focusing on syntactic clarity. "
                "Transform clumsy passive voice constructions into direct, active voice (e.g., 'We analyzed' instead of 'An analysis was performed by us') where appropriate. "
                "Break up overly complex sentences exceeding 35 words into cohesive, digestible clauses. "
                "CRITICAL: Keep all citation brackets and technical meanings intact. "
                "Output strictly in the specified JSON schema."
            )
        }
    }

    @classmethod
    def proofread(
        cls,
        text: str,
        mode: str = "tone_precision",
        section_name: str = "",
        api_key: str = "",
        passcode: str = "",
        admin_user: str = "",
        admin_pass: str = ""
    ) -> Dict[str, Any]:
        """Performs academic proofreading, diff generation, and improvement metric calculation."""
        text = (text or "").strip()
        if not text:
            return {"error": "添削対象のテキストが入力されていません。"}

        mode_config = cls.MODES.get(mode, cls.MODES["tone_precision"])
        effective_key, auth_source = GeminiService.resolve_key(api_key, passcode, admin_user, admin_pass)

        # 1. If no live API key is available, run comprehensive intelligent simulated engine
        if not effective_key:
            return cls._simulate_proofread(text, mode, section_name)

        # 2. Live Gemini 1.5 Flash Execution
        json_schema = (
            "{\n"
            '  "revised_text": "Complete revised passage in English",\n'
            '  "improvements": ["Specific improvement point 1 (in Japanese)", "Specific improvement point 2 (in Japanese)"],\n'
            '  "rationale": "Overall executive summary of changes and academic rationale (in Japanese)"\n'
            "}"
        )

        prompt = (
            f"Manuscript Section: {section_name or 'General Section'}\n"
            f"Proofreading Objective: {mode_config['en_name']} ({mode_config['name']})\n\n"
            f"Original Passage:\n{text}\n\n"
            f"Respond with strict JSON adhering to this schema:\n{json_schema}"
        )

        gemini_res = GeminiService.call_gemini_api(
            effective_key,
            prompt,
            system_instruction=mode_config["system_instruction"],
            model="gemini-1.5-flash"
        )

        if "error" in gemini_res:
            return gemini_res

        raw_output = gemini_res.get("text", "").strip()
        if raw_output.startswith("```json"):
            raw_output = raw_output[7:]
        if raw_output.startswith("```"):
            raw_output = raw_output[3:]
        if raw_output.endswith("```"):
            raw_output = raw_output[:-3]

        try:
            parsed = json.loads(raw_output.strip())
            revised_text = parsed.get("revised_text", "").strip() or text
            improvements = parsed.get("improvements", [])
            rationale = parsed.get("rationale", "学術基準に基づく推敲を適用しました。")
        except Exception:
            revised_text = raw_output.strip() or text
            improvements = ["学術トーンおよび構文の最適化"]
            rationale = "学術エディターによる最適化修正案を生成しました。"

        diff_result = cls.compute_word_diff(text, revised_text)

        return {
            "mode": mode,
            "mode_name": mode_config["name"],
            "original_text": text,
            "revised_text": revised_text,
            "diff_html": diff_result["diff_html"],
            "diff_stats": diff_result["stats"],
            "improvements": improvements,
            "rationale": rationale,
            "source": f"Gemini 1.5 Flash ({auth_source})"
        }

    @classmethod
    def compute_word_diff(cls, original: str, revised: str) -> Dict[str, Any]:
        """
        Computes granular token-level diff using difflib and returns formatted HTML and statistics.
        Preserves whitespace and markdown punctuation.
        """
        orig_tokens = re.findall(r'\S+|\s+', original)
        rev_tokens = re.findall(r'\S+|\s+', revised)

        matcher = difflib.SequenceMatcher(None, orig_tokens, rev_tokens)
        html_chunks = []
        added_count = 0
        deleted_count = 0
        unchanged_count = 0

        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            if tag == "equal":
                chunk = "".join(orig_tokens[i1:i2])
                html_chunks.append(html.escape(chunk))
                unchanged_count += len([t for t in orig_tokens[i1:i2] if t.strip()])
            elif tag == "delete":
                chunk = "".join(orig_tokens[i1:i2])
                html_chunks.append(f'<del class="diff-del" title="削除">{html.escape(chunk)}</del>')
                deleted_count += len([t for t in orig_tokens[i1:i2] if t.strip()])
            elif tag == "insert":
                chunk = "".join(rev_tokens[j1:j2])
                html_chunks.append(f'<ins class="diff-ins" title="追加・置換">{html.escape(chunk)}</ins>')
                added_count += len([t for t in rev_tokens[j1:j2] if t.strip()])
            elif tag == "replace":
                del_chunk = "".join(orig_tokens[i1:i2])
                ins_chunk = "".join(rev_tokens[j1:j2])
                html_chunks.append(f'<del class="diff-del" title="削除">{html.escape(del_chunk)}</del>')
                html_chunks.append(f'<ins class="diff-ins" title="追加・置換">{html.escape(ins_chunk)}</ins>')
                deleted_count += len([t for t in orig_tokens[i1:i2] if t.strip()])
                added_count += len([t for t in rev_tokens[j1:j2] if t.strip()])

        orig_words = len([w for w in re.split(r'\s+', original.strip()) if w])
        rev_words = len([w for w in re.split(r'\s+', revised.strip()) if w])
        diff_words = rev_words - orig_words
        diff_pct = round((diff_words / orig_words * 100), 1) if orig_words > 0 else 0

        return {
            "diff_html": "".join(html_chunks),
            "stats": {
                "orig_words": orig_words,
                "rev_words": rev_words,
                "diff_words": diff_words,
                "diff_pct": diff_pct,
                "added_tokens": added_count,
                "deleted_tokens": deleted_count
            }
        }

    @classmethod
    def _simulate_proofread(cls, text: str, mode: str, section_name: str) -> Dict[str, Any]:
        """Provides realistic academic editorial suggestions across domain samples without requiring an API key."""
        mode_config = cls.MODES.get(mode, cls.MODES["tone_precision"])
        revised = text
        improvements = []
        rationale = ""

        # Domain/context-aware intelligent replacements
        if mode == "tone_precision":
            replacements = [
                ("is a leading cause of morbidity in", "remains a primary determinant of morbidity among"),
                ("remains a predominant cause of recurrent hospitalization and healthcare expenditure", "constitutes a primary driver of recurrent hospitalization and clinical expenditure"),
                ("must therefore adhere to rigorous reporting standards", "necessitates strict compliance with validated reporting frameworks"),
                ("We analyzed", "We comprehensively investigated"),
                ("good performance", "superior diagnostic efficacy"),
                ("look into", "interrogate the acoustic properties of"),
                ("big difference", "statistically significant divergence"),
                ("Recent advances in digital phonography", "Substantial recent progressions in digital phonography"),
                ("offers a robust clinical decision support tool", "represents a potent adjunctive clinical decision support system")
            ]
            for old, new in replacements:
                if old in revised:
                    revised = revised.replace(old, new)
                    improvements.append(f"『{old}』を学術フォーマル語彙『{new}』に洗練")

            if not improvements:
                revised = re.sub(r'\bis important\b', 'is of paramount clinical significance', revised)
                revised = re.sub(r'\bshowed that\b', 'demonstrated that', revised)
                improvements.append("標準的な学術動詞およびコロケーションの格調を引き上げました。")

            rationale = "査読付きトップジャーナルに即した客観的かつ厳格な学術トーンに統一し、口語的ニュアンスを完全に排除しました。"

        elif mode == "hedging_objective":
            replacements = [
                ("proves that", "suggests that"),
                ("clearly demonstrates", "provides empirical evidence indicating"),
                ("undeniably", "substantially"),
                ("flawless", "highly robust"),
                ("categorically exempt", "subject to qualified fair-use scrutiny"),
                ("is superior to all existing", "demonstrates competitive advantages relative to conventional"),
                ("demonstrated superior discriminative capacity", "demonstrated favorable discriminative capacity"),
                ("ensured 100% adherence to reporting guidelines", "supported close concordance with reporting guidelines"),
                ("offers a robust clinical decision support tool", "shows potential as an adjunctive decision support tool"),
                ("were the most informative discriminators", "served as prominent diagnostic indicators")
            ]
            for old, new in replacements:
                if old in revised:
                    revised = revised.replace(old, new)
                    improvements.append(f"過大主張『{old}』を客観的エビデンス表現『{new}』に緩和")

            if not improvements:
                revised = re.sub(r'\bdefinitely\b', 'consistently', revised)
                revised = re.sub(r'\bwill solve\b', 'has the potential to mitigate', revised)
                improvements.append("断定的な結論表現を適切な科学的ヘッジング（推測・示唆）へ是正しました。")

            rationale = "査読者による反論リスクを低減するため、過度な断定や誇張を抑制し、データに基づく誠実な客観性を確保しました。"

        elif mode == "conciseness":
            replacements = [
                ("Vascular access dysfunction remains a predominant cause of recurrent hospitalization and healthcare expenditure among patients undergoing maintenance hemodialysis.",
                 "Vascular access dysfunction is a major cause of hospitalization and healthcare costs among maintenance hemodialysis patients."),
                ("In accordance with the TRIPOD reporting guidelines [4], a soft-voting ensemble model combining Support Vector Machine (SVM), Random Forest, and LightGBM was evaluated via 5-fold cross-validation.",
                 "Following TRIPOD guidelines [4], we evaluated an SVM, Random Forest, and LightGBM ensemble via 5-fold cross-validation."),
                ("High-frequency murmurs in the 300-600 Hz band were the most informative discriminators for hemodynamically significant stenosis.",
                 "Murmurs in the 300-600 Hz band were key discriminators of significant stenosis."),
                ("must therefore adhere to rigorous reporting standards, such as the TRIPOD statement [4], to ensure reproducibility and clinical safety.",
                 "must adhere to reporting standards like TRIPOD [4] to ensure clinical reproducibility."),
                ("In order to achieve this goal, we conducted", "To this end, we conducted"),
                ("owing to the fact that", "because"),
                ("at the present time", "presently"),
                ("a large number of", "numerous"),
                ("for the purpose of evaluating", "to evaluate")
            ]
            for old, new in replacements:
                if old in revised:
                    revised = revised.replace(old, new)
                    improvements.append(f"冗長な修辞表現を圧縮し、情報密度を向上")

            if not improvements:
                revised = revised.replace(" It should be noted that ", " Notably, ")
                revised = revised.replace(" conducted an evaluation of ", " evaluated ")
                improvements.append("冗長な前置きや重複修辞を削除し、文構造をコンパクト化しました。")

            rationale = "読者の認知的負荷を減らし、語数制限に抵触しないよう、論理の流れを維持したまま文字数をスリム化しました。"

        elif mode == "clarity_active":
            replacements = [
                ("Phonocardiographic sound signals were recorded at a sampling frequency of 44,100 Hz using an electronic stethoscope placed directly over the arteriovenous anastomosis and downstream venous segments.",
                 "We recorded phonocardiographic sound signals at 44,100 Hz using an electronic stethoscope placed directly over the arteriovenous anastomosis and downstream venous segments."),
                ("Signal preprocessing included a 4th-order Butterworth bandpass filter (50-2000 Hz) to eliminate baseline drift and ambient acoustic interference.",
                 "We applied a 4th-order Butterworth bandpass filter (50-2000 Hz) to eliminate baseline drift and ambient acoustic interference."),
                ("A total of 20 acoustic features, including Mel-Frequency Cepstral Coefficients (MFCCs), spectral centroid, spectral rolloff, and zero-crossing rate, were extracted from normalized 3-second segments.",
                 "We extracted 20 acoustic features, including MFCCs, spectral centroid, spectral rolloff, and zero-crossing rate, from normalized 3-second segments."),
                ("A total of 142 audio recordings were acquired by our team", "We acquired 142 acoustic recordings"),
                ("was evaluated by three independent reviewers", "three independent reviewers evaluated"),
                ("is required to be performed", "must be conducted"),
                ("it was observed that the model achieved", "the model achieved")
            ]
            for old, new in replacements:
                if old in revised:
                    revised = revised.replace(old, new)
                    improvements.append(f"受動態句を著者主体の能動態に転換し、文構造を明瞭化")

            if not improvements:
                revised = revised.replace("were performed by us", "we performed")
                revised = revised.replace("was analyzed using", "we analyzed using")
                improvements.append("主語を明確にし、文の動作主体（研究チーム）を能動的に明示しました。")

            rationale = "文章の主語と述語を近接させ、受動態の連続を排除することで、英語論文としての直接的で力強い可読性を担保しました。"

        diff_result = cls.compute_word_diff(text, revised)

        return {
            "mode": mode,
            "mode_name": mode_config["name"],
            "original_text": text,
            "revised_text": revised,
            "diff_html": diff_result["diff_html"],
            "diff_stats": diff_result["stats"],
            "improvements": improvements,
            "rationale": rationale,
            "source": "デモ添削エンジン (※Gemini APIキーまたはAdmin認証で本番LLM推論)"
        }
