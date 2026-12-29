# Changelog

## v1.1.0

- **STT `end_of_turn_threshold` and `eager_end_of_turn_threshold`** (`scribe_v3_live` with
  `commit_strategy="turn_prediction"` only). Sent on the realtime WebSocket only when set, so
  the server defaults apply otherwise. `eager_end_of_turn` from the server becomes a preflight
  transcript and `turn_resumed` an interim one; both are ignored when no eager threshold is set.
  The forced-commit guard compares against the configured end-of-turn threshold instead of a
  fixed 0.9. Values outside the server's ranges (0.7-0.95, eager 0.3-0.95) raise `ValueError`.
  Backported from upstream livekit/agents#9233 without the 1.9.7 connection changes; every other
  behaviour is unchanged from v1.0.0.
- **STT `filter_background_audio`** (realtime only). Sends `filter_background_audio=true` when
  set to True, so the server filters background audio; not sent otherwise. ElevenLabs does not
  resume sessions started with it. Upstream has no option for it yet.

## v1.0.0

Upstream `livekit-plugins-elevenlabs` 1.9.0, plus:

- **STT `multilang_mode`** (`scribe_v3_live` only). Sends `multilang_mode=true` on the realtime
  WebSocket so Scribe v3 Live follows language switches, including mid-sentence, and writes each
  language in its own script. Upstream has no option for it yet. Any other model raises
  `ValueError`, matching the server's `invalid_request`.
