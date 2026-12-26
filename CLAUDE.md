# SeeQ — FT8 station (the name's a nod to ham radio's universal "CQ")

**Project:** Command-line FT8 chaser + live dashboard for Xiegu G90 + DE-19 interface. Runtime: $0 (no AI, no API keys). Tinkering: cents/hour with Haiku or free with local models.

*Renamed from COTA ("Claude on the Air") on 2026-07-23 — that name implied Claude does the
transmitting, which was never true: SeeQ is claude-less at runtime, and a licensed human is always the
control operator. The GitHub repo, the `bin/coa` entrypoint (now `bin/seeq`, with `coa` kept
as a back-compat alias), and every doc were updated together. Old links to
`github.com/d4rkd0s/cota` still resolve — GitHub redirects renamed repos automatically.*

## The three baseline docs — read this before you start

- **`CLAUDE.md`** (this file) — how to work here: rules, safety, structure, test gates.
- **[`STATUS.md`](STATUS.md)** — what is true *right now*: shipped, in progress, gated.
- **[`ROADMAP.md`](ROADMAP.md)** — the workstreams and how they're sequenced. Station-code
  engineering detail stays in **[`docs/ROADMAP.md`](docs/ROADMAP.md)**; the top-level
  `ROADMAP.md` is the program view.

When you change one, check whether the others now lie. A shipped feature touches `STATUS.md`;
a new or finished workstream touches `ROADMAP.md`; a new rule touches `CLAUDE.md`.

**This repo is public.** Keep every doc repo-centric — what the software is, does, and
needs. No station configuration, no credentials, no location or personal details, no
operational logs. `station.conf` is never committed. If a fact is about the owner rather
than about the code, it does not belong in a file here.

## Project structure

```
bin/          seeq (entrypoint), rx-loop.sh, dashboard.py, qso.py, world_map.py
tools/        ft8synth.py, test_*.py suites (jt9_wisdom.dat and *.wav are git-ignored local files)
agents/       PREPROMPT.md (safety), role-specific pre-prompts
data/         slot.wav, decodes/YYYY-MM-DD/HH.jsonl (rotated decode log), status.json
docs/         ROADMAP.md (Phase 2 now), COST.md, LOCAL-MODELS.md (Phase 3)
station.conf  Config (never commit; copy from station.conf.example, edit for your rig)
```

## Safety (ABSOLUTE — violation = mission failure)

From `agents/PREPROMPT.md` — these are codified in the watchdog and frequency read-back chain:

1. **Never key PTT / transmit autonomously.** TX out of scope unless the control operator's explicit go with announced duration.
2. **Frequency read-back before every key-up** (`rigctl f` must match the configured dial within
   `DIAL_TOLERANCE_HZ`: 100 Hz by default, set in `station.conf`).
3. **Independent pre-armed unkey watchdog** (default 14 s, before every frame; fires even if main process dies).
4. **Attended semi-automation only** — the control operator stays at the radio when chasing.
5. **No hold on CAT serial port while WSJT-X runs.** Use PulseAudio for audio capture only.

**TX safety chain is frozen code** — no cheap-model or local-model session may modify watchdog, frequency verification, or attended gates without full test suite + control-operator review.

## TDD (required, repo-wide)

Every new feature and every bug/regression fix goes red → green. No exceptions for
"it's just a UI tweak" or "it's just a one-liner":

1. **New feature:** write a test that specifies the expected behavior *before* the
   implementation exists. Run it, confirm it fails (red) — a passing test at this
   point means the test isn't testing anything.
2. **Bug/regression fix:** write a test that reproduces the bug against the current
   (broken) code first. Confirm it fails (red) for the reason you think it's failing,
   not some unrelated error.
3. Implement the minimal fix/feature, rerun, confirm green.
4. Wire the new test into `Makefile`'s `test` target so CI enforces it forever, not
   just this one session.

This is a general practice, separate from (and doesn't weaken) the stricter frozen-code
rule above — TX safety code needs full-suite + control-operator review *in addition to*
its own red/green cycle.

Dashboard UI logic lives as JS text embedded in Python strings inside `bin/dashboard.py`
— not importable Python. Don't reimplement that logic in Python to test it (the copies
drift and stop catching real bugs); extract the real JS source and execute it under
Node via subprocess instead. `tools/test_dashboard_js.py` is the reference pattern:
it slices `CALL_PREFIXES`/`callCountry()` out of `dashboard.py` between two stable
source markers and runs it with `node -e`. Reuse that approach for any future
dashboard.py JS changes (Node ships preinstalled on GitHub Actions `ubuntu-latest`
runners, no extra CI setup needed).

## Test commands

```bash
make test
```

`make test` runs every suite plus the Python and Bash syntax checks, the same as CI. Run it before
each commit. Every suite must be green, and per the TDD section above, any test added for the
commit must have been red first.

It needs numpy and Node. On macOS two `TestHostCompatibility` tests in `tools/test_js8_vendor.py`
always fail, because they check the host's glibc, and `make` stops there. Run the later suites with
`make -i test` (its exit code means nothing), and take the green gate from Linux or CI.

## Releasing

**Every push of new code gets a version tag + GitHub Release** — don't let commits pile up
unreleased. Don't hardcode "current version" here — it goes stale (this line once said v1.1.0
while the repo was already at v1.9.0). Check the real current version with `git describe --tags`
or https://github.com/d4rkd0s/seeq/releases before bumping.

