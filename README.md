# Group Watch Adviser

A terminal prototype of a conversational group recommendation agent, built with the OpenAI Agents SDK. A future Telegram interface can reuse its agent and storage.

**The bundled catalog contains entirely fictional titles and fictional scores.** It exists to test the agent, not to find real things to watch. No IMDb data is included. The agent can only recommend records returned by that catalog.

## Setup

Requires Python 3.10+ and an OpenAI API key with API access. Model calls incur API usage charges. In this directory:

```bash
python3 -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
export OPENAI_API_KEY="your-key-here"
python app.py --group friends --session tonight
```

On Windows PowerShell, set the key with `$env:OPENAI_API_KEY = "your-key-here"`. Never commit the key. Optionally set `OPENAI_MODEL` to an available compatible model; the default is `gpt-4.1-mini`. API access and model availability depend on your account. The process needs internet access to call the model.

## Try it

Type a single-word name, a colon, and a message. The prototype responds to each message; it does not yet monitor a Telegram group or decide when to stay quiet.

```text
Anna: I love mysteries. I liked Sherlock.
Leo: I prefer light comedy and never want horror.
Anna: Suggest a movie under two hours with a rating over 7.
Leo: No, I don't want that one. Suggest another.
/memory Anna
/forget Anna 1
/quit
```

`/memory NAME` shows that person's structured saved memories with IDs. `/forget NAME ID` deletes a structured memory. Names and group IDs are simple, case-sensitive identifiers, not authentication. Anyone with access to the terminal or database can read or edit them; do not use this as a multi-user security boundary. These commands do not remove conversation history.

Memories live in `watch_agent.sqlite3`, scoped by group and name. Session conversation history lives in `.watch_agent_sessions.sqlite3`, scoped by group and session ID. Both are local and persist across restarts. To start a new watch night use a new `--session` value; preferences remain for the group. To remove session history, delete the session database while the program is stopped; this deletes all its sessions. To remove all structured memories, delete the memory database. Exclude both databases from source control. The agent sends conversation context and tool results to the model provider; use only with participants who agree.

## How it works

The SDK runs an agent with three Python tools: reading memories, saving memories, and searching the demo catalog. The model interprets and balances the conversation, and is instructed to distinguish ongoing preferences from tonight-only constraints and avoid rejected suggestions. This is model-guided behavior, not a guarantee: review saved memories and recommendations. Hard filters (format, time, score) are enforced by the catalog search when supplied; semantic dealbreakers and rejection handling currently rely on the model and conversation history. It can ask questions when information is missing. For a series, demo runtime is per episode.

## Run offline tests

```bash
python -m unittest discover -s tests -v
```

These tests cover local storage and catalog filtering. A live end-to-end run requires installing dependencies, internet access and an API key.

## Next steps

Replace `Catalog` with a real provider behind the same interface, including reliable source-labelled ratings and missing-data handling. Add stronger deterministic validation of constraints and rejected titles, automated agent evaluations, per-user identity and privacy controls, and a Telegram adapter. The current demo is not production-ready or a Telegram bot.
