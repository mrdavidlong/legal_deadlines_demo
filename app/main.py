import os
import json
from datetime import datetime
from pathlib import Path

from app.extract import get_extractor
from app.rules import compute_deadline, build_jurisdiction_path
from app.rag import fetch_citations

# Load sample doc
SAMPLE_DOC = (Path(__file__).parent.parent / "sample_docs" / "sample1.txt").read_text()

def choose_best_service_date(candidates):
    """
    Pick a single service_date candidate with ISO date, preferring earliest span.
    """
    svc = [c for c in candidates if c.get("kind") == "service_date" and c.get("date_iso")]
    if not svc:
        return None, None
    svc.sort(key=lambda c: c.get("span", [0])[0] if c.get("span") else 0)
    chosen = svc[0]
    return chosen["date_iso"], chosen

def run_demo():
    # Select extractor (LLM if key/pkg present, otherwise mock)
    extract_doc = get_extractor()
    if os.getenv("OPENAI_API_KEY"):
        print("✅ Using OpenAI LLM extractor.")
    else:
        print("⚙️  Using mock extractor (no OPENAI_API_KEY).")

    # 1) Extract structured fields
    extract = extract_doc(SAMPLE_DOC)

    # 2) Determine event date
    event_date_iso, evidence = choose_best_service_date(extract.get("candidates", []))
    if not event_date_iso:
        raise SystemExit("No service date found in candidates.")

    event_date = datetime.fromisoformat(event_date_iso).date()
    trigger = extract.get("trigger_event", "unknown")
    doc_type = extract.get("doc_type", "unknown")
    service_method = extract.get("service_method", "unknown")

    # 3) Compute deadline
    matter_court_id = "us-federal-wdwa"
    judge_id = "J-WDWA-SMITH"  # set to None to see local rule (rank 90) win over federal (rank 60)

    result = compute_deadline(
        event_date=event_date,
        court_id=matter_court_id,
        trigger_event=trigger,
        doc_type=doc_type,
        service_method=service_method,
        judge_id=judge_id
    )

    # 4) Attach extraction & citations
    result["extraction"] = {
        "trigger_event": trigger,
        "service_method": service_method,
        "event_date": event_date_iso,
        "evidence_excerpt": evidence.get("evidence_text") if evidence else None
    }
    result["jurisdiction_path"] = build_jurisdiction_path(matter_court_id)
    result["citations_fulltext"] = fetch_citations(result["citations"])

    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    run_demo()
