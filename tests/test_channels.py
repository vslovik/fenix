"""How a post asks to be answered, read from its text."""
import pytest

from fenix.channels import channel, find_email
from fenix.threads import Post


@pytest.mark.parametrize("text, address", [
    ("Email jobs@acme.com with your CV", "jobs@acme.com"),
    ("Write to hiring [at] acme [dot] io", "hiring@acme.io"),
    ("reach us: careers at acme dot co dot uk", "careers@acme.co.uk"),
    ("Contact: First.Last+hn@Acme.com.", "first.last+hn@acme.com"),
    ("look at acme.com for details", None),
    ("We are at 20M users", None),
])
def test_find_email(text, address):
    assert find_email(text) == address


def post(body):
    return Post("1", "Acme | Remote (EU)", body, "https://news.ycombinator.com/item?id=1")


def test_an_address_wins_over_a_form():
    way = channel(post("Apply at https://jobs.lever.co/acme or email jobs@acme.com"))
    assert (way.kind, way.target) == ("email", "jobs@acme.com")


def test_a_form_link_alone_is_a_form():
    way = channel(post("Apply: https://acme.com/careers/ai-engineer."))
    assert (way.kind, way.target) == ("form", "https://acme.com/careers/ai-engineer")


def test_neither_is_a_comment_under_the_post():
    way = channel(post("We build agents. Say hello below."))
    assert (way.kind, way.target) == ("comment", "https://news.ycombinator.com/item?id=1")


def test_comment_only_posts_are_tagged_open_or_closed():
    from fenix.posts import openness
    by_email = post("Email jobs@acme.com")
    closed = Post("2", "Beta | Remote", "Say hello below.", "u2")
    still_open = Post("3", "Gamma | Remote", "Say hello below.", "u3")
    ranked = [(0.9, "p", by_email), (0.8, "p", closed), (0.7, "p", still_open)]
    assert openness(ranked, {}, open_for_replies=lambda s, p: p.id == "3") == {
        "2": "closed", "3": "open"}


def test_takes_replies_reads_the_reply_form():
    from fenix.threads import takes_replies
    assert takes_replies('<form><textarea name="text" rows="8"></textarea></form>')
    assert not takes_replies("<table><tr><td>a post</td></tr></table>")
