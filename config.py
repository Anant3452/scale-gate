"""
Settings for Scale Gate. Edit this file to change the bar, the ICP,
the routing lists or the scoring weights. No code changes needed elsewhere.
"""

# ---------------------------------------------------------------------------
# Scale bar
# ---------------------------------------------------------------------------
DEFAULT_SCALE_BAR = 5_000_000  # 5M monthly active users (or a company-reported equivalent)

# When the only thing we know is how many times the app was installed,
# we assume at least this share of installs are active in a month.
# This is OUR heuristic, not a fact, and is always labelled Low confidence.
INSTALL_FLOOR_RATE = 0.10

# ---------------------------------------------------------------------------
# ICP (ideal customer profile)
# ---------------------------------------------------------------------------
ICP_SEGMENTS = ["Bank", "SFB", "NBFC/lender", "Insurer", "Broker/wealth", "Payments"]

# ---------------------------------------------------------------------------
# Routing lists (used from milestone 2). Names must match "company" in the seed data.
# ---------------------------------------------------------------------------
EXISTING_CUSTOMERS = [
    "PhonePe", "Bajaj Finance", "Bajaj Finserv", "Motilal Oswal", "IIFL",
    "Aditya Birla Capital", "DCB Bank", "Moneyview", "Kissht", "Razorpay",
    "Easebuzz", "IN Prime",
]
COMPETITORS = {
    "Paytm": "Launched 'Paytm Intelligence' (agentic AI for banks and insurers), Sept 2026",
}
INCUMBENT_VENDORS = {
    "Groww": "Ringg AI",
}
INCUMBENT_PENALTY = -10

# ---------------------------------------------------------------------------
# Labels shown in the UI
# ---------------------------------------------------------------------------
FOOTER = (
    "Scale estimates are filters to focus effort, not audited figures. "
    "No message is sent automatically."
)
SEED_NOTE = "Re-check install bands and contacts live; roles and figures change."
NO_DATA = "No public data found"
NO_CONTACT = "No public contact found"

# App-store developer names that differ from the brand (legal entity). Matching stays strict
# otherwise: an app titled "Groww" by an unrelated developer is never accepted.
APP_DEVELOPER_ALIASES = {
    "Groww": ["Billionbrains Garage Ventures"],
}
