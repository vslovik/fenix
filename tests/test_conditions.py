"""The rules on first lines taken from a real hiring thread, with the default settings."""
import pytest

from fenix.conditions import judge, pay_top_eur
from fenix.threads import split_post


@pytest.mark.parametrize("head, top", [
    ("WireScreen | NYC - hybrid | Full-time | $180k-$225k + equity |", 225_000 * 0.92),
    ("Mesmer (YC P25) | Founding Engineer | Berlin | ONSITE | €100–140k + 0.5–1% equity",
     140_000),
    ("BREAKFAST Studio | Brooklyn | Full-time | $170k to $200k base + profit share", 184_000),
    ("ClearWatt | London, UK | ONSITE | Full-time | £40k–£60k", 60_000 * 1.17),
    ("Enthought | Tokyo, Japan | Salary: ¥10M to ¥14M per year | Full-time", 14e6 * 0.0061),
    ("Acme | Senior Engineer | Remote (EU) | EUR 120,000 - 150,000", 150_000),
    ("REX | Frankfurt, Germany | REMOTE (Germany) | Full Time | 90k € to 105k €", 105_000),
    ("AI Sound Lab | REMOTE | Full-time (Contractor) | USD 3,000/month", 36_000 * 0.92),
    ("Acme | Senior Engineer | Remote (EU) | Full-time", None),
    ("Acme | raised $20M Series A | Remote (EU) | Full-time", None),
    ("Acme | Remote (EU) | Contract | $90/hr", None),
])
def test_pay_top(head, top):
    found = pay_top_eur(head)
    assert found == pytest.approx(top) if top else found is None


@pytest.mark.parametrize("head, passed, reason", [
    ("PlantingSpace | Full-time | Remote (EU time zone) + Quarterly Meet-ups", True,
     "remote, open to the user's region"),
    ("Mastra YC'25| AI Engineer | REMOTE (AMER or EMEA time zones) | Full-time", True,
     "remote, open to the user's region"),
    ("Grist Labs | Software Engineer | Full-time | NYC OR REMOTE | $100k-$120k + equity", False,
     "pay up to €110,400, below the floor of €130,000"),
    ("Tasig | Founding engineer | REMOTE (US; East Coast time preferred) | 2027", False,
     "remote, limited to another region"),
    ("Qualcomm | Canada | Full Time | Engineer | Remote(Canada)| QEMU", False,
     "remote, limited to another region"),
    ("Shepherd (Series B) | ONSITE | San Francisco, CA & New York City, NY", False,
     "onsite or hybrid outside the user's places"),
    ("We The Flywheel | Agentic QA Engineer | REMOTE (worldwide) | Contract, hourly", False,
     "engagement: hourly"),
    ("Affitor | Software Engineer Intern | San Francisco Bay Area | INTERNS", False,
     "engagement: intern"),
    ("ClearWatt | London, UK | ONSITE (in person, not remote) | Full-time | £40k–£60k", False,
     "onsite or hybrid outside the user's places"),
    ("Acme | Staff Engineer | Milan, Italy | HYBRID | Full-time", False,
     "names a home place and states no pay"),
    ("Acme | Staff Engineer | Milan, Italy | HYBRID | €140k–€170k", True, "names a home place"),
    ("Acme | Staff Engineer | Milan, Italy | HYBRID | €50k–€70k", False,
     "pay up to €70,000, below the floor of €130,000"),
    ("Acme | Engineers | France, Spain, Portugal | HYBRID | Full-time", True,
     "several European countries"),
    ("Acme | AI Architect | Remote | Contract | €100k–€120k", True, "remote"),
    ("Acme | AI Architect | Remote | Full-time | €100k–€120k", False,
     "pay up to €120,000, below the floor of €130,000"),
    ("Common Prefix | Athens, Greece / REMOTE | Full-time | $80k to $160k + equity", True,
     "remote"),
    ("DuckDuckGo - we are looking for candidates that are excited to join us | fully remote",
     True, "remote"),
    ("Software Engineer — Remote — US Only — US Work Authorization Required", False,
     "remote, limited to another region"),
    ("Software Engineer, Platform | We're Hiring (100% US Remote)", False,
     "remote, limited to another region"),
    ("REX | Frankfurt, Germany | REMOTE (Germany) | Full Time | 90k € to 105k €", False,
     "remote, limited to another region"),
    ("Coveo | Multiple roles | Canada, US | Full-time | Hybrid/Remote", False,
     "remote, limited to another region"),
    ("Freelance Senior Software Engineers (Remote, up to $100/hr)", False, "engagement: /hr"),
    ("Location: Rome, Italy | Remote: yes | SEEKING WORK", False,
     "a post by someone seeking work"),
])
def test_judge(head, passed, reason):
    verdict = judge(head)
    assert (verdict.passed, verdict.reason) == (passed, reason)


def test_marks_say_what_a_kept_post_does_not_state():
    assert judge("Acme | AI Engineer | REMOTE | Full-time").marks == ["region unstated",
                                                                    "pay unstated"]
    assert judge("Acme | AI Architect | Remote (EU) | Contract | €120k").marks == [
        "pay up to €120,000", "contract"]


def test_split_post_reads_hn_html():
    head, body = split_post("Acme | Remote (EU) &amp; UK<p>We build <i>agents</i>.<p>Apply.")
    assert head == "Acme | Remote (EU) & UK"
    assert body == "We build agents.\n\nApply."


def test_split_post_takes_the_full_address_of_a_shortened_link():
    text = ('Acme<p>Apply: <a href="https:&#x2F;&#x2F;jobs.ashbyhq.com&#x2F;acme&#x2F;531a3fe8">'
            'https:&#x2F;&#x2F;jobs.ashbyhq.com&#x2F;acme&#x2F;531...</a>')
    assert split_post(text)[1] == "Apply: https://jobs.ashbyhq.com/acme/531a3fe8"
