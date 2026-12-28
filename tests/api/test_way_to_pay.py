"""The preferred way to pay from outside: data from the version before, things that are no way to pay, and what removing leaves behind."""
import json
import sqlite3

import pytest

from tests.running import DETAILS, Running


@pytest.fixture
def shop():
    s = Running()
    yield s
    s.stop()


def test_data_from_before_the_update_loads_and_answers_as_before(tmp_path):
    data = tmp_path / "shop.db"
    db = sqlite3.connect(data)
    db.executescript("""CREATE TABLE people (customer INTEGER PRIMARY KEY, details TEXT NOT NULL);
        CREATE TABLE orders (number INTEGER PRIMARY KEY, buyer INTEGER, total INTEGER, placed INTEGER, delivered INTEGER);
        CREATE TABLE shop (one INTEGER PRIMARY KEY CHECK (one = 1), next INTEGER NOT NULL);
        INSERT INTO orders VALUES (1, 1, 8490, 3, NULL);
        INSERT INTO shop VALUES (1, 2);""")
    db.execute("INSERT INTO people VALUES (1, ?)", (json.dumps(DETAILS["Anna"]),))
    db.commit()
    db.close()
    before = {"details": DETAILS["Anna"], "orders": [{"number": 1, "buyer": 1, "total": 8490, "placed": 3, "delivered": None}]}
    shop = Running(data=data)
    try:
        assert shop.call("Anna", "GET", "/me") == (200, before)
        assert shop.call("Anna", "PUT", "/me/way", {"way": "card"}) == (200, {"done": True})
        assert shop.call("Anna", "GET", "/me") == (200, {**before, "way": "card"})
    finally:
        shop.stop()


def test_a_choice_is_still_there_after_a_restart(shop):
    shop.call("Anna", "PUT", "/me/way", {"way": "mobilePay"})
    again = Running(data=shop.data)
    try:
        assert again.call("Anna", "GET", "/me")[1]["way"] == "mobilePay"
    finally:
        again.stop()


@pytest.mark.parametrize("sent", [None, 1, True, ["card"], {"way": "card"}, "Card", "card ", "mobilepay", "Qvistrand-7731"])
def test_anything_else_is_refused(shop, sent):
    shop.call("Anna", "PUT", "/me/way", {"way": "invoice"})
    assert shop.call("Anna", "PUT", "/me/way", {"way": sent}) == (400, {"refused": "noSuchWay"})
    assert shop.call("Anna", "GET", "/me")[1]["way"] == "invoice"
    assert "Qvistrand" not in shop.log()


@pytest.mark.parametrize("body", [None, {}, [], "card"])
def test_a_request_without_a_choice_changes_nothing(shop, body):
    shop.call("Anna", "PUT", "/me/way", {"way": "invoice"})
    assert shop.call("Anna", "PUT", "/me/way", body)[0] == 400
    assert shop.call("Anna", "GET", "/me")[1]["way"] == "invoice"


def test_the_warehouse_has_no_say(shop):
    shop.call("Anna", "PUT", "/me/way", {"way": "invoice"})
    assert shop.call("warehouse", "PUT", "/me/way", {"way": "card"})[0] == 403
    assert shop.call("warehouse", "DELETE", "/me/way")[0] == 403
    assert shop.call("Anna", "GET", "/me")[1]["way"] == "invoice"


def test_a_removed_choice_leaves_nothing_on_disk(shop):
    shop.call("Anna", "PUT", "/me/way", {"way": "mobilePay"})
    assert b"mobilePay" in shop.data.read_bytes()
    shop.call("Anna", "DELETE", "/me/way")
    shop.stop_only()
    assert b"mobilePay" not in shop.data.read_bytes()
