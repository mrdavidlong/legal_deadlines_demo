"""
app/rag.py
Retrieval-Augmented Generation (RAG) layer mock.

- For demo: returns static citation text.
- In production: would query a search index (OpenSearch, Bedrock Knowledge Base,
  or a vector store) and optionally summarize retrieved content via LLM.
"""

import os
import json

# Mock database of legal rule text
RULE_TEXT_DB = {
    "FRCP 6(d)": "Federal Rule of Civil Procedure 6(d): When service is made by mail, add 3 days to the prescribed period.",
    "W.D. Wash. LCR 7(b)": "Western District of Washington Local Civil Rule 7(b): Responses to motions must be filed within 10 days after service of the motion.",
    "Judge Smith Standing Order (2024)": "Judge Smith’s Standing Order (2024) modifies motion deadlines: responses due within 10 days of service, unless otherwise ordered."
}

def fetch_citations(citations: list[str]) -> dict:
    """
    For each citation key, return the full rule text and a short summary.
    In a real RAG pipeline, this would:
      1. Search an index or embedding store for the citation or rule number.
      2. Optionally use an LLM to generate a concise explanation.
    """
    results = {}

    for c in citations:
        text = RULE_TEXT_DB.get(c, f"No text available for {c}.")
        results[c] = {
            "text": text,
            "summary": summarize_rule_text(text)
        }

    return results


def summarize_rule_text(text: str) -> str:
    """
    Summarize rule text. Uses OpenAI if available, otherwise simple heuristic.
    """
    key = os.getenv("OPENAI_API_KEY")
    model_name = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    if not key:
        # Offline deterministic fallback
        return text.split(":")[0] + "..." if ":" in text else text[:100] + "..."

    try:
        from openai import OpenAI
        client = OpenAI()
        resp = client.chat.completions.create(
            model=model_name,
            temperature=1,
            messages=[
                {"role": "system", "content": "Summarize the following legal rule for a case management system."},
                {"role": "user", "content": text}
            ]
        )
        return resp.choices[0].message.content.strip()
    except Exception:
        return text[:100] + "..."