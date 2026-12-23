"""Adapters that fetch a thread of posts and return each post as a first line and a body.

Each kind of source has its own adapter; the conditions, the ranking and the channels see only the
posts it returns, so they work the same on every source.
"""
import html
import re
import time
from dataclasses import dataclass

import requests

HN_SEARCH = "https://hn.algolia.com/api/v1/search_by_date"
HN_ITEM = "https://hn.algolia.com/api/v1/items/{}"
HN_LINK = "https://news.ycombinator.com/item?id={}"
HN_PAGE = "https://news.ycombinator.com/item?id={}"
HN_REPLY_FORM = '<textarea name="text"'
HN_PAUSE = 1.0  # seconds between page requests, so as not to load the site
HEAD_CHARS = 250  # a first line longer than this has run into the post's body


@dataclass
class Post:
    id: str
    head: str  # the first line, where the post states its essentials
    body: str
    url: str


def _plain(fragment):
    # HN shortens a long link's text with "..."; the full address is in the link's href.
    fragment = re.sub(r'<a\s[^>]*href="([^"]+)"[^>]*>.*?</a>', r"\1", fragment, flags=re.S)
    text = re.sub(r"<[^>]+>", "", fragment.replace("<p>", "\n\n"))
    return html.unescape(text).strip()


def split_post(text):
    """The first line and the rest of a post written in HN's HTML, as plain text."""
    first, _, rest = text.partition("<p>")
    head = " ".join(_plain(first).split())
    if len(head) > HEAD_CHARS:
        head = head[:HEAD_CHARS].rsplit(" ", 1)[0]
    return head, _plain(rest)


def hn_thread(title, month=None):
    """The thread posted by the `whoishiring` account whose title starts with `title`, for the
    given month, such as "December 2026", or the latest one."""
    hits = requests.get(HN_SEARCH, params={"tags": "story,author_whoishiring",
                                           "hitsPerPage": 50}, timeout=30).json()["hits"]
    for hit in hits:
        if title in hit["title"] and (month is None or f"({month})" in hit["title"]):
            return hit["objectID"], hit["title"]
    raise LookupError(f"no thread titled {title!r}" + (f" for {month}" if month else ""))


def hn_posts(thread_id):
    """The top-level posts of an HN thread; replies to posts are left out."""
    item = requests.get(HN_ITEM.format(thread_id), timeout=60).json()
    posts = []
    for child in item.get("children", []):
        if not child.get("text"):
            continue
        head, body = split_post(child["text"])
        posts.append(Post(str(child["id"]), head, body, HN_LINK.format(child["id"])))
    return posts


def takes_replies(page):
    """Whether an HN item's page offers a reply form; a closed thread's posts show none."""
    return HN_REPLY_FORM in page


def hn_open(post):
    """Whether the post can still be answered under it. The search service does not say, so the
    post's page is read once."""
    time.sleep(HN_PAUSE)
    page = requests.get(HN_PAGE.format(post.id), headers={"User-Agent": "fenix"}, timeout=30)
    return takes_replies(page.text)


ADAPTERS = {"hn_whoishiring": (hn_thread, hn_posts, hn_open)}


def fetch(source, month=None):
    """The title and posts of the thread a source in `sources.yaml` names."""
    find, read, _ = ADAPTERS[source["type"]]
    thread_id, title = find(source["title"], month)
    return title, read(thread_id)


def open_for_replies(source, post):
    """Whether the post can still be answered under it, by its source's adapter."""
    return ADAPTERS[source["type"]][2](post)
