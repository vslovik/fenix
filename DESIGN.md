# Fenix design

Anyone following a market, whether for the roles a field offers or the tools it adopts, receives
more than they can read: newsletters, blogs, monthly threads. Most of them publish a feed, a list
of their latest items that a program can read, each with a title, a summary of a line or two and
a link to the full text; the newsletter Latent Space, on AI engineering, publishes one. Fenix
does two things with that stream. It ranks each new item against a description the user writes
in prose, called a *position*, such as *"Information about agent roles"*, so the closest matches
come first. And it keeps the full text of everything the feeds publish, so that the user can
ask questions about it, such as *"What changed in agent tooling this month?"*, whatever the
positions say, and get answers that cite the passage behind each claim.

## Similarity rather than keywords

There are two ways to pick the items worth reading out of a stream. A keyword filter keeps the
items that contain words the user chose in advance, and misses every item that describes the
same thing in other words; the items worth finding rarely use the words a job title suggests. A
similarity score turns each item and the user's description into vectors, lists of numbers an
embedding model produces so that texts with similar meanings point in similar directions, and
ranks the items by how close their direction is to the description's. The description can then
be a paragraph of prose rather than a title someone has already invented. For example, a keyword
filter for *"AI engineer"* misses an article about how a team tested whether its agents' answers
held up, while the position *"I want to design how agents call tools and to measure whether their
answers hold up"* ranks that article near the top, although the two share few words.

Fenix ranks by similarity, and similarity does not understand "not". The position *"Information
about agent roles, except in crypto"* moves closer to articles about crypto, because the word is
in it. Written as *"Information about agent roles"*, it no longer pulls those articles up, though
it cannot push them down either.

## Components

Fenix has five components:

- the positions: descriptions in prose that act as search queries, against which the stream is
  ranked;
- the scan, which reads the feeds the user follows and ranks each new item against every
  position;
- the answering, which takes a question the user asks and answers it from the full text the
  feeds have published, citing the passages behind each claim;
- the instruments, which measure whether the items the scan puts first for a position are the
  ones the user wanted when writing it.
- the posts selector, which picks from a thread the posts that meet the user's conditions and
  match a position, and drafts a reply to each for the user to approve and send.

## Positions

A position is a text file in `search/positions/`, one file per description. Everything in the
file below its header is turned into a single vector, and every item is ranked by how close its
own vector's direction is to that one. The header, a block at the top of the file, holds what
must stay out of the vector: tags that label the position in the scan's results, and notes about
the description. A note written in the body would be embedded with the description and pull the
vector towards itself. How to write a file is set out in
[search/positions/README.md](search/positions/README.md).

A short position, with its header:

```
---
tags: [job-search]
note: this line is kept out of the vector
---
Information about agent roles: designing how agents call tools,
and measuring whether their answers hold up.
```

Any number of positions can sit side by side, and the scan ranks every new item against each of
them, so one run reads the stream from several angles at once: a role wanted, a role to fill, a
tool being watched. Fenix makes no difference between them; each is a description, and each gets
its own ranking.

One rule for writing a position follows from how embeddings work: a position states only what is
wanted, since a negation pulls the vector towards what it rejects, as the section on similarity
shows.

## The scan

The user keeps the list of feeds to follow in `search/sources.yaml`:

```yaml
- name: "Latent Space"
  url: "https://www.latent.space/feed"
  status: active
- name: "r/LLMDevs"
  url: "https://www.reddit.com/r/LLMDevs/new/.rss"
  status: blocked
  note: "Reddit refuses requests from programs; needs an authenticated client."
- name: "MLOps Community Slack"
  url: "https://mlops.community/"
  status: manual
  note: "No public feed. Check by hand."
```

Each entry gives a feed's name, its address and its status. An active feed is read on every scan.
A feed known to fail is kept with the reason, so that it is not retried blindly. A source that
publishes no feed is kept to be checked by hand, so that it is not forgotten. The list holds what
the user has chosen to follow, and changes as sources prove worth reading or not.

Each scan reads the active feeds and keeps only the items it has not seen before, recording the
ones it reads so that the next scan starts where this one stopped. For each new item it embeds the
title and the summary the feed carries, not the full article, and compares the item's vector with
every position's. It then writes to [search/signals_log.md](search/signals_log.md), for each
position, the new items ranked from the closest to the furthest, each with its score: the cosine
similarity of the two vectors, a number up to 1, higher for a closer direction.

Before each position's results, the scan writes one line that records what produced them:

```
`<hash>` · <embedding model> · <length> chars · max <score> · median <score> · min <score>
```

The hash is computed from the position's text as embedded, with its header removed, so a change of
a single word gives a new hash. Without it, a score that moved between two scans could mean that
the stream changed or that the position was edited, and the log could not tell which. The model's
name does the same for a change of model. The highest, middle and lowest scores record each scan's
range, so that a series exists when one is needed; none of it can be added to past scans, which is
why every scan writes it.

