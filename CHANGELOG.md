# Changelog

## v1.0.0

Upstream `livekit-plugins-elevenlabs` 1.9.0, plus:

- **STT `multilang_mode`** (`scribe_v3_live` only). Sends `multilang_mode=true` on the realtime
  WebSocket so Scribe v3 Live follows language switches, including mid-sentence, and writes each
  language in its own script. Upstream has no option for it yet. Any other model raises
  `ValueError`, matching the server's `invalid_request`.
