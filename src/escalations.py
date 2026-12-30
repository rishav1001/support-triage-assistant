import json
from pathlib import Path


class EscalationSystem:
    """Stands in for a real ticketing system. Stores escalations in a file."""

    def __init__(self, path):
        self.path = Path(path)

    def all(self):
        if not self.path.exists():
            return []
        return json.loads(self.path.read_text(encoding="utf-8"))

    def create(self, ticket_id, reason, key=None, lose_response=False):
        records = self.all()
        record = next((r for r in records if key and r["key"] == key), None)
        if record is None:  # only save if this key is new
            record = {"ticket_id": ticket_id, "reason": reason, "key": key}
            records.append(record)
            self.path.write_text(json.dumps(records, indent=2), encoding="utf-8")
        if lose_response:  # simulate: saved, but the caller never hears back
            raise TimeoutError("no response")
        return record


def escalate(system, ticket_id, reason, lose_first_response=False, attempts=3):
    key = f"escalation-{ticket_id}"  # the same ticket always gets the same key
    for attempt in range(attempts):
        try:
            lose = lose_first_response and attempt == 0
            return system.create(ticket_id, reason, key, lose_response=lose)
        except TimeoutError:
            if attempt == attempts - 1:
                raise