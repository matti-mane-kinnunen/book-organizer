# Backlog

Open questions and waiting tasks. When a question is settled, move it to [DECISIONS.md](DECISIONS.md). The results of the trials are in [TRIALS.md](TRIALS.md).

## Tasks

- [ ] Matti: go through the books to check and the ones not found on the lookup page (D11).
- [ ] Photographing again (D19): a book that is taken off completely, and a new book, have not been tried with a real photo yet.
- [ ] Matti: name the bookcases outside the living room and the corridor, such as the one in photo 7791 (D4).
- [ ] Matti: take better photos of c-1 and c-2, two or three shelves per photo (D15), planned for 2026-12-28. The present photos work reasonably. On 2026-12-27 shelves 5 and 6 of c-2 had no books in the catalogue yet.
- [ ] Matti: take the middle photo of d-2 again. It cuts off the first book on shelf 4.
- [ ] Matti: try the search file (D40) on the last laptop at home. It works in Safari and Chrome on this Mac and on Matti's own (2026-12-27). On an iPhone it works from Google Drive in Safari, but not in the Files app (2026-12-28). Windows and Android phones have not been tried.
- [ ] Improve the shelf finder: it misses some boards and often the sides, so the frames must be corrected by hand. White and dark boards are untested.
- [ ] Check that Claude tells magazines, maps and notebooks from books (D13). On a-1 and b-1 it marked 4 magazines, 2 maps and 2 notebooks. Matti removed the ones that could not be read, and has not said whether the rest were right.

## From the review of 2026-12-27

Another Claude read the whole repository. The twelve things that Matti chose to correct were done the same day. Left out for now:

- A shelf with 111 or more items cannot be saved. The fullest shelf has 85.
- *C Primer Plus* and *C++ Primer Plus* would be one title. There are no such books in the catalogue.
- `pyproject.toml` has no settings for the formatter.

## Design questions for the first version (D8)

- [ ] Using the page from the phone on the home network has been put aside: Matti does not find it so useful, because the Mac must be on and awake (2026-12-26). Going online is looked at instead.
- [ ] How to remember to copy the backups to Google Drive (D22).
- [ ] The backup command shows a long technical error if the disk or folder it is given does not exist.
- [ ] How slow work runs in the background (D10). For now it runs inside the web page's own program, which is the simplest way. If the program stops, unfinished shelves must be started again and may be paid for twice.
- [ ] What replaces the photo tool when the system goes online (D7). It works only on a Mac.
- [ ] Whether to check every book on the first few shelves, to see if Claude's confident readings hold up (Claude's suggestion, D11).
- [ ] What to do when libraries give a book different classes (D18). For now the page shows every class that at least half as many records have as the most common one (Claude's choice). *Vastavirran ilot* gets four: 04, 11.9, 17.3 and 84.2.
- [ ] Whether a missing author alone should mark a book (D11). On b-1 the lookup suggested an author for 13 of the 15 books without one, but only after Matti chooses.
- [ ] When a shelf is photographed again, a title that only resembles a book of the same shelf is taken as that book without asking, unless they differ a lot (Claude's choice, D20). On b-1 that would have saved about 50 questions, and all the matches looked right to Claude.
- [ ] What to do with an "Unknown book" when a new photo makes it readable. For now it goes to the holding shelf and the readable one is added as new. There are none in the catalogue at the moment.
- [ ] Whether to warn that the count may be wrong when many books on a shelf are unclear (Claude's suggestion, D14).
- [ ] How to handle books whose spines are not visible.
- [ ] Whether to try one bookcase from start to finish before photographing the whole library (Claude's suggestion).

## Later, after the first version

- [ ] Showing on the picture also roughly how far along the shelf the book is (D26). The order of the books is known, but not their thickness.
- [ ] Adding a shelf at the top or in the middle of a numbered bookcase, so that the others shift by one (D23). Needed only if books are put on top of a bookcase that had none there.
- [ ] Going online (D7), put off by D24 until there are more users or services to share the cost. Looked at on 2026-12-26. Prices are without VAT where the page says so, and must be checked again before ordering.
  - A managed service: Fly.io 1 GB in Frankfurt $7.73 and disk $0.15 per GB a month, Render 512 MB $7 and disk $0.25 per GB.
  - An own virtual server: UpCloud from about 3 euros (not checked on its own page), Hetzner CX23 5.99 euros, not available when checked.
  - PythonAnywhere, 10 euros: does not allow background threads, which the readings and lookups use.
  - A small computer at home, reached through a private network such as Tailscale.
  - Or only a search copy online, while photos are still read on the Mac.
  - Needed in every case where photos are read online: sign-in, a replacement for the Mac's photo tool, background work that survives a restart, settings for public use, automatic backups, and a Claude API key with a spending limit.
- [ ] Chat with Claude on top of the catalogue, for vague questions.
- [ ] Highlighting a book in the shelf photo.
