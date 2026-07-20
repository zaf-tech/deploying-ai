# Compass: Travel Concierge Chat

Compass is an upbeat, well-traveled AI concierge that helps plan trips. It's built with
LangGraph + Gradio, following the same pattern as the course's `course_chat` example.

## Services

### Service 1 — API call: destination briefing (`tools_destination.py`)
Calls two free, keyless APIs: [countriesnow.space](https://countriesnow.space) for capital and
currency, and [Open-Meteo](https://open-meteo.com) for current weather (via its free geocoding
endpoint to resolve a place name to coordinates). The tool returns structured data only; the
system prompt (`prompts.py`) requires Compass to rephrase it into a natural 2-3 sentence travel
tip rather than showing raw fields or JSON.

(The original design called for [REST Countries](https://restcountries.com), but that API was
found to be deprecated by its provider mid-build — it now requires a paid key. `countriesnow.space`
replaced it; it only exposes capital/currency, so `region`/`languages` were dropped from the
`DestinationBriefing` model rather than kept as always-empty fields.)

### Service 2 — Semantic search: city guides (`tools_city_guides.py`)
A curated dataset of 20 short destination passages (`data/city_guides.csv`, one row per city:
city, country, region, best season, budget level, and a ~100-150 word passage) is embedded with
`text-embedding-3-small` (see `EMBEDDING_MODEL` in `.env`) into a `chromadb.PersistentClient` store
committed at `chroma_store/` (~1MB, well under the 40MB limit). The one-time build
script is `data/build_embeddings.py`; it does not need to be re-run to use the app — only if the
CSV changes. At query time, `search_city_guides` runs a Chroma similarity search and then reads
`data/city_guides.csv` with `pandas` to attach structured metadata (region/season/budget) to each
hit, replacing the course's Postgres/SQLAlchemy enrichment step (SQLite is disallowed by the
assignment, and a live Postgres instance isn't guaranteed to be available).

### Service 3 — Web search: current travel info (`tools_web_search.py`)
A single, non-agentic [Tavily](https://tavily.com) search call (`langchain-tavily`) answers
time-sensitive questions the other two services can't — visa/entry rules, local events, safety
advisories. It's deliberately one-shot (no chained follow-up searches), which is why it doesn't
need the "agentic search" justification the assignment calls out. If `TAVILY_API_KEY` isn't set,
the tool degrades gracefully with a message instead of raising.

## Guardrails

`guardrails.py` runs as a deterministic pre-filter **before** the LangGraph invocation:
- `check_restricted_topic` blocks cats/dogs, horoscopes/Zodiac signs, and Taylor Swift via
  word-boundary keyword matching, returning a canned in-persona refusal.
- `check_prompt_injection` blocks common system-prompt-extraction/override phrasings the same way.

This is a two-layer defense: the code-level filter is a hard guarantee for the phrasings it
recognizes (it never even calls the LLM), and `prompts.py` separately instructs Compass to refuse
the same topics and never discuss its own instructions, as a fallback for phrasings the filter
misses. Keyword matching is a pragmatic, demonstrable guardrail for this assignment's scope, not a
production-grade content-safety system — it can be evaded by sufficiently indirect phrasing.

## Memory management

`main.py`'s `call_model` node trims the message history with `langchain_core.messages.trim_messages`
before every LLM call (last 10 messages, always starting on a human turn) so the context sent to
the model stays bounded. The full conversation still accumulates in LangGraph state; only the
window sent to the LLM on each turn is capped. Full-history coverage isn't required per the
assignment.

## Running it

From the `05_src` directory, with the course's virtual environment active:

```bash
python -m assignment_chat.app
```

This needs `05_src/.secrets` configured with:
- `API_GATEWAY_KEY` — this course environment routes OpenAI calls (chat model + city-guide
  embeddings) through the course's API gateway rather than calling OpenAI directly (see
  `utils.clients.get_gateway_kwargs()`, toggled by `USE_GATEWAY` in `.env`). If `USE_GATEWAY=false`,
  a real `sk-...` `OPENAI_API_KEY` is required instead.
- `TAVILY_API_KEY` — optional, enables Service 3 (web search); the app degrades gracefully without it.

If `.env`'s `LANGSMITH_TRACING=true` but `LANGSMITH_API_KEY`/`LANGSMITH_PROJECT` aren't configured with
real values, you may see `LangSmithError ... 403 Forbidden` lines in the console. This is optional
tracing failing to upload in the background — it doesn't affect the chatbot's responses and can be
ignored, or silenced by setting `LANGSMITH_TRACING=false`.

## Decisions / notes

- Orchestration follows `course_chat`'s LangGraph `StateGraph` + `ToolNode` pattern rather than a
  manual OpenAI Responses API loop, since it scales more cleanly to three tools and makes the
  trimming step a one-line addition to `call_model`.
- No Docker or Postgres dependency: Chroma uses file persistence (`PersistentClient`), and
  structured enrichment uses `pandas` over a CSV instead of SQL.
- Discovered mid-build that this environment's `OPENAI_API_KEY` isn't valid for direct OpenAI
  calls. Added `utils.clients.get_gateway_kwargs()` so the chat model and city-guide embeddings
  route through the course's API gateway (toggled by `USE_GATEWAY` in `.env`) instead of calling
  OpenAI directly.
