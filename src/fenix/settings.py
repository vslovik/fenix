"""Every value Fenix depends on that a person may change: models, addresses, paths, conditions.

Each other module imports its values from here. A value that depends on whose machine runs Fenix,
such as a private folder, is read from the environment, which the untracked `.envrc.local` sets.
"""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

# The local model service, and the two models it runs.
OLLAMA_HOST = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
EMBED_MODEL = "nomic-embed-text"  # turns a text into a vector
CHAT_MODEL = "qwen2.5:7b"  # writes answers and drafts

# Files in the repository.
SEARCH_DIR = ROOT / "search"
SOURCES_FILE = SEARCH_DIR / "sources.yaml"  # feeds and threads
POSITIONS_DIR = SEARCH_DIR / "positions"  # what the user wants to find
PROBES_DIR = SEARCH_DIR / "probes"  # sample postings, marked wanted or not
LOG_FILE = SEARCH_DIR / "signals_log.md"  # every scan, appended by `fenix scan`
RATINGS_FILE = SEARCH_DIR / "ratings.md"  # the user's ratings, appended by `fenix rate`

# Files Fenix keeps for itself, not tracked.
STATE_DIR = ROOT / ".state"
DB_PATH = STATE_DIR / "corpus.db"  # the articles' passages and vectors, built by `fenix ingest`
SEEN_FILE = STATE_DIR / "signal_scan_seen.json"  # items the scan has already logged
BASELINE_FILE = STATE_DIR / "score_baseline.json"  # the last `fenix score` run

# The posts selector's private files, set in `.envrc.local`.
DRAFTS_DIR = Path(os.environ.get("FENIX_DRAFTS", ROOT / "private" / "posts"))  # its output
PROFILE_FILE = Path(os.environ.get("FENIX_PROFILE", ROOT / "private" / "profile.md"))  # the user

# How many ranked posts a run shows, and how many of them get a draft.
POSTS_SHOWN = 10
POSTS_DRAFTED = 5

# The conditions an opening must meet, read from its first line.
# Remote work passes when it is open to one of these, or names no region at all.
OPEN_REGIONS = ["europe", "eu", "emea", "cet", "cest", "utc+1", "gmt+1", "worldwide", "global",
                "anywhere"]
# Countries and cities where the user can be employed, whatever the remote policy.
HOME_PLACES = ["italy", "italia", "milan", "milano", "rome", "roma", "turin", "torino", "bologna",
               "florence", "firenze", "naples", "napoli"]
# A post naming at least this many of these marks a company able to hire across Europe.
EUROPEAN_COUNTRIES = ["uk", "united kingdom", "ireland", "france", "germany", "spain", "portugal",
                      "netherlands", "belgium", "switzerland", "austria", "poland", "sweden",
                      "denmark", "norway", "finland", "czech", "romania", "greece", "italy"]
EUROPEAN_COUNTRIES_MIN = 2
# Words that make a post an engagement the user does not take.
EXCLUDED_ENGAGEMENTS = ["part-time", "part time", "half-time", "hourly", "/hr", "/hour",
                        "per hour", "h/week", "hours/week", "commission", "intern", "interns",
                        "internship", "fractional"]
# Words that make a post a contract rather than employment.
CONTRACT_WORDS = ["contract", "contractor", "freelance"]
# The top of a stated pay range must reach the floor, in euros a year.
PAY_FLOOR_EMPLOYMENT = 130_000
PAY_FLOOR_CONTRACT = 100_000
# Euros per unit of each currency, and the currency assumed when a post names none.
EUR_RATES = {"EUR": 1.0, "USD": 0.92, "GBP": 1.17, "CHF": 1.05, "CAD": 0.67, "JPY": 0.0061}
DEFAULT_CURRENCY = "USD"
# What happens to a post that states no pay: kept and marked, unless it passes only by naming a
# home place, where a missing range usually hides a local salary.
KEEP_UNSTATED_PAY = True
HOME_REQUIRES_PAY = True