1. Test gate first: `make test` must be green.
2. **Secrets/callsign sweep before anything touches origin** — this repo once had the operator's
   real callsign, grid locator, and a live `station.conf` exposed on GitHub for about a week
   before it was caught and scrubbed (2026-07-11 remediation: squashed history, force-pushed via
   SSH, verified server-side via the GitHub API). Never repeat that: `git diff` must not contain
   the operator's real callsign, grid square, personal email, or home directory path — check
   against the actual values in your local (gitignored) `station.conf`, never hardcode any of
   them into this file or any other tracked doc, even as a "here's what to grep for" example.
3. Bump version by semver: patch for fixes, **minor for new features** (the common case here —
   most sessions add dashboard/UI capability), major only for a breaking change to the TX safety
   contract or config format.
4. **Add a row to README.md's `## Releases` table** (version, date, one-line "what shipped")
   *before* committing, so the version bump and its changelog entry land in the same commit —
   never a separate follow-up. Newest release goes at the top of the visible table; once the
   visible table would exceed ~8 rows, move the oldest visible row into the `<details>` block
   below it instead of letting the table grow unbounded. If this release changes what's next
   (a roadmap doc's next milestone lands, or the plan changes), update the `## Roadmap` section
   too — that section must always reflect the current state of `docs/ROADMAP.md`/
   `docs/MODES-ROADMAP.md`, not a stale snapshot from whenever it was last touched.
5. `git add <specific files>` (never `-A`/`.`) → commit → `git tag -a vX.Y.Z -m "..."` →
   `git push origin master` → `git push origin vX.Y.Z`.
6. `gh release create vX.Y.Z --title "vX.Y.Z" --notes "..."` — GitHub auto-attaches the zip/tar.gz
   source archives to every tag by default, nothing extra to configure for that.
7. Verify server-side, not just locally — pull the pushed tag's tree via the GitHub API and grep
   raw file contents for the callsign/grid pattern above. Trust but verify what's actually public.

## JS8 mode — in progress

JS8 is unreleased and being rebuilt as a native SeeQ mode. Before touching `bin/modes/js8/`, read
**[docs/js8/README.md](docs/js8/README.md)**: status, the wrapper's role, known traps, and the
wrapper's weaker unkey guarantee.

**Two hard rules from the control operator, both non-negotiable:**

1. **Deleting JS8Call entirely is the definition of done.** JS8 mode is not "finished"
   while that AppImage is still on the machine. That is P7, and it gates the release.
2. **JS8 ships as `v4.0.0`** — a major bump — and only after the control operator has personally
   exercised the mode on the live dashboard and said go. Commits land on `master` as
   work progresses; the release checklist does not run before that approval.

**JS8 is gated off in two places, and they must be flipped together** (as of v2.7.0):
`MODE_INFO["js8"]["status"] == "in-development"` (the chooser shows it as *In
Development*, with no Select button) and **`"js8"` is absent from `MODES`** (so
`load_mode`/`/action/mode/switch` refuse it with HTTP 400 — hiding the button is not
enough, the endpoint is reachable by curl or a stale tab). `tools/test_mode_registry.py`
enforces that anything not `"available"` stays out of `MODES`. Promoting JS8 at v4.0.0
means restoring the `MODES` entry *and* flipping the status — never just one.
The `bin/modes/js8/` package still satisfies the pipeline/engine contract while gated,
which is what keeps re-enabling it a one-line change rather than a re-integration.

## Operating

```bash
cp station.conf.example station.conf    # Edit EVERY value: callsign, grid, rig, audio device
bin/seeq start                           # RX only, no TX — preflight + dashboard at :8074
bin/seeq chase 5                         # Answer CQs, log 5 QSOs — stay at radio!
bin/seeq stop                            # Force PTT release + shutdown
```

## References

- **[README.md](README.md)** — quick start, architecture, on-air etiquette
- **[MISSION.md](MISSION.md)** — original project goals and status
- **[docs/ROADMAP.md](docs/ROADMAP.md)** — Phase 1–5 tasks, model tiers, acceptance criteria (build *process*)
- **[docs/MODES-ROADMAP.md](docs/MODES-ROADMAP.md)** — FT8 → JS8 → email-over-radio mode roadmap and mode-switching architecture (build *capability*)
- **[docs/js8/PROTOCOL.md](docs/js8/PROTOCOL.md)** — JS8 wire spec (see the JS8 section above)
- **[docs/js8/NATIVE-PLAN.md](docs/js8/NATIVE-PLAN.md)** — phased plan for the native JS8 build
- **[docs/COST.md](docs/COST.md)** — runtime cost ($0), dev cost breakdown, tinkering options
- **[agents/PREPROMPT.md](agents/PREPROMPT.md)** — every agent reads this first: rig facts, safety chain, skill pointers

## For agents

- Use [.claude/agents/](/.claude/agents/) pre-prompts (docs-editor, ui-tweaker, engine-dev) — they embed safety rules and model pins
- Read PREPROMPT.md + relevant skill file (rig-control, de19-interface, wsjtx-ft8, antenna-atu) before any work
- The `~/Radio/...` paths in PREPROMPT.md exist on the radio machine only. Elsewhere read this repo's `MISSION.md` and skip the skill files; the safety rules still apply
- Keep sessions short and scoped (one task per session)
- Never edit TX safety paths without full tests + the control operator's review
