import argparse
import os
from pathlib import Path

from watch_agent.core import Catalog, Store


def main():
    parser = argparse.ArgumentParser(description="Conversational group watch adviser")
    parser.add_argument("--group", default="friends", help="Separate memory by group (default: friends)")
    parser.add_argument("--session", default="tonight", help="Conversation ID; use a new ID for a new watch night")
    args = parser.parse_args()
    if not os.getenv("OPENAI_API_KEY"):
        parser.error("Set OPENAI_API_KEY in your environment before starting.")
    from agent import run_chat
    catalog = Catalog(Path(__file__).parent / "watch_agent" / "demo_catalog.json")
    run_chat(Store("watch_agent.sqlite3"), catalog, args.group, f"{args.group}:{args.session}")


if __name__ == "__main__":
    main()
