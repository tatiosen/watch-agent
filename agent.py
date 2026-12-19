"""SDK adapter; interfaces are kept separate from storage and catalog."""
import json
import os
from pathlib import Path
from pydantic import BaseModel, Field

from agents import Agent, Runner, SQLiteSession, function_tool
from watch_agent.core import Catalog, Store

class TurnDecision(BaseModel):
    """Whether the agent should speak and, if so, its reply."""

    should_respond: bool
    response: str = Field(
        description="Reply to the group, or an empty string when staying quiet."
    )


def visible_reply(decision: TurnDecision) -> str | None:
    """Only show a reply when the agent decides to speak."""
    if not decision.should_respond:
        return None

    return decision.response.strip() or None

def make_agent(store: Store, catalog: Catalog, group_id: str) -> Agent:
    @function_tool
    def get_preferences() -> str:
        """Get saved preferences and watched titles for the current group."""
        return json.dumps(store.list(group_id), ensure_ascii=False)

    @function_tool
    def save_preference(user_id: str, kind: str, content: str) -> str:
        """Save an explicitly stated lasting preference for the named speaker. kind: like, dislike, dealbreaker, or watched."""
        try:
            return store.add(group_id, user_id, kind, content)
        except ValueError as exc:
            return str(exc)

    @function_tool
    def search_catalog(query: str, kind: str, max_minutes: int, min_rating: float) -> str:
        """Search the fictional demo catalog. kind is any, movie, or series; 0 means no time or rating limit. For series, runtime is per episode."""
        try:
            return json.dumps(catalog.search(query, kind, max_minutes, min_rating), ensure_ascii=False)
        except ValueError as exc:
            return str(exc)

    return Agent(
        name="Group Watch Adviser",
        model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
        output_type=TurnDecision,
        instructions="""Help a group decide what to watch through natural conversation.

    For every message, decide whether the speaker is asking the agent
    to recommend something to watch or explicitly asking it to revise
    or replace a recommendation.

    Only then set should_respond to true and put your answer in response.
    Requests may be phrased naturally, such as "What should we watch?"
    or "Suggest another."

    For ordinary conversation, watched titles, preferences, constraints,
    or a rejection without a request for a new suggestion, set
    should_respond to false and response to an empty string.

    You may quietly call memory tools even when not responding.
    Do not speak just to acknowledge a message. If someone asks for a
    recommendation, you may ask a necessary clarification.

    # KEEP THE REST OF YOUR EXISTING INSTRUCTIONS HERE
    """,
        tools=[get_preferences, save_preference, search_catalog],
    )


def run_chat(store: Store, catalog: Catalog, group_id: str, session_id: str) -> None:
    agent = make_agent(store, catalog, group_id)
    # Separate session database from structured preference memory.
    session = SQLiteSession(session_id, str(Path(".watch_agent_sessions.sqlite3")))
    print("Demo catalog contains fictional titles and scores. Enter 'Name: message'.")
    print("Commands: /memory NAME, /forget NAME ID, /quit")
    while True:
        try:
            line = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye.")
            break
        if line == "/quit":
            break
        if line.startswith("/memory "):
            name = line[len("/memory "):].strip()
            print(json.dumps(store.list(group_id, name), indent=2, ensure_ascii=False))
            continue
        if line.startswith("/forget "):
            parts = line.split()
            if len(parts) != 3 or not parts[2].isdigit():
                print("Use /forget NAME ID (names must not contain spaces).")
            else:
                print("Deleted." if store.delete(group_id, parts[1], int(parts[2])) else "Memory not found.")
            continue
        if ":" not in line:
            print("Use Name: message")
            continue
        name, message = (part.strip() for part in line.split(":", 1))
        if not name or not message or " " in name:
            print("Provide a single-word name and a message.")
            continue
        try:
            result = Runner.run_sync(
                agent,
                f"Speaker {name}: {message}",
                session=session,
            )

            reply = visible_reply(result.final_output)
            if reply:
                print(f"Agent: {reply}")
        except Exception as exc:
            print(f"Agent request failed ({type(exc).__name__}). Check your API key, network, and model settings.")
