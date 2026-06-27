# Vision — yt-digest

## The problem

Developers building "AI video" features in 2026 hit the same three-way glue problem. Independently, the pieces are solved:

1. **Audio extraction** — `yt-dlp` works well, but wrapping it async with caching and WAV format conversion is annoying boilerplate.
2. **Transcription** — `openai-whisper` is too slow on CPU; `faster-whisper` is the standard but needs careful CUDA-fallback handling and runtime recovery.
3. **Summarization** — needs an LLM. OpenAI is the default, but the bill adds up at scale and privacy-conscious users won't send transcripts to a third party.

Every YouTube/AI project re-implements this glue. The glue is rarely the project's actual product — it's overhead before the project can start.

## The opportunity

There is **no widely-adopted Python package** that does this glue well with a **local-first** LLM path. The existing options:

- `youtube-transcript` — transcripts only, often breaks on age-restricted or member videos, no summarization, no audio download, unmaintained.
- `openai-whisper` — transcription only, no audio download, no LLM.
- Direct `yt-dlp` — audio download only, no transcription, no LLM.

A library that wraps all three with a single async function, defaults to local inference (LMStudio or Ollama), handles CUDA fallback gracefully, and is genuinely async-first — **this is the gap**.

The local-first angle is what differentiates this. Most "AI" libraries in 2026 assume OpenAI/Anthropic. The privacy-conscious, cost-sensitive, and offline-capable crowd is large, growing, and underserved.

## Target audience

**Other developers**, not end users. Specifically:

- Devs building podcast summarizers, lecture-note tools, research assistants, video-clipping tools, content-repurposing pipelines.
- Indie hackers shipping "AI for X" features where X involves video.
- Privacy-conscious projects (medical, legal, education, internal enterprise) that need a local-LLM path.
- AI tooling authors who want to add "summarize this video" as a feature without rebuilding the pipeline.

Not the audience:

- End users who want to "summarize a video" themselves (they go to ChatGPT, Eightify, or the SaaS competitors).
- Enterprises (they want a vendor with an SLA, not a PyPI package).
- People who want a CLI tool, a web UI, or a hosted service (those are out of scope by design — see PRINCIPLES.md and SCOPE.md).

## What success looks like

Concrete, modest, honest:

- **v0.1.0 ships within one weekend of starting implementation.** The fact of shipping is the first win.
- **At least one external project uses it within 6 months.** Any signal counts: a GitHub issue, a PR, a "I used this in…" email, a sponsor, a star from a non-friend account.
- **The package becomes a credential that compounds.** A published, used Python library is a line on a resume, a portfolio piece, a conversation starter, and a path to opportunities that don't exist otherwise.
- **Maintainer reputation grows modestly.** Not "famous." Just "the person who maintains `yt-digest`." That's enough.

If 5 people star it and one person uses it in production, that's a complete success. Everything else is upside.

## What this is explicitly not trying to be

- **Not a SaaS business.** The decision to extract a library instead of deploying the SaaS was made deliberately. The SaaS market for YouTube summarization is saturated with bloat, and the maintainer's instinct for "simple, cheap, no dark patterns" is not enough to win against well-funded incumbents.
- **Not a personal-income project.** If income arrives (sponsorships, donations), it's a bonus and a validation signal — not the goal. The goal is shipping, learning, and reputation.
- **Not a framework.** It's a single async function and its supporting types. Nothing more.
- **Not a competitor to `youtube-transcript` or `yt-dlp`.** It's a thin orchestration layer on top of them.

## The compounding effect

Libraries compound differently than products:

- A SaaS needs constant feeding: support, marketing, retention, payment disputes, abuse handling.
- A library, once shipped, sits there. People find it via search. They use it. They might sponsor, contribute, or hire you. The marginal cost of the 1000th user is zero.

That's the closest "almost passive" outcome available to a solo developer, and it's exactly what makes this extraction worth doing.

## Origin story (for context)

This package is being extracted from a personal YouTube summarizer the maintainer built and uses ~10 times per week. The maintainer built the full SaaS — auth, billing-ready Stripe integration, rate limiting, quotas, observability, security hardening, 52 tests, retro CRT frontend. The product works.

The decision was made *not* to deploy it as a SaaS, because:
- The market is saturated.
- The competitive advantage ("simpler and cheaper") is a story, not a moat.
- Operating costs (support, abuse, payment disputes) are real and ongoing.
- The maintainer already gets the value personally.

Instead, the core — the audio download, transcription, LLM summarization pipeline — is being extracted as a library so other developers can use it in *their* products. The maintainer keeps the personal use, the codebase gets a second life, and the maintainer builds reputation as someone who ships reliable infrastructure.

That's the vision. Simple. Honest. Modest in scope, ambitious in execution.
