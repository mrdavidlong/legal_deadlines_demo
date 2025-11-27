"""
app/extract.py

Handles document ingestion and structured field extraction for the Legal Deadline System.
Supports both:
  1. Real OpenAI-powered extraction (if OPENAI_API_KEY is set)
  2. Mock extractor fallback for offline/demo mode

Output Schema:
{
  "trigger_event": "service_of_motion",
  "service_method": "mail",
  "doc_type": "order",
  "candidates": [
    {
      "kind": "service_date",
      "date_raw": "February 10, 2025",
      "date_iso": "2025-02-10",
      "evidence_text": "served by mail on February 10, 2025"
    }
  ],
  "schema_valid": true
}
"""

import os, re, json, logging
from datetime import datetime
from typing import Optional, List, Dict

logger = logging.getLogger(__name__)

# -------------------------------------------------------------------------
# Utility: normalize natural-language dates to ISO format
# -------------------------------------------------------------------------
def normalize_date(s: str) -> Optional[str]:
    for fmt in ("%B %d, %Y", "%Y-%m-%d", "%m/%d/%Y", "%m/%d/%y"):
        try:
            return datetime.strptime(s, fmt).date().isoformat()
        except Exception:
            pass
    return None


# -------------------------------------------------------------------------
# MOCK EXTRACTOR (fallback)
# -------------------------------------------------------------------------
def mock_llm_extract(document: str) -> Dict:
    """Rule-based mock extractor for offline mode."""
    lower = document.lower()

    trigger_event = None
    if "served" in lower and "motion" in lower:
        trigger_event = "service_of_motion"
    elif "order" in lower and "entered" in lower:
        trigger_event = "order_entered"
    elif "hearing" in lower and ("set" in lower or "scheduled" in lower):
        trigger_event = "hearing_set"
    else:
        trigger_event = "unknown"

    service_method = "unknown"
    if "served by mail" in lower:
        service_method = "mail"
    elif "served via cm/ecf" in lower or "nef" in lower:
        service_method = "electronic"
    elif "personal service" in lower or "personally served" in lower:
        service_method = "personal"

    doc_type = "unknown"
    for t in ["motion", "order", "notice", "judgment", "complaint"]:
        if t in lower:
            doc_type = t
            break

    DATE_PATTERNS = [
        r"([Jj]anuary|[Ff]ebruary|[Mm]arch|[Aa]pril|[Mm]ay|[Jj]une|[Jj]uly|[Aa]ugust|[Ss]eptember|[Oo]ctober|[Nn]ovember|[Dd]ecember)\s+\d{1,2},\s+\d{4}",
        r"\d{4}-\d{2}-\d{2}",
        r"\d{1,2}/\d{1,2}/\d{2,4}"
    ]

    candidates = []
    for pat in DATE_PATTERNS:
        for m in re.finditer(pat, document):
            raw = m.group(0)
            iso = normalize_date(raw)
            around = document[max(0, m.start()-40): m.end()+40]
            kind = "service_date" if "serv" in around.lower() else "other_date"
            candidates.append({
                "kind": kind,
                "date_raw": raw,
                "date_iso": iso,
                "span": [m.start(), m.end()],
                "evidence_text": around.strip()
            })

    return {
        "trigger_event": trigger_event,
        "service_method": service_method,
        "doc_type": doc_type,
        "candidates": candidates,
        "schema_valid": True
    }


# -------------------------------------------------------------------------
# REAL LLM EXTRACTOR (OpenAI)
# -------------------------------------------------------------------------
def extract_with_llm(document: str) -> Dict:
    """Use OpenAI model to extract structured fields from a legal document."""
    from openai import OpenAI

    client = OpenAI()
    model_name = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    prompt = f"""
You are a legal AI assistant. Read the document below and extract key metadata in strict JSON.

Document:
\"\"\"{document[:4000]}\"\"\"

Return JSON like:
{{
  "trigger_event": "service_of_motion",
  "service_method": "mail",
  "doc_type": "order",
  "candidates": [
    {{
      "kind": "service_date",
      "date_raw": "February 10, 2025",
      "date_iso": "2025-02-10",
      "evidence_text": "served by mail on February 10, 2025"
    }}
  ]
}}
"""

    response = client.chat.completions.create(
        model=model_name,
        temperature=1,
        messages=[
            {"role": "system", "content": "You extract structured metadata from legal documents."},
            {"role": "user", "content": prompt}
        ],
        response_format={"type": "json_object"}  # ensures valid JSON
    )

    raw = response.choices[0].message.content
    try:
        data = json.loads(raw)
    except Exception as e:
        logger.warning(f"Failed to parse LLM JSON: {e}")
        data = {"trigger_event": "unknown", "service_method": "unknown", "doc_type": "unknown", "candidates": []}

    # normalize any raw dates
    for c in data.get("candidates", []):
        if "date_raw" in c:
            c["date_iso"] = c.get("date_iso") or normalize_date(c["date_raw"])

    data["schema_valid"] = True
    return data


# -------------------------------------------------------------------------
# AUTO-SELECTION: choose real LLM or mock
# -------------------------------------------------------------------------
def get_extractor():
    """Return the right extractor function depending on env."""
    if os.getenv("OPENAI_API_KEY"):
        try:
            _ = __import__("openai")
            logger.info("Using OpenAI extractor.")
            return extract_with_llm
        except Exception as e:
            logger.warning(f"OpenAI import failed ({e}), using mock extractor.")
            return mock_llm_extract
    else:
        logger.info("OPENAI_API_KEY not set; using mock extractor.")
        return mock_llm_extract
