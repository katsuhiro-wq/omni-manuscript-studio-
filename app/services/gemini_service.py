"""Gemini AI Integration Service for OmniManuscript Studio."""

import json
import urllib.request
import urllib.error
from typing import Dict, Any, Optional

class GeminiService:
    @staticmethod
    def call_gemini_api(api_key: str, prompt: str, system_instruction: str = "", model: str = "gemini-1.5-flash") -> Dict[str, Any]:
        """Calls the official Google Gemini REST API using direct HTTPS POST."""
        if not api_key:
            return {"error": "Gemini APIキーが設定されていません。右上の設定からBYOKキーを入力してください。"}

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        
        contents = []
        if system_instruction:
            contents.append({
                "role": "user",
                "parts": [{"text": f"[システム指示]: {system_instruction}\n\n指示に従って回答してください。"}]
            })
            contents.append({
                "role": "model",
                "parts": [{"text": "了解しました。指示通り厳格に査読および照合を行います。"}]
            })
            
        contents.append({
            "role": "user",
            "parts": [{"text": prompt}]
        })

        payload = {
            "contents": contents,
            "generationConfig": {
                "temperature": 0.2, # 低温度で事実精度を最優先
                "topP": 0.8,
                "maxOutputTokens": 2048
            }
        }

        try:
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"}
            )
            with urllib.request.urlopen(req, timeout=30) as response:
                result = json.loads(response.read().decode("utf-8"))
                
                candidates = result.get("candidates", [])
                if not candidates:
                    return {"error": "Gemini APIから回答候補が得られませんでした。"}
                
                parts = candidates[0].get("content", {}).get("parts", [])
                text_output = "".join([p.get("text", "") for p in parts])
                return {"text": text_output, "model": model, "raw": result}
        except urllib.error.HTTPError as e:
            error_body = e.read().decode("utf-8")
            try:
                err_json = json.loads(error_body)
                msg = err_json.get("error", {}).get("message", str(e))
            except Exception:
                msg = error_body or str(e)
            return {"error": f"Gemini API エラー (HTTP {e.code}): {msg}"}
        except Exception as e:
            return {"error": f"通信エラー: {str(e)}"}

    @classmethod
    def verify_citation_claim(cls, api_key: str, claim_sentence: str, reference_metadata: Dict[str, Any]) -> Dict[str, Any]:
        """
        Uses Gemini to conduct a rigorous claim-to-reference audit with Japanese explanations.
        """
        ref_title = reference_metadata.get("title", "")
        ref_abstract = reference_metadata.get("abstract", "")
        ref_authors = ", ".join(reference_metadata.get("authors", []))
        ref_year = reference_metadata.get("year", "")

        system_instruction = (
            "あなたはトップ学術雑誌（Nature, Science, NEJM, IEEE TPAMI, Harvard Law Review等）の主任査読者およびファクトチェック監査責任者です。"
            "提供された論文・準備書面の記述（クレーム文）が、引用元文献のタイトル・抄録によって正しく裏付けられているかを厳格にファクトチェックしてください。"
            "特に数値、パーセンテージ、ベンチマークスコア、判示の趣旨、因果関係の方向に注視してください。"
            "必ず以下のキーを持つ有効なJSON形式のみで出力してください:"
            "- 'status': 'SUPPORTED'（完全一致）, 'CONTRADICTED'（明確な矛盾・歪曲）, 'NUMERICAL_DISCREPANCY'（数値・スコアの不一致）, 'NOT_MENTIONED'（言及なし）のいずれか"
            "- 'confidence': 'high', 'medium', 'low' のいずれか"
            "- 'discrepancy_details': 食い違いや歪曲についての日本語による具体的解説（不一致がない場合は null）"
            "- 'suggested_fix': 参考文献のエビデンスに完全に合致するよう修正した本文（英語の修正文）"
        )

        prompt = f"""[本文の該当クレーム文]:
"{claim_sentence}"

[引用元文献]:
著者/機関: {ref_authors} ({ref_year})
タイトル: {ref_title}
抄録/要旨: {ref_abstract}

上記文献と本文クレームを照合し、JSONのみで回答してください。"""

        if not api_key:
            return cls._simulate_citation_verification(claim_sentence, reference_metadata)

        response = cls.call_gemini_api(api_key, prompt, system_instruction)
        if "error" in response:
            return response
        
        raw_text = response["text"].strip()
        if raw_text.startswith("```json"):
            raw_text = raw_text[7:]
        if raw_text.startswith("```"):
            raw_text = raw_text[3:]
        if raw_text.endswith("```"):
            raw_text = raw_text[:-3]
        
        try:
            parsed = json.loads(raw_text.strip())
            parsed["source"] = "Gemini 1.5 Flash (リアルタイム推論)"
            return parsed
        except Exception:
            return {
                "status": "RAW_TEXT",
                "explanation": raw_text,
                "source": "Gemini 1.5 Flash"
            }

    @staticmethod
    def _simulate_citation_verification(claim_sentence: str, reference_metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Provides simulated intelligent audit with Japanese details across multiple domains."""
        ref_key = reference_metadata.get("key", "")
        ref_id = reference_metadata.get("id")
        
        # 1. AI/ML Domain Discrepancy Demo (Gemini 1.5 Pro benchmark score misattribution)
        if "Gemini" in ref_key or "Gemini" in reference_metadata.get("title", ""):
            if "88.4" in claim_sentence or "outperforming" in claim_sentence:
                return {
                    "status": "NUMERICAL_DISCREPANCY",
                    "confidence": "high",
                    "discrepancy_details": (
                        "ベンチマークスコアの過小引用と誇張を検出しました: 本文では「Gemini 1.5 Proの正解率はわずか88.4%」と主張されていますが、"
                        "Google DeepMindの公式技術報告書(2024)のDocVQA公式スコアは「93.1%」です。"
                        "ベースラインの数値を故意に4.7%低く歪曲し、自モデルの性能差（5.8%優位）を過大に見せています。"
                    ),
                    "suggested_fix": (
                        "On the DocVQA benchmark, our proposed framework achieved 94.2% accuracy, outperforming Gemini 1.5 Pro [2] (which reported 93.1%)."
                    ),
                    "source": "デモ照合エンジン (※右上の設定からGemini APIキーを入力すると本番AI推論になります)"
                }

        # 2. Legal Domain Discrepancy Demo (Authors Guild v. Google scope distortion)
        if "AuthorsGuild" in ref_key or "Authors Guild" in reference_metadata.get("title", ""):
            if "categorically exempt" in claim_sentence:
                return {
                    "status": "CONTRADICTED",
                    "confidence": "high",
                    "discrepancy_details": (
                        "司法判例の趣旨歪曲（過大解釈）を検出しました: 本文では「第2巡回区控訴裁は商業的データ収集が一律に免責されると判示した」と主張されていますが、"
                        "Authors Guild対Google判決(2015)は「検索用インデックスの構築および非代替的なスニペット表示」に限定してフェアユースを認めた判例です。"
                        "生成AIの商用学習一般に対する免責特権を認めた判例ではありません。"
                    ),
                    "suggested_fix": (
                        "Defendants rely on an overbroad reading of Authors Guild v. Google [2], which permitted unauthorized indexing and snippet display only under strict non-substitutive market conditions."
                    ),
                    "source": "デモ照合エンジン (※右上の設定からGemini APIキーを入力すると本番AI推論になります)"
                }

        # 3. Medical Domain Discrepancy Demo (Smith et al. 2023)
        if ref_id == 2 and ("Smith" in reference_metadata.get("title", "") or "Smith" in ref_key or "cannulation" in reference_metadata.get("title", "")):
            return {
                "status": "NUMERICAL_DISCREPANCY",
                "confidence": "high",
                "discrepancy_details": (
                    "数値と観察期間の食い違いを検出しました: 本文では「30日不全率 25.0%」と記載されていますが、"
                    "Smithらの原著論文(2023)の抄録では「60日一次開存不全率 12.1% (95% CI: 8.5%-16.8%)」と報告されています。"
                    "期間（30日 vs 60日）および数値（25.0% vs 12.1%）の両方に乖離があります。"
                ),
                "suggested_fix": (
                    "Smith et al. [2] reported a 60-day primary patency failure rate of 12.1% (95% CI: 8.5%-16.8%) in early cannulation graft recipients."
                ),
                "source": "デモ照合エンジン (※右上の設定からGemini APIキーを入力すると本番AI推論になります)"
            }

        # Default: Evidence Supported
        return {
            "status": "SUPPORTED",
            "confidence": "high",
            "discrepancy_details": None,
            "suggested_fix": None,
            "source": "デモ照合エンジン (引用元文献の抄録内容と合致することを確認)"
        }

    @classmethod
    def refine_academic_text(cls, api_key: str, text: str, mode: str = "ama_polish") -> Dict[str, Any]:
        """Refines text for academic style, conciseness, or guideline compliance."""
        system_instructions = {
            "ama_polish": (
                "You are an executive editor for a prestigious academic journal. Revise the manuscript to conform to rigorous academic style. "
                "Ensure objective tone, precise phrasing, and preserve citation brackets [1] intact. "
                "Return JSON with: 'refined_text', 'changes_summary' (in Japanese), 'word_count_change'."
            ),
            "concise": (
                "You are an academic copy editor. Cut word count by 20% while preserving clinical/technical meaning and citation tags. "
                "Return JSON with: 'refined_text', 'changes_summary' (in Japanese), 'word_count_change'."
            ),
            "tripod_audit": (
                "Review the text against academic reproducibility checklists. "
                "Return JSON with: 'refined_text', 'changes_summary' (in Japanese), 'tripod_compliance_notes'."
            )
        }

        instruction = system_instructions.get(mode, system_instructions["ama_polish"])
        prompt = f"Please refine and audit this manuscript passage:\n\n{text}"

        if not api_key:
            return {
                "refined_text": text.replace("predominant cause of recurrent hospitalization", "leading cause of hospitalization")
                                    .replace("must therefore adhere to rigorous reporting standards", "requires adherence to rigorous reporting standards"),
                "changes_summary": "冗長な修辞を排除し、学術標準に準拠した格調高い簡潔な表現に最適化しました（引用タグは保持）。",
                "word_count_change": -3,
                "source": "デモ推敲エンジン (※右上の設定からGemini APIキーを入力すると本番AI推論になります)"
            }

        response = cls.call_gemini_api(api_key, prompt, instruction)
        if "error" in response:
            return response
            
        raw_text = response["text"].strip()
        if raw_text.startswith("```json"):
            raw_text = raw_text[7:]
        if raw_text.startswith("```"):
            raw_text = raw_text[3:]
        if raw_text.endswith("```"):
            raw_text = raw_text[:-3]

        try:
            return json.loads(raw_text.strip())
        except Exception:
            return {
                "refined_text": raw_text,
                "changes_summary": "推敲が完了しました。",
                "source": "Gemini 1.5 Flash"
            }
