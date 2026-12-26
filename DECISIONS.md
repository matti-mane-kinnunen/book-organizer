# Decisions

What we have decided, and why. Newest first. Only Matti's decisions go here; open questions and tasks are in [BACKLOG.md](BACKLOG.md). If a decision changes, add a new one and mark the old one as replaced.

## D3. Claude reads the first catalogue, the Mac reads re-photographed shelves

**Date:** 2026-12-26

**Decision:** The Claude API reads every shelf once to build the first catalogue. When a shelf is reorganised and photographed again, the Mac's own text recognition reads it and matches the text against the books already in the catalogue.

**Why:** The tests showed that the Mac is weak at identifying unknown books but good at finding known ones.

| Test (simple scripts, Claude's own readings as the reference) | Result |
|---|---|
| Claude in a chat session, three new shelves | 134 of 139 books read |
| Mac text looked up in Finna and Open Library | 79 of 136 titles right, 3 wrong |
| Mac text matched against 325 known books, one shelf in two orders | 28 and 24 of 32 recognised, 1 wrong match, 2 of 4 moved books found, no false moves |

**Alternatives considered:**
- Mac first, then Claude for what the Mac could not read. Less than half of the books would be sent to Claude, but it needs more work before there is a catalogue, and wrong matches can go unnoticed.
- Claude for every photo. Simplest to build, but each reorganisation costs a little and sends photos again.
- Mac only. Free and local, but weaker reading and more manual work.

**Consequences:**
- Photos of all shelves are sent to Anthropic once, cropped to the shelves.
- The cost should be about $6 per 3,000 books, based on a trial with eight shelves.
- Two readers must be built and maintained, so the photo reader should be a separate part of the system.
- The Mac misses some books that are there. A book it does not find must not be treated as gone.
- In the same trial, automated reading identified 294 of 310 items (95%). Matti checked one shelf of 35 books: all 32 titles marked as read were right, and one of them lacked its author. Details are in [BACKLOG.md](BACKLOG.md).

## D2. Look books up in Finna, then Open Library

**Date:** 2026-12-26

**Decision:** Book data is looked up in Finna first. If Finna lacks the book, it is looked up in Open Library. Books found in neither are added by hand.

**Why:** Together the two had 157 of the 158 test titles. Open Library needs no key and usually lists the publisher seen on the spine.

**Alternatives considered** (tested on the 16 titles Finna missed):

| Source | Titles found | Lists the publisher on the spine |
|---|---|---|
| Open Library | 15 of 16 | 12 of 13 |
| Library of Congress | 14 of 16 | 6 of 13 |
| Google Books | Not tested, needs an API key | Not tested |

**Consequences:**
- The system needs a way to add a book by hand.
- Open Library is edited by volunteers, so its records can contain errors and duplicates.
- There is no backup for the books Finna lacks when Open Library is unavailable. Another source can be added later.
- The sample was small and mostly English, so coverage of other shelves may differ.

## D1. Build the catalogue from photos first

**Date:** 2026-12-26

**Decision:** The catalogue is built from shelf photos. An ISBN is scanned only when a book cannot be read from its spine. The exact edition is often left open.

**Why:** The main need is to find a book, and that takes only the title and the shelf. In a test, most books could be identified from their spines (see below).

**Alternatives considered:**
- Scan every ISBN first. This gives the right edition, but every book has to be handled, older books have no ISBN, and photos are still needed for location.
- Photos for everything, plus scans for selected groups where the edition matters.

**Consequences:**
- ISBN, year and publisher must be optional in the database.
- Wrong matches can slip in unnoticed, so uncertain ones need a way to be checked.
- Scans can be added later without redoing the photos.

### The test behind D1

Two photos, five shelves, 170 books, 2026-12-26. Claude read enlarged crops of each shelf in a chat session and judged its own readings. Matti has not checked them yet.

| Check | Result |
|---|---|
| Identified from the spine | 164 of 170 books |
| Author or title only | 4 |
| No readable text | 2 |
| Distinct titles found in Finna | 142 of 158 |
| Found titles with exactly one ISBN | 38 of 142 |
| Titles the Mac's own text recognition could find, best case | 137 of 158 |

The bottom shelves were left out. Some books there have their spines facing away and cannot be read.