## The answering

A question such as *"What changed in agent tooling this month?"* cannot be answered from titles
and two-line summaries, so Fenix keeps the full text of what the feeds publish, in a store called
the corpus. When the user runs an ingest, Fenix follows each new item's link, downloads the page,
and keeps only the article's own text, without the menus, advertisements and comments around it.
The corpus holds every article the active feeds have published since the first ingest, whatever
the scan ranked them.

Each article is cut into passages of a few paragraphs, because a question is usually answered by
one part of an article, and a single vector for a whole article blurs its parts together. The cuts
fall between paragraphs, and neighbouring passages overlap by a sentence or two, so that a sentence
near a cut can be found from either side. A paragraph too long for one passage is cut between
sentences, and a short remainder is joined to its neighbour. Each passage is turned into a vector,
as items and positions are, and stored beside its text.

To answer a question, Fenix turns it into a vector and takes the passages whose vectors lie closest
to it, a configured number of them. It numbers them and gives them to a generation model, a
language model that writes text, as the only material it may use. The model is told to cite each
claim with the number of the passage it came from, and to say so when the passages do not answer
the question. That last instruction is the point: a system that always answers cannot be told
apart from one that invents, and a citation lets the user check a claim against its source
rather than trust it.

## The instruments

A position is prose, but it behaves like a setting of the system: a word changed in it changes
what the scan puts first. A first draft rarely ranks items the way its writer means, so the user
edits it, runs it again and compares, as with any setting tuned by trial. Without a measurement,
every edit seems to work, because the user judges it by the items they hoped to see. Fenix
measures each edit with three commands, used in this order:

- `fenix score`, run right after each edit, ranks a set of sample postings against the position.
  The user chooses these postings once, from any job board, and marks each as wanted or not, so
  the command shows at once whether the wanted ones come first.
- `fenix scan`, described above, ranks the new articles from the feeds against the position.
- `fenix rate` shows the user those articles without their scores, takes the user's rating of
  each, and compares the ratings with the scan's order.

The two instruments test the same position on two different sets of texts: `fenix score` on the
sample postings, `fenix rate` on the articles of the last scan. Postings and articles use
different words, so a position that ranks the wanted postings above the unwanted ones can still
rank articles badly.

`fenix score` reads the sample postings from `search/probes/`, one file each, with the user's mark
in its header. For example, a posting titled *"AI agent engineering"* may be marked wanted, and one
titled *"Java Spring backend"* unwanted. It reports how far apart the two groups score on average;
the margin, the lowest wanted score minus the highest unwanted one, which says whether any
threshold could separate them; and the pairs in the wrong order, a wanted posting ranked below an
unwanted one. Each run saves its results as the baseline, in `.state/score_baseline.json`, and the
next run reports its results beside the baseline's, so an edit is judged as a before and after.
The unwanted postings are what make the comparison mean something: an edit that raises the wanted
scores and the unwanted ones alike has changed the position's length or wording, not its aim.

`fenix rate` reads the last scan from [search/signals_log.md](search/signals_log.md) and shows its
items to the user one at a time, with the scores hidden and the order shuffled; the user rates each
as on target, borderline or off target. The scores are hidden and the order shuffled because a user
who can see the ranker's answer tends to agree with it, and the ratings would then measure nothing
independent of the scan. It then sets the ratings beside the scan's order and reports, for the top
five and the top ten, how many of the items rated on target the scan placed there, out of as many
as could fit. The ratings are kept in `search/ratings.md`, the only record in Fenix of what the
user actually wanted.

## The posts selector

Some sources publish posts written to be answered: a forum's monthly thread where companies post
their openings, another where people post that they are available, a community's channel for jobs.
A user looking for work reads the openings to answer companies directly, with no agency in between;
a user who is hiring reads the availability posts. Such a thread can hold hundreds of posts, most of
which fail a condition the user cannot give up, such as remote work or a pay range, and every post
that remains needs a reply written for it.

There are three ways to pick the posts worth answering. Ranking every post by similarity to a
position finds the posts about the right work, but cannot apply a condition: as the section on
similarity shows, a post that says *"remote: no"* lies as close to a position asking for remote
work as one that says *"remote: yes"*. Asking a language model to judge each post against the
conditions reads the conditions, but is slow on a laptop when a thread holds hundreds of posts, and
its judgement cannot be tested the way a rule can, so a post wrongly dropped goes unnoticed. Rules
written in code, such as "the post names remote work open to Europe", apply a condition the same
way every time and can be tested, but cannot tell which of the posts that pass are about the work
the user wants.

