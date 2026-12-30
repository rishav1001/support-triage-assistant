import json
from pathlib import Path

import anthropic
from dotenv import load_dotenv

load_dotenv()
client = anthropic.Anthropic()

ROOT = Path(__file__).resolve().parent.parent
RULES = (ROOT / "triage_rules.md").read_text(encoding="utf-8")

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


lines = (ROOT / "data" / "tickets.jsonl").read_text(encoding="utf-8").splitlines()
for line in lines:
    if line.strip():
        ticket = json.loads(line)
        print(ticket["id"], classify(ticket))