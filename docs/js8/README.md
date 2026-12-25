# JS8 mode: background

Read this before touching `bin/modes/js8/`. The two hard rules and the two-place gate that keeps
JS8 switched off are in the JS8 section of [CLAUDE.md](../../CLAUDE.md).

**Status as of 2026-07-26: mid-pivot. Nothing about JS8 is released.**

The native encoder core (P1 below) has landed since; [STATUS.md](../../STATUS.md) has the current state.

The JS8 mode on `master` is still a **wrapper** that drives JS8Call-improved (a third-party
Qt GUI) over its TCP API. The control operator's decision on 2026-07-26 is that this is the wrong
shape: **JS8 must be a full native SeeQ mode** — our own protocol implementation, tone
generation, decoder and frontend, exactly as FT8 is ours. Not a remote control for
someone else's application.

The wrapper is deliberately kept, for now, as a **cross-check oracle**. JS8Call's
`TX.FRAME` API event exposes the exact 79-tone channel-symbol sequence for any message,
and with the rig set to `None` it will encode without transmitting — which makes every
stage of our own modem verifiable bit-exactly, offline.

- **[PROTOCOL.md](PROTOCOL.md)** — the full wire spec, extracted from
  JS8Call's C++ source. **This is the artifact that makes JS8Call deletable.** Frame
  geometry, CRC-12, LDPC(174,87), submode table, Varicode layouts, decoder pipeline,
  plus the fork's own documentation errata.
- **[NATIVE-PLAN.md](NATIVE-PLAN.md)** — the approved phased plan
  (P0 spec → P1 encoder → P2 varicode → P3 synthesis → P4 decoder → P5 protocol →
  P6 UI → P7 delete JS8Call → P8 first on-air TX), each phase with a gate.

**Three facts that cost real time to discover — don't rediscover them:**

- **The AppImage is pinned to v3.0.2, not the newer v3.0.3, on purpose.** v3.0.3 is
  built against Ubuntu 24.04 libraries (`GLIBC_2.38`/`GLIBCXX_3.4.32`) and dies at the
  dynamic linker on this station's Ubuntu 22.04. **CI cannot catch this** — its runner
  has newer glibc than the station — which is why `vendor.host_can_run()` checks the
  *running* host and `doctor.py`/`preflight()` surface it.
- **JS8's TCP API port is 2442, not 2242.** The fork's own `docs/API.md` says 2242 in
  both its prose and its telnet example; the source shows that is the *UDP* port.
- **JS8 Normal is FT8's waveform.** Same 79 symbols, same 6.25 baud / 6.25 Hz spacing,
  same Costas array, same 0/36/72 sync positions. It differs in payload encoding
  (Varicode free text), in having **no Gray coding**, and in using plain
  phase-continuous FSK rather than FT8's Gaussian-shaped GFSK.

**Safety note specific to the wrapper:** while JS8Call owns the CAT port, SeeQ's unkey
watchdog can only *ask* it to halt (`RIG.TX_HALT`) — a request to the very process being
guarded. That is a genuinely weaker guarantee than FT8's detached
`sleep N; rigctl T 0`, and it is documented in `bin/modes/js8/watchdog.py`, on the
dashboard panel, and in the roadmap. **Going native removes this problem** — once SeeQ
owns the modem, JS8 gets the same hardware-independent unkey guarantee FT8 has.
