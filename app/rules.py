
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import Dict, Any, List, Optional, Tuple

COURT_PARENT = {
    "us-federal": None,
    "us-federal-wdwa": "us-federal",
    "us-federal-wdwa-judge-smith": "us-federal-wdwa",
}

COURT_TZ = {
    "us-federal": "America/New_York",
    "us-federal-wdwa": "America/Los_Angeles",
    "us-federal-wdwa-judge-smith": "America/Los_Angeles",
}

HOLIDAYS = {
    ("us-federal", date(2025, 2, 17)): "Presidents Day",
    ("us-federal-wdwa", date(2025, 2, 17)): "Presidents Day",
    ("us-federal-wdwa-judge-smith", date(2025, 2, 17)): "Presidents Day",
}

@dataclass
class RuleDef:
    # ──────────────────────────────────────────────────────────────
    # 🔹 Basic Identification
    # ──────────────────────────────────────────────────────────────

    rule_id: str
    """A unique, stable identifier for this rule.
    Example: "wdwa_smith_resp10" or "frcp6_resp14"
    """

    court_id: str
    """The jurisdiction or court scope where the rule applies.
    Follows hierarchical IDs (e.g., "us-federal-wdwa-judge-smith").
    Used to build the jurisdiction path and resolve depth.
    Example: "us-federal-wdwa"
    """

    trigger_event: str
    """The procedural event that activates this rule.
    Maps to extracted 'trigger_event' from documents.
    Example: "service_of_motion", "order_entered", "judgment_entered"
    """

    doc_type_filter: List[str]
    """Optional list of document types this rule applies to.
    If empty, rule applies to all docs with the same trigger event.
    Example: ["order", "notice"]
    """

    # ──────────────────────────────────────────────────────────────
    # 🔹 Authority and Applicability
    # ──────────────────────────────────────────────────────────────

    specificity_rank: int
    """Numeric weight of rule authority.
    Higher = more specific and higher precedence.
    Example: 60 (Federal Rule), 90 (Local Rule), 100 (Standing Order)
    """

    effective_start: date
    """Date when this rule became effective.
    Used for historical or version-based rule lookup.
    Example: date(2024, 6, 1)
    """

    effective_end: Optional[date]
    """Date when the rule expired (if any). None = still active.
    Example: None or date(2025, 12, 31)
    """

    # ──────────────────────────────────────────────────────────────
    # 🔹 Core Deadline Logic
    # ──────────────────────────────────────────────────────────────

    offset_days: int
    """Base number of days after the event to compute the deadline.
    Example: 14 (response due 14 days after service)
    """

    offset_business: bool
    """If True, count only business days (skip weekends/holidays).
    If False, count all calendar days.
    Example: True
    """

    include_day_of_event: bool
    """If True, include the event date in counting; otherwise start from the next day.
    Example: False (FRCP 6(a)(1) excludes day of event)
    """

    end_of_day_time: time
    """Time of day when the filing or response is due.
    Used to form a full datetime deadline.
    Example: time(16, 30, 0) → 4:30 PM
    """

    # ──────────────────────────────────────────────────────────────
    # 🔹 Service-Specific Add-ons
    # ──────────────────────────────────────────────────────────────

    add_if_service_method: Dict[str, int]
    """Additional days added depending on service method.
    Example: {"mail": 3, "electronic": 0, "personal": 0}
    """

    stop_on_stay: bool
    """If True, suspend deadline computation when a case stay is in effect.
    Used for pause/resume behavior.
    Example: False
    """

    # ──────────────────────────────────────────────────────────────
    # 🔹 Governance and Citations
    # ──────────────────────────────────────────────────────────────

    citation_primary: str
    """Primary legal citation for this rule.
    Used for audit trails and explainability.
    Example: "FRCP 6(a)(1)" or "Judge Smith Standing Order (2024)"
    """

    citation_more: List[str]
    """Additional related citations.
    Example: ["FRCP 6(d)", "W.D. Wash. LCR 7(b)"]
    """

    source_ref_id: str
    """Internal reference ID linking to the authoritative source file (PDF, URL, database entry).
    Example: "src-smith-2024" or "src-frcp6"
    """

    # ──────────────────────────────────────────────────────────────
    # 🔹 Operational Metadata
    # ──────────────────────────────────────────────────────────────

    is_active: bool = True
    """Indicates whether this rule is currently active.
    Allows temporary deactivation without deleting record.
    Example: True
    """

