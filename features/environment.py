"""A shop for each scenario. In the test environment (SHOP_URL) all scenarios share the deployed one, each with customers of its own."""
import itertools
import os
import sys
import time

sys.path.insert(0, os.getcwd())
from tests.running import Running  # noqa: E402

numbers = itertools.count(int(time.time()) * 1000)


def before_scenario(context, scenario):
    context.shop = Running()
    context.people = {n: next(numbers) for n in ("Anna", "Ben")} if os.environ.get("SHOP_URL") else {"Anna": 1, "Ben": 2}
    context.log_from = len(context.shop.log())
    context.day = 10


def after_scenario(context, scenario):
    context.shop.stop()
