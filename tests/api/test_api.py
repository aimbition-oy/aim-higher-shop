"""The running shop from outside: what scenarios don't say, because no customer would. Bad requests, lost connections, and where personal data turns up."""
import json
import urllib.request

import pytest

from tests.running import DETAILS, Running

SECRET_WORDS = {"name": "Qvistrand-7731", "email": "qv.7731@mail.example", "address": "Salakatu 7731, Kajaani"}


@pytest.fixture
def shop():
    s = Running()
    yield s
    s.stop()


def on_disk(shop):
    return b"".join(f.read_bytes() for f in shop.data.parent.iterdir() if f.is_file() and f != shop.log_file)


def test_personal_data_is_nowhere_but_in_its_own_table(shop):
    assert shop.call(7, "PUT", "/me", SECRET_WORDS)[0] == 200
    n = shop.call(7, "POST", "/orders", {"total_cents": 777177})[1]["order"]
    seen = [shop.call(c, m, p, b) for c in (8, "warehouse") for m, p, b in (("GET", "/me", None), ("GET", f"/orders/{n}", None), ("POST", "/orders", {"total_cents": 1}),
                                                                             ("GET", f"/orders/{n + 1}", None), ("POST", f"/warehouse/orders/{n + 1}/delivered", None))]
    shop.call(7, "PUT", "/me", {**SECRET_WORDS, "email": 5})                                     # refused, and the refusal repeats nothing
    seen.append(shop.call(7, "PUT", "/me", {"oops": SECRET_WORDS["email"]}))
    for word in [*SECRET_WORDS.values(), "777177"]:
        assert word not in json.dumps(seen) and word not in shop.log(), word
    assert SECRET_WORDS["email"].encode() in on_disk(shop)                                       # the search does find it where it belongs


def test_changed_details_leave_no_old_ones_behind(shop):
    shop.call(7, "PUT", "/me", SECRET_WORDS)
    shop.call(7, "PUT", "/me", DETAILS["Anna"])
    shop.stop_only()
    assert not [w for w in SECRET_WORDS.values() if w.encode() in on_disk(shop)]


@pytest.mark.parametrize("method,path,body,status", [
    ("GET", "/nothing", None, 404), ("DELETE", "/orders/1", None, 404), ("POST", "/orders", {"total_cents": "1"}, 400), ("POST", "/orders", [], 400),
    ("PUT", "/me", {"name": "A"}, 400), ("GET", "/orders/1/../2", None, 404), ("GET", "/orders/" + "9" * 13, None, 404), ("GET", "/warehouse/orders/1/label", None, 403)])
def test_requests_that_make_no_sense(shop, method, path, body, status):
    assert shop.call("Anna", method, path, body)[0] == status


def test_nobody_gets_in_without_a_token(shop):
    for t in ("", "x.y", "e30.00", "Bearer"):
        assert shop.call("Anna", "GET", "/me", token=t or " ")[0] == 401
    with pytest.raises(urllib.error.HTTPError) as e:
        urllib.request.urlopen(shop.url + "/me")
    assert e.value.code == 401


def test_too_much_at_once(shop):
    assert shop.call("Anna", "PUT", "/me", {"name": "x" * 20_000})[0] == 413


def test_it_goes_on_after_a_restart(shop):
    shop.call("Anna", "PUT", "/me", DETAILS["Anna"])
    n = shop.call("Anna", "POST", "/orders", {"total_cents": 8490})[1]["order"]
    again = Running(data=shop.data)
    try:
        assert again.call("Anna", "GET", f"/orders/{n}")[1]["order"]["total"] == 8490
    finally:
        again.stop()
