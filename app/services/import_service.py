"""Import and Document Parsing Engine for OmniManuscript Studio."""

import json
import re
from typing import Dict, Any, List, Tuple
from pathlib import Path

SECTION_KEYWORD_PATTERNS = [
    ("abstract", re.compile(r"^(abstract|抄録|要旨)\b", re.IGNORECASE)),
    ("introduction", re.compile(r"^(1[\.\s]+)?(introduction|背景|はじめに|緒言)\b", re.IGNORECASE)),
    ("methods", re.compile(r"^(2[\.\s]+)?(methods|materials\s+and\s+methods|methodology|対象と方法|研究方法)\b", re.IGNORECASE)),
    ("results", re.compile(r"^(3[\.\s]+)?(results|findings|結果|研究結果)\b", re.IGNORECASE)),
    ("discussion", re.compile(r"^(4[\.\s]+)?(discussion|考察)\b", re.IGNORECASE)),
    ("conclusion", re.compile(r"^(5[\.\s]+)?(conclusions?|結語|結論)\b", re.IGNORECASE)),
]

class ImportService:
    @staticmethod
    def parse_oms_project(content_bytes: bytes) -> Dict[str, Any]:
        """Parses an exported .oms (JSON) project backup."""
        if isinstance(content_bytes, str):
            content_bytes = content_bytes.encode("utf-8")
        text = content_bytes.decode("utf-8")
        data = json.loads(text)
        
        # Validation
        if not isinstance(data, dict):
            raise ValueError("無効なプロジェクトファイル形式です (辞書オブジェクトではありません)。")
            
        manuscript = data.get("manuscript")
        if not manuscript or "sections" not in manuscript:
            # If the user directly uploaded active_manuscript.json
            if "sections" in data:
                manuscript = data
                references = []
                figures = []
            else:
                raise ValueError("原稿データ (sections) が見つかりません。")
        else:
            references = data.get("references", [])
            figures = data.get("figures", [])
            tables = data.get("tables", [])
            
        return {
            "type": "oms_project",
            "manuscript": manuscript,
            "references": references,
            "figures": figures,
            "tables": tables,
            "annotations": manuscript.get("annotations", [])
        }

    @staticmethod
    def _build_section_dict(sec_id: str, title: str, raw_content: str, title_ja: str = "") -> Dict[str, Any]:
        """Separates embedded Japanese text, and creates fully populated section dict matching all standard schemas."""
        en_parts = []
        ja_parts = []
        in_ja_block = False

        for line in raw_content.splitlines():
            stripped = line.strip()
            # Detect section-level Japanese divider like 【和文抄録】, 【和文導入】, 【和文方法】
            if re.search(r"^[【\[](?:和文|日本語|抄録|要約|導入|方法|結果|考察)", stripped):
                in_ja_block = True
                clean_line = re.sub(r"^[【\[](?:和文|日本語)[^】\]]*[】\]]\s*", "", stripped)
                if clean_line:
                    ja_parts.append(clean_line)
                continue

            if in_ja_block:
                ja_parts.append(line)
            else:
                en_parts.append(line)

        text_en = "\n".join(en_parts).strip()
        text_ja = "\n".join(ja_parts).strip()
        guessed_ja = title_ja or ImportService._guess_ja_title(sec_id, title)

        return {
            "id": sec_id,
            "heading": title,
            "heading_ja": guessed_ja,
            "title_en": title,
            "title_ja": guessed_ja,
            "text": text_en,
            "text_ja": text_ja,
            "content_en": text_en,
            "content_ja": text_ja
        }

    @staticmethod
    def parse_markdown(content_bytes: bytes) -> Dict[str, Any]:
        """Parses a Markdown (.md) or Plain Text (.txt) file into structured sections."""
        if isinstance(content_bytes, str):
            content_bytes = content_bytes.encode("utf-8")
        text = content_bytes.decode("utf-8", errors="replace")
        lines = text.splitlines()

        title_en = "Untitled Manuscript"
        title_ja = "無題の原稿"
        sections = []
        references_text_list = []

        current_sec_title = ""
        current_sec_id = ""
        current_lines = []
        
        # Check title and Japanese subtitle (# Title / ## Subtitle)
        first_line_idx = 0
        for i, line in enumerate(lines):
            stripped = line.strip()
            if stripped:
                if stripped.startswith("# ") and title_en == "Untitled Manuscript":
                    title_en = stripped.lstrip("# ").strip()
                    first_line_idx = i + 1
                    # Check next line for ## Japanese title
                    if i + 1 < len(lines):
                        next_line = lines[i + 1].strip()
                        if next_line.startswith("## "):
                            title_ja = next_line.lstrip("## ").strip()
                            first_line_idx = i + 2
                    break

        in_references = False

        for line in lines[first_line_idx:]:
            stripped = line.strip()
            heading_match = re.match(r"^#{1,3}\s+(.+)$", stripped)
            
            if heading_match:
                heading_title = heading_match.group(1).strip()
                
                # Check if this heading is References
                if re.match(r"^(references|bibliography|文献|参考文献)\b", heading_title, re.IGNORECASE):
                    in_references = True
                    # flush previous section
                    if current_lines and any(l.strip() for l in current_lines) and current_sec_id:
                        sections.append(ImportService._build_section_dict(
                            current_sec_id, current_sec_title, "\n".join(current_lines)
                        ))
                        current_lines = []
                    continue

                if in_references:
                    in_references = False

                # Flush current section
                if current_lines and any(l.strip() for l in current_lines) and current_sec_id:
                    sections.append(ImportService._build_section_dict(
                        current_sec_id, current_sec_title, "\n".join(current_lines)
                    ))
                    current_lines = []

                # Determine section ID from heading
                current_sec_title = heading_title
                current_sec_id = ImportService._identify_section_id(heading_title)
            else:
                if in_references:
                    if stripped:
                        references_text_list.append(stripped)
                else:
                    if not current_sec_id and stripped:
                        current_sec_id = "introduction"
                        current_sec_title = "Introduction"
                    current_lines.append(line)

        # Flush final section
        if current_lines and any(l.strip() for l in current_lines) and current_sec_id:
            sections.append(ImportService._build_section_dict(
                current_sec_id, current_sec_title, "\n".join(current_lines)
            ))

        if not sections:
            # Fallback if no headings
            sections.append(ImportService._build_section_dict(
                "introduction", "Main Manuscript", text
            ))

        parsed_refs = ImportService._parse_raw_references(references_text_list)

        return {
            "type": "document",
            "manuscript": {
                "title": title_en,
                "title_ja": title_ja,
                "sections": sections,
                "annotations": []
            },
            "references": parsed_refs,
            "figures": []
        }

    @staticmethod
    def parse_docx(content_bytes: bytes) -> Dict[str, Any]:
        """Parses a Word (.docx) document into structured sections."""
        import io
        import docx

        bio = io.BytesIO(content_bytes)
        doc = docx.Document(bio)

        title_en = ""
        sections = []
        references_text_list = []

        current_sec_title = ""
        current_sec_id = ""
        current_paragraphs = []
        in_references = False

        for p in doc.paragraphs:
            text = p.text.strip()
            if not text:
                continue

            style_name = p.style.name.lower() if p.style else ""
            is_heading = "heading" in style_name or "title" in style_name
            
            # Check if title
            if not title_en and ("title" in style_name or style_name == "heading 1"):
                title_en = text
                continue

            # Check if this paragraph is a section header (either by style or bold/text match)
            matched_id = ImportService._match_section_header(text, is_heading)
            
            if matched_id == "references":
                in_references = True
                if current_paragraphs and current_sec_id:
                    sections.append(ImportService._build_section_dict(
                        current_sec_id, current_sec_title, "\n\n".join(current_paragraphs)
                    ))
                    current_paragraphs = []
                continue

            if matched_id:
                in_references = False
                if current_paragraphs and current_sec_id:
                    sections.append(ImportService._build_section_dict(
                        current_sec_id, current_sec_title, "\n\n".join(current_paragraphs)
                    ))
                    current_paragraphs = []

                current_sec_id = matched_id
                current_sec_title = text
            else:
                if in_references:
                    references_text_list.append(text)
                else:
                    if not current_sec_id:
                        # Before any explicit section header
                        current_sec_id = "introduction"
                        current_sec_title = "Introduction"
                    current_paragraphs.append(text)

        # Flush final section
        if current_paragraphs and current_sec_id:
            sections.append(ImportService._build_section_dict(
                current_sec_id, current_sec_title, "\n\n".join(current_paragraphs)
            ))

        if not sections:
            sections.append(ImportService._build_section_dict(
                "introduction", "Main Text", "\n\n".join([p.text.strip() for p in doc.paragraphs if p.text.strip()])
            ))

        parsed_refs = ImportService._parse_raw_references(references_text_list)

        return {
            "type": "document",
            "manuscript": {
                "title": title_en or "Imported Word Document",
                "title_ja": "インポートされたWord文書",
                "sections": sections,
                "annotations": []
            },
            "references": parsed_refs,
            "figures": []
        }

    @staticmethod
    def _match_section_header(text: str, is_heading_style: bool) -> str:
        """Determines if a paragraph is a section header."""
        cleaned = text.strip()
        if re.match(r"^(references|bibliography|文献|参考文献)\b", cleaned, re.IGNORECASE):
            return "references"
            
        for sec_id, pattern in SECTION_KEYWORD_PATTERNS:
            if pattern.search(cleaned):
                return sec_id

        if is_heading_style and len(cleaned) < 80:
            return re.sub(r"[^a-zA-Z0-9_]+", "_", cleaned.lower()).strip("_") or "section"

        return ""

    @staticmethod
    def _identify_section_id(title: str) -> str:
        for sec_id, pattern in SECTION_KEYWORD_PATTERNS:
            if pattern.search(title):
                return sec_id
        slug = re.sub(r"[^a-zA-Z0-9_]+", "_", title.lower()).strip("_")
        return slug or "section"

    @staticmethod
    def _guess_ja_title(sec_id: str, title_en: str) -> str:
        translations = {
            "abstract": "抄録",
            "introduction": "はじめに・背景",
            "methods": "対象と方法",
            "results": "結果",
            "discussion": "考察",
            "conclusion": "結論"
        }
        return translations.get(sec_id, title_en)

    @staticmethod
    def _parse_raw_references(raw_lines: List[str]) -> List[Dict[str, Any]]:
        """Parses AMA/numbered formatted reference lines into structured reference objects."""
        refs = []
        for line in raw_lines:
            line = line.strip()
            if not line:
                continue
            # Look for leading number like [1] or 1.
            m = re.match(r"^\[?(\d+)\]?[\.\s]+(.+)$", line)
            ref_id = f"ref_{len(refs) + 1}"
            text_body = line
            if m:
                text_body = m.group(2).strip()

            # Attempt simple heuristic parse: Author. Title. Journal. Year;Vol(Issue):Pages.
            doi_match = re.search(r"doi:\s*([^\s]+)", text_body, re.IGNORECASE)
            doi = doi_match.group(1).rstrip(".") if doi_match else ""

            parts = [p.strip() for p in text_body.split(".") if p.strip()]
            authors = [parts[0]] if len(parts) > 0 else ["Unknown Author"]
            title = parts[1] if len(parts) > 1 else text_body
            journal = parts[2] if len(parts) > 2 else ""

            # Year search
            year_match = re.search(r"\b(19\d\d|20\d\d)\b", text_body)
            year = int(year_match.group(1)) if year_match else ""

            refs.append({
                "id": ref_id,
                "title": title,
                "authors": authors,
                "journal": journal,
                "year": year,
                "doi": doi,
                "raw_text": text_body
            })
        return refs
