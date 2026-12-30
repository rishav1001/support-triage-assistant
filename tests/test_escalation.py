import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from escalations import EscalationSystem, escalate

with tempfile.TemporaryDirectory() as folder:
    # Without a key, retrying after a timeout creates a duplicate
    naive = EscalationSystem(Path(folder) / "naive.json")
    try:
        naive.create("T001", "refund", lose_response=True)
    except TimeoutError:
        naive.create("T001", "refund")
    print("Without key:", len(naive.all()), "escalations")
    assert len(naive.all()) == 2

    # With a key, the retry returns the one already saved
    safe = EscalationSystem(Path(folder) / "safe.json")
    escalate(safe, "T001", "refund", lose_first_response=True)
    print("With key:", len(safe.all()), "escalation")
    assert len(safe.all()) == 1

print("PASS")