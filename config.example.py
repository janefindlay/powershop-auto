# Powershop Auto-Buyer — configuration
# Copy this file to config.py and fill in your own values.
# config.py is listed in .gitignore and will never be committed.

WIFI_SSID     = "your-wifi-ssid"
WIFI_PASSWORD = "your-wifi-password"

# From the Firebase response in your HAR file (the refreshToken field).
# This is long-lived — no OTP needed once set.
FIREBASE_REFRESH_TOKEN = "AMf-v...paste-your-refresh-token-here"

# Your Powershop account number (found in any API response).
ACCOUNT_NUMBER = "A-XXXXXXXX"

# Set to False only after you've confirmed a dry run looks correct.
DRY_RUN = True

# Skip must-have packs if remaining pack credit covers at least this many months.
MONTHS_BUFFER = 2

# Check for must-have packs every N hours. 6 = four times a day.
CHECK_INTERVAL_HOURS = 6

# NZ timezone offset from UTC in hours (12 = NZST, 13 = NZDT).
# The script uses 12 year-round; a 1-hour drift is fine for this purpose.
NZ_UTC_OFFSET = 12

# Days of the month on which to run the monthly value-pack check.
MONTHLY_CHECK_DAYS = (17, 18, 19)

# ntfy.sh push notification topic. Must be unique — pick something random-ish.
# Subscribe to this topic in the ntfy app on your phone to receive alerts.
NTFY_TOPIC = "powershop-yourname-random123"