The posts selector combines the two that can be tested, in order. First, rules in code drop every
post that fails a condition the user set; then the posts that remain are ranked by similarity to a
position, as the scan ranks articles. The rules decide what is possible and the ranking decides
what is wanted, so neither has to do the other's work. A language model writes only the drafts, the
one step whose result the user reads in full before anything is sent.

The conditions are the user's own settings, of three kinds: where the work can be done, the form of
engagement, and the pay. Each is applied by a rule that reads what the post states about it,
usually in its first line, where posts in such threads put the essentials. A post that does not
state a term is neither passed nor dropped by default: what happens to it is a setting too, since a
missing pay range means one thing in one market and another elsewhere. The rules are written in
code and tested; the values they compare with are not, so another user, or the same user in another
search, changes the settings and not the code.

For each of the posts ranked highest, a language model drafts a reply from two texts only: the
post, and a description the user writes of themselves, such as the profile they publish. The model
may claim nothing the description does not say, and each draft quotes the part of the post it
answers, so the user can check both against their sources. Drafts are written to a private place
the user names, outside the repository, a folder on their own machine or private storage in a
deployment, since they carry the user's own correspondence. The user approves, edits or rejects
each one, and sends it themselves; Fenix sends nothing. Each decision is recorded beside its draft,
and the decisions show, over time, how many of the posts the selector ranked first the user chose
to answer.

Each kind of source is read by its own adapter, a small piece of code that fetches a thread and
returns each post as a first line and a body; the conditions, the ranking and the drafts see only
that, so they work the same on every source. The threads to read are listed in
`search/sources.yaml`, beside the feeds. The first adapter reads Hacker News, a news site for
software developers, through its public search service, and finds each month's thread by itself,
so the list needs no change from one month to the next. Reading the availability posts instead of
the openings is the same work with the other thread and the user's other conditions.

## Running the commands

Each command starts, does its work and ends, and keeps in the project's files what the next run
needs: the scan records the items it has seen, and the ingest skips the articles already in the
corpus. So `fenix scan` and `fenix ingest` can be started by hand or by a scheduler, such as cron,
a program that starts commands at set times. `fenix rate` and `fenix ask` wait for the user, so they
are run by hand. Fenix itself schedules nothing.

## Tools

Each tool below was chosen among alternatives that would also work; the reasons are given beside
each. Two reasons recur. The tools run on an ordinary laptop, with 16 GB of memory and no GPU, a
graphics processor that speeds up models. And they cost nothing per call, so a scan or a question
costs nothing however often it runs.

**Ollama** serves both models. The alternatives are a paid model service, which charges per call
and needs an account and a key, or loading the models directly into Fenix's Python process, which
ties Fenix to one way of running them. Ollama runs the models as a separate service that Fenix
calls over HTTP, so the same calls work whether it runs on the user's machine or on a server.

**`nomic-embed-text`** turns texts into vectors. The alternatives are larger embedding models, such
as `mxbai-embed-large` or the BGE family, or a paid embedding service. It was chosen because it is
small and fast on a processor without a GPU, so a scan embeds every new item in seconds and the
corpus can be embedded again in one sitting, while its vectors separate the items well enough for
the instruments to measure.

**`qwen2.5:7b`** writes the answers. The alternatives are other open models of a similar size, such
as Llama 3.1 8B or Mistral 7B, or a larger model through a paid service. It was chosen because it
fits in the memory of an ordinary laptop beside the embedding model and costs nothing per call. It
is told to cite its sources, as the section on answering sets out.

**sqlite-vec** stores the passages and their vectors. It is an extension of SQLite, a database kept
in a single file, with no server to run. The alternatives are plain Python lists, which hold
nothing between runs; a vector library such as FAISS, which keeps the vectors apart from the texts
they belong to; or a database server, such as PostgreSQL with pgvector, which has to be installed
and kept running. sqlite-vec is the smallest store that keeps passages and vectors in one place
that can be queried. Vectors are compared by cosine distance, which measures the angle between
them, rather than the extension's default, Euclidean distance, the straight-line distance between
their ends: `nomic-embed-text` does not return vectors of equal length, so Euclidean distance would
rank a passage partly by its vector's length rather than its direction. SQLite accepts one writer
at a time, which suits one copy of Fenix; several copies writing at once, as in a deployment with
many containers, would need a database server.

**`trafilatura`** extracts an article's text from its web page, keeping the main text and dropping
menus, advertisements and comments. The alternatives are similar libraries, such as
`readability-lxml` or `newspaper3k`, or rules written by hand for each site, which break whenever a
site changes its layout. It was chosen as a maintained library that handles most news and blog
pages without rules for each site.

**`feedparser`** reads the feeds. It is the usual Python library for them, and reads the common
feed formats alike, so a new feed needs only its address in the list.
