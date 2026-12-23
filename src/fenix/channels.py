"""How a post asks to be answered: by email, through an application form, or under the post.

Rules read the post's text; an address is taken as written, never composed, so a reply cannot go
to an address the post does not give.
"""
import re
from dataclasses import dataclass

# "jobs@acme.com", and the forms posts use to hide it: "jobs at acme dot com", "jobs [at] acme.com".
AT = r"(?:@|\s*[\[(]\s*at\s*[\])]\s*|\s+at\s+)"
DOT = r"(?:\.|\s*[\[(]\s*dot\s*[\])]\s*|\s+dot\s+)"
EMAIL = re.compile(rf"([\w.+-]+){AT}([\w-]+(?:{DOT}[\w-]+)+)", re.I)
PLAIN_AT = re.compile(r"\s+at\s+", re.I)
# Links that lead to an application form rather than to a person.
FORM_LINK = re.compile(
    r"https?://\S*(?:lever\.co|greenhouse\.io|ashbyhq\.com|workable\.com|bamboohr\.com|"
    r"recruitee\.com|smartrecruiters\.com|teamtailor\.com|personio\.\w+|breezy\.hr|"
    r"/careers?\b|/jobs?\b|/apply\b)\S*", re.I)


@dataclass
class Channel:
    kind: str  # "email", "form" or "comment"
    target: str  # the address, the form's link, or the post's link


def find_email(text):
    """The first email address the text gives, written out, or None."""
    for match in EMAIL.finditer(text):
        whole = match.group(0)
        # "at" and "dot" written as plain words count only together, so that a sentence such as
        # "look at acme.com" is not read as an address.
        if PLAIN_AT.search(whole) and not re.search(r"\sdot\s", whole, re.I):
            continue
        domain = re.sub(DOT, ".", match.group(2), flags=re.I)
        return f"{match.group(1)}@{domain}".lower()
    return None


def channel(post):
    """Email when the post gives an address, a form when it links only to one, else a comment."""
    text = f"{post.head}\n{post.body}"
    address = find_email(text)
    if address:
        return Channel("email", address)
    form = FORM_LINK.search(text)
    if form:
        return Channel("form", form.group(0).rstrip(".,;)]}"))
    return Channel("comment", post.url)
