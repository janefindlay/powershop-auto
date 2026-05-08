# Powershop Auto-Buyer — ESP32 Setup

## What you need
- ESP32 development board (any variant)
- USB cable
- Thonny IDE (free): https://thonny.org

---

## Step 1 — Flash MicroPython onto the ESP32

1. Download the latest ESP32 MicroPython firmware (.bin) from:
   https://micropython.org/download/ESP32_GENERIC/
2. In Thonny: Tools → Options → Interpreter → MicroPython (ESP32)
3. Click "Install or update MicroPython" and select the .bin file
4. Flash it

---

## Step 2 — Get your Firebase refresh token

1. Open Chrome or Edge and go to `app.powershop.nz`
2. Press **F12** to open DevTools, then click the **Network** tab
3. Check **Preserve log** (checkbox near the top of the Network tab)
4. Log in to your Powershop account
5. Once logged in, type `token` in the filter bar at the top of the Network tab
6. Click the request to `securetoken.googleapis.com`
7. Click the **Response** tab in the right panel
8. Copy the value of `"refresh_token"` (starts with `AMf-v...`)
9. Paste it into `config.py` as `FIREBASE_REFRESH_TOKEN`

---

## Step 3 — Set up ntfy notifications

The device sends push notifications to your phone via [ntfy.sh](https://ntfy.sh) — a free, no-account-required notification service.

1. Install the **ntfy** app on your phone (available on Android and iOS)
2. Pick a topic name — this is like a private channel, so make it unique and hard to guess (e.g. `powershop-yourname-random123`)
3. In the ntfy app, tap **+** and subscribe to your topic
4. Put your topic name in `config.py` as `NTFY_TOPIC`

That's it — no account or API key needed. The ESP32 posts to `https://ntfy.sh/<your-topic>` and your phone receives the notification.

---

## Step 4 — Edit config.py

Open `config.py` and fill in:
- `WIFI_SSID` and `WIFI_PASSWORD` — your home WiFi
- `FIREBASE_REFRESH_TOKEN` — from Step 2
- `ACCOUNT_NUMBER` — find yours in any API response (e.g. HAR file), format is `A-XXXXXXXX`
- `NTFY_TOPIC` — from Step 3
- Leave `DRY_RUN = True` for now

---

## Step 5 — Upload files to the ESP32

In Thonny, connect to the ESP32, then upload all four files:
- `boot.py`
- `config.py`
- `powershop.py`
- `main.py`

---

## Step 6 — Test with dry run

With `DRY_RUN = True` in config.py, press the reset button on the ESP32
(or run `main.main()` in the Thonny shell). You should see output like:

```
NZ time: 2026-05-06 09:xx
No must-have packs available.
Sleeping 3.2 hours.
```

Or on the 17th–19th:
```
Account balance: $-12.34
Balance negative — buying Golden Pear.
DRY RUN: would buy 'Golden Pear' for $175.00
```

---

## Step 7 — Go live

Once dry run looks correct and the purchase endpoint is confirmed:
1. Set `DRY_RUN = False` in `config.py`
2. Re-upload `config.py`
3. Reset the ESP32

The device will deep-sleep between checks (~10µA draw) and wake every
6 hours to check for must-have packs, and once in the 17th–19th window
each month for the value-pack check.

---

## Troubleshooting

**WiFi fails**: Check SSID/password. The ESP32 only supports 2.4GHz networks.

**Auth fails**: The refresh token may have expired (rare, but happens if
Powershop revokes sessions). Log back in via the website and capture a new
HAR to get a fresh refresh token.

**Purchase fails with 404/405**: The purchase endpoint URL needs to be
confirmed — see Step 6.
