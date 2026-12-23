<!-- Evidence: none -->
# File tree

Drawn by `trees files` from the description each file carries: a module's docstring, a notebook's
first markdown cell, a document's title.

- `.envrc.local`
- `.gitignore`
- `.python-version`
- [DESIGN.md](DESIGN.md) — Fenix design
- [FILE_TREE.md](FILE_TREE.md) — File tree
- `LICENSE`
- [README.md](README.md) — fenix
- `lessons/`
  - [embedding-anchors.md](lessons/embedding-anchors.md) — What a similarity anchor actually does
  - [measuring-a-position.md](lessons/measuring-a-position.md) — How do you know a position file is
    any good?
- `pyproject.toml`
- `search/`
  - [discovery_mining_ideas.md](search/discovery_mining_ideas.md) — Discovery Mining — Creative
    Ideas
  - [discovery_pipeline.md](search/discovery_pipeline.md) — Discovery Pipeline — How It Works, and
    the Chaining Question
  - `positions/`
    - [README.md](search/positions/README.md) — Positions
    - [target_role.md](search/positions/target_role.md) — Early stage suits me
  - `probes/`
    - [README.md](search/probes/README.md) — Probes — the control group for a position anchor
    - [ai-agent-engineering.md](search/probes/ai-agent-engineering.md) — AI agent engineering
    - [engineering-team-staff.md](search/probes/engineering-team-staff.md) — Staff engineer in an
      existing team
    - [founding-engineer-seed.md](search/probes/founding-engineer-seed.md) — Founding engineer
      (seed)
    - [fullstack-javascript.md](search/probes/fullstack-javascript.md) — Full-stack JavaScript
    - [java-spring-backend.md](search/probes/java-spring-backend.md) — Java/Spring backend
    - [llm-evaluation-observability.md](search/probes/llm-evaluation-observability.md) — LLM
      evaluation and observability
    - [ml-research-scientist.md](search/probes/ml-research-scientist.md) — ML research scientist
    - [rag-engineer.md](search/probes/rag-engineer.md) — RAG engineer
    - [software-architect.md](search/probes/software-architect.md) — Software architect
    - [sole-technical-hire.md](search/probes/sole-technical-hire.md) — Sole technical hire
  - [signals_log.md](search/signals_log.md) — Scan log
  - `sources.yaml`
- `src/`
  - `fenix/` — fenix — a discovery tool for reading the state of a market
    - `__main__.py` — Runs the `fenix` commands when the package is started with `python -m fenix`
    - `ask.py` — Answer a question from the corpus, citing the chunks the answer came from
    - `channels.py` — How a post asks to be answered: by email, through an application form, or
      under the post
    - `chunking.py` — Chunking strategy for article text
    - `conditions.py` — Rules that pass or drop a post by what its first line states about place,
      engagement and pay
    - `embedding.py` — Local embeddings and generation via Ollama
    - `ingest.py` — Build the retrievable corpus: fetch articles, extract text, chunk, embed, store
    - `posts.py` — Pick from a thread the posts that meet the user's conditions and match a
      position, and find how each asks to be answered
    - `rate.py` — Rate scan results by hand, then compare your judgement against the ranking
    - `score.py` — Score every position anchor against labelled probe postings
    - `settings.py` — Every value Fenix depends on that a person may change: models, addresses,
      paths, conditions
    - `signal_scan.py` — Fetch new items from signal sources, rank by similarity to each file in
      positions/, log all
    - `source_similarity.py` — Score candidate sources by embedding similarity to a reference —
      either a source's own recent content, or a specific matched signal item's text (relevance
      feedback: find more like what actually scored well, not more like the aggregator you started
      with)
    - `store.py` — SQLite-backed chunk store with vector search via sqlite-vec
    - `threads.py` — Adapters that fetch a thread of posts and return each post as a first line and
      a body
- `tests/`
  - `test_channels.py` — How a post asks to be answered, read from its text
  - `test_chunking.py` — The chunking strategy is the part of a RAG system most easily got wrong
    silently: bad chunks still retrieve, they just retrieve badly
  - `test_conditions.py` — The rules on first lines taken from a real hiring thread, with the
    default settings
  - `test_rate.py` — Log parsing and precision, both pure — no Ollama, no network
  - `test_score.py` — Anchor metrics — pure arithmetic over (score, want) pairs
  - `test_store.py` — Store behaviour that the retrieval path depends on: dedupe, cascade, and that
    vector search ranks by direction rather than magnitude
- `uv.lock`
