"""CLI: python -m companion_brain scenarios/cliff_edge.json --mock"""
from __future__ import annotations

import argparse
import json
import sys

from .brain import CompanionBrain
from .events import EventError, load_scenario
from .grok_client import GrokClient, GrokError
from .mock_client import MockClient


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="companion_brain",
                                description="Run world-event scenarios through the companion brain (Layer 2).")
    p.add_argument("scenario", nargs="+", help="scenario JSON file(s)")
    p.add_argument("--mock", action="store_true", help="no API calls; use the offline mock (not a model)")
    p.add_argument("--lang", default="en", choices=["en", "ru"], help="language of the companion's lines")
    p.add_argument("--model", default=None, help="xAI model (default: $XAI_MODEL or grok-4.7)")
    p.add_argument("--json", action="store_true", help="print decisions as JSON lines")
    args = p.parse_args(argv)

    try:
        client = MockClient(args.lang) if args.mock else GrokClient(model=args.model)
    except GrokError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2

    if args.mock and not args.json:
        print("# MOCK MODE: lines below come from a fixed offline table, NOT from Grok.")
    for path in args.scenario:
        try:
            scenario = load_scenario(path)
        except (EventError, OSError, json.JSONDecodeError) as e:
            print(f"error: cannot load {path}: {e}", file=sys.stderr)
            return 2
        brain = CompanionBrain(client, lang=args.lang)  # fresh state per scenario
        if not args.json:
            print(f"\n== {scenario.name}: {scenario.description}")
        for d in brain.run(scenario.events):
            if args.json:
                print(json.dumps(d.to_dict(), ensure_ascii=False))
                continue
            ev = f"{d.event['type']}:{d.event['id']}"
            if d.speak:
                u = d.utterance
                extra = f" [{d.reason}]" if d.reason else ""
                print(f"[t={d.t:6.1f}s] {ev:<48} SAY ({d.source}, score {d.score:.2f}){extra}\n"
                      f"             \"{u.text}\"  emotion={u.emotion} gesture={u.gesture} look_at={u.look_at}")
            else:
                print(f"[t={d.t:6.1f}s] {ev:<48} silent: {d.reason}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
