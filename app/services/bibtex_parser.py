"""BibTeX and RIS Reference File Parser for OmniManuscript Studio."""

import re
import json
from typing import List, Dict, Any

class BibTeXParser:
    @classmethod
    def parse_text(cls, text: str) -> List[Dict[str, Any]]:
        """Auto-detects format (BibTeX, RIS, or JSON) and parses into reference dicts."""
        text_strip = text.strip()
        if not text_strip:
            return []

        # 1. Try JSON
        if text_strip.startswith("[") or text_strip.startswith("{"):
            try:
                data = json.loads(text_strip)
                if isinstance(data, dict):
                    data = [data]
                if isinstance(data, list):
                    return cls._normalize_json_refs(data)
            except Exception:
                pass

        # 2. Try RIS (Starts with TY  - )
        if "TY  -" in text_strip:
            return cls.parse_ris(text_strip)

        # 3. Default: BibTeX
        return cls.parse_bibtex(text_strip)

    @classmethod
    def parse_bibtex(cls, bib_text: str) -> List[Dict[str, Any]]:
        """Parses BibTeX string into structured list of references."""
        # Split on @
        raw_entries = re.split(r'\n\s*@', '\n' + bib_text)
        results = []

        for entry in raw_entries:
            entry = entry.strip()
            if not entry or entry.startswith("%"):
                continue

            # Match type and citekey: e.g. article{Smith2023,
            match = re.match(r'([a-zA-Z]+)\s*\{\s*([^,\s]+)\s*,', entry)
            if not match:
                continue

            entry_type = match.group(1).lower()
            key = match.group(2).strip()

            # Extract fields: field_name\s*=\s*[{"]?(.*?)[}"]?,?\s*(?=[a-zA-Z_]+\s*=|\}$)
            field_pattern = re.compile(r'([a-zA-Z_]+)\s*=\s*(?:\{([^}]*)\}|"([^"]*)"|([^\s,}]+))', re.DOTALL)
            fields = {}
            for f_match in field_pattern.finditer(entry):
                name = f_match.group(1).lower().strip()
                val = f_match.group(2) if f_match.group(2) is not None else (
                    f_match.group(3) if f_match.group(3) is not None else f_match.group(4)
                )
                if val:
                    # Clean newlines and double spaces
                    fields[name] = re.sub(r'\s+', ' ', val.strip())

            # Format authors
            raw_authors = fields.get("author", "")
            authors = []
            if raw_authors:
                for a in raw_authors.split(" and "):
                    a = a.strip()
                    if "," in a:
                        parts = a.split(",")
                        authors.append(f"{parts[0].strip()} {parts[1].strip()[:1]}".strip())
                    else:
                        authors.append(a)

            results.append({
                "key": key,
                "title": fields.get("title", "Untitled Reference"),
                "authors": authors,
                "journal": fields.get("journal", fields.get("booktitle", fields.get("publisher", ""))),
                "year": fields.get("year", ""),
                "volume": fields.get("volume", ""),
                "issue": fields.get("number", ""),
                "pages": fields.get("pages", ""),
                "doi": fields.get("doi", ""),
                "abstract": fields.get("abstract", "")
            })

        return results

    @classmethod
    def parse_ris(cls, ris_text: str) -> List[Dict[str, Any]]:
        """Parses RIS reference manager format."""
        entries = re.split(r'\n\s*ER\s*-\s*', ris_text)
        results = []

        for e in entries:
            e = e.strip()
            if not e:
                continue

            title = ""
            authors = []
            journal = ""
            year = ""
            volume = ""
            issue = ""
            pages = ""
            doi = ""
            abstract = ""

            for line in e.split("\n"):
                line = line.strip()
                if len(line) >= 6 and line[2:6] == "  - ":
                    tag = line[:2]
                    val = line[6:].strip()
                    if tag in ("TI", "T1"):
                        title = val
                    elif tag in ("AU", "A1"):
                        authors.append(val)
                    elif tag in ("JO", "JF", "T2", "JA"):
                        journal = val
                    elif tag in ("PY", "Y1"):
                        year = val.split("/")[0] if "/" in val else val[:4]
                    elif tag == "VL":
                        volume = val
                    elif tag == "IS":
                        issue = val
                    elif tag in ("SP", "EP"):
                        pages = f"{pages}-{val}" if pages else val
                    elif tag == "DO":
                        doi = val
                    elif tag in ("AB", "N2"):
                        abstract = val

            if title or authors:
                key = (authors[0].split()[0] if authors else "Ref") + (year or "")
                results.append({
                    "key": key,
                    "title": title or "Untitled Reference",
                    "authors": authors,
                    "journal": journal,
                    "year": year,
                    "volume": volume,
                    "issue": issue,
                    "pages": pages,
                    "doi": doi,
                    "abstract": abstract
                })

        return results

    @classmethod
    def export_bibtex(cls, refs: List[Dict[str, Any]]) -> str:
        """Converts a list of reference dictionaries into a valid BibTeX string."""
        entries = []
        for r in refs:
            key = r.get("key") or f"ref_{r.get('id', 'item')}"
            title = r.get("title", "Untitled").replace("{", "").replace("}", "")
            authors = " and ".join(r.get("authors", [])) or "Anonymous"
            journal = r.get("journal", "")
            year = str(r.get("year", ""))
            volume = str(r.get("volume", ""))
            issue = str(r.get("issue", ""))
            pages = str(r.get("pages", ""))
            doi = r.get("doi", "")
            abstract = r.get("abstract", "").replace("{", "").replace("}", "")

            fields = [f"  title = {{{title}}}", f"  author = {{{authors}}}"]
            if journal:
                fields.append(f"  journal = {{{journal}}}")
            if year:
                fields.append(f"  year = {{{year}}}")
            if volume:
                fields.append(f"  volume = {{{volume}}}")
            if issue:
                fields.append(f"  number = {{{issue}}}")
            if pages:
                fields.append(f"  pages = {{{pages}}}")
            if doi:
                fields.append(f"  doi = {{{doi}}}")
            if abstract:
                fields.append(f"  abstract = {{{abstract}}}")

            entry_str = f"@article{{{key},\n" + ",\n".join(fields) + "\n}"
            entries.append(entry_str)

        return "\n\n".join(entries)

    @classmethod
    def _normalize_json_refs(cls, data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        normalized = []
        for item in data:
            normalized.append({
                "key": item.get("key", "Ref"),
                "title": item.get("title", "Untitled Reference"),
                "authors": item.get("authors", []),
                "journal": item.get("journal", ""),
                "year": str(item.get("year", "")),
                "volume": str(item.get("volume", "")),
                "issue": str(item.get("issue", "")),
                "pages": str(item.get("pages", "")),
                "doi": item.get("doi", ""),
                "abstract": item.get("abstract", "")
            })
        return normalized
