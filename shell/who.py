"""Who is asking. Signing in is another service's job; it hands out signed tokens, and the shop checks the signature.
For trying things out:  SHOP_SECRET=… python -m shell.who customer 1   or   … warehouse"""
import base64
import binascii
import hashlib
import hmac
import json
import os
import sys


def sign(caller, secret):
    body = base64.urlsafe_b64encode(json.dumps(caller).encode()).decode()
    return f"{body}.{hmac.new(secret.encode(), body.encode(), hashlib.sha256).hexdigest()}"


def read(header, secret):
    """The caller, as the core knows them, or None."""
    body, _, mark = (header or "").removeprefix("Bearer ").partition(".")
    if not body or not hmac.compare_digest(mark.encode(), hmac.new(secret.encode(), body.encode(), hashlib.sha256).hexdigest().encode()):
        return None
    try:
        return json.loads(base64.urlsafe_b64decode(body))
    except (ValueError, binascii.Error):
        return None


def customer(n):
    return {"customer": {"number": n}}


WAREHOUSE = "warehouse"

if __name__ == "__main__":
    a = sys.argv[1:]
    sys.stdout.write(sign(customer(int(a[1])) if a[0] == "customer" else WAREHOUSE, os.environ["SHOP_SECRET"]) + "\n")
