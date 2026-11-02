"""Citation Network and Knowledge Graph Service for OmniManuscript Studio."""

import re
from collections import defaultdict
from itertools import combinations
from typing import Dict, List, Any
from app.services.citation_checker import CitationChecker

class GraphService:
    @classmethod
    def build_citation_graph(cls, manuscript: Dict[str, Any], references: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Builds a multi-layer interactive network graph data structure
        compatible with Vis Network / D3.js.
        """
        ref_map = {r.get("id"): r for r in references if r.get("id") is not None}
        checker = CitationChecker(references)

        # 1. Parse citations per section
        sections = manuscript.get("sections", [])
        section_citations = {} # sec_id -> list of ref_ids (unique per section)
        ref_section_counts = defaultdict(int) # ref_id -> total mention count
        ref_sections_map = defaultdict(list)  # ref_id -> list of section names

        for s in sections:
            sec_id = s.get("id", "sec")
            sec_heading = s.get("heading", sec_id)
            sec_text = s.get("text", "")

            extracted = checker.parse_citations_from_text(sec_text)
            ref_ids_in_sec = [item["ref_id"] for item in extracted if item["ref_id"] in ref_map]
            
            # Unique refs in this section for co-citation
            unique_refs_in_sec = sorted(list(set(ref_ids_in_sec)))
            section_citations[sec_id] = {
                "heading": sec_heading,
                "refs": unique_refs_in_sec
            }

            for rid in ref_ids_in_sec:
                ref_section_counts[rid] += 1
            for rid in unique_refs_in_sec:
                ref_sections_map[rid].append(sec_heading)

        # 2. Build Reference Nodes
        nodes = []
        for r in references:
            rid = r.get("id")
            if rid is None:
                continue

            authors = r.get("authors", [])
            first_author = authors[0] if authors else "Unknown"
            year = r.get("year", "")
            title = r.get("title", "Untitled Reference")
            cite_count = ref_section_counts[rid]
            cited_in_sections = ref_sections_map[rid]
            is_cited = cite_count > 0

            # Label format: [1] Author (Year)
            display_label = f"[{rid}] {first_author.split()[0]} ({year})" if year else f"[{rid}] {first_author.split()[0]}"

            # Node styling
            if is_cited:
                color = {
                    "background": "#e8f0fe",
                    "border": "#1a73e8",
                    "highlight": {"background": "#d2e3fc", "border": "#174ea6"}
                }
                size = 14 + min(cite_count * 4, 20)
            else:
                color = {
                    "background": "#f1f3f4",
                    "border": "#9aa0a6",
                    "highlight": {"background": "#e8eaed", "border": "#5f6368"}
                }
                size = 12

            nodes.append({
                "id": f"ref_{rid}",
                "node_type": "reference",
                "ref_id": rid,
                "label": display_label,
                "title": f"<b>[{rid}] {title}</b><br><i>{', '.join(authors[:3])}{' et al.' if len(authors) > 3 else ''}</i><br>{r.get('journal', '')} ({year})<br><b>引用回数: {cite_count}回</b>",
                "value": size,
                "shape": "dot",
                "color": color,
                "borderWidth": 2,
                "font": {"size": 12, "color": "#202124", "face": "system-ui, sans-serif"},
                "meta": {
                    "id": rid,
                    "key": r.get("key", f"ref_{rid}"),
                    "title": title,
                    "authors": authors,
                    "journal": r.get("journal", ""),
                    "year": year,
                    "volume": r.get("volume", ""),
                    "issue": r.get("issue", ""),
                    "pages": r.get("pages", ""),
                    "doi": r.get("doi", ""),
                    "pmid": r.get("pmid", ""),
                    "abstract": r.get("abstract", ""),
                    "citation_count": cite_count,
                    "sections_cited": cited_in_sections
                }
            })

        # 3. Build Section Nodes (for Section-Citation layout)
        section_nodes = []
        for s in sections:
            sec_id = s.get("id", "sec")
            sec_heading = s.get("heading", sec_id)
            c_refs = section_citations.get(sec_id, {}).get("refs", [])
            section_nodes.append({
                "id": f"sec_{sec_id}",
                "node_type": "section",
                "label": f"📄 {sec_heading.split('(')[0].strip()}",
                "title": f"<b>セクション: {sec_heading}</b><br>引用文献数: {len(c_refs)}件",
                "shape": "box",
                "color": {
                    "background": "#f8f9fa",
                    "border": "#dadce0",
                    "highlight": {"background": "#e8f0fe", "border": "#1a73e8"}
                },
                "font": {"size": 13, "bold": True, "color": "#3c4043"},
                "margin": 10,
                "meta": {
                    "section_id": sec_id,
                    "heading": sec_heading,
                    "ref_count": len(c_refs)
                }
            })

        # 4. Build Co-Citation Edges (References cited in same section)
        co_citation_counts = defaultdict(lambda: {"count": 0, "sections": []})
        for sec_id, data in section_citations.items():
            refs_in_sec = data["refs"]
            sec_h = data["heading"].split("(")[0].strip()
            for r1, r2 in combinations(refs_in_sec, 2):
                pair = tuple(sorted([r1, r2]))
                co_citation_counts[pair]["count"] += 1
                co_citation_counts[pair]["sections"].append(sec_h)

        edges = []
        for (r1, r2), info in co_citation_counts.items():
            edges.append({
                "id": f"edge_cocite_{r1}_{r2}",
                "from": f"ref_{r1}",
                "to": f"ref_{r2}",
                "edge_type": "co_citation",
                "value": info["count"],
                "width": 1 + (info["count"] * 1.5),
                "title": f"<b>共引用関係 ({info['count']}回)</b><br>章: {', '.join(info['sections'])}",
                "color": {"color": "#1a73e8", "highlight": "#174ea6", "opacity": 0.75},
                "smooth": {"type": "continuous"}
            })

        # 5. Build Author Connection Edges (References sharing authors)
        author_map = defaultdict(list) # author_surname -> list of ref_ids
        for r in references:
            rid = r.get("id")
            for a in r.get("authors", []):
                surname = a.split()[0].replace(",", "").lower()
                if len(surname) > 2: # Ignore single letter initials
                    author_map[surname].append(rid)

        author_edges_added = set()
        for surname, rids in author_map.items():
            unique_rids = sorted(list(set(rids)))
            if len(unique_rids) > 1:
                for r1, r2 in combinations(unique_rids, 2):
                    pair = (r1, r2)
                    if pair not in author_edges_added:
                        author_edges_added.add(pair)
                        edges.append({
                            "id": f"edge_author_{r1}_{r2}",
                            "from": f"ref_{r1}",
                            "to": f"ref_{r2}",
                            "edge_type": "author_connection",
                            "dashes": True,
                            "width": 1.5,
                            "title": f"<b>共通著者:</b> {surname.capitalize()}",
                            "color": {"color": "#f2994a", "highlight": "#d97706", "opacity": 0.65}
                        })

        # 6. Build Section-to-Reference Edges
        section_edges = []
        for sec_id, data in section_citations.items():
            for rid in data["refs"]:
                section_edges.append({
                    "id": f"edge_sec_{sec_id}_{rid}",
                    "from": f"sec_{sec_id}",
                    "to": f"ref_{rid}",
                    "edge_type": "section_citation",
                    "arrows": "to",
                    "width": 1,
                    "color": {"color": "#bdc1c6", "highlight": "#1a73e8", "opacity": 0.5}
                })

        # 7. Summary Stats
        total_refs = len(references)
        cited_count = sum(1 for c in ref_section_counts.values() if c > 0)
        uncited_count = total_refs - cited_count
        most_cited_ref = None
        if ref_section_counts:
            top_rid = max(ref_section_counts.items(), key=lambda x: x[1])[0]
            top_r = ref_map.get(top_rid)
            if top_r:
                most_cited_ref = {
                    "id": top_rid,
                    "title": top_r.get("title", ""),
                    "count": ref_section_counts[top_rid]
                }

        return {
            "reference_nodes": nodes,
            "section_nodes": section_nodes,
            "co_citation_edges": edges,
            "section_edges": section_edges,
            "stats": {
                "total_references": total_refs,
                "cited_references": cited_count,
                "uncited_references": uncited_count,
                "co_citation_pairs": len(edges),
                "total_citations_in_text": sum(ref_section_counts.values()),
                "most_cited": most_cited_ref
            }
        }
