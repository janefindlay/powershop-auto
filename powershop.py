"""
Powershop API layer.

All amounts are in cents (NZD × 100). Negative balance = money owed.
"""
import os
import binascii
import ujson
import urequests
import config

_FIREBASE_API_KEY  = "AIzaSyCYCKXQhGmo7haJxAAyO_7mIPrV7jtxsK8"
_GQL_URL           = "https://api.powershop.nz/v1/graphql/"
_PACKS_LIST_URL    = "https://powerpacks.powershop.nz/v2/powerpacks"
_PACKS_BUY_URL     = "https://powerpacks.powershop.nz/v1/powerpacks/{}/pay-later"
_TOKEN_URL         = "https://securetoken.googleapis.com/v1/token?key=" + _FIREBASE_API_KEY


def _uuid():
    """Generate a random UUID v4 string."""
    b = bytearray(os.urandom(16))
    b[6] = (b[6] & 0x0F) | 0x40
    b[8] = (b[8] & 0x3F) | 0x80
    h = binascii.hexlify(b).decode()
    return "{}-{}-{}-{}-{}".format(h[0:8], h[8:12], h[12:16], h[16:20], h[20:32])


def _post_json(url, body, headers=None):
    h = {"Content-Type": "application/json"}
    if headers:
        h.update(headers)
    resp = urequests.post(url, data=ujson.dumps(body), headers=h)
    result = resp.json()
    resp.close()
    return result


def get_id_token():
    """Exchange the stored refresh token for a fresh Firebase idToken."""
    data = _post_json(_TOKEN_URL, {
        "grant_type": "refresh_token",
        "refresh_token": config.FIREBASE_REFRESH_TOKEN,
    })
    return data["id_token"]


def _gql(token, op, query, variables):
    data = _post_json(
        _GQL_URL + "?opName=" + op,
        {"operationName": op, "query": query, "variables": variables},
        headers={"Authorization": "Bearer " + token},
    )
    if "errors" in data:
        raise RuntimeError("GraphQL error: " + str(data["errors"]))
    return data["data"]


# ---------- account info ----------

_BALANCE_QUERY = (
    "query accountViewer($b:[BrandChoices]){"
    "viewer{accounts(allowedBrandCodes:$b)"
    "{...on AccountType{balance(includeAllLedgers:true)}}}}"
)

def get_balance_cents(token):
    """Current account balance in cents. Negative means money is owed."""
    data = _gql(token, "accountViewer", _BALANCE_QUERY, {"b": ["POWERSHOP"]})
    return data["viewer"]["accounts"][0]["balance"]


_VOUCHERS_QUERY = (
    "query VouchersForAccount($a:ID!,$r:Boolean!,$f:Int){"
    "vouchersForAccount(accountNumber:$a,redeemableOnly:$r,first:$f)"
    "{edges{node{balance}}}}"
)

def get_pack_credit_cents(token):
    """Total remaining credit across all purchased-but-unredeemed packs, in cents."""
    data = _gql(token, "VouchersForAccount", _VOUCHERS_QUERY, {
        "a": config.ACCOUNT_NUMBER,
        "r": True,
        "f": 100,
    })
    return sum(e["node"]["balance"] for e in data["vouchersForAccount"]["edges"])


_TXN_QUERY = (
    "query transactions($a:String!,$f:Int){"
    "account(accountNumber:$a){"
    "transactions(first:$f){edges{node{amount postedDate __typename}}}}}"
)

def get_avg_monthly_spend_cents(token):
    """Estimate average monthly spend from charges in the last 90 days."""
    data = _gql(token, "transactions", _TXN_QUERY, {
        "a": config.ACCOUNT_NUMBER,
        "f": 100,
    })
    import utime
    now_epoch = utime.time()
    cutoff    = now_epoch - 90 * 86400
    total = 0
    for edge in data["account"]["transactions"]["edges"]:
        node = edge["node"]
        if node["__typename"] != "Charge":
            continue
        amt = node.get("amount", 0)
        if amt <= 0:
            continue
        # postedDate is "YYYY-MM-DD"; parse it
        try:
            y, m, d = node["postedDate"].split("-")
            posted = utime.mktime((int(y), int(m), int(d), 0, 0, 0, 0, 0))
        except Exception:
            continue
        if posted >= cutoff:
            total += amt
    return total // 3 if total else 15000  # fallback $150/month


# ---------- pack shop ----------

def get_available_packs(token):
    """Return list of available packs from the shop (errors filtered out)."""
    resp = urequests.get(
        _PACKS_LIST_URL,
        headers={
            "x-account-number": config.ACCOUNT_NUMBER,
            "Authorization": "Bearer " + token,
        },
    )
    data = resp.json()
    resp.close()
    return [e for e in data["data"] if not e.get("error")]


def purchase_pack(token, template_id, pack_name, price):
    """
    Buy a pack. Returns True on success.

    Endpoint confirmed from HAR: POST /v1/powerpacks/{templateId}/pay-later
    Empty body. Requires x-account-number and a fresh x-journey-id UUID.
    """
    if config.DRY_RUN:
        print("DRY RUN: would buy '{}' for ${:.2f}".format(pack_name, price))
        return True

    resp = urequests.post(
        _PACKS_BUY_URL.format(template_id),
        data=b"",
        headers={
            "x-account-number": config.ACCOUNT_NUMBER,
            "x-journey-id":     _uuid(),
            "Authorization":    "Bearer " + token,
            "content-length":   "0",
        },
    )
    status = resp.status_code
    body   = resp.text
    resp.close()

    if status == 200:
        print("Purchased '{}' for ${:.2f}".format(pack_name, price))
        return True

    print("Purchase FAILED ({}): {}".format(status, body[:200]))
    return False
