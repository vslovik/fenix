"""Pick from a thread the posts that meet the user's conditions and match a position, and draft
a reply to each for the user to approve and send.

    fenix posts [--month "December 2026"] [--no-drafts]

The run is written to one Markdown file in the drafts folder: the ranked posts with their drafts
and a decision line for each, then every dropped post with the rule that dropped it.
"""
import sys
from collections import defaultdict
from datetime import datetime, timezone

import yaml

from . import conditions, settings, threads
from .embedding import cosine_similarity, embed, generate
from .signal_scan import load_positions

RANK_CHARS = 1500  # how much of a post is embedded for ranking; its opening carries its subject

DRAFT_PROMPT = """You write a short first reply to a job opening, on behalf of the person
described below. Use only facts the description states about the person; claim nothing else.
Start by quoting, in one line, the part of the opening the reply answers. Then write at most
120 words: why this person fits that part, and one question about the role. Plain text, no
greeting line, no signature.

DESCRIPTION OF THE PERSON:
{profile}

THE OPENING:
{post}

REPLY:"""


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


def draft(post, profile):
    return generate(DRAFT_PROMPT.format(profile=profile, post=f"{post.head}\n\n{post.body}"),
                    temperature=0.3)


def report(title, positions, ranked, verdicts, dropped, drafts):
    now = datetime.now(timezone.utc).strftime("%d/%m/%Y %H:%M UTC")
    lines = [f"# {title}", "", f"Run {now} · {settings.EMBED_MODEL} · "
             + ", ".join(f"{n} `{p['digest']}`" for n, p in positions.items()),
             "", f"{len(ranked) + len(dropped)} posts: {len(ranked)} meet the conditions, "
             f"{len(dropped)} dropped. The {min(len(ranked), settings.POSTS_SHOWN)} ranked "
             "highest follow.", "", "## Ranked", ""]
    for score, position, post in ranked[:settings.POSTS_SHOWN]:
        verdict = verdicts[post.id]
        lines += [f"### {post.head}", "",
                  f"{score:.3f} against {position} · {verdict.reason}"
                  + "".join(f" · {m}" for m in verdict.marks) + f" · [post]({post.url})", ""]
        if post.id in drafts:
            lines += ["```", drafts[post.id], "```", "", "Decision: ", ""]
    lines += ["## Dropped", ""]
    by_reason = defaultdict(list)
    for post, verdict in dropped:
        by_reason[verdict.reason].append(post)
    for reason, posts in sorted(by_reason.items(), key=lambda r: -len(r[1])):
        lines += [f"### {reason} ({len(posts)})", ""]
        lines += [f"- [{p.head}]({p.url})" for p in posts] + [""]
    return "\n".join(lines)


def posts(month=None, drafts_wanted=True):
    sources = load_threads()
    if not sources:
        print(f"No active thread in {settings.SOURCES_FILE}.")
        return
    profile = None
    if drafts_wanted:
        if not settings.PROFILE_FILE.exists():
            print(f"No profile at {settings.PROFILE_FILE}; set FENIX_PROFILE, or run with "
                  "--no-drafts.")
            return
        profile = settings.PROFILE_FILE.read_text()
    positions = load_positions()
    settings.DRAFTS_DIR.mkdir(parents=True, exist_ok=True)
    for source in sources:
        title, found = threads.fetch(source, month)
        verdicts = {p.id: conditions.judge(p.head) for p in found}
        kept = [p for p in found if verdicts[p.id].passed]
        dropped = [(p, verdicts[p.id]) for p in found if not verdicts[p.id].passed]
        print(f"{title}: {len(found)} posts, {len(kept)} meet the conditions; ranking them")
        ranked = rank(kept, positions)
        drafts = {}
        if drafts_wanted:
            for i, (_, _, post) in enumerate(ranked[:settings.POSTS_DRAFTED], 1):
                print(f"  drafting {i}/{min(len(ranked), settings.POSTS_DRAFTED)}: {post.head[:60]}")
                drafts[post.id] = draft(post, profile)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M")
        out = settings.DRAFTS_DIR / f"{stamp}_{source['type']}.md"
        out.write_text(report(title, positions, ranked, verdicts, dropped, drafts))
        print(f"  written to {out}")


def main(args):
    month = None
    if "--month" in args:
        month = args[args.index("--month") + 1]
    posts(month, drafts_wanted="--no-drafts" not in args)


if __name__ == "__main__":
    main(sys.argv[1:])
