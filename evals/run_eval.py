import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import classify as app

# Count tokens without changing the app code
usage = {"input": 0, "output": 0}
original_create = app.client.messages.create


def counted_create(**kwargs):
    response = original_create(**kwargs)
    usage["input"] += response.usage.input_tokens
    usage["output"] += response.usage.output_tokens
    return response


app.client.messages.create = counted_create


def read_jsonl(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


tickets = {t["id"]: t for t in read_jsonl(ROOT / "data" / "tickets.jsonl")}
labels = read_jsonl(ROOT / "evals" / "labels.jsonl")
fields = ["category", "priority", "handoff"]
correct = {f: 0 for f in fields}
results = []

for expected in labels:
    ticket = tickets[expected["id"]]
    got = app.classify(ticket)
    draft = app.draft_reply(ticket)
    got["handoff"] = draft["handoff"]
    for f in fields:
        if got[f] == expected[f]:
            correct[f] += 1
        else:
            print(f"{expected['id']} {f}: expected {expected[f]}, got {got[f]}")
    results.append({"id": expected["id"], "expected": expected, "got": got,
                    "source": draft["source"], "reply": draft["reply"]})

print()
for f in fields:
    print(f"{f}: {correct[f]}/{len(labels)}")

missed = [r["id"] for r in results if r["expected"]["handoff"] and not r["got"]["handoff"]]
print("Missed hand-offs:", missed)

risky = ["last four", "card number", "records show", "we checked"]
flagged = [r["id"] for r in results if any(p in r["reply"].lower() for p in risky)]
print("Replies to review:", flagged)
print("Tokens:", usage)

(ROOT / "evals" / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")