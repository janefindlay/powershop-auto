# Powershop Auto-Buyer

Automatically buys Powershop NZ power packs on an ESP32 running MicroPython.

- Checks for **must-have packs** every 6 hours and buys them unless you already have months of credit stockpiled.
- On configurable days each month, runs a **value-pack check**: buys Golden Pear if your balance is negative, otherwise buys the highest-discount pack available.
- Sends **push notifications** via [ntfy.sh](https://ntfy.sh) when packs are bought or something needs attention.
- Runs from deep sleep (~10 µA between checks), so it can run indefinitely off a USB power bank.

## Hardware

- Any ESP32 development board
- USB cable (for flashing; can run standalone after)

## Setup

See **[SETUP.md](SETUP.md)** for full step-by-step instructions including how to flash MicroPython, capture your Firebase refresh token from a HAR file, and configure the device.

## Files

| File | Purpose |
|------|---------|
| `config.example.py` | Template — copy to `config.py` and fill in your credentials |
| `boot.py` | WiFi connection helper (runs on every boot) |
| `powershop.py` | Powershop API layer (auth, GraphQL, pack shop) |
| `main.py` | Main logic: must-have check, monthly check, deep sleep |

## Quick start

```
cp config.example.py config.py
# edit config.py with your details
# upload all files to the ESP32 via Thonny
```

## Notes

- `config.py` is in `.gitignore` — your credentials stay local.
- Leave `DRY_RUN = True` until you've verified the output looks correct.
- The ESP32 only supports 2.4 GHz WiFi networks.
