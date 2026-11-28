"""Academic Table Generation, Booktabs Formatting, and Numerical Cross-Audit Service."""

import re
import csv
import io
import json
from typing import Dict, Any, List, Optional
from app.services.gemini_service import GeminiService


class TableService:
    """Parses raw tabular data (CSV/TSV), generates publication-ready tables, and audits numerical alignment."""

    SAMPLE_TABLES = {
        "medical": {
            "title": "Table 1. Baseline Demographics and Acoustic Surveillance Cohort Characteristics",
            "caption": "Table 1. Clinical characteristics of maintenance hemodialysis patients stratified by significant stenosis status.",
            "csv": (
                "Characteristic,Overall (N=142),Non-Stenotic (n=94),Stenotic (n=48),p-value\n"
                "Age (years; mean ± SD),65.4 ± 11.2,64.8 ± 10.8,66.5 ± 12.0,0.38\n"
                "Female sex (%),43.7% (62/142),42.6% (40/94),45.8% (22/48),0.72\n"
                "Dialysis vintage (months),48.2 ± 32.5,46.1 ± 30.2,52.3 ± 36.4,0.28\n"
                "Access type: AVF (%),78.9% (112/142),80.9% (76/94),75.0% (36/48),0.42\n"
                "Access type: AVG (%),21.1% (30/142),19.1% (18/94),25.0% (12/48),0.42\n"
                "Brachial artery flow (mL/min),840 ± 290,980 ± 240,560 ± 190,<0.001\n"
                "Stenosis severity >50% (%),33.8% (48/142),0.0% (0/94),100.0% (48/48),<0.001\n"
            )
        },
        "ai_ml": {
            "title": "Table 1. Benchmark Comparison on Visual Document Understanding (DocVQA)",
            "caption": "Table 1. Performance comparison of multi-modal vision-language architectures on the DocVQA test split.",
            "csv": (
                "Model Architecture,Input Resolution,Precision (%),Recall (%),DocVQA Accuracy (%)\n"
                "LayoutLMv3-Base,224x224,84.1,81.5,82.8\n"
                "Donut-Proto,1280x960,87.3,86.2,86.7\n"
                "Gemini 1.5 Pro (Baseline),Native,93.5,92.8,93.1\n"
                "Proposed Framework,Adaptive,94.8,93.6,94.2\n"
            )
        },
        "legal": {
            "title": "Table 1. Comparison of Fair Use Factor 1 Judicial Findings Across Generative AI Precedents",
            "caption": "Table 1. Synthetic analysis of transformative purpose and commercial impact in federal intellectual property litigation.",
            "csv": (
                "Case Citation,Jurisdiction,Primary Use Analyzed,Transformative Finding,Factor 1 Disposition\n"
                "Authors Guild v. Google (2015),2nd Cir.,Snippet Indexing,Highly Transformative,Favors Fair Use\n"
                "Andy Warhol Found. v. Goldsmith (2023),U.S. Sup. Ct.,Commercial Licensing,Non-Transformative,Favors Copyright Owner\n"
                "Thomson Reuters v. Ross Intel. (2023),D. Del.,AI Model Training,Triable Issue of Fact,Summary Judgment Denied\n"
                "NYT v. OpenAI (Pending 2024),S.D.N.Y.,LLM Pretraining,Substitutive Retrieval,Pending Motion to Dismiss\n"
            )
        },
        "custom": {
            "title": "Table 1. Diagnostic Performance Comparison Across Machine Learning Models",
            "caption": "Table 1. Diagnostic performance of machine learning algorithms under 5-fold cross-validation.",
            "csv": (
                "Model,Accuracy (%),Sensitivity (%),Specificity (%),F1-Score,ROC-AUC (95% CI)\n"
                "LightGBM,82.5%,77.0%,87.2%,0.801,0.903 (0.868–0.933)\n"
                "Random Forest,83.8%,79.1%,87.8%,0.818,0.907 (0.871–0.936)\n"
                "SVM (RBF Kernel),83.8%,79.9%,87.2%,0.819,0.898 (0.861–0.933)\n"
                "Logistic Regression,83.2%,79.9%,86.0%,0.813,0.909 (0.875–0.940)\n"
            )
        }
    }

    DEFAULT_DOMAIN_TABLES = {
        "medical": [
            {
                "id": "table_medical_baseline",
                "number": "Table 1",
                "title": "Table 1. Baseline Demographics and Acoustic Surveillance Cohort Characteristics",
                "caption": "透析患者コホートの患者背景・シャント血管特性表（N=142、群間比較p値付き）",
                "footnote": "Note: Continuous variables are reported as mean ± SD and compared using two-tailed Welch's t-test; categorical variables are reported as frequency (%) and compared using Pearson's chi-square test. AVF, arteriovenous fistula; AVG, arteriovenous graft.",
                "csv": (
                    "Characteristic,Overall (N=142),Non-Stenotic (n=94),Stenotic (n=48),p-value\n"
                    "Age (years; mean ± SD),65.4 ± 11.2,64.8 ± 10.8,66.5 ± 12.0,0.38\n"
                    "Female sex (%),43.7% (62/142),42.6% (40/94),45.8% (22/48),0.72\n"
                    "Dialysis vintage (months),48.2 ± 32.5,46.1 ± 30.2,52.3 ± 36.4,0.28\n"
                    "Access type: AVF (%),78.9% (112/142),80.9% (76/94),75.0% (36/48),0.42\n"
                    "Access type: AVG (%),21.1% (30/142),19.1% (18/94),25.0% (12/48),0.42\n"
                    "Brachial artery flow (mL/min),840 ± 290,980 ± 240,560 ± 190,<0.001\n"
                    "Stenosis severity >50% (%),33.8% (48/142),0.0% (0/94),100.0% (48/48),<0.001"
                ),
                "markdown": (
                    "**Table 1. Baseline Demographics and Acoustic Surveillance Cohort Characteristics**\n\n"
                    "| Characteristic | Overall (N=142) | Non-Stenotic (n=94) | Stenotic (n=48) | p-value |\n"
                    "| :--- | :---: | :---: | :---: | :---: |\n"
                    "| Age (years; mean ± SD) | 65.4 ± 11.2 | 64.8 ± 10.8 | 66.5 ± 12.0 | 0.38 |\n"
                    "| Female sex (%) | 43.7% (62/142) | 42.6% (40/94) | 45.8% (22/48) | 0.72 |\n"
                    "| Dialysis vintage (months) | 48.2 ± 32.5 | 46.1 ± 30.2 | 52.3 ± 36.4 | 0.28 |\n"
                    "| Access type: AVF (%) | 78.9% (112/142) | 80.9% (76/94) | 75.0% (36/48) | 0.42 |\n"
                    "| Access type: AVG (%) | 21.1% (30/142) | 19.1% (18/94) | 25.0% (12/48) | 0.42 |\n"
                    "| Brachial artery flow (mL/min) | 840 ± 290 | 980 ± 240 | 560 ± 190 | <0.001 |\n"
                    "| Stenosis severity >50% (%) | 33.8% (48/142) | 0.0% (0/94) | 100.0% (48/48) | <0.001 |\n\n"
                    "*Note: Continuous variables are reported as mean ± SD and compared using two-tailed Welch's t-test; categorical variables are reported as frequency (%) and compared using Pearson's chi-square test. AVF, arteriovenous fistula; AVG, arteriovenous graft.*"
                )
            },
            {
                "id": "table_medical_performance",
                "number": "Table 2",
                "title": "Table 2. Diagnostic Performance of Acoustic Machine Learning Models for Stenosis Detection",
                "caption": "音響特徴量を用いた機械学習モデルによるシャント血管狭窄スクリーニング性能比較",
                "footnote": "Note: Evaluated with 5-fold cross-validation. Sensitivity, specificity, and ROC-AUC are reported for significant (>50%) stenosis detection.",
                "csv": (
                    "Model Architecture,Accuracy (%),Sensitivity (%),Specificity (%),F1-Score,ROC-AUC (95% CI)\n"
                    "LightGBM (Acoustic),85.2%,83.3%,86.2%,0.840,0.912 (0.870–0.945)\n"
                    "Random Forest,84.5%,81.3%,86.2%,0.830,0.905 (0.862–0.938)\n"
                    "Support Vector Machine (RBF),82.4%,79.2%,84.0%,0.808,0.887 (0.841–0.925)\n"
                    "Ensemble (LGBM + RF + SVM),86.6%,85.4%,87.2%,0.857,0.924 (0.885–0.956)"
                ),
                "markdown": (
                    "**Table 2. Diagnostic Performance of Acoustic Machine Learning Models for Stenosis Detection**\n\n"
                    "| Model Architecture | Accuracy (%) | Sensitivity (%) | Specificity (%) | F1-Score | ROC-AUC (95% CI) |\n"
                    "| :--- | ---: | ---: | ---: | ---: | ---: |\n"
                    "| LightGBM (Acoustic) | 85.2% | 83.3% | 86.2% | 0.840 | 0.912 (0.870–0.945) |\n"
                    "| Random Forest | 84.5% | 81.3% | 86.2% | 0.830 | 0.905 (0.862–0.938) |\n"
                    "| Support Vector Machine (RBF) | 82.4% | 79.2% | 84.0% | 0.808 | 0.887 (0.841–0.925) |\n"
                    "| Ensemble (LGBM + RF + SVM) | 86.6% | 85.4% | 87.2% | 0.857 | 0.924 (0.885–0.956) |\n\n"
                    "*Note: Evaluated with 5-fold cross-validation. Sensitivity, specificity, and ROC-AUC are reported for significant (>50%) stenosis detection.*"
                )
            }
        ],
        "ai_ml": [
            {
                "id": "table_aiml_benchmark",
                "number": "Table 1",
                "title": "Table 1. Benchmark Comparison on Visual Document Understanding (DocVQA)",
                "caption": "DocVQAテストスプリットにおけるマルチモーダル視覚言語アーキテクチャの性能比較",
                "footnote": "Note: Evaluated on DocVQA test split under identical prompting protocols.",
                "csv": (
                    "Model Architecture,Input Resolution,Precision (%),Recall (%),DocVQA Accuracy (%)\n"
                    "LayoutLMv3-Base,224x224,84.1,81.5,82.8\n"
                    "Donut-Proto,1280x960,87.3,86.2,86.7\n"
                    "Gemini 1.5 Pro (Baseline),Native,93.5,92.8,93.1\n"
                    "Proposed Framework,Adaptive,94.8,93.6,94.2"
                ),
                "markdown": (
                    "**Table 1. Benchmark Comparison on Visual Document Understanding (DocVQA)**\n\n"
                    "| Model Architecture | Input Resolution | Precision (%) | Recall (%) | DocVQA Accuracy (%) |\n"
                    "| :--- | :---: | ---: | ---: | ---: |\n"
                    "| LayoutLMv3-Base | 224x224 | 84.1 | 81.5 | 82.8 |\n"
                    "| Donut-Proto | 1280x960 | 87.3 | 86.2 | 86.7 |\n"
                    "| Gemini 1.5 Pro (Baseline) | Native | 93.5 | 92.8 | 93.1 |\n"
                    "| Proposed Framework | Adaptive | 94.8 | 93.6 | 94.2 |\n\n"
                    "*Note: Evaluated on DocVQA test split under identical prompting protocols.*"
                )
            },
            {
                "id": "table_aiml_ablation",
                "number": "Table 2",
                "title": "Table 2. Ablation Study on Context Filtering and Vision Encoder Components",
                "caption": "コンテキストフィルタリングおよび視覚エンコーダモジュールの寄与度アブレーション分析",
                "footnote": "Note: Delta (Δ) indicates performance gain relative to the baseline configuration.",
                "csv": (
                    "Configuration,Context Filter,Vision Resolution,DocVQA Accuracy (%),Latency (ms)\n"
                    "Baseline Model,None,224x224,82.8,42\n"
                    "+ High-Res Vision,None,1280x960,86.7 (+3.9),115\n"
                    "+ Semantic Filtering,Cross-Attention,224x224,88.4 (+5.6),58\n"
                    "Full Proposed System,Dynamic Multi-Scale,Adaptive,94.2 (+11.4),76"
                ),
                "markdown": (
                    "**Table 2. Ablation Study on Context Filtering and Vision Encoder Components**\n\n"
                    "| Configuration | Context Filter | Vision Resolution | DocVQA Accuracy (%) | Latency (ms) |\n"
                    "| :--- | :---: | ---: | ---: | ---: |\n"
                    "| Baseline Model | None | 224x224 | 82.8 | 42 |\n"
                    "| + High-Res Vision | None | 1280x960 | 86.7 (+3.9) | 115 |\n"
                    "| + Semantic Filtering | Cross-Attention | 224x224 | 88.4 (+5.6) | 58 |\n"
                    "| Full Proposed System | Dynamic Multi-Scale | Adaptive | 94.2 (+11.4) | 76 |\n\n"
                    "*Note: Delta (Δ) indicates performance gain relative to the baseline configuration.*"
                )
            }
        ],
        "legal": [
            {
                "id": "table_legal_factor1",
                "number": "Table 1",
                "title": "Table 1. Comparison of Fair Use Factor 1 Judicial Findings Across Generative AI Precedents",
                "caption": "生成AI著作権訴訟におけるフェアユース第1要素（変容的利用目的・商業性）の連邦裁判所判断比較",
                "footnote": "Note: Findings synthesized from federal district court orders and circuit precedent as of 2024.",
                "csv": (
                    "Case Citation,Jurisdiction,Primary Use Analyzed,Transformative Finding,Factor 1 Disposition\n"
                    "Authors Guild v. Google (2015),2nd Cir.,Snippet Indexing,Highly Transformative,Favors Fair Use\n"
                    "Andy Warhol Found. v. Goldsmith (2023),U.S. Sup. Ct.,Commercial Licensing,Non-Transformative,Favors Copyright Owner\n"
                    "Thomson Reuters v. Ross Intel. (2023),D. Del.,AI Model Training,Triable Issue of Fact,Summary Judgment Denied\n"
                    "NYT v. OpenAI (Pending 2024),S.D.N.Y.,LLM Pretraining,Substitutive Retrieval,Pending Motion to Dismiss"
                ),
                "markdown": (
                    "**Table 1. Comparison of Fair Use Factor 1 Judicial Findings Across Generative AI Precedents**\n\n"
                    "| Case Citation | Jurisdiction | Primary Use Analyzed | Transformative Finding | Factor 1 Disposition |\n"
                    "| :--- | :---: | :--- | :--- | :--- |\n"
                    "| Authors Guild v. Google (2015) | 2nd Cir. | Snippet Indexing | Highly Transformative | Favors Fair Use |\n"
                    "| Andy Warhol Found. v. Goldsmith (2023) | U.S. Sup. Ct. | Commercial Licensing | Non-Transformative | Favors Copyright Owner |\n"
                    "| Thomson Reuters v. Ross Intel. (2023) | D. Del. | AI Model Training | Triable Issue of Fact | Summary Judgment Denied |\n"
                    "| NYT v. OpenAI (Pending 2024) | S.D.N.Y. | LLM Pretraining | Substitutive Retrieval | Pending Motion to Dismiss |\n\n"
                    "*Note: Findings synthesized from federal district court orders and circuit precedent as of 2024.*"
                )
            },
            {
                "id": "table_legal_remedies",
                "number": "Table 2",
                "title": "Table 2. Summary of Statutory Damages and Injunctive Relief Demands in AI Copyright Actions",
                "caption": "AI著作権侵害訴訟における原告側請求救済（差止命令・法定損害賠償・モデル破棄）の類型分析",
                "footnote": "Note: 17 U.S.C. § 504 statutory damages capped at $150,000 per registered work for willful infringement.",
                "csv": (
                    "Action Title,Statutory Damages Claim,Preliminary Injunction,Model Weight Destruction,Settlement Status\n"
                    "Authors Guild Class Action,$150000 per work,Requested,Requested,Active Discovery\n"
                    "Music Publishers v. Anthropic,Actual + Statutory,Denied (Bond),Not Requested,Active Pretrial\n"
                    "Artists v. Stability AI,Statutory Damages,Pending,Requested,Survives MTD in Part\n"
                    "Getty Images v. Stability AI,Statutory Damages,Pending in UK/US,Requested,Pending Trial"
                ),
                "markdown": (
                    "**Table 2. Summary of Statutory Damages and Injunctive Relief Demands in AI Copyright Actions**\n\n"
                    "| Action Title | Statutory Damages Claim | Preliminary Injunction | Model Weight Destruction | Settlement Status |\n"
                    "| :--- | :---: | :---: | :---: | :---: |\n"
                    "| Authors Guild Class Action | $150000 per work | Requested | Requested | Active Discovery |\n"
                    "| Music Publishers v. Anthropic | Actual + Statutory | Denied (Bond) | Not Requested | Active Pretrial |\n"
                    "| Artists v. Stability AI | Statutory Damages | Pending | Requested | Survives MTD in Part |\n"
                    "| Getty Images v. Stability AI | Statutory Damages | Pending in UK/US | Requested | Pending Trial |\n\n"
                    "*Note: 17 U.S.C. § 504 statutory damages capped at $150,000 per registered work for willful infringement.*"
                )
            }
        ],
        "custom": [
            {
                "id": "table_baseline_characteristics",
                "number": "Table 1",
                "title": "Table 1. Baseline Demographic and Clinical Characteristics of the Study Cohort",
                "caption": "コホート全体の患者背景・臨床特性表（N=303、群間比較p値付き）",
                "footnote": "Note: Continuous variables are reported as mean ± SD and compared using two-tailed Welch's t-test; categorical variables are reported as frequency (%) and compared using Pearson's chi-square test. CAD, coronary artery disease; BP, blood pressure.",
                "csv": (
                    "Characteristic,Overall Cohort (N=303),Non-CAD (N=164),CAD (N=139),p-value\n"
                    "Age (years) mean ± SD,54.4 ± 9.0,52.6 ± 9.5,56.6 ± 7.9,<0.001\n"
                    "Male sex n (%),206 (68.0%),92 (56.1%),114 (82.0%),<0.001\n"
                    "Resting BP (mm Hg) mean ± SD,131.7 ± 17.6,129.2 ± 16.2,134.6 ± 18.8,0.009\n"
                    "Serum Cholesterol (mg/dL) mean ± SD,246.7 ± 51.8,242.6 ± 53.5,251.5 ± 49.5,0.137\n"
                    "Fasting Blood Sugar > 120 mg/dL n (%),45 (14.9%),23 (14.0%),22 (15.8%),0.781\n"
                    "Maximum Heart Rate (bpm) mean ± SD,149.6 ± 22.9,158.4 ± 19.2,139.3 ± 22.6,<0.001\n"
                    "Exercise-induced ST depression mean ± SD,1.0 ± 1.2,0.6 ± 0.8,1.6 ± 1.3,<0.001"
                ),
                "markdown": (
                    "**Table 1. Baseline Demographic and Clinical Characteristics of the Study Cohort**\n\n"
                    "| Characteristic | Overall Cohort (N=303) | Non-CAD (N=164) | CAD (N=139) | p-value |\n"
                    "| :--- | :---: | :---: | :---: | :---: |\n"
                    "| Age (years), mean ± SD | 54.4 ± 9.0 | 52.6 ± 9.5 | 56.6 ± 7.9 | <0.001 |\n"
                    "| Male sex, n (%) | 206 (68.0%) | 92 (56.1%) | 114 (82.0%) | <0.001 |\n"
                    "| Resting BP (mm Hg), mean ± SD | 131.7 ± 17.6 | 129.2 ± 16.2 | 134.6 ± 18.8 | 0.009 |\n"
                    "| Serum Cholesterol (mg/dL), mean ± SD | 246.7 ± 51.8 | 242.6 ± 53.5 | 251.5 ± 49.5 | 0.137 |\n"
                    "| Fasting Blood Sugar > 120 mg/dL, n (%) | 45 (14.9%) | 23 (14.0%) | 22 (15.8%) | 0.781 |\n"
                    "| Maximum Heart Rate (bpm), mean ± SD | 149.6 ± 22.9 | 158.4 ± 19.2 | 139.3 ± 22.6 | <0.001 |\n"
                    "| Exercise-induced ST depression, mean ± SD | 1.0 ± 1.2 | 0.6 ± 0.8 | 1.6 ± 1.3 | <0.001 |\n\n"
                    "*Note: Continuous variables are reported as mean ± SD and compared using two-tailed Welch's t-test; categorical variables are reported as frequency (%) and compared using Pearson's chi-square test. CAD, coronary artery disease; BP, blood pressure.*"
                )
            },
            {
                "id": "table_model_comparison",
                "number": "Table 2",
                "title": "Table 2. Diagnostic Performance Comparison Across Machine Learning Models",
                "caption": "5分割交差検証による各機械学習モデルの診断精度比較（Accuracy, Sensitivity, Specificity, F1, ROC-AUC）",
                "footnote": "Note: All performance metrics represent out-of-fold evaluations under 5-fold cross-validation (mean values with 95% bootstrap confidence intervals for ROC-AUC).",
                "csv": (
                    "Model,Accuracy (%),Sensitivity (%),Specificity (%),F1-Score,ROC-AUC (95% CI)\n"
                    "LightGBM,82.5%,77.0%,87.2%,0.801,0.903 (0.868–0.933)\n"
                    "Random Forest,83.8%,79.1%,87.8%,0.818,0.907 (0.871–0.936)\n"
                    "SVM (RBF Kernel),83.8%,79.9%,87.2%,0.819,0.898 (0.861–0.933)\n"
                    "Logistic Regression,83.2%,79.9%,86.0%,0.813,0.909 (0.875–0.940)"
                ),
                "markdown": (
                    "**Table 2. Diagnostic Performance Comparison Across Machine Learning Models**\n\n"
                    "| Model | Accuracy (%) | Sensitivity (%) | Specificity (%) | F1-Score | ROC-AUC (95% CI) |\n"
                    "| :--- | ---: | ---: | ---: | ---: | ---: |\n"
                    "| LightGBM | 82.5% | 77.0% | 87.2% | 0.801 | 0.903 (0.868–0.933) |\n"
                    "| Random Forest | 83.8% | 79.1% | 87.8% | 0.818 | 0.907 (0.871–0.936) |\n"
                    "| SVM (RBF Kernel) | 83.8% | 79.9% | 87.2% | 0.819 | 0.898 (0.861–0.933) |\n"
                    "| Logistic Regression | 83.2% | 79.9% | 86.0% | 0.813 | 0.909 (0.875–0.940) |\n\n"
                    "*Note: All performance metrics represent out-of-fold evaluations under 5-fold cross-validation (mean values with 95% bootstrap confidence intervals for ROC-AUC).*"
                )
            }
        ]
    }

    @classmethod
    def get_default_tables(cls, domain_id: str) -> List[Dict[str, Any]]:
        """Returns deep-copied default tables for a given domain."""
        import copy
        tables = cls.DEFAULT_DOMAIN_TABLES.get(domain_id, cls.DEFAULT_DOMAIN_TABLES.get("medical", []))
        return copy.deepcopy(tables)

    @classmethod
    def parse_csv(cls, raw_csv: str) -> Dict[str, Any]:
        """Parses CSV text into structured rows, headers, and column metadata."""
        raw_csv = (raw_csv or "").strip()
        if not raw_csv:
            raise ValueError("CSVデータが入力されていません。")

        # Determine delimiter (comma or tab)
        delimiter = "\t" if "\t" in raw_csv.splitlines()[0] else ","
        reader = csv.reader(io.StringIO(raw_csv), delimiter=delimiter)
        rows = [row for row in reader if row and any(cell.strip() for cell in row)]

        if not rows:
            raise ValueError("有効な行データが検出されませんでした。")

        headers = [h.strip() for h in rows[0]]
        data_rows = [[cell.strip() for cell in row] for row in rows[1:]]

        return {
            "headers": headers,
            "rows": data_rows,
            "row_count": len(data_rows),
            "col_count": len(headers)
        }

    @classmethod
    def format_three_line_html(cls, headers: List[str], rows: List[List[str]], caption: str = "", footnote: str = "") -> str:
        """Generates academic 3-line table (booktabs style) in clean HTML with inline CSS."""
        html_lines = []
        html_lines.append('<div class="academic-table-container" style="margin: 14px 0; overflow-x: auto;">')
        if caption:
            html_lines.append(f'  <div style="font-weight: 700; font-size: 13px; color: #202124; margin-bottom: 6px;">{caption}</div>')
        
        html_lines.append('  <table class="academic-three-line-table" style="width: 100%; border-collapse: collapse; font-family: -apple-system, BlinkMacSystemFont, \'Segoe UI\', Roboto, sans-serif; font-size: 12.5px; line-height: 1.5; color: #202124;">')
        
        # Header with Top rule and Mid rule
        html_lines.append('    <thead>')
        html_lines.append('      <tr style="border-top: 2px solid #202124; border-bottom: 1px solid #202124; background: #f8f9fa;">')
        for idx, h in enumerate(headers):
            align = "left" if idx == 0 else "right"
            html_lines.append(f'        <th style="padding: 8px 10px; font-weight: 700; text-align: {align}; white-space: nowrap;">{h}</th>')
        html_lines.append('      </tr>')
        html_lines.append('    </thead>')

        # Body rows
        html_lines.append('    <tbody>')
        for r_idx, r in enumerate(rows):
            bg = "#fafafa" if r_idx % 2 == 1 else "#ffffff"
            html_lines.append(f'      <tr style="background: {bg}; border-bottom: 1px solid #f1f3f4;">')
            for c_idx, cell in enumerate(r):
                align = "left" if c_idx == 0 else "right"
                html_lines.append(f'        <td style="padding: 6px 10px; text-align: {align}; white-space: nowrap;">{cell}</td>')
            html_lines.append('      </tr>')
        html_lines.append('    </tbody>')

        # Bottom rule & Footnote
        html_lines.append('    <tfoot>')
        html_lines.append('      <tr style="border-top: 2px solid #202124;">')
        fn_text = footnote.strip() if footnote else "* Values presented as mean ± SD, percentage (count/total), or p-values. Bold values indicate statistical significance (p < 0.05)."
        html_lines.append(f'        <td colspan="{len(headers)}" style="padding: 6px 10px; font-size: 11px; color: #5f6368; font-style: italic;">{fn_text}</td>')
        html_lines.append('      </tr>')
        html_lines.append('    </tfoot>')
        html_lines.append('  </table>')
        html_lines.append('</div>')

        return "\n".join(html_lines)

    @classmethod
    def format_markdown(cls, headers: List[str], rows: List[List[str]], caption: str = "", footnote: str = "") -> str:
        """Generates standard GitHub Flavored Markdown table with caption above and footnote below."""
        lines = []
        if caption:
            lines.append(f"**{caption}**\n")
        
        lines.append("| " + " | ".join(headers) + " |")
        lines.append("| " + " | ".join(["---" if idx == 0 else "---:" for idx in range(len(headers))]) + " |")
        for r in rows:
            # Pad row if fewer columns
            padded = r + [""] * (len(headers) - len(r))
            lines.append("| " + " | ".join(padded[:len(headers)]) + " |")

        if footnote:
            clean_fn = footnote.strip()
            if not clean_fn.startswith("*"):
                clean_fn = f"*{clean_fn}*"
            lines.append(f"\n{clean_fn}")
        
        return "\n".join(lines)

    @classmethod
    def format_latex(cls, headers: List[str], rows: List[List[str]], caption: str = "") -> str:
        """Generates LaTeX booktabs table syntax."""
        col_align = "l" + "r" * (len(headers) - 1)
        lines = [
            "\\begin{table}[htbp]",
            "  \\centering",
            f"  \\caption{{{caption or 'Table title'}}}",
            f"  \\begin{{tabular}}{{{col_align}}}",
            "    \\toprule",
            "    " + " & ".join(headers) + " \\\\",
            "    \\midrule"
        ]
        for r in rows:
            padded = r + [""] * (len(headers) - len(r))
            escaped = [c.replace("%", "\\%").replace("&", "\\&").replace("_", "\\_") for c in padded[:len(headers)]]
            lines.append("    " + " & ".join(escaped) + " \\\\")
        lines.extend([
            "    \\bottomrule",
            "  \\end{tabular}",
            "\\end{table}"
        ]        )
        return "\n".join(lines)

    @classmethod
    def audit_numerical_alignment(cls, headers: List[str], rows: List[List[str]], manuscript_text: str) -> List[Dict[str, Any]]:
        """Audits whether metrics/numbers in the table match claims in the manuscript text."""
        findings = []
        if not manuscript_text:
            return findings

        # Extract percentages and numbers from table
        for r in rows:
            label = r[0] if r else "Metric"
            for cell in r[1:]:
                # Find percentages like 89.2% or numbers like 0.92
                pct_match = re.findall(r'(\d+\.?\d*)\s*%', cell)
                for pct in pct_match:
                    # Look for occurrence in manuscript
                    if pct in manuscript_text:
                        findings.append({
                            "status": "MATCH",
                            "metric": f"{label} ({pct}%)",
                            "table_val": f"{pct}%",
                            "msg": f"✓ 表中の値（{pct}%）が本文中にも正確に言及されています。"
                        })
                    else:
                        findings.append({
                            "status": "UNANCHORED_IN_TEXT",
                            "metric": f"{label} ({pct}%)",
                            "table_val": f"{pct}%",
                            "msg": f"ℹ️ 表中の値（{pct}%）は本文（Results/Methods）でまだ言及されていません（表のみ記載）。"
                        })

                # Check for p-values
                p_match = re.search(r'p\s*([<=])\s*(\d+\.?\d*)', cell, re.IGNORECASE)
                if p_match:
                    sign, val = p_match.groups()
                    if f"p {sign} {val}" in manuscript_text or f"p{sign}{val}" in manuscript_text:
                        findings.append({
                            "status": "MATCH",
                            "metric": f"p-value ({sign} {val})",
                            "table_val": f"p {sign} {val}",
                            "msg": f"✓ p値の表記が本文と完全に一致しています。"
                        })

        return findings[:8] # return top concise matches

    @classmethod
    def process_table(cls, raw_csv: str, caption: str = "", manuscript_text: str = "", footnote: str = "") -> Dict[str, Any]:
        """Full pipeline: parses CSV, formats Markdown/LaTeX/HTML, and audits alignment."""
        parsed = cls.parse_csv(raw_csv)
        headers = parsed["headers"]
        rows = parsed["rows"]

        html_table = cls.format_three_line_html(headers, rows, caption=caption, footnote=footnote)
        md_table = cls.format_markdown(headers, rows, caption=caption, footnote=footnote)
        latex_table = cls.format_latex(headers, rows, caption=caption)
        alignment = cls.audit_numerical_alignment(headers, rows, manuscript_text=manuscript_text)

        return {
            "title": caption or "Table 1",
            "footnote": footnote,
            "row_count": len(rows),
            "col_count": len(headers),
            "headers": headers,
            "rows": rows,
            "html_table": html_table,
            "markdown_table": md_table,
            "latex_table": latex_table,
            "alignment_notes": alignment
        }

    @classmethod
    def swap_manuscript_tables(
        cls,
        manuscript_data: Dict[str, Any],
        table_a: int = 1,
        table_b: int = 2,
        swap_positions: bool = False
    ) -> Dict[str, Any]:
        """Swaps two tables (Table A <-> Table B) across manuscript text, citations, and titles.
        
        Args:
            manuscript_data: The manuscript dictionary containing sections.
            table_a: First table number (e.g. 1).
            table_b: Second table number (e.g. 2).
            swap_positions: If True, also swaps the physical locations of the table markdown blocks.
        
        Returns:
            Updated manuscript dictionary with table numbers, titles, and mentions safely swapped.
        """
        import copy
        doc = copy.deepcopy(manuscript_data)
        sections = doc.get("sections", [])

        if table_a == table_b:
            return doc

        # If physical position swap is requested, find and swap the table markdown blocks
        if swap_positions:
            block_a_info = None
            block_b_info = None
            # Regex for table markdown or HTML block
            tbl_pattern_a = re.compile(rf'(\*\*Table\s+{table_a}\.[\s\S]*?(?:\n\n|\Z))|(<div[^>]*?(?:id=["\']table-{table_a}["\']|class=["\']academic-table-container["\'])[^>]*>[\s\S]*?Table\s+{table_a}[\s\S]*?</div>)')
            tbl_pattern_b = re.compile(rf'(\*\*Table\s+{table_b}\.[\s\S]*?(?:\n\n|\Z))|(<div[^>]*?(?:id=["\']table-{table_b}["\']|class=["\']academic-table-container["\'])[^>]*>[\s\S]*?Table\s+{table_b}[\s\S]*?</div>)')

            for idx, sec in enumerate(sections):
                text = sec.get("text", "")
                m_a = tbl_pattern_a.search(text)
                if m_a and not block_a_info:
                    block_a_info = {"sec_idx": idx, "span": m_a.span(), "block": m_a.group(0)}
                m_b = tbl_pattern_b.search(text)
                if m_b and not block_b_info:
                    block_b_info = {"sec_idx": idx, "span": m_b.span(), "block": m_b.group(0)}

            if block_a_info and block_b_info:
                # If they are in the same section or different sections
                sec_a = sections[block_a_info["sec_idx"]]
                sec_b = sections[block_b_info["sec_idx"]]
                if block_a_info["sec_idx"] == block_b_info["sec_idx"]:
                    # In same section, replace with unique tokens first
                    orig_text = sec_a["text"]
                    tok_a = f"__OMS_TBL_BLOCK_A_{table_a}__"
                    tok_b = f"__OMS_TBL_BLOCK_B_{table_b}__"
                    replaced = tbl_pattern_a.sub(tok_a, orig_text, count=1)
                    replaced = tbl_pattern_b.sub(tok_b, replaced, count=1)
                    replaced = replaced.replace(tok_a, block_b_info["block"])
                    replaced = replaced.replace(tok_b, block_a_info["block"])
                    sec_a["text"] = replaced
                else:
                    sec_a["text"] = tbl_pattern_a.sub(block_b_info["block"], sec_a["text"], count=1)
                    sec_b["text"] = tbl_pattern_b.sub(block_a_info["block"], sec_b["text"], count=1)

        temp_token = f"__OMS_SWAP_TABLE_TEMP_TOKEN_{table_a}_{table_b}__"
        temp_anchor = f"__OMS_SWAP_ANCHOR_TEMP_TOKEN_{table_a}_{table_b}__"
        temp_ja = f"__OMS_SWAP_TABLE_JA_TEMP_{table_a}_{table_b}__"

        # 1. Swap in-text references, table titles, and anchors across all sections (EN and JA)
        for sec in sections:
            for text_key in ("text", "text_ja"):
                val = sec.get(text_key, "")
                if not val:
                    continue

                # In-text mention Table A <-> Table B (e.g. "Table 1" <-> "Table 2")
                val = re.sub(rf'\bTable\s+{table_a}\b', temp_token, val)
                val = re.sub(rf'\bTable\s+{table_b}\b', f'Table {table_a}', val)
                val = re.sub(rf'{temp_token}', f'Table {table_b}', val)

                # Japanese mentions (表A <-> 表B)
                val = re.sub(rf'表\s*{table_a}(?!\d)', temp_ja, val)
                val = re.sub(rf'表\s*{table_b}(?!\d)', f'表{table_a}', val)
                val = re.sub(rf'{temp_ja}', f'表{table_b}', val)

                # Anchor links #table-A <-> #table-B
                val = re.sub(rf'#table-{table_a}\b', temp_anchor, val)
                val = re.sub(rf'#table-{table_b}\b', f'#table-{table_a}', val)
                val = re.sub(rf'{temp_anchor}', f'#table-{table_b}', val)

                sec[text_key] = val

        return doc

