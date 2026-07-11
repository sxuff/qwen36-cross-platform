#!/usr/bin/env python3
"""Generate deterministic retrieval cases that fit a 32K-token runtime context."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
KINDS = [
    ("exact-32k", "What is Project Kestrel's launch code?", "LIME-482", ["d17"]),
    ("distractor-32k", "Which port does the current Amber service use?", "7319", ["d23"]),
    ("multi-hop-32k", "What color badge is used by the team that owns service Nimbus?", "violet", ["d08", "d31"]),
    ("not-present-32k", "What is Project Zephyr's budget?", "UNKNOWN", []),
]


def documents(kind: str) -> list[dict[str, str]]:
    docs = []
    for i in range(40):
        ident = f"d{i:02d}"
        body = (
            f"Archive record {i:02d}. This record discusses routine inventory, maintenance windows, "
            f"and quarterly planning. Reference values {1000+i} and zone-{i%7} are unrelated to user questions. "
        ) * 22
        docs.append({"id": ident, "text": body})
    if kind == "exact-32k":
        docs[17]["text"] = "Project Kestrel's launch code is LIME-482. This supersedes all earlier codes."
    elif kind == "distractor-32k":
        docs[4]["text"] = "Historical Amber service port was 7001; this record is obsolete."
        docs[23]["text"] = "Current deployment record: Amber service uses port 7319."
    elif kind == "multi-hop-32k":
        docs[8]["text"] = "The team that owns service Nimbus is Team Rowan."
        docs[31]["text"] = "Team Rowan uses a violet badge. Team Cedar uses an amber badge."
    return docs


def main() -> None:
    cases = []
    for kind, question, answer, citations in KINDS:
        cases.append(
            {
                "id": kind,
                "documents": documents(kind),
                "question": question,
                "expected": {"answer": answer, "citations": citations},
            }
        )
    output = ROOT / "tasks/retrieval/cases-32k.json"
    output.write_text(json.dumps({"version": 1, "context_label": "32k", "cases": cases}, indent=2) + "\n")


if __name__ == "__main__":
    main()
