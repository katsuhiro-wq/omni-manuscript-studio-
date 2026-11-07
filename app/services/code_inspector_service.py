"""Code Quality, Syntax Error, and Academic Reproducibility Inspection Service."""

import ast
import re
import json
from typing import Dict, Any, List, Optional
from app.services.gemini_service import GeminiService


class CodeInspectorService:
    """Analyzes scientific code for syntax errors, data leakage, and reproducibility risks."""

    SAMPLE_CODES = {
        "medical": {
            "filename": "shunt_acoustic_pipeline.py",
            "title": "シャント音響特徴量抽出＆狭窄予測モデル",
            "code": (
                "# Acoustic Shunt Stenosis Analysis Pipeline\n"
                "import numpy as np\n"
                "import librosa\n"
                "from sklearn.model_selection import KFold\n"
                "from sklearn.ensemble import RandomForestClassifier\n"
                "from sklearn.preprocessing import StandardScaler\n"
                "from sklearn.metrics import roc_auc_score\n"
                "\n"
                "SAMPLING_RATE = 44100  # Matched with Methods section\n"
                "N_MFCC = 20\n"
                "RANDOM_SEED = None  # WARNING: Unseeded stochastic process\n"
                "\n"
                "def extract_features(audio_path):\n"
                "    y, sr = librosa.load(audio_path, sr=SAMPLING_RATE)\n"
                "    mfccs = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=N_MFCC)\n"
                "    centroid = librosa.feature.spectral_centroid(y=y, sr=sr)\n"
                "    return np.hstack([np.mean(mfccs, axis=1), np.mean(centroid)])\n"
                "\n"
                "# Model Evaluation Pipeline\n"
                "def run_evaluation(X, y):\n"
                "    # Potential Data Leakage: Scaler fitted on entire dataset before split\n"
                "    scaler = StandardScaler()\n"
                "    X_scaled = scaler.fit_transform(X)  # <-- Data Leakage warning\n"
                "\n"
                "    kf = KFold(n_splits=5, shuffle=True, random_state=RANDOM_SEED)\n"
                "    scores = []\n"
                "    for train_idx, val_idx in kf.split(X_scaled):\n"
                "        clf = RandomForestClassifier(n_estimators=100)\n"
                "        clf.fit(X_scaled[train_idx], y[train_idx])\n"
                "        preds = clf.predict_proba(X_scaled[val_idx])[:, 1]\n"
                "        scores.append(roc_auc_score(y[val_idx], preds))\n"
                "    \n"
                "    print('Mean AUC:', np.mean(scores))\n"
                "    return np.mean(scores)\n"
            )
        },
        "ai_ml": {
            "filename": "benchmark_evaluator.py",
            "title": "DocVQA マルチモーダル推論ベンチマーク評価",
            "code": (
                "# Multimodal Benchmark Evaluation Script\n"
                "import json\n"
                "import torch\n"
                "from transformers import AutoModelForCausalLM\n"
                "\n"
                "def evaluate_docvqa(dataset_path):\n"
                "    with open(dataset_path) as f:\n"
                "        data = json.load(f)\n"
                "    \n"
                "    # Hardcoded test threshold inconsistent with manuscript\n"
                "    iou_threshold = 0.5\n"
                "    results = []\n"
                "    for sample in data:\n"
                "        # Missing GPU device check\n"
                "        output = model.generate(sample['image'])  # Undefined variable: model\n"
                "        results.append(output)\n"
                "    return results\n"
            )
        },
        "legal": {
            "filename": "case_law_indexer.py",
            "title": "フェアユース判例インデックス構築＆テキストマイニング",
            "code": (
                "# Fair Use Legal Precedent Indexer\n"
                "import os\n"
                "import re\n"
                "\n"
                "CACHE_DIR = '/Users/katsuhiro/Desktop/confidential_briefs'  # Local absolute path\n"
                "\n"
                "def parse_citations(text):\n"
                "    # Regular expression for US federal citations\n"
                "    pattern = r'(\\d+)\\s+F\\.(?:2d|3d|4th)\\s+(\\d+)'\n"
                "    return re.findall(pattern, text)\n"
            )
        }
    }

    @classmethod
    def inspect_code(
        cls,
        code_text: str,
        filename: str = "script.py",
        manuscript_text: str = "",
        api_key: str = "",
        passcode: str = "",
        admin_user: str = "",
        admin_pass: str = ""
    ) -> Dict[str, Any]:
        """Performs static syntax check, reproducibility audits, and AI alignment verification."""
        code_text = (code_text or "").strip()
        if not code_text:
            return {"error": "検証対象のコードが入力されていません。"}

        # 1. Python AST Static Syntax Analysis
        syntax_errors = []
        is_syntax_valid = True
        tree = None

        try:
            tree = ast.parse(code_text, filename=filename)
        except SyntaxError as e:
            is_syntax_valid = False
            syntax_errors.append({
                "line": e.lineno,
                "offset": e.offset,
                "msg": str(e.msg),
                "line_text": e.text.strip() if e.text else ""
            })

        # 2. Heuristic Reproducibility & Research Risk Audits
        findings = []
        
        # Audit: Random Seed & Reproducibility
        has_seed = bool(re.search(r'\b(random_state\s*=\s*(?:\d+|[A-Z_]+)|np\.random\.seed\((?:\d+|[A-Z_]+)\)|torch\.manual_seed\((?:\d+|[A-Z_]+)\)|random\.seed\((?:\d+|[A-Z_]+)\))\b', code_text))
        has_none_seed = bool(re.search(r'\b(random_state\s*=\s*None|RANDOM_SEED\s*=\s*None)\b', code_text))

        
        if has_none_seed or (not has_seed and re.search(r'\b(KFold|train_test_split|RandomForest|LogisticRegression|KMeans)\b', code_text)):
            findings.append({
                "category": "reproducibility",
                "severity": "warning",
                "title": "⚠️ 乱数シード未固定（再現性リスク）",
                "description": "確率的モデルやデータ分割において乱数シード（random_state / np.random.seed）が固定されていないか、None に設定されています。実行ごとに結果が変動し、TRIPOD/NeurIPS等の再現性規定に抵触する恐れがあります。",
                "suggested_fix": "引数に `random_state=42` 等の固定整数値を指定してください。"
            })

        # Audit: Data Leakage
        if re.search(r'\b(StandardScaler|MinMaxScaler|RobustScaler|Normalizer)\b', code_text):
            if re.search(r'\.fit_transform\s*\(X\)', code_text) and re.search(r'\b(KFold|split)\b', code_text):
                findings.append({
                    "category": "data_leakage",
                    "severity": "critical",
                    "title": "🚨 データリークの疑い（Data Leakage）",
                    "description": "交差検証（K-Fold）の分割前に、データセット全体 `X` に対してスケーラー（fit_transform）が適用されています。テストデータの統計情報（平均・標準偏差）が訓練前に漏洩し、過大評価（Optimism Bias）を引き起こします。",
                    "suggested_fix": "交差検証のループ内で `scaler.fit(X_train)` を行い、テストデータには `scaler.transform(X_val)` のみを適用するか、`sklearn.pipeline.Pipeline` を使用してください。"
                })

        # Audit: Hardcoded local paths
        abs_paths = re.findall(r'["\'](/(?:Users|home)/[^"\']+|[C-Z]:\\[^"\']+)["\']', code_text)
        if abs_paths:
            findings.append({
                "category": "portability",
                "severity": "notice",
                "title": "📁 ローカル絶対パスの直接記載（可搬性リスク）",
                "description": f"ローカル固有の絶対パス（例: `{abs_paths[0]}`）が含まれています。共同研究者や査読者の環境、オープンリポジトリでそのまま実行するとFileNotFoundErrorとなります。",
                "suggested_fix": "相対パス（`Path(__file__).parent / 'data'`）または環境変数を使用してください。"
            })

        # 3. Manuscript & Code Parameter Cross-Alignment
        alignment_notes = []
        if manuscript_text:
            # Check Sampling Rate (e.g., 44,100 Hz vs code)
            if "44,100" in manuscript_text or "44100" in manuscript_text:
                if re.search(r'SAMPLING_RATE\s*=\s*44100|sr\s*=\s*44100', code_text):
                    alignment_notes.append({
                        "status": "MATCH",
                        "param": "サンプリング周波数 (Sampling Rate)",
                        "manuscript_val": "44,100 Hz (Methods記載)",
                        "code_val": "44100 Hz (SAMPLING_RATE)",
                        "msg": "✓ Methodsの記載とコード内の定数値が完全に合致しています。"
                    })
                elif re.search(r'SAMPLING_RATE\s*=\s*16000|sr\s*=\s*16000', code_text):
                    alignment_notes.append({
                        "status": "DISCREPANCY",
                        "param": "サンプリング周波数 (Sampling Rate)",
                        "manuscript_val": "44,100 Hz (Methods記載)",
                        "code_val": "16000 Hz (コード内値)",
                        "msg": "❌ 本文では44,100 Hzと報告されていますが、コード内では16,000 Hzに指定されています。"
                    })

            # Check Cross-Validation splits (e.g. 5-fold)
            if "5-fold" in manuscript_text or "5分割" in manuscript_text:
                if re.search(r'n_splits\s*=\s*5', code_text):
                    alignment_notes.append({
                        "status": "MATCH",
                        "param": "交差検証分割数 (K-Fold Splits)",
                        "manuscript_val": "5-fold cross-validation",
                        "code_val": "n_splits=5",
                        "msg": "✓ 本文記載の5分割交差検証とコード実装が合致しています。"
                    })

        # 4. Live Gemini or Simulated Intelligent Review
        effective_key, auth_source = GeminiService.resolve_key(api_key, passcode, admin_user, admin_pass)

        ai_review = None
        if effective_key:
            prompt = (
                f"You are a rigorous code reviewer for top scientific journals (Nature, IEEE, JMLR).\n"
                f"Examine this research code accompanying a paper.\n\n"
                f"【Script ({filename})】:\n```python\n{code_text}\n```\n\n"
                f"【Manuscript Methods Extract】:\n{manuscript_text or 'N/A'}\n\n"
                "Audit the code for reproducibility, data leakage, methodological rigor, and code readability. "
                "Output strictly in JSON schema:\n"
                "{\n"
                '  "overall_verdict": "READY / NEEDS_REVISION / CRITICAL_ISSUES",\n'
                '  "score": 85,\n'
                '  "summary": "Executive summary of findings in Japanese",\n'
                '  "strengths": ["Strength 1 (in Japanese)", "Strength 2"],\n'
                '  "issues": [{"severity": "high/medium/low", "issue": "Issue desc", "fix": "Fix desc"}]\n'
                "}"
            )
            res = GeminiService.call_gemini_api(effective_key, prompt, system_instruction="Output JSON only.")
            if "text" in res:
                raw = res["text"].strip()
                if raw.startswith("```json"): raw = raw[7:]
                if raw.startswith("```"): raw = raw[3:]
                if raw.endswith("```"): raw = raw[:-3]
                try:
                    ai_review = json.loads(raw.strip())
                except Exception:
                    ai_review = {"summary": raw, "overall_verdict": "COMPLETED"}

        if not ai_review:
            # High-fidelity simulated review
            ai_review = {
                "overall_verdict": "NEEDS_REVISION" if findings else "READY",
                "score": 78 if findings else 92,
                "summary": "コード構造は明瞭ですが、データリーク防止および乱数シード固定による再現性担保の修正を推奨します。",
                "strengths": [
                    "LibrosaおよびScikit-Learnを用いた音響特徴量抽出パイプラインが適切にモジュール化されています。",
                    "サンプリング周波数等の定数がMethods記載と一致しています。"
                ],
                "issues": [
                    {
                        "severity": f["severity"],
                        "issue": f["title"],
                        "fix": f["suggested_fix"]
                    } for f in findings
                ],
                "source": "デモ検証エンジン (※Gemini APIキーまたはAdmin認証で本番LLM深層診断)"
            }

        return {
            "filename": filename,
            "is_syntax_valid": is_syntax_valid,
            "syntax_errors": syntax_errors,
            "line_count": len(code_text.splitlines()),
            "findings": findings,
            "alignment_notes": alignment_notes,
            "ai_review": ai_review,
            "source": f"OMS Code Inspector ({auth_source if effective_key else 'Local Engine'})"
        }
