# Decisions

What we have decided, and why. Newest first. Only Matti's decisions go here; open questions and tasks are in [BACKLOG.md](BACKLOG.md). If a decision changes, add a new one and mark the old one as replaced.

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
