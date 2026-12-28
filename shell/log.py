"""The only file that may write a log. It takes the core's lines, which can't hold text, and refuses everything else."""
import json
import sys

WHAT = {"registered", "placed", "exported", "labelled", "delivered", "refused", "choiceSaved", "choiceRemoved"}


def write(lines, out=None):
    for x in lines:
        if set(x) != {"day", "what", "order"} or x["what"] not in WHAT or type(x["day"]) is not int or not (x["order"] is None or type(x["order"]) is int):
            raise ValueError("not a log line of the core")
        print(json.dumps(x), file=out or sys.stdout, flush=True)


def fault(e, out=None):
    """Something broke. Only the kind of error: its text could hold what a customer typed."""
    print(json.dumps({"fault": type(e).__name__}), file=out or sys.stdout, flush=True)
