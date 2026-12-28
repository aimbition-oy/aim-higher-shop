import json

from behave import given, then, when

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


@then('the log doesn\'t hold "{a}", "{b}" or "{c}"')
def silent(context, a, b, c):
    assert not [x for x in (a, b, c) if x in log(context)], log(context)
