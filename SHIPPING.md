# Shipping — yt-digest v0.1.0

The release process. Read this when v0.1.0 is ready to ship — not before.

---

## Versioning

Semantic versioning. We ship `0.1.0`, not `1.0.0`. The `0.x` line means "API may evolve."

- `0.1.0` — first public release.
- `0.1.x` — patches, bug fixes, no new features, no API changes.
- `0.2.0` — first feature addition. See `SCOPE.md` for the candidate list.
- `1.0.0` — API frozen. Probably 6–12 months after 0.1.0, after real users and feedback.

The version is the **only** signal that says "this is a real release." Every commit between versions is iteration; every tagged version is a checkpoint.

---

## First release checklist (v0.1.0)

Run through this list in order. Do not skip steps. Do not reorder.

### Code readiness

- [ ] All 6 source files ported (per `MIGRATION.md`).
- [ ] `_settings.py`, `_errors.py`, `_types.py` written.
- [ ] `__init__.py` exports the 11 public names from `API_DESIGN.md`.
- [ ] `digest()` is callable end-to-end with a real YouTube URL.
- [ ] All exceptions raised by `digest()` are subclasses of `YtDigestError`.
- [ ] No `from app.*` imports remain anywhere in the package.
- [ ] No `asyncio.get_event_loop()` calls remain (use `get_running_loop()`).
- [ ] All public functions have type hints and docstrings.
- [ ] All public dataclasses have docstrings on each field.
- [ ] Logger names are `yt_digest` (not `app.*`).

### Tests

- [ ] `conftest.py` exists with shared fixtures.
- [ ] At least one integration test: real YouTube URL, real faster-whisper, real LMStudio or Ollama. The test should be marked `@pytest.mark.integration` so it can be skipped in fast CI runs.
- [ ] At least 2 unit tests with mocks (e.g., test that `download_audio` handles a missing cookies file, test that `transcribe_audio` returns cached transcript on second call).
- [ ] All tests pass locally.
- [ ] `pytest -v` exits 0.

### Packaging

- [ ] `pyproject.toml` is filled out per the template in `MIGRATION.md`.
- [ ] Python version requirement is `>=3.11`.
- [ ] All 6 production dependencies are listed.
- [ ] All 3 dev dependencies are listed under `[project.optional-dependencies].dev`.
- [ ] Classifiers include `Development Status :: 3 - Alpha`.
- [ ] `[project.urls]` has the maintainer's GitHub repo URL.
- [ ] `LICENSE` (MIT) is in the repo root with the maintainer's name and year.
- [ ] `src/` layout is used (not flat module).
- [ ] `MANIFEST.in` or hatchling config includes `README.md`, `LICENSE`, and `CHANGELOG.md` in the wheel.

### README

- [ ] First paragraph: one-sentence description of what it is and what makes it different.
- [ ] "Why this exists" section: 2–3 sentences linking to `VISION.md` or summarizing it.
- [ ] "Installation" section: `pip install yt-digest`.
- [ ] "Quickstart" section: 5–10 lines of runnable code.
- [ ] "Requirements" section: Python 3.11+, LMStudio or Ollama, ffmpeg, GPU optional.
- [ ] "Configuration" section: a table of `YT_DIGEST_*` env vars.
- [ ] "License" section: MIT, link to `LICENSE` file.
- [ ] "Links" section: GitHub repo, issue tracker.
- [ ] No emojis (unless the maintainer insists).
- [ ] Real example output in the quickstart (paste actual output from a real run).
- [ ] Total length: 100–250 lines. Not a novel, not a tweet.

### CHANGELOG

- [ ] `CHANGELOG.md` exists with the entry for 0.1.0.
- [ ] Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
- [ ] Entry lists "Added" items only (no "Changed" or "Removed" for first release).

### Pre-release testing (mandatory)

The maintainer will not publish until **all** of these are true:

- [ ] Fresh venv created: `python -m venv /tmp/vd-test && source /tmp/vd-test/bin/activate`.
- [ ] `pip install -e .` from the local checkout completes without errors.
- [ ] All `pip install` warnings reviewed (none related to conflicts).
- [ ] `python -c "from yt_digest import digest; print('OK')"` succeeds.
- [ ] The README's quickstart example runs without modification in the fresh venv.
- [ ] The integration test passes in the fresh venv.
- [ ] `python -m build` produces a wheel and sdist without errors.
- [ ] `twine check dist/*` reports no errors.
- [ ] The wheel installs cleanly in a second venv: `pip install dist/yt_digest-0.1.0-py3-none-any.whl`.

If any of these fail, fix the issue. Do not publish.

### Publishing to testPyPI (dry run)

- [ ] `twine upload --repository testpypi dist/*` succeeds.
- [ ] Install from testPyPI in a fresh venv: `pip install --index-url https://test.pypi.org/simple/ yt-digest`.
- [ ] Run the README quickstart in that venv.
- [ ] Verify the version installed: `pip show yt-digest` shows `0.1.0`.
- [ ] Verify the package metadata: `pip show -v yt-digest` shows the description, URLs, license.

If the testPyPI install doesn't work, fix it before publishing to real PyPI. testPyPI is the dry run.

### Publishing to PyPI

