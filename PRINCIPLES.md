# Principles — yt-digest

This file is the **rulebook**. Read it before every "should I add this?" question. When the Coding-LLM suggests something that conflicts with this file, this file wins.

---

## Hard rules (do not violate)

### Rule 1 — v0.1.0 contains exactly what the source app does today

Not what the source app *could* do. Not what the maintainer wishes it did. **What it does, packaged as a library.**

If a feature wasn't in `/home/max/saas-summarizer/backend/app/services/` or in the `summarize_pipeline()` orchestration in `tasks/summarize.py`, it does not ship in v0.1.0.

### Rule 2 — Local-first is the default

LMStudio and Ollama are first-class. The library must work end-to-end with no internet calls beyond the YouTube audio download. OpenAI / Anthropic / Gemini provider support is **explicitly deferred to v0.2.0**. If a user needs a cloud LLM, they can wrap the library or wait.

### Rule 3 — Async-first, async-only

All public functions are `async`. No sync wrappers. No thread-off bridges. The source is FastAPI-async; the library inherits that constraint.

If a feature would force a sync path or a thread pool, redesign or cut.

### Rule 4 — Frozen public API for the 0.x line

The `digest()` function signature, the `DigestResult` dataclass fields, the exception hierarchy, and the `Settings` class are **frozen for the 0.x line**. They may be *added to* (new optional parameters, new fields with defaults) but not changed incompatibly until 1.0.

This is the contract with users. Breaking it without a major version bump is unacceptable.

### Rule 5 — Maintainer will not publish without testing

The maintainer will not run `twine upload` until:

- The integration test has run end-to-end with a real YouTube URL.
- A real LMStudio or Ollama instance has produced a real summary.
- A real `faster-whisper` transcription has been generated.
- A fresh venv install from `pip install -e .` works.
- The README's quickstart example has been run by hand.

If the maintainer can't run it locally, v0.1.0 does not ship. No "I'll test in production" shortcuts.

### Rule 6 — MIT license

Permissive, no surprises. The maintainer is a fan of open source and wants the lowest possible friction for adoption.

---

## Decision rules — "should I add this?"

When in doubt, run this checklist in order. Stop at the first "no."

1. **Is it in the source app's pipeline today?** If no, cut it. File an issue for v0.2.
2. **Is it local-first compatible?** If it requires OpenAI, Google, or any cloud LLM, cut it (deferred to v0.2).
3. **Is it async-compatible?** If it would force a sync path or thread off, redesign or cut.
4. **Would removing it make the library materially less useful for the target audience?** If "no" or "only in edge cases," cut it.
5. **Did the Coding-LLM suggest it during a moment of feature creep?** If yes, **the answer is no.** The Coding-LLM's enthusiasm is not evidence of need.

If all five pass, the feature is allowed. **Default to "no" always.**

---

## User preferences (working style)

The maintainer has demonstrated these traits. Coding-LLM, take note:

- **Strong scope discipline.** Says "no" easily, often, and without ceremony. Will close feature suggestions in a single sentence.
- **Prefers minimal work.** Less code, less surface, less support burden. A 50-line implementation that does 80% is better than a 200-line implementation that does 100%.
- **Prioritizes stability.** "It works reliably for 5 use cases" beats "it might work for 50." No clever tricks, no premature abstraction.
- **Tests first-hand before publishing.** Will not release what they haven't run. Will not merge suggestions without verifying.
- **Excellent at guiding LLMs.** Will correct the Coding-LLM's output directly. Will say "no" to scope creep. Will close the chat if the LLM is being unhelpful. Trust that correction immediately.
- **Platform engineer background.** Knows packaging, CI/CD, PyPI workflows, version semantics, build backends. Don't over-explain these. Match their level.
- **Fan of open source and the status that comes with maintaining a public package.** Reputation-building is a real (if modest) motivator. The library is a portfolio piece, not just a tool.

### What the Coding-LLM should do

- Suggest the minimum viable implementation. Always.
- Refactor existing code **only when asked**. Don't proactively restructure.
- Add type hints and docstrings aggressively. The maintainer values these.
- When adding a new parameter or field, **ask first**. Don't assume permission.
- When the maintainer says "no," drop it. Don't argue, don't re-suggest, don't say "but consider…"
- Match the source app's style: simple, async, explicit, minimal comments, no clever one-liners.

### What the Coding-LLM should not do

- Don't suggest OpenAI / Anthropic / Gemini / cloud-LLM providers. (Deferred to v0.2.)
- Don't suggest a CLI. (Not in v0.1.)
- Don't suggest a web UI or a demo. (Not in v0.1.)
- Don't suggest podcast / non-YouTube URL support. (Out of scope.)
- Don't add retry / circuit-breaker policies. (Source doesn't have them; v0.1 doesn't either.)
- Don't add structured logging configuration. (Source uses stdlib logging; do the same.)
- Don't suggest a docs site. (A good README is enough.)
- Don't suggest "while I'm in here" refactors. Stay laser-focused.
- Don't add tests for things that aren't in the public API.

---

## What "good" looks like for v0.1.0

- Single `digest()` function that works end-to-end.
- Three production dependencies: `yt-dlp`, `faster-whisper`, `aiohttp`. Plus `pydantic` / `pydantic-settings`.
- One file of public API exports (`__init__.py`).
- One `Settings` class.
- One exception hierarchy (5–6 classes).
- Two result dataclasses (`DigestResult`, `VideoInfo`).
- README with: 30-second quickstart, "why this exists," one real example with real output, install instructions.
- A test or two that actually run.
- A `pyproject.toml` that's not embarrassing.
- An MIT LICENSE.

**That's the whole deliverable. Nothing more.**

If v0.1.0 ships with this, it's a complete success. If it ships with more, it's a scope-creep failure that happens to work.

---

## The "ask first" list

When the maintainer says "ask first if…" they mean the Coding-LLM should ask, then wait, then act. Do not act on assumption.

Ask first:
- Adding a new public function (beyond `digest()`).
- Adding a new exception class (beyond the defined hierarchy).
- Adding a new required parameter to `digest()`.
- Changing a frozen public API element.
- Adding a new production dependency.
- Restructuring internal modules.

Don't ask, just do:
- Adding optional parameters with defaults.
- Adding type hints and docstrings.
- Adding internal helper functions.
- Writing tests.
- Improving the README.
- Fixing obvious bugs in extracted code.
- Adding internal caching.

---

## Working agreement

The maintainer provides: architectural decisions, "yes/no" rulings, testing, and final review.

The Coding-LLM provides: boilerplate, type hints, docstrings, test scaffolding, README drafts, refactoring suggestions (when asked), and the implementation itself under the maintainer's direction.

Neither party should run away with scope. **Discipline is the entire game.**
