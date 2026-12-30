import json
from pathlib import Path

import anthropic
from dotenv import load_dotenv
from escalations import EscalationSystem, escalate

load_dotenv()
client = anthropic.Anthropic()

ROOT = Path(__file__).resolve().parent.parent
RULES = (ROOT / "triage_rules.md").read_text(encoding="utf-8")
ESCALATIONS = EscalationSystem(ROOT / "escalations.json")

# The model's answer must match this shape
SCHEMA = {
    "type": "object",
    "properties": {
        "category": {
            "type": "string",
            "enum": ["billing", "login", "time_entries", "export", "feature_request"],
        },
        "priority": {"type": "string", "enum": ["P1", "P2", "P3"]},
    },
    "required": ["category", "priority"],
    "additionalProperties": False,
}


def classify(ticket):
    response = client.messages.create(
        model="claude-haiku-5-5",
        max_tokens=1000,
        system=RULES,
        messages=[{
            "role": "user",
            "content": f"Subject: {ticket['subject']}\n\n{ticket['body']}",
        }],
        output_config={"format": {"type": "json_schema", "schema": SCHEMA}},
    )
    if response.stop_reason != "end_turn":
        raise RuntimeError(f"No usable answer: {response.stop_reason}")
    text = "".join(b.text for b in response.content if b.type == "text")
    return json.loads(text)

DOCS = {p.name: p.read_text(encoding="utf-8") for p in (ROOT / "docs").glob("*.md")}
ARTICLES = "\n\n".join(f"### {name}\n{text}" for name, text in DOCS.items())

REPLY_SCHEMA = {
    "type": "object",
    "properties": {
        "source": {"type": "string", "enum": list(DOCS) + ["none"]},
        "handoff": {"type": "boolean"},
        "handoff_reason": {"type": "string"},
        "reply": {"type": "string"},
    },
    "required": ["source", "handoff", "handoff_reason", "reply"],
    "additionalProperties": False,
}

REPLY_INSTRUCTIONS = """
Draft a short reply to the customer using only the help articles below.
Set source to the article you used, or "none" if no article answers the ticket.
Never promise a refund or an account change.
If handing off, say a team member will follow up, and ask for any detail they need.
Leave handoff_reason empty if handoff is false.
Never ask for passwords or any card details.
You cannot see accounts or records. Never say or imply that you checked them.
"""


def draft_reply(ticket):
    response = client.messages.create(
        model="claude-haiku-5-5",
        max_tokens=2000,
        system=f"{RULES}\n{REPLY_INSTRUCTIONS}\n{ARTICLES}",
        messages=[{
            "role": "user",
            "content": f"Subject: {ticket['subject']}\n\n{ticket['body']}",
        }],
        output_config={"format": {"type": "json_schema", "schema": REPLY_SCHEMA}},
    )
    if response.stop_reason != "end_turn":
        raise RuntimeError(f"No usable answer: {response.stop_reason}")
    result = json.loads("".join(b.text for b in response.content if b.type == "text"))
    if result["source"] == "none":
        result["handoff"] = True  # enforced in code, not left to the model
    return result

if __name__ == "__main__":
    lines = (ROOT / "data" / "tickets.jsonl").read_text(encoding="utf-8").splitlines()
    for line in lines:
        if line.strip():
            ticket = json.loads(line)
            label = classify(ticket)
            draft = draft_reply(ticket)
            print(f"\n{ticket['id']} {label['category']} {label['priority']}")
            print(f"Hand off: {draft['handoff']} {draft['handoff_reason']}")
            print(f"Source: {draft['source']}")
            if draft["handoff"]:
                escalate(ESCALATIONS, ticket["id"], draft["handoff_reason"])
                print("Escalation recorded")
            print(draft["reply"])