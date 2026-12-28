"""The thin layer around the core. What the core decides is proved, so it isn't tested here."""
import io
import json

import pytest
from hypothesis import given
from hypothesis import strategies as st

from shell import log, who
from shell.server import amount, text
from shell.store import Store

SECRET = "s" * 32
details = st.fixed_dictionaries({k: st.text(min_size=1, max_size=40) for k in ("name", "email", "address")})
order = st.fixed_dictionaries({"buyer": st.integers(1, 9), "total": st.integers(1, 10**6), "placed": st.integers(0, 99), "delivered": st.none() | st.integers(100, 200)})


@st.composite
def worlds(draw):
    orders = [{"number": i + 1, **o} for i, o in enumerate(draw(st.lists(order, max_size=5)))][::-1]
    return {"people": [[c, d] for c, d in sorted(draw(st.dictionaries(st.integers(1, 9), details, max_size=4)).items())], "orders": orders, "next": len(orders) + 1}


@given(worlds(), worlds())
def test_what_was_saved_comes_back(a, b):
    s = Store(":memory:")
    for w in (a, b):
        s.save(s.load(), w)
        assert s.load() == w


def test_a_failed_save_changes_nothing():
    s = Store(":memory:")
    old = s.load()
    with pytest.raises(Exception):
        s.save(old, {**old, "people": [[1, {"name": "Anna"}]], "orders": [{"number": 1}]})
    assert s.load() == old


@given(st.text(min_size=1))
def test_the_log_takes_no_text(t):
    out = io.StringIO()
    for line in ({"day": 1, "what": t, "order": None}, {"day": 1, "what": "placed", "order": t}, {"day": t, "what": "placed", "order": 1}, {"day": 1, "what": "placed", "order": 1, "note": t}):
        if t not in log.WHAT:
            with pytest.raises(ValueError):
                log.write([line], out)
    assert out.getvalue() == ""


def test_a_fault_says_only_what_kind_it_was():
    out = io.StringIO()
    log.fault(KeyError("anna@example.com"), out)
    assert json.loads(out.getvalue()) == {"fault": "KeyError"}


@given(st.integers(1, 10**6), st.integers(0, 200), st.characters(codec="ascii"))
def test_a_changed_token_is_nobody(n, at, c):
    t = who.sign(who.customer(n), SECRET)
    assert who.read(f"Bearer {t}", SECRET) == who.customer(n)
    at %= len(t)
    bent = t[:at] + c + t[at + 1:]
    assert bent == t or who.read(f"Bearer {bent}", SECRET) is None
    assert who.read(f"Bearer {t}", "x" * 32) is None


@pytest.mark.parametrize("bad", [None, 1, "", "x" * 301, ["a"], {"a": 1}])
def test_details_are_short_texts(bad):
    with pytest.raises(ValueError):
        text(bad)


@pytest.mark.parametrize("bad", [None, 0, -1, True, 1.5, "10", 10**9 + 1])
def test_an_amount_is_cents(bad):
    with pytest.raises(ValueError):
        amount(bad)
