# OmniManuscript Studio (OMS)
> **Active Scientific Authoring, Evidence Grounding & Citation Audit Engine**  
> *Google AI Challenge 2026 Submission Entry*

---

## 🌟 Executive Summary & Concept

While generic generative AI and tools like **Google NotebookLM** excel at reading, synthesizing, and brainstorming from source documents, **scientific publication requires the exact opposite**:
- Zero tolerance for hallucinated claims or altered numerical metrics.
- Strict compliance with journal standards (AMA Manual of Style 11th ed., TRIPOD, CONSORT).
- Traceable, tamper-proof audit trails for peer-review defense.

**OmniManuscript Studio (OMS)** is an active manuscript copilot and verification engine. It sits between researchers and academic publishers, continuously fact-checking written claims against primary literature abstracts, enforcing citation sequencing, and detecting ungrounded statements using **Google Gemini 1.5**.

---

## 🔬 Core Capabilities

### 1. Bidirectional Claim-to-Citation Grounding (Fact-Checking)
- Automatically isolates sentences with reference brackets (e.g., `Smith et al. [2] claimed a 30-day failure rate of 25.0%`).
- Cross-references the claim against the primary study abstract in the library.
- Flags **Numerical Discrepancies** (e.g., source actually reported 60-day failure rate of 12.1%!) and generates evidence-grounded revisions in 1 click.

### 2. Automated Citation Renumbering (AMA / Vancouver Style)
- Reorganizes references dynamically into true sequential order `[1, 2, 3...]` upon first appearance in the manuscript.
- Updates all text brackets and synchronizes the bibliography library instantly.

### 3. Unsupported Empirical Claim Detection
- Highlights clinical or quantitative assertions that lack citation anchors or empirical backing before journal submission.

### 4. Zero-Trust BYOK Architecture
- Users supply their own Gemini API key, stored exclusively in the browser (`localStorage`).
- Sensitive patient health data and proprietary algorithms never leave the local environment.

---

## 🚀 Quickstart & Local Execution

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Run Application
```bash
python3 -m app.main
```
Open [http://localhost:5055](http://localhost:5055) in your web browser.

*(Default credentials if authentication is enabled: `admin` / `oms2026` or `reviewer` / `demo2026`)*

---

## ☁️ Cloud Run Deployment (1-Command)

```bash
gcloud run deploy omni-manuscript-studio \
  --source . \
  --platform managed \
  --region asia-northeast1 \
  --allow-unauthenticated
```

---

## 🏗️ Architecture

```text
google ai challenge/
├── app/
│   ├── main.py                     # Application factory & WSGI entry
│   ├── routes/
│   │   ├── manuscript.py           # Manuscript section CRUD & storage
│   │   ├── citation.py             # Grounding engine & renumbering
│   │   ├── gemini.py               # Gemini 1.5 Flash / Pro REST integration
│   │   └── audit.py                # Activity & audit log
│   ├── services/
│   │   ├── citation_checker.py     # Parser & Vancouver rule auditor
│   │   └── gemini_service.py       # Grounding prompt & academic polish
│   ├── static/                     # CSS & Client-side controller
│   └── templates/                  # Single-page application HTML
├── data/
│   ├── sample_manuscript.json      # Benchmark test paper
│   ├── guidelines/                 # TRIPOD & AMA checklists
│   └── references/                 # Structured bibliographic library
├── config.py                       # Runtime settings
├── Dockerfile                      # Production container image
└── requirements.txt
```
