"""
Powershop Auto-Buyer for ESP32 (MicroPython)

On each wake from deep sleep:
  1. Check for must-have packs (buy unless already well-stocked).
  2. On days 17-19 of the month, run the monthly value-pack check.
  3. Sleep until the next check-interval boundary in NZ time.
"""
import machine
import utime
import ntptime
import urequests
import config
import boot
import powershop


# ---------- notifications ----------

def notify(title, message, priority="default"):
    """Send a push notification via ntfy.sh. Silently fails if offline."""
    try:
        resp = urequests.post(
            "https://ntfy.sh/" + config.NTFY_TOPIC,
            data=message.encode(),
            headers={
                "Title": title,
                "Priority": priority,
                "Tags": "electric_plug",
            },
        )
        resp.close()
    except Exception as e:
        print("Notify failed:", e)


# ---------- helpers ----------

def nz_now():
    """Return (year, month, day, hour) in NZ time (UTC + NZ_UTC_OFFSET)."""
    t = utime.localtime(utime.time() + config.NZ_UTC_OFFSET * 3600)
    return t[0], t[1], t[2], t[3]  # year, month, day, hour


def secs_until_next_boundary():
    """
    Seconds until the next CHECK_INTERVAL_HOURS boundary in NZ time.
    Boundaries: 00:00, 06:00, 12:00, 18:00 (for interval=6).
    """
    _, _, _, hour = nz_now()
    interval = config.CHECK_INTERVAL_HOURS
    next_hour = ((hour // interval) + 1) * interval % 24
    hours_away = (next_hour - hour) % 24 or interval
    return hours_away * 3600


def monthly_already_done(month):
    try:
        with open("monthly_done.txt") as f:
            return int(f.read().strip()) == month
    except Exception:
        return False


def mark_monthly_done(month):
    with open("monthly_done.txt", "w") as f:
        f.write(str(month))


# ---------- must-have logic ----------

def run_must_have_check(token):
    packs      = powershop.get_available_packs(token)
    must_haves = [p for p in packs if p["type"] == "Must Have"]

    if not must_haves:
        print("No must-have packs available.")
        return

    pack_credit = powershop.get_pack_credit_cents(token)
    avg_monthly = powershop.get_avg_monthly_spend_cents(token)
    threshold   = avg_monthly * config.MONTHS_BUFFER

    if pack_credit >= threshold:
        msg = "Already have ${:.2f} in packs ({}+ months covered) — skipping.".format(
            pack_credit / 100, config.MONTHS_BUFFER)
        print(msg)
        notify("Powershop — must-have skipped", msg)
        return

    for entry in must_haves:
        pp   = entry["powerpack"]
        name = pp["name"]
        price = float(pp["discountPrice"])
        ok = powershop.purchase_pack(token, pp["templateId"], name, price)
        if ok:
            notify(
                "Powershop — pack bought!",
                "Bought '{}' for ${:.2f}".format(name, price),
                priority="high",
            )
        else:
            notify(
                "Powershop — purchase failed",
                "Could not buy must-have pack '{}'".format(name),
                priority="high",
            )


# ---------- monthly value-pack logic ----------

def run_monthly_check(token):
    balance_cents = powershop.get_balance_cents(token)
    print("Account balance: ${:.2f}".format(balance_cents / 100))

    packs       = powershop.get_available_packs(token)
    value_packs = [p for p in packs if p["type"] == "Value Pack"]

    if balance_cents < 0:
        # Current month not covered — buy Golden Pear first.
        golden_pear = next(
            (p for p in value_packs if "golden pear" in p["powerpack"]["name"].lower()),
            None,
        )
        if golden_pear:
            pp    = golden_pear["powerpack"]
            price = float(pp["discountPrice"])
            ok    = powershop.purchase_pack(token, pp["templateId"], pp["name"], price)
            if ok:
                notify(
                    "Powershop — monthly pack bought",
                    "Balance was ${:.2f} — bought Golden Pear for ${:.2f}".format(
                        balance_cents / 100, price),
                    priority="high",
                )
            else:
                notify(
                    "Powershop — purchase failed",
                    "Tried to buy Golden Pear but it failed. Check your account.",
                    priority="high",
                )
        else:
            msg = "Balance ${:.2f} but Golden Pear not available — no purchase made.".format(
                balance_cents / 100)
            print(msg)
            notify("Powershop — action needed", msg, priority="high")
        return

    # Current month covered — buy the best value pack by discount percentage.
    if not value_packs:
        print("No value packs available.")
        notify("Powershop — monthly check", "Balance OK but no value packs available.")
        return

    best = max(
        value_packs,
        key=lambda p: (
            float(p["powerpack"]["originalPrice"]) - float(p["powerpack"]["discountPrice"])
        ) / float(p["powerpack"]["originalPrice"]),
    )
    pp    = best["powerpack"]
    price = float(pp["discountPrice"])
    discount_pct = (float(pp["originalPrice"]) - price) / float(pp["originalPrice"]) * 100
    ok = powershop.purchase_pack(token, pp["templateId"], pp["name"], price)
    if ok:
        notify(
            "Powershop — monthly pack bought",
            "Balance OK — bought '{}' for ${:.2f} ({:.1f}% off)".format(
                pp["name"], price, discount_pct),
            priority="high",
        )
    else:
        notify(
            "Powershop — purchase failed",
            "Tried to buy '{}' but it failed. Check your account.".format(pp["name"]),
            priority="high",
        )


# ---------- main ----------

def main():
    if not boot.connect(config.WIFI_SSID, config.WIFI_PASSWORD):
        print("WiFi failed — sleeping 30 min then retrying.")
        machine.deepsleep(30 * 60 * 1000)
        return

    try:
        ntptime.settime()
    except Exception as e:
        print("NTP sync failed:", e)

    year, month, day, hour = nz_now()
    print("NZ time: {}-{:02d}-{:02d} {:02d}:xx".format(year, month, day, hour))
    notify("Powershop — started", "Script running at {}-{:02d}-{:02d} {:02d}:xx NZ".format(year, month, day, hour))

    try:
        token = powershop.get_id_token()
    except Exception as e:
        print("Auth failed:", e)
        notify("Powershop — auth failed", "Could not log in. Refresh token may need updating.", priority="high")
        machine.deepsleep(15 * 60 * 1000)
        return

    # Always check for must-have packs.
    try:
        run_must_have_check(token)
    except Exception as e:
        print("Must-have check error:", e)
        notify("Powershop — error", "Must-have check failed: " + str(e), priority="high")

    # Monthly value-pack check: run once on the first wake on a MONTHLY_CHECK_DAY.
    if day in config.MONTHLY_CHECK_DAYS and not monthly_already_done(month):
        try:
            run_monthly_check(token)
            mark_monthly_done(month)
        except Exception as e:
            print("Monthly check error:", e)
            notify("Powershop — error", "Monthly check failed: " + str(e), priority="high")

    sleep_secs = secs_until_next_boundary()
    print("Sleeping {:.1f} hours.".format(sleep_secs / 3600))
    machine.deepsleep(sleep_secs * 1000)


main()