- [ ] `twine upload dist/*` to real PyPI.
- [ ] `https://pypi.org/project/yt-digest/` loads and shows v0.1.0.
- [ ] `pip install yt-digest` works in a fresh venv on a different machine (or at least confirm via the PyPI page).

### GitHub release

- [ ] `git tag v0.1.0` on the release commit.
- [ ] `git push --tags`.
- [ ] Create a GitHub release on the tagged commit.
- [ ] Release title: `v0.1.0 — initial public release`.
- [ ] Release notes: paste the `CHANGELOG.md` entry for 0.1.0.
- [ ] Attach the wheel and sdist from `dist/` to the release.

### Announcement

Post v0.1.0 to the following (one announcement, copy-paste adapted for each):

- [ ] **Hacker News** — `Show HN: yt-digest – async YouTube summarization pipeline, local-first`. Submit via https://news.ycombinator.com/submit. Don't over-explain in the title.
- [ ] **r/Python** — title: `yt-digest 0.1.0: async YouTube summarization, local-first (LMStudio/Ollama)`. Link to PyPI or GitHub. Don't be salesy.
- [ ] **r/MachineLearning** — only if the maintainer regularly posts there. Otherwise skip.
- [ ] **r/LocalLLaMA** — relevant audience (LMStudio / Ollama users). Worth a post.
- [ ] **IndieHackers** — short post about the journey from SaaS-build to library-extract.
- [ ] **Maintainer's own socials** — Twitter/Mastodon/LinkedIn if applicable. One post, link to GitHub, not "please RT."
- [ ] **Python weekly newsletters** — consider submitting to `pythonweekly.com`, `PyCoder's Weekly`.

Don't spam. One announcement per channel, no follow-ups unless someone asks a question. Don't cross-post the same message verbatim; adapt the framing for each audience.

---

## Post-release protocol (the discipline part)

After v0.1.0 ships, **resist the urge to immediately start v0.2.0**. Follow this protocol:

### Days 1–7 after release

- Watch the GitHub repo for issues and stars. Don't react to every one.
- If a real bug is reported, fix it as `0.1.1`. Don't bundle it into a feature.
- Respond to issues within 48 hours, even if the response is "thanks, will look at this for 0.2."
- Don't tweet "thanks for the stars!" — let the work speak.

### Days 8–30 after release

- Continue monitoring.
- Don't add features. If you're tempted, file an issue in the v0.2 milestone and walk away.
- If a serious security issue is reported, cut `0.1.1` immediately.
- If zero signals after 30 days (no stars, no issues, no downloads, no emails), **that's fine**. The package is complete. Move on to the next project.

### Days 30–60 after release

- Look at the accumulated signals: GitHub issues, stars, forks, PyPI download stats, sponsor activity, any emails.
- If real signals exist (an actual user, a real question, a serious issue), prioritize v0.2.0 by what's actually asked for, not by the parking lot in `SCOPE.md`.
- If still zero signals, the package is done. Don't iterate for the sake of iterating.

### The "should I add X" question after release

The same rules from `SCOPE.md` apply: default to no. v0.2.0 is a separate decision from "should I add this feature." Adding features should be in response to **real user demand**, not the maintainer's idle curiosity.

---

## PyPI account setup (one-time, before first release)

If the maintainer doesn't already have a PyPI account:

1. Create an account at https://pypi.org/account/register/.
2. Enable 2FA (required for upload).
3. Generate an API token at https://pypi.org/manage/account/token/.
   - Scope: "Entire account" for the first token, or "Project: yt-digest" if creating per-project tokens.
   - Copy the token (starts with `pypi-`). It is shown only once.
4. Save the token to `~/.pypirc`:
   ```ini
   [pypi]
   username = __token__
   password = pypi-AgEIcHlwaS5vcmcC...  # the full token string
   ```
5. Make `~/.pypirc` readable only by you: `chmod 600 ~/.pypirc`.

For testPyPI:
1. Create an account at https://test.pypi.org/account/register/.
2. Same token process.
3. Add to `~/.pypirc`:
   ```ini
   [testpypi]
   repository = https://test.pypi.org/legacy/
   username = __token__
   password = pypi-...  # testPyPI token
   ```

---

## Build backend choice

The maintainer is a platform engineer; this section is a reminder, not a tutorial.

**Recommendation:** `hatchling`. It's modern, fast, single-purpose, and the default for new projects. Alternatives:

- `setuptools` — works, but legacy. Avoid for new projects.
- `flit` — simpler than setuptools, but less flexible.
- `poetry` — heavyweight, brings its own lockfile and virtualenv management. Overkill for a library this small.
- `pdm` — similar to poetry, also overkill.

`hatchling` is what `pyproject.toml` templates in `MIGRATION.md` uses. Stick with it.

---

## The "ship ugly" rule (re-stated)

If Sunday evening arrives and the maintainer has:
- A package that imports
- A `digest()` function that works
- A README that explains what it is
- A `pyproject.toml` that builds

…then **ship 0.1.0**. Don't write one more test, don't refactor one more function, don't add one more optional parameter. The version number `0.1.0` is permission to be incomplete. Real users will tell you what's missing. They'll tell you faster than you can guess.

The 0.1.0 release that ships beats the 0.1.0 release that's perfect but never published.
