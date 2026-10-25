"""PubMed and Crossref API Integration Service for OmniManuscript Studio."""

import re
import json
import urllib.request
import urllib.parse
from typing import Dict, Any, List, Optional

class PubMedService:
    USER_AGENT = "OmniManuscriptStudio/1.0 (academic-audit; mailto:oms-audit@example.org)"

    @classmethod
    def lookup_pmid(cls, pmid: str) -> Dict[str, Any]:
        """Fetches metadata and abstract from NCBI PubMed using E-utilities."""
        pmid = str(pmid).strip()
        if not pmid.isdigit():
            return {"error": "PMID must be numeric"}

        # 1. Fetch Summary
        summary_url = f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?db=pubmed&id={pmid}&retmode=json"
        req = urllib.request.Request(summary_url, headers={"User-Agent": cls.USER_AGENT})
        
        try:
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                result = data.get("result", {}).get(pmid)
                if not result or "error" in result:
                    return {"error": f"PMID {pmid} not found in PubMed"}

                title = result.get("title", "").rstrip(".")
                authors = [a.get("name", "") for a in result.get("authors", [])]
                journal = result.get("source", "")
                pubdate = result.get("pubdate", "")
                year = pubdate.split()[0] if pubdate else ""
                volume = result.get("volume", "")
                issue = result.get("issue", "")
                pages = result.get("pages", "")
                
                # Extract DOI from articleids
                doi = ""
                for aid in result.get("articleids", []):
                    if aid.get("idtype") == "doi":
                        doi = aid.get("value", "")
                        break

                # 2. Fetch Abstract via EFetch
                abstract = cls._fetch_abstract_text(pmid)

                return {
                    "source": "PubMed",
                    "pmid": pmid,
                    "doi": doi,
                    "title": title,
                    "authors": authors,
                    "journal": journal,
                    "year": year,
                    "volume": volume,
                    "issue": issue,
                    "pages": pages,
                    "abstract": abstract
                }
        except Exception as e:
            return {"error": f"PubMed fetch failed: {str(e)}"}

    @classmethod
    def _fetch_abstract_text(cls, pmid: str) -> str:
        """Fetches raw abstract text via efetch XML/text."""
        fetch_url = f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pubmed&id={pmid}&rettype=abstract&retmode=text"
        req = urllib.request.Request(fetch_url, headers={"User-Agent": cls.USER_AGENT})
        try:
            with urllib.request.urlopen(req, timeout=6) as resp:
                raw_text = resp.read().decode("utf-8", errors="ignore").strip()
                # Remove header lines if any
                lines = raw_text.split("\n\n")
                if len(lines) >= 2:
                    return lines[-1].strip()
                return raw_text
        except Exception:
            return ""

    @classmethod
    def lookup_doi(cls, doi: str) -> Dict[str, Any]:
        """Fetches metadata from Crossref REST API."""
        doi_clean = doi.strip()
        if doi_clean.startswith("http"):
            doi_clean = re.sub(r'https?://[^/]+/', '', doi_clean)

        url = f"https://api.crossref.org/works/{urllib.parse.quote(doi_clean)}"
        req = urllib.request.Request(url, headers={"User-Agent": cls.USER_AGENT})
        
        try:
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                msg = data.get("message", {})
                
                title = (msg.get("title") or [""])[0]
                journals = msg.get("container-title") or [""]
                journal = journals[0] if journals else ""
                
                authors = []
                for a in msg.get("author", []):
                    given = a.get("given", "")
                    family = a.get("family", "")
                    authors.append(f"{family} {given[:1]}".strip() if family else given)

                year = ""
                created = msg.get("published-print") or msg.get("published-online") or msg.get("created")
                if created and "date-parts" in created and created["date-parts"]:
                    year = str(created["date-parts"][0][0])

                abstract = msg.get("abstract", "")
                if abstract:
                    # Clean JATS tags
                    abstract = re.sub(r'<[^>]+>', '', abstract).strip()

                return {
                    "source": "Crossref",
                    "doi": doi_clean,
                    "title": title,
                    "authors": authors,
                    "journal": journal,
                    "year": year,
                    "volume": msg.get("volume", ""),
                    "issue": msg.get("issue", ""),
                    "pages": msg.get("page", ""),
                    "abstract": abstract
                }
        except Exception as e:
            return {"error": f"Crossref lookup failed: {str(e)}"}

    @classmethod
    def search_pubmed(cls, query: str, max_results: int = 5) -> List[Dict[str, Any]]:
        """Searches PubMed by keyword or topic and returns top hits."""
        encoded_q = urllib.parse.quote(query.strip())
        search_url = f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&term={encoded_q}&retmax={max_results}&retmode=json"
        req = urllib.request.Request(search_url, headers={"User-Agent": cls.USER_AGENT})
        
        try:
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                id_list = data.get("esearchresult", {}).get("idlist", [])
                
                results = []
                for pmid in id_list:
                    item = cls.lookup_pmid(pmid)
                    if "error" not in item:
                        results.append(item)
                return results
        except Exception as e:
            return [{"error": f"Search failed: {str(e)}"}]
