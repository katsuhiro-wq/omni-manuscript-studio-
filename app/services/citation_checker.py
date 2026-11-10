"""Reference Verification and Citation Audit Engine for OmniManuscript Studio."""

import re
import json
import urllib.request
import urllib.parse
from typing import List, Dict, Any, Optional

class CitationChecker:
    def __init__(self, references: List[Dict[str, Any]]):
        self.references = references
        self.ref_map = {ref["id"]: ref for ref in references}

    def parse_citations_from_text(self, text: str) -> List[Dict[str, Any]]:
        """
        Extracts citations in formats such as [1], [1, 2], [3-5]
        along with the surrounding sentence/claim.
        Protects legal and academic abbreviations (v., vs., et al., Fig., No.).
        """
        # Exclude common abbreviations like 'v.', 'vs.', 'et al.', 'Fig.', 'No.' from sentence boundaries
        sentence_delimiters = re.compile(r'(?<!\bv)(?<!\bvs)(?<!\bal)(?<!\bFig)(?<!\bNo)(?<!\bi\.e)(?<!\be\.g)(?<=[.!?])\s+(?=[A-Z0-9])')
        paragraphs = text.split("\n")
        
        extracted_citations = []
        pattern = re.compile(r'\[([\d\s,\-]+)\]')
        
        global_order = 0
        for p_idx, para in enumerate(paragraphs):
            if not para.strip():
                continue
            sentences = sentence_delimiters.split(para)
            for s_idx, sentence in enumerate(sentences):
                sentence = sentence.strip()
                matches = list(pattern.finditer(sentence))
                for match in matches:
                    raw_bracket = match.group(0)
                    inner_str = match.group(1)
                    ids = self._parse_bracket_content(inner_str)
                    for ref_id in ids:
                        global_order += 1
                        extracted_citations.append({
                            "global_order": global_order,
                            "paragraph_index": p_idx,
                            "sentence_index": s_idx,
                            "sentence": sentence,
                            "raw_bracket": raw_bracket,
                            "ref_id": ref_id,
                            "exists_in_library": ref_id in self.ref_map
                        })
        return extracted_citations

    def _parse_bracket_content(self, inner_str: str) -> List[int]:
        ids = []
        parts = inner_str.split(",")
        for part in parts:
            part = part.strip()
            if "-" in part:
                subparts = part.split("-")
                if len(subparts) == 2 and subparts[0].strip().isdigit() and subparts[1].strip().isdigit():
                    start = int(subparts[0].strip())
                    end = int(subparts[1].strip())
                    ids.extend(range(start, end + 1))
            elif part.isdigit():
                ids.append(int(part))
        return ids

    def audit_citation_sequence(self, citations: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Verifies numbering sequence.
        Checks if references appear sequentially (1, 2, 3...) upon first citation.
        """
        issues = []
        first_seen_order = []
        seen_set = set()

        for cit in citations:
            ref_id = cit["ref_id"]
            if ref_id not in seen_set:
                seen_set.add(ref_id)
                first_seen_order.append((ref_id, cit))

        expected_next = 1
        for ref_id, cit in first_seen_order:
            if ref_id != expected_next:
                issues.append({
                    "type": "SEQUENCE_MISMATCH",
                    "severity": "WARNING",
                    "ref_id": ref_id,
                    "expected_id": expected_next,
                    "sentence": cit["sentence"],
                    "message": f"引用 [{ref_id}] の出現順序が不整合です。初出順に 1, 2, 3... と並ぶ必要があります（想定期待値: [{expected_next}]）。"
                })
            expected_next += 1
            
        return issues

    def detect_unsupported_empirical_claims(self, text: str) -> List[Dict[str, Any]]:
        """
        Identifies sentences with quantitative/clinical/legal assertions that lack citation markers.
        """
        issues = []
        sentence_delimiters = re.compile(r'(?<!\bv)(?<!\bvs)(?<!\bal)(?<!\bFig)(?<!\bNo)(?<=[.!?])\s+(?=[A-Z0-9])')
        paragraphs = text.split("\n")
        
        claim_patterns = [
            re.compile(r'\b\d+(\.\d+)?%(?!\w)'),
            re.compile(r'\b(reported|demonstrated|indicated|found that|associated with|failure rate)\b', re.IGNORECASE),
            re.compile(r'\b(accounts for|prevalent|guidelines recommend|established that|held that)\b', re.IGNORECASE)
        ]
        citation_pattern = re.compile(r'\[[\d\s,\-]+\]')

        for p_idx, para in enumerate(paragraphs):
            if not para.strip():
                continue
            for sentence in sentence_delimiters.split(para):
                sentence = sentence.strip()
                if not sentence:
                    continue
                has_citation = bool(citation_pattern.search(sentence))
                if not has_citation:
                    matches = [p.pattern for p in claim_patterns if p.search(sentence)]
                    if len(matches) >= 2:
                        issues.append({
                            "type": "MISSING_CITATION",
                            "severity": "INFO",
                            "sentence": sentence,
                            "message": "数値データまたは断定的な主張が検出されましたが、裏付けとなる引用文献が付いていません。"
                        })
        return issues

    def perform_full_audit(self, sections: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Runs rule-based and structural audit across all sections."""
        combined_text = "\n\n".join([f"=== {s.get('heading', '')} ===\n{s.get('text', '')}" for s in sections])
        citations = self.parse_citations_from_text(combined_text)
        
        sequence_issues = self.audit_citation_sequence(citations)
        missing_citation_issues = self.detect_unsupported_empirical_claims(combined_text)
        
        missing_library_issues = []
        for cit in citations:
            if not cit["exists_in_library"]:
                missing_library_issues.append({
                    "type": "MISSING_BIBLIOGRAPHY_ENTRY",
                    "severity": "ERROR",
                    "ref_id": cit["ref_id"],
                    "sentence": cit["sentence"],
                    "message": f"引用資料 [{cit['ref_id']}] は本文中で参照されていますが、参考文献リストに登録されていません。"
                })

        matched_pairs = []
        for cit in citations:
            ref_entry = self.ref_map.get(cit["ref_id"])
            matched_pairs.append({
                "ref_id": cit["ref_id"],
                "sentence": cit["sentence"],
                "reference": ref_entry
            })

        return {
            "total_citations_found": len(citations),
            "unique_references_cited": len(set(c["ref_id"] for c in citations)),
            "sequence_issues": sequence_issues,
            "missing_citation_issues": missing_citation_issues,
            "missing_library_issues": missing_library_issues,
            "citation_pairs": matched_pairs
        }
