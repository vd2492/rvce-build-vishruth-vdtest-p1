"""Decides the next action for each shipment. Rule numbers refer to ASSUMPTIONS.md."""

import csv
import math
from datetime import datetime
from pathlib import Path

DATA_FILE = Path(__file__).resolve().parent / "p1_delivery_attempts.csv"

RETRY = "Retry tomorrow"
RETURN = "Return to seller"
ESCALATE = "Escalate to support"

REASON_TEXT = {
    "CUSTOMER_UNREACHABLE": "customer unreachable",
    "ADDRESS_ISSUE": "address issue",
    "REFUSED": "refused",
    "DAMAGED": "damaged",
    "DELIVERED": "delivered",
}
MAX_ATTEMPTS = 3  # rule 4
STALE_DAYS = 2  # rule 12


def normalise(outcome):
    # Rules 6 and 7
    return outcome.strip().upper().replace(" ", "_")


def parse_when(text):
    try:
        return datetime.strptime(text.strip(), "%Y-%m-%d %H:%M")
    except ValueError:
        return None  # rule 16


def parse_amount(text):
    """The amount as a number, or None if it is blank or not a valid amount."""
    try:
        amount = float(text)
    except ValueError:
        return None
    return amount if math.isfinite(amount) and amount >= 0 else None


def load_attempts(path=DATA_FILE):
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    attempts, seen = [], set()
    for row in rows:
        # a short or long line must not stop the page from loading
        row = {name: value or "" for name, value in row.items() if name is not None}
        key = tuple(row.values())
        if key in seen:  # rule 10
            continue
        seen.add(key)
        row["when"] = parse_when(row["attempted_at"])
        row["code"] = normalise(row["outcome"])
        attempts.append(row)
    return attempts


def day(when):
    return f"{when.day} {when:%b}"


def has_conflict(codes):
    """Rule 3: a refused or delivered record followed by a different outcome."""
    return any(
        code in ("REFUSED", "DELIVERED") and any(later != code for later in codes[i + 1 :])
        for i, code in enumerate(codes)
    )


def decide(history):
    """Returns (action, reason, flagged) for attempts in time order."""
    codes = [a["code"] for a in history]
    latest, count = history[-1], len(history)
    story = ", then ".join(
        f"{REASON_TEXT.get(a['code'], a['code'])} on {day(a['when'])}" for a in history
    )

    if has_conflict(codes):
        return ESCALATE, f"Records conflict: {story}", True
    unknown = [c for c in codes if c not in REASON_TEXT]
    if unknown:  # rule 7
        return ESCALATE, f"Unrecognised outcome {unknown[-1]} on {day(latest['when'])}", True
    if "DAMAGED" in codes:  # rule 15
        return ESCALATE, f"Parcel damaged: {story}", False

    code = latest["code"]
    last = f"last on {day(latest['when'])}"
    if code == "REFUSED":  # given rule
        return RETURN, f"Customer refused the parcel, {last}", False
    if code == "ADDRESS_ISSUE":  # rule 5
        return ESCALATE, f"Address issue on attempt {count}, {last}", False
    if count >= MAX_ATTEMPTS:  # rules 4 and 11
        return RETURN, f"Customer unreachable, {count} failed attempts (limit {MAX_ATTEMPTS}), {last}", False
    return RETRY, f"Customer unreachable, attempt {count} of {MAX_ATTEMPTS}, {last}", False


def notes_for(history, action, newest):
    notes = []
    latest = history[-1]
    if any(a["outcome"] != a["code"] for a in history):  # rule 6
        notes.append("outcome text was corrected")
    if action == RETRY and (newest.date() - latest["when"].date()).days >= STALE_DAYS:
        notes.append(f"no attempt since {day(latest['when'])}")  # rule 12
    if len({(a["payment_mode"], a["cod_amount"]) for a in history}) > 1:  # rule 13
        notes.append("payment details changed, verify before collecting")
    if latest["payment_mode"] == "COD":
        amount = parse_amount(latest["cod_amount"])
        if amount is None:  # rule 16
            notes.append("COD amount is invalid, verify")
        elif amount == 0:  # rule 14
            notes.append("COD amount is 0, verify")
    cities = {a["hub"].split("-")[0] for a in history if a["hub"].strip()}
    if len(cities) > 1:  # rule 9
        notes.append("attempts logged in more than one city")
    return notes


def triage(path=DATA_FILE):
    """One result per shipment that is not delivered, sorted by shipment ID."""
    attempts = load_attempts(path)
    newest = max((a["when"] for a in attempts if a["when"]), default=None)
    shipments = {}
    for attempt in attempts:
        shipments.setdefault(attempt["shipment_id"], []).append(attempt)

    results = []
    for shipment_id, history in sorted(shipments.items()):
        unreadable = [a["attempted_at"] for a in history if a["when"] is None]
        # rule 1; rows with unreadable dates go first, so a readable one counts as latest
        history.sort(key=lambda a: a["when"] or datetime.min)
        latest = history[-1]
        if unreadable:  # rule 16: the order is unknown, so even "delivered" is not trusted
            action, reason, flagged = ESCALATE, f"Unreadable attempt date '{unreadable[0]}'", True
        elif latest["code"] == "DELIVERED":  # rule 2
            continue
        else:
            action, reason, flagged = decide(history)
        results.append(
            {
                "shipment_id": shipment_id,
                "hub": latest["hub"].strip() or "Unknown",  # rules 8 and 9
                "action": action,
                "reason": reason,
                "flagged": flagged,
                "notes": notes_for(history, action, newest),
            }
        )
    return results
