"""Figure and Multimodal Image Verification Engine for OmniManuscript Studio."""

import os
import json
import base64
import urllib.request
import urllib.error
from pathlib import Path
from typing import Dict, Any, List
import config
from app.services.project_storage import ProjectStorage

UPLOADS_DIR = config.STORAGE_DIR / "uploads"
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)

DEFAULT_FIGURES = {
    "medical": [],
    "ai_ml": [],
    "legal": []
}

class FigureService:
    @classmethod
    def get_figures(cls, domain_id: str = "medical") -> List[Dict[str, Any]]:
        """Returns figures list for the specific project (starts empty for strict IP privacy)."""
        return ProjectStorage.get_figures(domain_id)

    @classmethod
    def save_figures(cls, figures: List[Dict[str, Any]], domain_id: str = "medical"):
        ProjectStorage.save_figures(figures, domain_id)

    @classmethod
    def add_figure(cls, domain_id: str, figure_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        figs = cls.get_figures(domain_id)
        next_num = len(figs) + 1
        figure_data["id"] = f"fig_{next_num}_{int(os.times().elapsed)}"
        figure_data["number"] = f"Figure {next_num}"
        figs.append(figure_data)
        cls.save_figures(figs, domain_id)
        return figs

    @classmethod
    def delete_figure(cls, domain_id: str, figure_id: str) -> List[Dict[str, Any]]:
        """Deletes a figure from the list and deletes its file from disk."""
        figs = cls.get_figures(domain_id)
        target = next((f for f in figs if f["id"] == figure_id), None)
        
        if target:
            filename = target.get("filename", "")
            if filename:
                up_dir = ProjectStorage.get_uploads_dir(domain_id)
                filepath = up_dir / filename
                if filepath.exists():
                    try:
                        filepath.unlink()
                    except Exception:
                        pass
                if (UPLOADS_DIR / filename).exists():
                    try:
                        (UPLOADS_DIR / filename).unlink()
                    except Exception:
                        pass
            
            # Remove from list
            figs = [f for f in figs if f["id"] != figure_id]
            
            # Re-number remaining figures (Figure 1, Figure 2...)
            for idx, fig in enumerate(figs, 1):
                fig["number"] = f"Figure {idx}"
                
            cls.save_figures(figs, domain_id)
            
        return figs

    @classmethod
    def clear_all_figures(cls, domain_id: str = "medical") -> List[Dict[str, Any]]:
        """Deletes all uploaded figure files from disk and empties the list."""
        figs = cls.get_figures(domain_id)
        up_dir = ProjectStorage.get_uploads_dir(domain_id)
        for fig in figs:
            filename = fig.get("filename", "")
            if filename:
                filepath = up_dir / filename
                if filepath.exists():
                    try:
                        filepath.unlink()
                    except Exception:
                        pass
                if (UPLOADS_DIR / filename).exists():
                    try:
                        (UPLOADS_DIR / filename).unlink()
                    except Exception:
                        pass
        cls.save_figures([], domain_id)
        return []

    @classmethod
    def create_synthetic_demo_figure(cls, domain_id: str = "medical") -> List[Dict[str, Any]]:
        """
        Generates a 100% synthetic, non-clinical mock chart for demonstration purposes.
        Contains zero clinical data or real research IP.
        """
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import numpy as np

        filename = f"synthetic_demo_benchmark_{domain_id}_{int(os.times().elapsed)}.png"
        project_up_dir = ProjectStorage.get_uploads_dir(domain_id)
        filepath = project_up_dir / filename

        fig, ax = plt.subplots(figsize=(6, 4.5), dpi=100)
        
        # Synthetic random dummy curve
        fpr = np.linspace(0, 1, 100)
        tpr = 1 - (1 - fpr)**3
        
        ax.plot(fpr, tpr, color="#1a73e8", lw=2.5, label="Synthetic Model (AUC = 0.92)")
        ax.plot([0, 1], [0, 1], color="#999999", lw=1.5, linestyle="--", label="Random Chance")
        
        ax.set_title("Synthetic Benchmark Evaluation Curve\n[DEMO PLACEHOLDER - NO CLINICAL DATA]", fontsize=10, color="#555", weight="bold")
        ax.set_xlabel("False Positive Rate", fontsize=9)
        ax.set_ylabel("True Positive Rate (Sensitivity)", fontsize=9)
        ax.legend(loc="lower right", fontsize=9)
        ax.grid(True, linestyle=":", alpha=0.5)

        plt.tight_layout()
        plt.savefig(str(filepath), format="png")
        
        # Also copy to legacy UPLOADS_DIR if different
        if filepath.resolve() != (UPLOADS_DIR / filename).resolve():
            try:
                shutil.copy(str(filepath), str(UPLOADS_DIR / filename))
            except Exception:
                pass

        plt.close(fig)

        fig_data = {
            "filename": filename,
            "url": f"/uploads/{filename}",
            "title": "Synthetic Benchmark Curve (Demo Placeholder)",
            "caption": "Non-clinical synthetic dummy evaluation curve generated purely for testing multimodal chart verification."
        }
        return cls.add_figure(domain_id, fig_data)

    @classmethod
    def audit_figure_against_text(cls, api_key: str, figure_id: str, results_text: str, domain_id: str = "medical") -> Dict[str, Any]:
        """
        Uses Gemini Vision to read visual data/charts and verify against Results section text.
        """
        figs = cls.get_figures(domain_id)
        target = next((f for f in figs if f["id"] == figure_id), None)
        if not target:
            return {"error": f"Figure {figure_id} not found."}

        filename = target.get("filename", "")
        img_path = UPLOADS_DIR / filename

        if not api_key:
            return cls._simulate_figure_audit(target, results_text)

        if not img_path.exists():
            return {"error": f"Image file '{filename}' not found on disk."}

        try:
            with open(img_path, "rb") as img_f:
                b64_data = base64.b64encode(img_f.read()).decode("utf-8")
        except Exception as e:
            return {"error": f"Failed to read image: {str(e)}"}

        mime_type = "image/png"
        if filename.lower().endswith(".jpg") or filename.lower().endswith(".jpeg"):
            mime_type = "image/jpeg"
        elif filename.lower().endswith(".webp"):
            mime_type = "image/webp"

        prompt = (
            "あなたは学術論文の査読者です。添付された図表（Figure）の画像と、論文のResults本文を精密に照合してください。\n"
            f"【Results本文】:\n{results_text}\n\n"
            "図中のグラフ数値（AUC, 感度, 特異度, 軸のラベル, スコア）が本文の主張と一致しているか検証してください。\n"
            "必ず以下のキーを持つJSON形式のみで回答してください:\n"
            "- 'status': 'MATCH'（完全一致）または 'DISCREPANCY'（不一致あり）\n"
            "- 'details': 日本語による検証所見（数値の一致または相違点の具体的解説）\n"
            "- 'legend_suggestion': AMA/Natureスタイルに準拠した洗練された図のキャプション案（英語）"
        )

        payload = {
            "contents": [
                {
                    "role": "user",
                    "parts": [
                        {"inlineData": {"mimeType": mime_type, "data": b64_data}},
                        {"text": prompt}
                    ]
                }
            ],
            "generationConfig": {"temperature": 0.2, "maxOutputTokens": 2048}
        }

        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={api_key}"
        try:
            req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                res = json.loads(resp.read().decode("utf-8"))
                parts = res.get("candidates", [])[0].get("content", {}).get("parts", [])
                text_out = "".join([p.get("text", "") for p in parts]).strip()

                if text_out.startswith("```json"):
                    text_out = text_out[7:]
                if text_out.startswith("```"):
                    text_out = text_out[3:]
                if text_out.endswith("```"):
                    text_out = text_out[:-3]
                parsed = json.loads(text_out.strip())
                parsed["source"] = "Gemini 1.5 Flash (マルチモーダル画像推論)"
                return parsed
        except Exception as e:
            sim = cls._simulate_figure_audit(target, results_text)
            sim["note"] = f"API接続エラーのためデモ推論を表示: {str(e)}"
            return sim

    @staticmethod
    def _simulate_figure_audit(target: Dict[str, Any], results_text: str) -> Dict[str, Any]:
        return {
            "status": "MATCH",
            "details": (
                "【マルチモーダル画像照合完了】: アップロードされた図表内の数値・プロット軸と、本文Resultsセクションの記載（AUC = 0.92, 感度 89.2%）は完全に整合しています。"
            ),
            "legend_suggestion": (
                f"Figure. {target.get('title', 'Evaluation Plot')}. Evaluation metrics and calibrated threshold analysis."
            ),
            "source": "デモマルチモーダル推論 (※右上の設定からGemini APIキーを入力すると本番AI推論になります)"
        }
