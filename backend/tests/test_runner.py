from pathlib import Path

from app.crawler.runner import (
    SourceState,
    load_adapters_from_yaml,
    should_disable_source,
    strip_pii,
)


def test_strip_pii_removes_email_and_phone() -> None:
    text = "Contact me at student@example.edu.ph or 0917-555-1234 for details."
    cleaned = strip_pii(text)
    assert cleaned is not None
    assert "student@example.edu.ph" not in cleaned
    assert "0917-555-1234" not in cleaned
    assert "[email]" in cleaned
    assert "[phone]" in cleaned


def test_source_auto_disables_after_five_failures() -> None:
    state = SourceState()
    for _ in range(4):
        state.record_failure("timeout")
        assert state.is_disabled() is False

    state.record_failure("timeout")
    assert should_disable_source(state.failures) is True
    assert state.is_disabled() is True

    state.record_success()
    assert state.is_disabled() is False
    assert state.failures == 0


def test_configured_sources_have_unique_scheduler_ids() -> None:
    config = Path(__file__).resolve().parents[2] / "config" / "sources.yaml"
    adapters = load_adapters_from_yaml(config)
    names = [adapter.name for adapter, _ in adapters]
    assert names
    assert len(names) == len(set(names))
