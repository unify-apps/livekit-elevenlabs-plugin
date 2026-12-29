import asyncio
from urllib.parse import parse_qs, urlsplit

import aiohttp
import pytest
from livekit.agents import utils
from livekit.agents.stt import SpeechEventType
from livekit.agents.utils.aio.channel import ChanEmpty

from livekit import rtc
from livekit.plugins import elevenlabs


def make_stt(**kwargs) -> elevenlabs.STT:
    return elevenlabs.STT(api_key="key", model="scribe_v3_live", language_code="ar", **kwargs)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"commit_strategy": "vad", "end_of_turn_threshold": 0.8},
        {"eager_end_of_turn_threshold": 0.6},
        {
            "commit_strategy": "turn_prediction",
            "end_of_turn_threshold": 0.8,
            "eager_end_of_turn_threshold": 0.85,
        },
        {"commit_strategy": "turn_prediction", "eager_end_of_turn_threshold": 0.95},
        {"commit_strategy": "turn_prediction", "end_of_turn_threshold": 0.6},
        {"commit_strategy": "turn_prediction", "end_of_turn_threshold": 0.96},
        {"commit_strategy": "turn_prediction", "eager_end_of_turn_threshold": 0.2},
    ],
)
def test_invalid_thresholds_are_rejected(kwargs):
    with pytest.raises(ValueError):
        make_stt(**kwargs)


async def connect_url(stt: elevenlabs.STT, monkeypatch) -> dict[str, list[str]]:
    urls: list[str] = []

    class FakeWS:
        closed = False

        async def send_str(self, data):
            pass

        async def receive(self, *args, **kwargs):
            await asyncio.sleep(3600)

        async def close(self, *args, **kwargs):
            pass

    async def ws_connect(self, url, *args, **kwargs):
        urls.append(str(url))
        return FakeWS()

    monkeypatch.setattr(aiohttp.ClientSession, "ws_connect", ws_connect)
    stream = stt.stream()
    stream.push_frame(rtc.AudioFrame.create(16000, 1, 1600))

    async def drain():
        async for _ in stream:
            pass

    task = asyncio.create_task(drain())
    for _ in range(50):
        if urls:
            break
        await asyncio.sleep(0.01)
    task.cancel()
    await stream.aclose()
    return parse_qs(urlsplit(urls[0]).query)


@pytest.mark.parametrize(
    "kwargs, expected",
    [
        ({"commit_strategy": "turn_prediction"}, {}),
        (
            {
                "commit_strategy": "turn_prediction",
                "end_of_turn_threshold": 0.8,
                "eager_end_of_turn_threshold": 0.6,
            },
            {"end_of_turn_threshold": ["0.8"], "eager_end_of_turn_threshold": ["0.6"]},
        ),
    ],
)
@pytest.mark.asyncio
async def test_thresholds_are_sent_only_when_set(kwargs, expected, monkeypatch):
    utils.http_context._new_session_ctx()
    try:
        params = await connect_url(make_stt(**kwargs), monkeypatch)
    finally:
        await utils.http_context._close_http_ctx()
    sent = {
        k: v
        for k, v in params.items()
        if k in ("end_of_turn_threshold", "eager_end_of_turn_threshold")
    }
    assert sent == expected
    assert params["commit_strategy"] == ["turn_prediction"]


def drain_events(stream) -> list[SpeechEventType]:
    events = []
    while True:
        try:
            events.append(stream._event_ch.recv_nowait().type)
        except ChanEmpty:
            return events


@pytest.mark.parametrize("eager", [None, 0.6])
@pytest.mark.asyncio
async def test_eager_and_resumed_messages_only_with_the_eager_threshold(eager):
    kwargs = {"commit_strategy": "turn_prediction"}
    if eager is not None:
        kwargs["eager_end_of_turn_threshold"] = eager
    utils.http_context._new_session_ctx()
    try:
        stream = make_stt(**kwargs).stream()
        stream._process_stream_event(
            {"message_type": "partial_transcript", "text": "hello there", "turn_probability": 0.5}
        )
        assert drain_events(stream) == [
            SpeechEventType.START_OF_SPEECH,
            SpeechEventType.INTERIM_TRANSCRIPT,
        ]

        stream._process_stream_event({"message_type": "eager_end_of_turn", "text": "hello there"})
        eager_events = drain_events(stream)
        stream._process_stream_event({"message_type": "turn_resumed", "text": "hello there and"})
        resumed_events = drain_events(stream)
        await stream.aclose()
    finally:
        await utils.http_context._close_http_ctx()

    if eager is None:
        assert eager_events == [] and resumed_events == []
    else:
        assert eager_events == [SpeechEventType.PREFLIGHT_TRANSCRIPT]
        assert resumed_events == [SpeechEventType.INTERIM_TRANSCRIPT]


@pytest.mark.parametrize("threshold, expected", [(None, 0.9), (0.8, 0.8)])
def test_forced_commit_guard_follows_the_end_of_turn_threshold(threshold, expected):
    kwargs = {"commit_strategy": "turn_prediction"}
    if threshold is not None:
        kwargs["end_of_turn_threshold"] = threshold
    assert make_stt(**kwargs)._opts.resolved_end_of_turn_threshold == expected


@pytest.mark.parametrize("value, expected", [(None, None), (False, None), (True, ["true"])])
@pytest.mark.asyncio
async def test_filter_background_audio_is_sent_only_when_true(value, expected, monkeypatch):
    kwargs = {"commit_strategy": "turn_prediction"}
    if value is not None:
        kwargs["filter_background_audio"] = value
    utils.http_context._new_session_ctx()
    try:
        params = await connect_url(make_stt(**kwargs), monkeypatch)
    finally:
        await utils.http_context._close_http_ctx()
    assert params.get("filter_background_audio") == expected
