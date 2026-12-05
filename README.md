# livekit-elevenlabs-plugin (patched fork)

A fork of LiveKit's [`livekit-plugins-elevenlabs`](https://github.com/livekit/agents/tree/main/livekit-plugins/livekit-plugins-elevenlabs)
with a small set of local patches on top of a specific upstream release. The importable
package is still `livekit.plugins.elevenlabs` and its API matches upstream; it only adds
what is listed in [CHANGELOG.md](CHANGELOG.md).

Each fork release is a Git tag (`v1.0.x`), independent of the upstream version number.
Always pin a tag:

```
livekit-plugins-elevenlabs @ git+https://github.com/unify-apps/livekit-elevenlabs-plugin.git@v1.0.0
```

Upstream's README is kept as [UPSTREAM_README.md](UPSTREAM_README.md).
