# Legal Grammar & Syntactic Corpus Explorer

Interactive web interface and complete dataset for the grammatical and syntactic analysis of **200 court judgments** (50 from each of 4 court categories: **Civil**, **Criminal**, **Family**, and **Peshawar High Court judgments**), totaling **345,424 words** and **15,829 sentences**.

## Features
- **Overview & Charts**: Corpus-wide KPIs, cross-category grammatical comparison table, interactive charts, and 11 publication-grade (300 DPI) figures.
- **4 Folders & Cases Browser**: Browse all 4 court categories and 50 judgments per folder; click any judgment to open the **Sentence-by-Sentence Annotated Reader** with highlighted clauses and passives.
- **Clause & Passive Provenance Explorer**: Search all **9,345 extracted clauses** (subordinate, embedded relative, embedded complement, embedded non-finite) and **8,961 passive constructions**; inspect exact sentence provenance and surrounding context (`Sentence N-1`, `N`, `N+1`), or jump directly to the source judgment.
- **Methodology & Regex Reference**: Plain-language documentation of libraries (`NLTK`, `re`, `collections`, `random`, `pandas`, `NumPy`, `Matplotlib`, `openpyxl`, `python-docx`), step-by-step workflow, and regular expressions.
- **Documents & Downloads**: Direct downloads for `.docx`, `.html`, `.md`, `.xlsx`, `.csv`, `analysis_50_cases.py`, and all 200 sampled `.txt` judgment files.

## Repository Structure
- `index.html`, `styles.css`, `app.js` — Interactive static web application
- `web_data/` — Pre-compiled JSON datasets for instant client-side exploration
- `corpus_texts/` — All 200 sampled plain-text court judgments organized by category
- `Grammar_Analysis_50_Cases/` — Complete reports (`.docx`, `.html`, `.md`), Excel/CSV datasets, and 35 publication figures
- `analysis_50_cases.py` — Reproducible Python NLP & regex pipeline
