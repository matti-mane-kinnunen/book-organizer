# Backlog

Open questions and waiting tasks. When a question is settled, move it to [DECISIONS.md](DECISIONS.md).

## Tasks

- [ ] Improve the Mac's matching against known books, and add a check for weak matches. In the test it placed *Crazy Like Us* on the wrong shelf.

## Design questions for later

- [ ] How to name shelves and link a photo to its shelf.
- [ ] How to update locations when a shelf is reorganised and photographed again.
- [ ] When to ask Claude for help with a re-photographed shelf, if the Mac misses books.
- [ ] How to store copies: the test shelves have two copies of one title and two editions of another.
- [ ] How to show and correct uncertain matches.
- [ ] What to do when a known book is not recognised in a new photo. Idea: keep its last known place and mark it as not seen, because the Mac often misses books that are there.
- [ ] How to handle books whose spines are not visible.
- [ ] How to ask where a book is (app, web page, chat or something else).
- [ ] Which language, database and platform to use.
- [ ] Whether shelf photos belong in the GitHub repository. `photos/` is not committed at the moment.

## Notes

- Claude API trial (2026-12-26, `claude-opus-5-6`, effort medium, eight shelves, 25 cropped photos, one request per shelf). Judged by Claude against its own chat readings and the photos. Matti checked one of the shelves, see below:
  - 310 items listed: 294 identified (95%), 7 partly read, 9 with no readable text. No book marked as read was found to be wrong. All 7 partly read ones were marked as uncertain by the API.
  - It listed two copies of one title, two editions of another and the volumes of a series separately.
  - Cost $0.65 in total, calculated from the token counts and list prices. That is about $6 for 3,000 books, or about $3 with batch processing, which was not tried. One shelf took 16 to 44 seconds.
- Matti's check of one trial shelf against the real books (2026-12-26, top shelf in photo 7784, 35 books):
  - No book was missing and none was extra. All 32 books marked as read had the right title.
  - One of the 32 had no author: *Joseph Brodsky: Conversations*, where the author is Joseph Brodsky.
  - The three marked books: *G* by John Berger was right. "Vaen virran tiet" is *Vastavirran ilot* by Lin Jutang. The unreadable one is *Keisarinna Wu* by Lin Jutang.
- Closer photos helped the Mac only a little: 26 to 29 of 33 titles on one shelf, and 55 to 58 of 67 on another.
- Finna's API refused requests after about ten quick ones. One request every 7 seconds, with four books in each, worked. Searches for single common words fail with a server error (500).
- Open Library's search answered every request at 1.5 seconds between requests, over an encrypted connection and without a key. How well it covers the Finnish books is untested.
- Library of Congress (tested 2026-12-26): the JSON API on loc.gov answered a script with a browser check (403). The separate SRU catalogue service, `http://lx2.loc.gov:210/LCDB`, worked. It is unencrypted, and some replies came back empty at 1.5 seconds between requests; 5 seconds worked.
- Library of Congress records are often a different edition from Matti's copy, so publisher, year and ISBN should not be copied from them without a check. Searches with ä or ü sometimes failed and needed a shorter query. Results also need an author check, because unrelated books come up.
