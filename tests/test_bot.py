"""Unit tests for the vibecoding gateway (no network, no secrets)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import bot
from scripts.sync_repo import merge_events


def test_agent_request_match():
    ok, agent, prompt = bot.is_agent_request("@hermes rebuild the view")
    assert (ok, agent, prompt) == (True, "hermes", "rebuild the view")


def test_agent_request_unknown_agent():
    ok, _, _ = bot.is_agent_request("@claude do things")
    assert ok is False


def test_agent_request_plain_chat():
    assert bot.is_agent_request("just talking")[0] is False


def test_sanitize_filename():
    assert bot.sanitize_filename("rebuild the calendar view!") == "rebuild_the_calendar_view_"
    assert bot.sanitize_filename("") == "run"


def test_split_message_short():
    assert bot.split_message("hi") == ["hi"]


def test_split_message_long_splits_on_lines():
    text = "a\n" * 3000
    chunks = bot.split_message(text)
    assert len(chunks) > 1
    assert all(len(c) <= 4000 for c in chunks)


def test_extract_chat_reply_prefers_hermes_box():
    raw = "Query: hello\n╭─ Hermes ────╮\n│ real answer\n╰─────────╯\n"
    assert bot.extract_chat_reply(raw) == "real answer"


def test_extract_chat_reply_fallback():
    assert "hello" in bot.extract_chat_reply("Query: x\nhello world")


def test_merge_events_local_wins():
    merged = merge_events({"1": {"title": "mine"}}, {"1": {"title": "theirs"}, "2": {"title": "keep"}})
    assert merged == {"1": {"title": "mine"}, "2": {"title": "keep"}}


def test_merge_events_rejects_lists():
    try:
        merge_events([], {})
    except ValueError:
        return
    raise AssertionError("expected ValueError")


def test_int_env_fallback(monkeypatch):
    monkeypatch.setenv("CHAT_TIMEOUT", "not-a-number")
    assert bot._int_env("CHAT_TIMEOUT", 300) == 300
