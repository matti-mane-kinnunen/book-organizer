# Backlog

Open questions and waiting tasks. When a question is settled, move it to [DECISIONS.md](DECISIONS.md).

## Tasks

- [ ] Matti: go through the books to check and the ones not found on the lookup page (D11).
- [ ] Matti: add the picture of the living room and mark its bookcases, and take one of the corridor for c-1 and c-2 (D26).
- [ ] Photographing again (D19): a book that is taken off completely, and a new book, have not been tried with a real photo yet.
- [ ] Matti: name the bookcases outside the living room and the corridor, such as the one in photo 7791 (D4).
- [ ] Matti: photograph c-1 and c-2 again, two or three shelves per photo (D15). They have seven shelves each in one photo.
- [ ] Matti: take the middle photo of d-2 again. It cuts off the first book on shelf 4.
- [ ] Improve the shelf finder: it misses some boards and often the sides, so the frames must be corrected by hand. White and dark boards are untested.
- [ ] Check that Claude tells magazines, maps and notebooks from books (D13). On a-1 and b-1 it marked 4 magazines, 2 maps and 2 notebooks. Matti removed the ones that could not be read, and has not said whether the rest were right.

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
- [ ] Whether shelf photos belong in the GitHub repository. `photos/` is not committed at the moment.

## Later, after the first version

- [ ] Showing on the picture also roughly how far along the shelf the book is (D26). The order of the books is known, but not their thickness.
- [ ] Adding a shelf at the top or in the middle of a numbered bookcase, so that the others shift by one (D23). Needed only if books are put on top of a bookcase that had none there.
- [ ] Using the catalogue on Matti's own MacBook at home: a search-only copy there, or the main catalogue there and the copy on this one. Decide which, and how the copy is brought over.
- [ ] Going online (D7), put off by D24 until there are more users or services to share the cost. Looked at on 2026-12-26. Prices are without VAT where the page says so, and must be checked again before ordering.
  - A managed service: Fly.io 1 GB in Frankfurt $7.73 and disk $0.15 per GB a month, Render 512 MB $7 and disk $0.25 per GB.
  - An own virtual server: UpCloud from about 3 euros (not checked on its own page), Hetzner CX23 5.99 euros, not available when checked.
  - PythonAnywhere, 10 euros: does not allow background threads, which the readings and lookups use.
  - A small computer at home, reached through a private network such as Tailscale.
  - Or only a search copy online, while photos are still read on the Mac.
  - Needed in every case where photos are read online: sign-in, a replacement for the Mac's photo tool, background work that survives a restart, settings for public use, automatic backups, and a Claude API key with a spending limit.
- [ ] Chat with Claude on top of the catalogue, for vague questions.
- [ ] Highlighting a book in the shelf photo.

## Notes

- Test of photographing again (2026-12-26): two Claude readings of b-1 from different photos, on a copy of the catalogue. The second photo was the older one of the whole bookcase, harder than the photos used now (D15).
  - Same shelves: of 238 items, 217 were recognised as still there, 1 was taken as new, and 21 were not seen. The photo had 25 spines without a readable title. Claude saw no wrong matches.
  - As if every book had moved to another shelf: 169 were moved without asking, all correctly. 48 were asked about, with the right book first in 47.
  - The Mac's recognition is no longer needed for this (D21).
- Matti's first real try of photographing again (2026-12-26): b-1 shelves 1 and 2 in one photo, $0.15.
  - Matti moved three books from shelf 1 to shelf 2 and two the other way. All five moved correctly, nothing was duplicated, and the holding shelf was empty afterwards.
  - Of the 71 books, 68 were read with the same title as in the catalogue. Two titles could not be read (*Keisarinna Wu* and *G*), and "Lietua" is misspelled in the catalogue: Claude now read "Liettua".
  - Matti: "The books moved as they should. It was easy to use."
- Lookup trial on b-1 (2026-12-26, 235 titles, on a copy of the catalogue):
  - Found: 206 titles (88%), about 173 in Finna and 33 in Open Library. To check: 17, of which 13 have no author on the spine. Not found: 12.
  - Claude read through the matches whose names were not identical, and found no wrong ones. Matti has not checked them.
  - Of the 200 found in the first run, 155 got a library class, 112 a genre and 165 subject words. Books found only in Open Library get no categories (D17).
  - An ISBN and year were filled in for 47 copies. That is done only when the publisher on the spine has a single edition of the book in Finna (D1).
  - Finna refused most requests with eight books, but answered four at a time. One request every 5 seconds worked. Letters such as ä and ö must be kept in the search.
