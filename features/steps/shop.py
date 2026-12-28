import json

import parse
from behave import given, register_type, then, when

from tests.running import DETAILS


def ask(context, name, method, path, body=None):
    context.status, context.answer = context.shop.call(context.people.get(name, name), method, path, body, context.day)
    return context.status, context.answer


def log(context):
    return context.shop.log()[context.log_from:]


@given("{name} has given her details")
@given("{name} has given his details")
def register(context, name):
    assert ask(context, name, "PUT", "/me", DETAILS[name])[0] == 200


@given("{name} hasn't given his details")
def nothing(context, name):
    pass


@given("{name} has ordered a coat for {euros:f}")
def ordered(context, name, euros):
    register(context, name)
    order(context, name, euros)
    placed(context, name)


@given("the coat has been delivered")
def delivered(context):
    assert ask(context, "warehouse", "POST", f"/warehouse/orders/{context.order}/delivered")[0] == 200, context.answer


@when("{name} orders a coat for {euros:f}")
def order(context, name, euros):
    ask(context, name, "POST", "/orders", {"total_cents": round(euros * 100)})


@when("{name} looks at that order")
def look(context, name):
    ask(context, name, "GET", f"/orders/{context.order}")


@when("the warehouse prints the label")
def label(context):
    ask(context, "warehouse", "GET", f"/warehouse/orders/{context.order}/label")


@when("{name} asks for her data")
def data(context, name):
    ask(context, name, "GET", "/me")


@then("{name}'s order is placed")
def placed(context, name):
    assert context.status == 201, context.answer
    context.order = context.answer["order"]


@then("{name} is told to give an address first")
def no_address(context, name):
    assert (context.status, context.answer) == (409, {"refused": "noAddress"}), context.answer


@then("{name} sees {euros:f}")
def sees(context, name, euros):
    assert context.status == 200 and context.answer["order"]["total"] == round(euros * 100), context.answer


@then("{name} is told there is no such order")
def unknown(context, name):
    assert (context.status, context.answer) == (404, {"refused": "unknown"}), context.answer


@then('the label shows "{name}" and "{address}"')
def shows(context, name, address):
    assert (context.status, context.answer) == (200, {"name": name, "address": address}), context.answer


@then("the warehouse is refused")
def refused(context):
    assert context.status == 403, context.answer


@then("{name} gets her name, her email, her address and {n:d} order")
def export(context, name, n):
    assert context.status == 200 and context.answer["details"] == DETAILS[name] and len(context.answer["orders"]) == n, context.answer


@then("the log mentions that order")
def mentions(context):
    assert context.order in [json.loads(x).get("order") for x in log(context).splitlines()], log(context)


@then('the log doesn\'t hold "{a}", "{b}", "{c}"')
def silent(context, a, b, c):
    assert not [x for x in (a, b, c) if x in log(context)], log(context)


# The preferred way to pay

WAYS = {"invoice": "invoice", "card": "card", "MobilePay": "mobilePay"}           # the business's word, the shop's word


@parse.with_pattern("|".join(WAYS))
def way_word(word):
    return WAYS[word]


register_type(Way=way_word)


def my_data(context, name):
    assert ask(context, name, "GET", "/me")[0] == 200, context.answer
    return context.answer


@given("{name} has no way to pay saved")
@given("{name} has chosen nothing")
def no_way(context, name):
    pass


@given("{name} has chosen {way:Way}")
def chosen(context, name, way):
    choose(context, name, way)
    saved(context)


@given("{name} gave her address and ordered a coat before the update")
def before_the_update(context, name):
    ordered(context, name, 84.90)                                   # all that could be done then


@when("{name} chooses {way:Way}")
def choose(context, name, way):
    ask(context, name, "PUT", "/me/way", {"way": way})


@when("{name} removes her choice")
def remove(context, name):
    ask(context, name, "DELETE", "/me/way")


@when('{name} sends "{sent}" as her way to pay')
def send(context, name, sent):
    ask(context, name, "PUT", "/me/way", {"way": sent})


@when("{name} sends an empty choice")
def send_nothing(context, name):
    send(context, name, "")


@when("{name} asks for his data")
def his_data(context, name):
    data(context, name)


@when('{name} changes her delivery address to "{address}"')
def move(context, name, address):
    ask(context, name, "PUT", "/me", {**DETAILS[name], "address": address})


@then("the choice is saved")
def saved(context):
    assert (context.status, context.answer) == (200, {"done": True}), context.answer


@then("it is refused")
def no_such_way(context):
    assert (context.status, context.answer) == (400, {"refused": "noSuchWay"}), context.answer


@then("{name}'s data shows {way:Way} as her way to pay")
@then("{name}'s data shows {way:Way} as his way to pay")
def shows_way(context, name, way):
    assert my_data(context, name).get("way") == way, context.answer


@then("{name}'s data shows that nothing is chosen")
def shows_no_way(context, name):
    assert my_data(context, name).get("way") is None, context.answer


@then("{name} sees that nothing is chosen")
def sees_no_way(context, name):
    assert context.status == 200 and context.answer.get("way") is None, context.answer


@then("{name} gets the same answer as when there was a choice to remove")
def same_answer(context, name):
    got = (context.status, context.answer)
    chosen(context, "Ben", "card")                                  # somebody who does have a choice to remove
    remove(context, "Ben")
    assert got == (context.status, context.answer) == (200, {"done": True}), (got, context.answer)


@then('"{sent}" is kept nowhere, not even in the log')
def kept_nowhere(context, sent):
    kept = log(context).encode()
    if data_file := getattr(context.shop, "data", None):            # in the test environment only the log can be read
        kept += b"".join(f.read_bytes() for f in data_file.parent.iterdir() if f.is_file())
    assert not [x for x in (sent, sent.replace(" ", "")) if x.encode() in kept], "it was kept"


@then("the label does not show {way:Way}")
def label_without_way(context, way):
    assert way.lower() not in json.dumps(context.answer).lower(), context.answer


@then("{name} learns nothing about {other}'s choice of {way:Way}")
def learns_nothing(context, name, other, way):
    assert way.lower() not in json.dumps(context.answer).lower(), context.answer


@then("the log says that a choice was saved and removed")
def log_of_choice(context):
    assert {"choiceSaved", "choiceRemoved"} <= {json.loads(x).get("what") for x in log(context).splitlines()}, log(context)


@then("the log does not say {way:Way}")
def log_without_way(context, way):
    assert way.lower() not in log(context).lower(), log(context)


@then("the log does not say that it was {name}")
def log_without_name(context, name):
    lines = [json.loads(x) for x in log(context).splitlines()]
    assert name not in log(context) and all(set(x) == {"day", "what", "order"} and x["order"] is None for x in lines), log(context)


@then('{name}\'s address is still "{address}"')
@then('{name}\'s address is now "{address}"')
def address_is(context, name, address):
    assert my_data(context, name)["details"]["address"] == address, context.answer


@then('the parcel is addressed to "{address}"')
def addressed(context, address):
    label(context)
    assert context.status == 200 and context.answer["address"] == address, context.answer
