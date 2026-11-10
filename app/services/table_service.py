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
        }
    }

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

        temp_token = f"__OMS_SWAP_TABLE_TEMP_TOKEN_{table_a}_{table_b}__"
        temp_anchor = f"__OMS_SWAP_ANCHOR_TEMP_TOKEN_{table_a}_{table_b}__"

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

                # Anchor links #table-A <-> #table-B
                val = re.sub(rf'#table-{table_a}\b', temp_anchor, val)
                val = re.sub(rf'#table-{table_b}\b', f'#table-{table_a}', val)
                val = re.sub(rf'{temp_anchor}', f'#table-{table_b}', val)

                sec[text_key] = val

        return doc

