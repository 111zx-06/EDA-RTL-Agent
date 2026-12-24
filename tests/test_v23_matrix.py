import pytest
from src.utils.config import AppConfig, load_config


def test_defaults_without_env(tmp_path,monkeypatch):
    for k in ("MODEL","EXPLORE_MODEL","REASONING_EFFORT","EXPLORE_REASONING_EFFORT"):
        monkeypatch.delenv("DEEPSEEK_"+k, raising=False)
    for cfg in (AppConfig(),load_config(tmp_path/"absent")):
        assert cfg.deepseek_model == cfg.deepseek_explore_model == "deepseek-flash"
        assert cfg.deepseek_reasoning_effort == cfg.deepseek_explore_reasoning_effort == "none"


def test_reservation_on_crash(tmp_path):
    from scripts.v23_ledger import Ledger
    ledger = Ledger(tmp_path,.1)
    assert ledger.reserve("one",10000,9000,{})
    assert not Ledger(tmp_path,.1).reserve("two",5000,10000,{})
    assert ledger.balance()["reserved"] == 92000


def test_missing_usage_halts(tmp_path):
    from scripts.v23_ledger import Ledger
    ledger = Ledger(tmp_path,10)
    ledger.reserve("a",200,300,{})
    ledger.settle("a",None)
    assert not ledger.reserve("b",20,50,{})
    assert ledger.balance()["reserved"] > 0


def test_manifest_pairing():
    from scripts.v23_matrix import build_tasks
    tasks = build_tasks(2, [str(i) for i in range(4)])
    assert len(tasks)==56
    for x,y in zip(tasks[::2], tasks[1::2]):
        assert (x["case"],x["repeat"]) == (y["case"],y["repeat"])
        assert {x["variant"],y["variant"]} == {"D","V23"}
    assert tasks[0]["variant"] != tasks[24]["variant"]


def test_ledger_usage(tmp_path):
    from scripts.v23_ledger import Ledger
    a = Ledger(tmp_path,10)
    a.reserve("r",200,400,{})
    a.settle("r",dict(prompt_tokens=100,completion_tokens=200))
    assert a.balance()["spent"]==1800 and a.balance()["reserved"]==0
    with pytest.raises(ValueError):
        a.settle("r",None)


def test_bad_request_stops_dispatch(tmp_path):
    from types import SimpleNamespace
    from scripts.v23_ledger import Ledger, instrument

    called = 0

    def boom(**kw):
        nonlocal called
        called += 1
        raise RuntimeError("HTTP 400 Bad Request")

    client = SimpleNamespace(
        _client=SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=boom))),
        config=SimpleNamespace(deepseek_max_retries=2),
    )
    ledger = Ledger(tmp_path, 10)
    instrument(client, ledger, dict(exp="A", suite="public", case="c1", repeat=1, variant="V23"))
    create = client._client.chat.completions.create

    # Unexpected model or reasoning_effort rejected before calling create
    with pytest.raises(ValueError):
        create(model="deepseek-chat", reasoning_effort="none", max_tokens=100, messages=[{"role": "user", "content": "x"}])
    with pytest.raises(ValueError):
        create(model="deepseek-flash", reasoning_effort="high", max_tokens=100, messages=[{"role": "user", "content": "x"}])
    assert called == 0

    # Transport/API error preserves reservation and halts subsequent dispatch
    with pytest.raises(RuntimeError, match="HTTP 400"):
        create(model="deepseek-flash", reasoning_effort="none", max_tokens=100, messages=[{"role": "user", "content": "x"}])
    assert called == 1
    bal = ledger.balance()
    assert bal["halted"] and bal["reserved"] > 0
    assert not ledger.reserve("after", 10, 10, {})

