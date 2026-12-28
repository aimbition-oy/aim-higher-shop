"""Ways to pay on disk: what was saved comes back, and a shop where nobody has chosen reads as one from before."""
from hypothesis import given
from hypothesis import strategies as st

from shell.server import WAYS
from shell.store import Store

ways = st.dictionaries(st.integers(1, 9), st.sampled_from(WAYS), max_size=4).map(lambda d: [list(x) for x in sorted(d.items())])


@given(ways, ways)
def test_saved_ways_come_back(a, b):
    s = Store(":memory:")
    for chosen in (a, b):
        old = s.load()
        s.save(old, {**old, "ways": chosen})
        assert s.load().get("ways", []) == chosen
        assert ("ways" in s.load()) == bool(chosen)