RULES: List[RuleDef] = [
    RuleDef(
        rule_id="frcp6_resp14",
        court_id="us-federal",
        trigger_event="service_of_motion",
        doc_type_filter=[],
        specificity_rank=60,
        effective_start=date(2016,12,1),
        effective_end=None,
        offset_days=14,
        offset_business=False,
        include_day_of_event=False,
        end_of_day_time=time(17,0,0),
        add_if_service_method={"mail":3, "electronic":0, "personal":0},
        stop_on_stay=False,
        citation_primary="FRCP 6(a)(1)",
        citation_more=["FRCP 6(d)"],
        source_ref_id="src-frcp6"
    ),
    RuleDef(
        rule_id="wdwa_lcr7_resp14",
        court_id="us-federal-wdwa",
        trigger_event="service_of_motion",
        doc_type_filter=[],
        specificity_rank=90,
        effective_start=date(2023,1,1),
        effective_end=None,
        offset_days=14,
        offset_business=True,
        include_day_of_event=False,
        end_of_day_time=time(17,0,0),
        add_if_service_method={"mail":3, "electronic":0, "personal":0},
        stop_on_stay=False,
        citation_primary="W.D. Wash. LCR 7(b)",
        citation_more=["FRCP 6(d)"],
        source_ref_id="src-wdwa-lcr7"
    ),
    RuleDef(
        rule_id="wdwa_smith_resp10",
        court_id="us-federal-wdwa-judge-smith",
        trigger_event="service_of_motion",
        doc_type_filter=["order","notice"],
        specificity_rank=100,
        effective_start=date(2024,6,1),
        effective_end=None,
        offset_days=10,
        offset_business=True,
        include_day_of_event=False,
        end_of_day_time=time(16,30,0),
        add_if_service_method={"mail":3, "electronic":0, "personal":0},
        stop_on_stay=False,
        citation_primary="Judge Smith Standing Order (2024)",
        citation_more=["W.D. Wash. LCR 7(b)"],
        source_ref_id="src-smith-2024"
    ),
]

def build_jurisdiction_path(leaf_court_id: str) -> List[str]:
    path = []
    cur = leaf_court_id
    while cur is not None:
        path.append(cur)
        cur = COURT_PARENT.get(cur)
    path.reverse()
    return path

def _depth(court_id: str, jurisdiction_path: List[str]) -> int:
    return jurisdiction_path.index(court_id) if court_id in jurisdiction_path else -1

def select_applicable_rule(court_id: str, trigger_event: str, event_date: date, doc_type: str) -> RuleDef:
    path = build_jurisdiction_path(court_id)
    candidates = [
        r for r in RULES
        if r.is_active
        and r.trigger_event == trigger_event
        and (not r.doc_type_filter or doc_type in r.doc_type_filter)
        and r.effective_start <= event_date
        and (r.effective_end is None or r.effective_end >= event_date)
        and _depth(r.court_id, path) >= 0
    ]
    if not candidates:
        raise RuntimeError(f"No rule found for {trigger_event} in path {path}")

    def score(r: RuleDef):
        return (r.specificity_rank, _depth(r.court_id, path), r.effective_start)

    return sorted(candidates, key=score, reverse=True)[0]

def is_business_day(d: date, court_id: str) -> bool:
    if d.weekday() >= 5:
        return False
    if (court_id, d) in HOLIDAYS:
        return False
    return True

def roll_to_business_day(d: date, court_id: str) -> date:
    while not is_business_day(d, court_id):
        d += timedelta(days=1)
    return d

def compute_deadline(event_date: date,
                     court_id: str,
                     trigger_event: str,
                     doc_type: str,
                     service_method: str,
                     judge_id: str = None):
    scope_court = court_id if not judge_id else f"{court_id}-judge-smith"  # demo simplification
    rule = select_applicable_rule(scope_court, trigger_event, event_date, doc_type)

    steps = []
    d = event_date

    if not rule.include_day_of_event:
        d = d + timedelta(days=1)
        steps.append(("exclude_day_of_event", d.isoformat()))

    d = d + timedelta(days=rule.offset_days)
    steps.append(("add_offset_days", rule.offset_days, d.isoformat()))

    addon = rule.add_if_service_method.get(service_method or "", 0)
    if addon:
        d = d + timedelta(days=addon)
        steps.append(("service_method_addon", service_method, addon, d.isoformat()))

    if rule.offset_business:
        d = roll_to_business_day(d, rule.court_id)
        steps.append(("roll_to_business_day", d.isoformat()))

    deadline_dt = datetime.combine(d, rule.end_of_day_time)

    return {
        "deadline_dt": deadline_dt.isoformat(),
        "rule_id": rule.rule_id,
        "citations": [rule.citation_primary] + rule.citation_more,
        "params_used": {
            "offset_days": rule.offset_days,
            "include_day_of_event": rule.include_day_of_event,
            "offset_business": rule.offset_business,
            "end_of_day_time": rule.end_of_day_time.isoformat(),
            "add_if_service_method": rule.add_if_service_method,
        },
        "selection_explain": {
            "court_path": build_jurisdiction_path(scope_court),
            "specificity_rank": rule.specificity_rank,
            "court_id": rule.court_id,
        },
        "steps": steps
    }
