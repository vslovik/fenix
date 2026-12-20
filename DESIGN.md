# Fenix design

Anyone following a market, whether for the roles a field offers or the tools it adopts, receives
more than they can read: newsletters, blogs, monthly threads. Most of them publish a feed, a list
of their latest items that a program can read, each with a title, a summary of a line or two and
a link to the full text; the newsletter Latent Space, on AI engineering, publishes one. Fenix
does two things with that stream. It ranks each new item against a description the reader writes
in prose, called a *position*, such as *"Information about agent roles"*, so the closest matches
come first. And it keeps the full text of everything the feeds publish, so that the reader can
ask questions about it, such as *"What changed in agent tooling this month?"*, whatever the
positions say, and get answers that cite the passage behind each claim.

## Similarity rather than keywords

There are two ways to pick the items worth reading out of a stream. A keyword filter keeps the
items that contain words the reader chose in advance, and misses every item that describes the
same thing in other words; the items worth finding rarely use the words a job title suggests. A
similarity score turns each item and the reader's description into vectors, lists of numbers an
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

Fenix has four components:

- the positions: descriptions in prose that act as search queries, against which the stream is
  ranked;
- the scan, which reads the feeds the reader follows and ranks each new item against every
  position;
- the answering, which takes a question the reader asks and answers it from the full text the
  feeds have published, citing the passages behind each claim;
- the instruments, which measure whether the items the scan puts first for a position are the
  ones the reader wanted when writing it.