- Claude costs: Matti bought $20 of credits, and $17.77 was left on 2026-12-26 after the trials and b-1. The readings of b-1 cost $0.59 by the token counts.
- Trial on Matti's new photos of bookcase d (2026-12-26, `photos/new-versions`, 1x lens, d-1 in two photos and d-2 in three landscape ones). Only the two bottom shelves were run, $0.145:
  - d-1, shelf 6: 32 of 34 read without doubt, against 10 of 33 in the earlier 0.5x photo. The other two are a book turned the wrong way and one whose subtitle is partly covered by a label.
  - d-2, shelf 6: 25 of 25 read without doubt.
  - Claude compared every title with the photos and found no mistakes. Matti has not checked them.
  - Books marked under D11 before the lookup: 4 of 34 and 1 of 25. In the earlier photo of d-1, shelf 6, it was 26 of 33.
  - The earlier list of d-1, shelf 6 lacked one book without any warning: Blaine Harden, *Leiri 14*. So Claude's count (D14) can be wrong when the photo is poor.
  - The middle photo of d-2 cuts off the first book on shelf 4 (yellow spine). Both sides of the bookcase must be in the photo.
  - Something stands behind the first book on d-2, shelf 6. The photo does not show what it is.
  - The shelf finder missed the bottom board in the upper photo of d-2, and found no left edge in the middle one, where the photo does not show it.
- Trial on d-1's lower photo (2026-12-26, shelves 3 to 6, cut by the shelf finder, instructions updated for D13, $0.31):
  - Read without doubt: 29 of 33, 25 of 25, 24 of 28, and only 10 of 33 on the bottom shelf. In all 88 of 119.
  - The bottom shelf is blurred, seen steeply from above and dark. The uncertain books were marked. No confident mistake was found, but not every book was checked against the photo.
  - All four d photos, and 7785, were taken with the phone's 0.5x wide lens at 4032 pixels. The others checked (a-4, b-1, c-1, c-2, 7784, 7790) used the 1x lens at 5712 pixels.
- Trial on b-1 with Matti's counts (2026-12-26, one photo with seven shelves, cut by the shelf finder, `claude-opus-5-6`, effort medium, $0.53):
  - Counts, Matti / Claude: 35/35, 36/36, 38/38, 37/37, 18/16, 47/48, 32/33. Both totals are 243, so only a comparison shelf by shelf shows the differences.
  - Matti rechecked the shelves that differed, and shelf 4. Claude was right on all of them. On shelf 5 Matti's count had included a folder of maps and a laptop. Shelf 4 has 36 books and a map: the first counts matched by accident, because Claude had counted the map and Matti had not.
  - So Claude's number was right on every shelf of b-1, and four of Matti's seven counts were off. A difference means that both should look again, not that Claude is wrong.
  - Read without doubt: 127 of 146 on shelves 1 to 4, but only 51 of 97 on shelves 5 to 7, where the spines are smaller and darker.
  - Shelves 1, 2 and 4 were also in the earlier trial, in a closer photo: 102 of 108 read then, 92 now. The differences were all marked as uncertain.
  - With the rules in D11, 81 of 243 would be marked before the lookup. 16 of them only lack an author, mostly cookbooks.
- Photos of the living room and the corridor (2026-12-26, 11 photos, a-1 to d-2): 9 bookcase parts with 42 shelves, counted by Claude from the photos: a-1, a-2 and a-3 have 2 each, a-4 has 3, b-1, c-1 and c-2 have 7 each, d-1 and d-2 have 6 each. Books also stand or lie on top of a-3 and a-4, and some seem to lie behind others on a-1, shelf 2.
- Shelf splitting on these 11 photos, without changing the script: boards right in 8 photos. In a-2 it missed the top and bottom boards, in a-3 it added a false one and missed the bottom one, and in c-1 it missed the top two, where light reflects on the wood. The wooden floor confuses it at the bottom. Knowing the number of shelves in advance would reveal such mistakes.
- Shelf splitting test (2026-12-26, a simple script on the Mac, ten photos of about six bookcases, checked by Claude by eye):
  - It found all 33 shelf boards with no false ones, in about a second for all ten photos. Two faults were fixed after the first run, so the script is tuned to these photos.
  - The side edges were unreliable: in three photos the cut would have gone through the last book on a shelf.
  - Photo 7792 does not show the top of the bookcase, so counting from the top would have named the shelves wrongly. The top must be visible, or Matti must say which shelf comes first.
  - It looks for wood-coloured boards. White or dark boards are untested.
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
