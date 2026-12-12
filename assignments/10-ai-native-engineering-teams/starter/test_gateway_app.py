"""Routing and fallback tests. litellm.completion is replaced, so no model is needed."""
from types import SimpleNamespace

import litellm
import pytest

import gateway_app as gw


@pytest.fixture
def provider(monkeypatch):
    """Fake provider: records the models called and fails for any model in `down`."""
    state = SimpleNamespace(calls=[], down={})

    def completion(model, **kwargs):
        state.calls.append(model)
        if model in state.down:
            raise state.down[model]
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=" ok "))],
            usage=SimpleNamespace(prompt_tokens=5, completion_tokens=2),
        )

    monkeypatch.setattr(litellm, "completion", completion)
    return state


def timeout(model):
    return litellm.Timeout(message="too slow", model=model, llm_provider="ollama")


def test_tasks_use_different_models(provider):
    gw.classify_sentiment("nice")
    gw.explain_bug("x = 1")
    assert provider.calls == [gw.EASY_MODEL, gw.HARD_MODEL]
    assert gw.EASY_MODEL != gw.HARD_MODEL


def test_unknown_task_is_rejected(provider):
    with pytest.raises(ValueError, match="unknown task"):
        gw.route("medium", "hi")
    assert provider.calls == []


@pytest.mark.parametrize("error", [timeout(gw.HARD_MODEL), ConnectionError("down")])
def test_falls_back_once_on_error_or_timeout(provider, error):
    provider.down[gw.HARD_MODEL] = error
    result = gw.route("hard", "hi")
    assert provider.calls == [gw.HARD_MODEL, gw.FALLBACK_MODEL]
    assert (result.text, result.model, result.used_fallback) == ("ok", gw.FALLBACK_MODEL, True)


def test_easy_route_is_backed_up_by_the_strong_model(provider):
    provider.down[gw.EASY_MODEL] = ConnectionError("down")
    assert gw.route("easy", "hi").model == gw.HARD_MODEL
    assert provider.calls == [gw.EASY_MODEL, gw.HARD_MODEL]


@pytest.mark.parametrize("task", ["easy", "hard"])
def test_stops_after_two_attempts_when_everything_is_down(provider, task):
    provider.down = {m: ConnectionError(m) for m in (gw.EASY_MODEL, gw.HARD_MODEL)}
    with pytest.raises(ConnectionError):
        gw.route(task, "hi")
    assert len(provider.calls) == 2


def test_a_model_is_never_its_own_backup(provider, monkeypatch):
    monkeypatch.setattr(gw, "HARD_MODEL", gw.FALLBACK_MODEL)
    provider.down[gw.FALLBACK_MODEL] = ConnectionError("down")
    with pytest.raises(ConnectionError):
        gw.call_model(gw.FALLBACK_MODEL, "hi")
    assert provider.calls == [gw.FALLBACK_MODEL]
