"""Pick from a thread the posts that meet the user's conditions and match a position, and find
how each asks to be answered.

    fenix posts [--month "December 2026"] [--check-open]

`--check-open` tags each ranked post that can be answered only by a comment as open or closed,
by reading its page once; a run on the first day of the month does not need it.

The run is written to one Markdown file in the private posts folder: the ranked posts, each with
its channel, its full text and a decision line, then every dropped post with the rule that dropped
it. The user writes the replies.
"""
import sys
from collections import defaultdict
from datetime import datetime, timezone

import yaml

from . import conditions, settings, threads
from .channels import channel
from .embedding import cosine_similarity, embed
from .signal_scan import load_positions

RANK_CHARS = 1500  # how much of a post is embedded for ranking; its opening carries its subject

def load_threads():
    sources = yaml.safe_load(settings.SOURCES_FILE.read_text())
    return [s for s in sources.get("threads", []) if s.get("status") == "active"]


def rank(posts, positions):
    """Each post with its best similarity to any position, highest first."""
    ranked = []
    for post in posts:
        vector = embed(f"{post.head}\n\n{post.body}"[:RANK_CHARS])
        scores = {name: cosine_similarity(vector, p["vector"]) for name, p in positions.items()}
        best = max(scores, key=scores.get)
        ranked.append((scores[best], best, post))
    return sorted(ranked, key=lambda r: r[0], reverse=True)


def openness(ranked, source, open_for_replies=threads.open_for_replies):
    """For each ranked post shown that can be answered only by a comment, "open" or "closed"."""
    return {post.id: "open" if open_for_replies(source, post) else "closed"
            for _, _, post in ranked[:settings.POSTS_SHOWN] if channel(post).kind == "comment"}


def report(title, positions, ranked, verdicts, dropped, tags=None):
    tags = tags or {}
    now = datetime.now(timezone.utc).strftime("%d/%m/%Y %H:%M UTC")
    lines = [f"# {title}", "", f"Run {now} · {settings.EMBED_MODEL} · "
             + ", ".join(f"{n} `{p['digest']}`" for n, p in positions.items()),
             "", f"{len(ranked) + len(dropped)} posts: {len(ranked)} meet the conditions, "
             f"{len(dropped)} dropped. The {min(len(ranked), settings.POSTS_SHOWN)} ranked "
             "highest follow.", "", "## Ranked", ""]
    for score, position, post in ranked[:settings.POSTS_SHOWN]:
        verdict, way = verdicts[post.id], channel(post)
        lines += [f"### {post.head}", "",
                  f"{score:.3f} against {position} · {verdict.reason}"
                  + "".join(f" · {m}" for m in verdict.marks) + f" · [post]({post.url})", "",
                  f"Reply by {way.kind}: {way.target}"
                  + (f" ({tags[post.id]})" if post.id in tags else ""), ""]
        lines += [f"> {line}" if line else ">" for line in post.body.splitlines()]
        lines += ["", "Decision: ", ""]
    lines += ["## Dropped", ""]
    by_reason = defaultdict(list)
    for post, verdict in dropped:
        by_reason[verdict.reason].append(post)
    for reason, posts in sorted(by_reason.items(), key=lambda r: -len(r[1])):
        lines += [f"### {reason} ({len(posts)})", ""]
        lines += [f"- [{p.head}]({p.url})" for p in posts] + [""]
    return "\n".join(lines)


def posts(month=None, check_open=False):
    sources = load_threads()
    if not sources:
        print(f"No active thread in {settings.SOURCES_FILE}.")
        return
    positions = load_positions()
    settings.POSTS_DIR.mkdir(parents=True, exist_ok=True)
    for source in sources:
        title, found = threads.fetch(source, month)
        verdicts = {p.id: conditions.judge(p.head) for p in found}
        kept = [p for p in found if verdicts[p.id].passed]
        dropped = [(p, verdicts[p.id]) for p in found if not verdicts[p.id].passed]
        print(f"{title}: {len(found)} posts, {len(kept)} meet the conditions; ranking them")
        ranked = rank(kept, positions)
        tags = openness(ranked, source) if check_open else {}
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M")
        out = settings.POSTS_DIR / f"{stamp}_{source['type']}.md"
        out.write_text(report(title, positions, ranked, verdicts, dropped, tags))
        print(f"  written to {out}")


def main(args):
    month = None
    if "--month" in args:
        month = args[args.index("--month") + 1]
    posts(month, check_open="--check-open" in args)


if __name__ == "__main__":
    main(sys.argv[1:])
