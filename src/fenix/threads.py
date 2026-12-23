"""Adapters that fetch a thread of posts and return each post as a first line and a body.

Each kind of source has its own adapter; the conditions, the ranking and the drafts see only the
posts it returns, so they work the same on every source.
"""
import html
import re
from dataclasses import dataclass

import requests

HN_SEARCH = "https://hn.algolia.com/api/v1/search_by_date"
HN_ITEM = "https://hn.algolia.com/api/v1/items/{}"
HN_LINK = "https://news.ycombinator.com/item?id={}"
HEAD_CHARS = 250  # a first line longer than this has run into the post's body


@dataclass
class Post:
    id: str
    head: str  # the first line, where the post states its essentials
    body: str
    url: str


def _plain(fragment):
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


ADAPTERS = {"hn_whoishiring": (hn_thread, hn_posts)}


def fetch(source, month=None):
    """The title and posts of the thread a source in `sources.yaml` names."""
    find, read = ADAPTERS[source["type"]]
    thread_id, title = find(source["title"], month)
    return title, read(thread_id)
