# Decisions

What we have decided, and why. Newest first. Only Matti's decisions go here; open questions and tasks are in [BACKLOG.md](BACKLOG.md). If a decision changes, add a new one and mark the old one as replaced. Give every new decision a line in the table too.

| Decision | About | Changed later |
|---|---|---|
| [D40](#d40-other-computers-search-with-one-file). Other computers search with one file | Search and pictures | |
| [D39](#d39-github-runs-the-tests-on-a-mac-at-every-push). GitHub runs the tests on a Mac at every push | The program | |
| [D38](#d38-one-rule-tells-the-authors-of-a-book-apart). One rule tells the authors of a book apart | Authors | |
| [D37](#d37-removing-a-bookcase-deletes-its-photos). Removing a bookcase deletes its photos | Data and backups | |
| [D36](#d36-a-suggestion-that-is-already-in-the-catalogue-joins-the-two-entries). A suggestion that is already in the catalogue joins the two entries | Library data | |
| [D35](#d35-one-press-sends-a-shelf-to-claude-once). One press sends a shelf to Claude once | Reading photos | |
| [D34](#d34-a-book-that-breaks-the-lookup-is-marked-as-failed-and-the-others-go-on). A book that breaks the lookup is marked as failed, and the others go on | Library data | |
| [D33](#d33-after-a-restored-backup-new-photos-skip-the-numbers-of-the-leftover-ones). After a restored backup, new photos skip the numbers of the leftover ones | Data and backups | |
| [D32](#d32-the-search-finds-a-book-by-either-form-of-its-isbn). The search finds a book by either form of its ISBN | Search and pictures | |
| [D31](#d31-shelf-photos-stay-out-of-the-github-repository). Shelf photos stay out of the GitHub repository | Data and backups | |
| [D30](#d30-authors-nationalities-come-from-wikidata-and-matti-checks-the-unsure-ones). Authors' nationalities come from Wikidata, and Matti checks the unsure ones | Authors | |
| [D29](#d29-the-app-knows-the-marks-of-publishers-on-the-spines). The app knows the marks of publishers on the spines | Library data | |
| [D28](#d28-the-page-of-a-book-has-a-closed-section-with-all-stored-library-data). The page of a book has a closed section with all stored library data | Library data | |
| [D27](#d27-books-with-only-the-authors-surname-are-listed-apart-on-the-authors-page). Books with only the author's surname are listed apart on the author's page | Authors | |
| [D26](#d26-the-search-shows-the-shelf-on-a-picture-of-the-room). The search shows the shelf on a picture of the room | Search and pictures | |
| [D25](#d25-matches-inside-a-longer-word-come-last-in-the-search). Matches inside a longer word come last in the search | Search and pictures | |
| [D24](#d24-no-paid-hosting-for-now). No paid hosting for now | The program | |
| [D23](#d23-the-top-of-a-bookcase-is-shelf-1-when-it-has-books). The top of a bookcase is shelf 1 when it has books | Shelves and places | |
| [D22](#d22-backups-go-to-google-drive-by-hand-photos-stay-in-google-photos). Backups go to Google Drive by hand, photos stay in Google Photos | Data and backups | |
| [D21](#d21-claude-also-reads-shelves-that-are-photographed-again). Claude also reads shelves that are photographed again | Reading photos | |
| [D20](#d20-a-book-seen-on-a-new-shelf-has-moved). A book seen on a new shelf has moved | Shelves and places | |
| [D19](#d19-one-holding-shelf-for-missing-and-removed-books-with-reasons). One holding shelf for missing and removed books, with reasons | Shelves and places | |
| [D18](#d18-the-library-class-is-shown-as-the-category). The library class is shown as the category | Library data | Partly changed by D28 |
| [D17](#d17-categories-come-from-finna). Categories come from Finna | Library data | |
| [D16](#d16-matti-confirms-the-first-shelf-of-each-photo). Matti confirms the first shelf of each photo | Reading photos | |
| [D15](#d15-tall-bookcases-two-or-three-shelves-per-photo). Tall bookcases: two or three shelves per photo | Reading photos | |
| [D14](#d14-claude-counts-and-the-system-shows-a-summary). Claude counts, and the system shows a summary | Reading photos | |
| [D13](#d13-everything-to-read-counts). Everything to read counts | Reading photos | |
| [D12](#d12-matti-counts-the-books-on-every-shelf). Matti counts the books on every shelf | Reading photos | Replaced by D14 |
| [D11](#d11-only-doubtful-books-are-checked-one-by-one). Only doubtful books are checked one by one | Reading photos | Done in another order, see the note |
| [D10](#d10-django-as-the-web-framework). Django as the web framework | The program | |
| [D9](#d9-python-and-sqlite). Python and SQLite | The program | |
| [D8](#d8-what-the-first-version-does). What the first version does | The program | |
| [D7](#d7-a-web-page-at-home-first-online-later). A web page at home first, online later | The program | Partly put off by D24 |
| [D6](#d6-one-entry-per-title-one-per-physical-copy). One entry per title, one per physical copy | Shelves and places | |
| [D5](#d5-one-photo-per-bookcase-split-into-shelves). One photo per bookcase, split into shelves | Reading photos | Partly replaced by D15 |
| [D4](#d4-shelves-are-named-by-position). Shelves are named by position | Shelves and places | |
| [D3](#d3-claude-reads-the-first-catalogue-the-mac-reads-re-photographed-shelves). Claude reads the first catalogue, the Mac reads re-photographed shelves | Reading photos | Partly replaced by D21 |
| [D2](#d2-look-books-up-in-finna-then-open-library). Look books up in Finna, then Open Library | Library data | |
| [D1](#d1-build-the-catalogue-from-photos-first). Build the catalogue from photos first | Reading photos | |

## D40. Other computers search with one file

**Date:** 2026-12-27

**Decision:** This Mac keeps the only catalogue that can be changed. The other laptops at home get a search file: one file that is made with a button, copied to them and opened in a browser. It finds the same books as the program and shows the shelf on the picture of the room.

**Why:** The other laptops are only for finding books. Nothing has to be installed on them, and it costs nothing (D24).

**Alternatives considered:**
- The program on each laptop, only for searching. No second search to write, and the statistics and authors' pages too, but it must be installed, started in Terminal and updated on every laptop.
- A server. Always up to date, but about 100 euros a year, and sign-in and security to look after.

**Consequences:**
- The file is as old as the day it was made, which is written at the bottom of its page. After adding books a new one must be made and copied.
- The search exists twice, in Python and in JavaScript. A test runs the same searches with both and compares the results, so a change to one must be made to the other.
- Anyone who has the file sees the list of books and the pictures of the home. Notes about books are not in it.

## D39. GitHub runs the tests on a Mac at every push

**Date:** 2026-12-27

**Decision:** At every push GitHub installs the program on one of its Macs and runs all the tests, also the three that find and cut shelves with the Mac's own tools.

**Why:** It shows if the program works only on Matti's Mac, for example because a file was left out of a commit. The program is made for a Mac, so it is tested on one.

**Alternatives considered:**
- Linux. It starts faster and changes less often, but the three tests of the photo tool are left out, and they depend most on the computer.
- No tests on GitHub. Nothing to look after, and Claude runs the tests before installing a change anyway.

**Consequences:**
- A test can fail because GitHub has changed its Macs, although the program is all right.
- The tests use no real catalogue, photos or Claude credits.

## D38. One rule tells the authors of a book apart

**Date:** 2026-12-27

**Decision:** The lookup, the links, the statistics and the nationalities all split an author field in the same way. Names are separated by a comma, semicolon, &, /, • or –, or by "and", "ja", "with", "och" or "und". "Edited by", "Toim.", "editors" and a text in brackets are not parts of a name. The author field itself is not changed.

**Why:** The lookup had its own rule, and the others did not know •, – and "with". Eight books had their authors counted as one person, and "editors" was an author with a nationality.

**Alternatives considered:**
- Only leave out the words for editors. Smaller, but the eight joined names stay.
- Leave it. It affects about ten books of 1,500, but more would come with new books.

**Consequences:**
- A change to the rule affects all four at once. It is in `catalogue/text.py`.
- The 16 authors who got their own entry took over the nationality that was given to them together. Namu became Chinese and Mathieu French.

## D37. Removing a bookcase deletes its photos

**Date:** 2026-12-27

**Decision:** When an empty bookcase is removed, its photos are deleted from the disk too. The question before removing tells how many photos there are.

**Why:** The files stayed on the disk, about 20 MB each, and nothing showed them any more. The photos of an empty bookcase do not tell where any book is.

**Alternatives considered:**
- Keep the files and tell where they are. Nothing is lost, but the folders have only numbers as names, and they must be cleaned by hand.
- Remove each photo by hand first. Safest, but the most work, and a photo that books were saved from cannot be removed by itself.

**Consequences:**
- A backup has only the catalogue. If a bookcase is removed by mistake, a backup brings it back without the photos, and they have to be added again.

## D36. A suggestion that is already in the catalogue joins the two entries

**Date:** 2026-12-27

**Decision:** If a chosen suggestion adds the author, and the catalogue already has that title by that author, the book becomes another copy of the existing entry. It keeps its place, publisher and note. If the catalogue's title would replace the one on the spine, and that title is already here, nothing is saved.

**Why:** The same book got two entries when its spine had no author. Matti's choice has just told which book it is, and D6 has one entry for each title.

**Alternatives considered:**
- Stop, and let Matti join them by hand. No wrong joins, but it is work each time.
- Ask each time. Safest, but it is one more question for something rare.

**Consequences:**
- After a wrong choice, the two have to be separated by hand.
- Taking the catalogue's title still stops, because Finna can have one title for a whole set. A trial with the real books would have made Plato's Teokset IV and VI copies of another volume.

## D35. One press sends a shelf to Claude once

**Date:** 2026-12-27

**Decision:** A failed request is not sent again by itself. Matti presses "Try again". The only exception is a request that Claude rejects because the sign-in is old: the sign-in is renewed and the request sent once more, because a rejected request costs nothing.

**Why:** The library that sends the requests repeated a failed one up to two times. After a slow answer each of them may be paid for, and nothing told about it.

**Alternatives considered:**
- Repeat only when Claude says that it is busy. A short busy moment would pass unnoticed, but it needs more code.
- Keep the repeats and only correct the messages. A shelf could still be paid for three times.

**Consequences:**
- When Claude is busy, all the shelves of a photo can fail at once, and each needs a press.
- The page counts every answer in the cost, also a list that was cut off and the earlier tries of the same shelf. A request without an answer cannot be counted, and the message says that it may have been charged.

## D34. A book that breaks the lookup is marked as failed, and the others go on

**Date:** 2026-12-27

**Decision:** If the program cannot understand an answer for a group of books, it looks them up one by one. Only the book that causes the error is marked as failed. The lookup page lists the failed books, and the details of the error are in the log.

**Why:** One odd library record stopped the whole lookup without any message, and the same books were tried again each time. The books behind them never got their turn.

**Alternatives considered:**
- Mark the whole group of four as failed. Simplest, but good books fail too, and trying again does not help.
- Leave the odd record out without telling. The book might still be found, but a change in Finna's data could go unnoticed.

**Consequences:**
- A few more requests are sent, but only when something breaks.
- The nationalities (D30) follow the same rule, but the search is split in halves. The author who causes the error is listed under "Not found", where the country can be typed.

## D33. After a restored backup, new photos skip the numbers of the leftover ones

**Date:** 2026-12-27

**Decision:** The files of a photo are in a folder with the number of the photo. If a new photo or room picture would get a number that already has a folder, it gets the next free number after all the folders. The leftover folder is not touched.

**Why:** A restored catalogue does not know the photos added after the backup, but their folders are still there. Every new photo failed because of them. After a restore something has already gone wrong, so nothing more should be deleted or mixed up.

**Alternatives considered:**
- Replace the leftover photo. No leftovers, but a photo is deleted without asking, and the newer catalogue would show the wrong photo if it is taken back into use.
- Move the leftover photos to a folder of their own. Nothing is deleted, but the newer catalogue would show the wrong photos too, and it needs more code.

**Consequences:**
- Leftover photos stay on the disk, and the app does not show them. They can be deleted by hand.

## D32. The search finds a book by either form of its ISBN

**Date:** 2026-12-27

**Decision:** A search with 10 or 13 digits finds the book whichever form is stored. The stored ISBNs are not changed.

**Why:** Finna gives the 10-digit form, so all 306 ISBNs in the catalogue had it, but barcodes have 13 digits. A barcode found nothing.

**Alternatives considered:**
- Store only 13 digits. One form everywhere, but older books have only the 10-digit form printed in them.
- Also show both forms on the page of the book (Claude's recommendation). Easy to compare with the barcode, but more to read on the page.

**Consequences:**
- The page of a book usually shows 10 digits, which differ from the barcode.
- Most books have no ISBN in the catalogue, so a barcode finds only about one book in five.

## D31. Shelf photos stay out of the GitHub repository

**Date:** 2026-12-27

**Decision:** Git ignores the `photos` folder, which has the photos used for testing.

**Why:** The repository is public, and the photos show Matti's home. A photo that has been published is hard to take back.

**Alternatives considered:**
- Leave the folder as it was, neither ignored nor committed. One `git add .` would have taken the photos along.

**Consequences:**
- The photos are only on Matti's Mac and in Google Photos (D22).
- Others cannot repeat the trials with the same photos.

## D30. Authors' nationalities come from Wikidata, and Matti checks the unsure ones

**Date:** 2026-12-27

**Decision:** The app looks the authors up in Wikidata by name and saves the country if the match is clear. If it is not clear, Matti chooses the right person from a list or types the country. The countries are used on the statistics page and shown on the author's page, where they can be corrected.

**Why:** Matti wants to see the books by the author's nationality, and neither the spines nor Finna and Open Library tell it.

**Alternatives considered:**
- Type the countries by hand. No wrong matches, but realistic only for the 33 authors with more than 3 books.
- The Finnish national name register. It has a country for only about 12 of 60 authors, and usually none for Finnish ones.
- Leave the nationality out of the statistics.

**Consequences:**
- The names of the authors are sent to one more service. Nothing else is sent.
- Some wrong matches will go unnoticed, because two people can have the same name. In the statistics, each country can be opened to see its authors.
- Nationality means citizenship, and an author can have several. A book is then counted under each country.
- Old states are counted as today's countries: Goethe is German, and Kafka is Czech.
- New authors are looked up only when Matti presses the button.

## D29. The app knows the marks of publishers on the spines

**Date:** 2026-12-27

**Decision:** The app has a list of the marks and short names that publishers use on spines, such as ff for Faber, SKS for Suomalaisen Kirjallisuuden Seura and FSG for Farrar, Straus and Giroux. With it, the publisher on the spine is compared with the publishers in Finna, to find the ISBN and year (D1).

**Why:** Finna has the full names, so books with only a mark never got an ISBN and year. The list filled in 29 books.

**Alternatives considered:**
- Only ignore "(ff)" after the name, and treat "&" and "and" as the same. The smallest change, but only 5 books.
- Wait until the study is added, to see which marks turn up.
- Leave it. Nothing in daily use depends on the ISBN.

**Consequences:**
- New marks must be added to the list in `catalogue/lookups.py`. `manage.py fill_in_editions` then fills in the books that are already in the catalogue.
- If the title names an edition, such as "2nd Edition", the ISBN and year are left empty, because the only edition in Finna can be another one. *The Cyclist's Training Bible, 4th Edition* had got the ISBN of a 2018 edition this way.
- Most books still have no ISBN: the publisher was not read, or it has several editions.

## D28. The page of a book has a closed section with all stored library data

**Date:** 2026-12-27

**Decision:** Under "Looked up", the page of a book has the section "Library catalogue info", which is closed at first. It shows everything that is stored from Finna and Open Library: every record with its author, publisher, year, ISBN, language, library classes, genres and subjects.

**Why:** Matti's request.

**Consequences:**
- Genres and subjects can now be seen here. Elsewhere they are still hidden (D18).
- The records are often of other editions than Matti's copy, and the section says so.
- A popular book can have dozens of records, so the section can be long.
- Suggestions that are still to be checked are only on the lookup page, because they may be other books.

## D27. Books with only the author's surname are listed apart on the author's page

**Date:** 2026-12-27

**Decision:** An author in a list of books is a link to a page with the author's books. Books that have only the surname as the author come after them, under the heading "Only the surname is known". The names in the catalogue are not changed.

**Why:** Many spines have only the surname. The page of Haruki Murakami showed 4 books, and 7 more had only "Murakami".

**Alternatives considered:**
- Matti corrects the names by hand. The catalogue itself becomes right, but it is slow.
- The app suggests full names, and Matti accepts each one. Also corrects the catalogue, but is the most to build and knows only the names already in it.
- Leave it until the study is added.

**Consequences:**
- A common surname brings in books by others: *Bicycling Science* by another Wilson is on the page of Colin Wilson. The page says that this can happen.
- The short names stay in the catalogue. They can still be corrected later.

## D26. The search shows the shelf on a picture of the room

**Date:** 2026-12-27

**Decision:** The search shows on a picture of the room where a book is, to the shelf. Matti marks the bookcases on the picture: a click on each of the four corners, and then the lines between the shelves are dragged to their places.

**Why:** Matti's idea. The exact place of the book is not needed; getting the shelf right is enough. Marking by hand is exact and free, and can be done again for any picture.

**Alternatives considered:**
- Claude finds the bookcases on the picture. Fewer clicks if it works, but untested, costs a little, and mistakes would still have to be corrected by hand.
- Claude Code marks this one picture. The quickest, but every new picture or moved bookcase would need it again.

**Consequences:**
- Marking the living room takes 32 clicks and some dragging. The corridor needs a picture of its own.
- Moving books changes nothing on the picture. If a bookcase or its boards are moved, it must be marked again.
- If shelves are added to or removed from a bookcase, the whole bookcase is shown until its lines are checked.
- The outline is drawn also where something is in front of the shelf, such as the sofa.
- The pictures show the home, so they stay in the `data` folder, which is not in git. The backup has the marks but not the pictures, so the original must be kept (D22).

## D25. Matches inside a longer word come last in the search

**Date:** 2026-12-26

**Decision:** The search first lists the books where every searched word starts a word in the title, author or categories. Books where a searched word is found only inside a longer word come after them, under the heading "Found inside a longer word", with the reason, such as "subject: hiukkasfysiikka".

**Why:** Searching for SFY also found a book on quantum field theory, because its hidden subject word contains those letters. In Finnish such matches are often useful: "sota" should still find "talvisota".

**Alternatives considered:**
- Matching only the start of a word when the search has up to three letters. A smaller change, but "ilma" would still be mixed with "maailma", and "työ" would not find "kotityö".
- Matching only the start of a word always. The shortest lists, but "sota" would not find "talvisota", and nothing would tell that something is left out.

**Consequences:**
- Nothing disappears from the results. Short searches can still give a long second list.
- Genres and subjects are still hidden on the book's page (D18), but the search shows one when it is the reason.
- A book in the first list shows no reason, even if the match is a hidden subject.

## D24. No paid hosting for now

**Date:** 2026-12-26

**Decision:** The system is not put on a paid server for now. It keeps running on a Mac at home. This puts off the online part of D7.

**Why:** About 100 euros a year is too much for one user. It would make sense if Matti develops other services with more users, which could share the cost.

**Alternatives considered:**
- A managed service, an own virtual server, or a search copy online. The prices and requirements found are in the backlog.

**Consequences:**
- The catalogue cannot be searched away from home, unless a computer at home is reached through a private network.
- Sign-in, a photo tool that works without a Mac, and automatic backups to another place are not needed yet.

## D23. The top of a bookcase is shelf 1 when it has books

**Date:** 2026-12-26

**Decision:** If there are books on top of a bookcase, the top is shelf 1 and the boards below it follow as 2, 3 and so on. If there are none, shelf 1 is the top board, as before (D4).

**Why:** Matti's choice, and how A-4 was numbered. It is simple and works without building anything.

**Alternatives considered:**
- A separate name, "top". The numbers would always match the boards, but it needs building, and A-4 would have to be renumbered.

**Consequences:**
- The number of shelves in a bookcase includes the top when it has books.
- If books are later put on top of a bookcase that is already numbered, such as b-1, every shelf number there has to shift by one. The app cannot do that yet: it adds shelves only at the bottom.

## D22. Backups go to Google Drive by hand, photos stay in Google Photos

**Date:** 2026-12-26

**Decision:** Matti copies the catalogue's backups to Google Drive by hand. The original shelf photos stay on Matti's phone, which copies them to Google Photos. The app's backup does not include photos.

**Why:** Matti's choice. Google Drive is safer than the Mac's own disk, and automatic saving there is probably not possible on this Mac.

**Alternatives considered:**
- An external disk, preferably with Time Machine. Automatic while it is connected and covers the photos too, but it needs a disk, which would probably be kept in the same home.
- iCloud Drive. Automatic, but it is not available on this Mac now.

**Consequences:**
- The copy in Google Drive is only as new as the last time Matti made one.
- If the Mac is lost, the catalogue can be restored, but the shelf pictures in the app are gone. They come back only by adding the photos and reading the shelves again, about $0.09 per shelf.

## D21. Claude also reads shelves that are photographed again

**Date:** 2026-12-26

**Decision:** Claude reads every photo, also when a shelf is photographed again. This replaces the part of D3 that gave those photos to the Mac.

**Why:** Matti's choice. A new photo must show both new and missing books (D19, D20). The Mac is weak at new books, and it would have shown 4 to 8 books per shelf falsely as not seen.

**Alternatives considered:**
- The Mac only, as in D3. Free and private, but new books would usually be typed in by hand, and a second reader would have to be built.
- The Mac first, then Claude for the spines it could not match. Cheaper, but the most work. It needs single spines cut out of the photo, which has not been tested.

**Consequences:**
- About $0.09 per shelf each time: the nine saved shelves cost $0.83. Photographing 90 shelves again would cost about $8.
- The photos, cropped to the shelf, go to Anthropic again each time.
- Claude does not write every title the same way twice. In two readings of b-1, 161 of 238 titles were identical and 54 matched loosely, so the system must compare titles loosely.

## D20. A book seen on a new shelf has moved

**Date:** 2026-12-26

**Decision:** When a photo shows a book that the catalogue has on another shelf, the system assumes that it has moved. The check page says where it came from, and Matti presses a button if it is a second copy.

**Why:** Matti's choice. Most books have one copy. The four titles with two copies on a-1 and b-1 have both copies on the same shelf.

**Alternatives considered:**
- Ask each time. No silent mistakes, but a big reorganisation could mean 20 to 30 questions for one shelf, nearly all with the same answer.
- Show both places until the old shelf is photographed again. The system never guesses, but "where is it?" has two answers and the book is counted twice.

**Consequences:**
- The count of the old shelf drops at once.
- A second copy that Matti does not notice would jump between the two shelves each time they are photographed.
- A book on the holding shelf (D19) moves to the shelf where it is seen.
- A title that matches only roughly is not moved without asking. "Tour de France" alone fits three books.

## D19. One holding shelf for missing and removed books, with reasons

**Date:** 2026-12-26

**Decision:** Books that are no longer on their shelf go to one holding shelf. Each is marked with why it is there: not seen in a new photo, or removed by Matti. They stay until Matti deletes them there.

**Why:** Matti's idea and choice. Nothing disappears by accident, and there is one place to look for a book that has no shelf.

**Alternatives considered:**
- One shelf without reasons. The simplest, but books given away would mix with books that are only lost, and the wrong one could be deleted.
- Missing books keep their old place, marked as not seen. That keeps the best clue to where they are, but shelf counts and answers to "where is it?" could be wrong.

**Consequences:**
- "Remove" no longer deletes a book at once. Only deleting it on the holding shelf is final.
- Books on the holding shelf are not in any bookcase's count, but the search still finds them.
- "Not seen" does not always mean gone, because a photo can hide a spine. Each book therefore shows its two previous places.

## D18. The library class is shown as the category

**Date:** 2026-12-26

**Decision:** A book's category is its library class from Finna, shown with its Finnish name, such as "79.19 Pyöräily". Genres and subject words are stored and can be searched, but they are not shown. (Changed by D28: they are shown in a closed section on the page of the book.)

**Why:** Matti's choice between three options, with results from b-1. The class was the tidiest: 155 of the 200 found books had one, usually exactly one.

**Alternatives considered:**
- Class and genre. Genre tells memoirs from historical novels, but only 112 of 200 had one, and the names come in Finnish, Swedish and English.
- All three. Nothing is hidden, but b-1 alone had almost 1,500 different subject words.

**Consequences:**
- Fiction is coarse. 55 books on b-1 are "84.2 Suomenkielinen kertomakirjallisuus", which mostly tells the language.
- Books found only in Open Library have no category (33 on b-1).
- The names come from Finto, the National Library's vocabulary service. A class with an ending, such as 62.5309, gets the name of its main class.
- A search can find a book by a genre or subject that is not visible on its page.

## D17. Categories come from Finna

**Date:** 2026-12-26

**Decision:** Categories come from Finna. There is no separate list of own categories.

**Why:** Matti's choice. It needs no work by hand.

**Alternatives considered:**
- Matti's own categories, or both. They would fit this library better, but every book would need a choice by hand.

**Consequences:**
- Finna has three kinds: a library class (such as 84.2), genres and subject words. All three are stored. Which one is shown is decided in D18.
- Libraries give the same book different classes. *Vastavirran ilot* has 11.9 in some records and 84.2 in others.
- Books that Finna does not have, and magazines, maps and notebooks (D13), have no category.

## D16. Matti confirms the first shelf of each photo

**Date:** 2026-12-26

**Decision:** For each photo, Matti picks the bookcase and confirms which shelf the photo starts from. The system suggests the shelf after the last one added. Before anything is saved, it shows the photo with a name on each shelf, such as "d-1, shelf 4".

Shelves that appear in two photos (proposed by Claude together with the options, no objection from Matti):
- Shelves that are cut off in the photo are skipped. Matti can remove or add a shelf before the photo goes to Claude.
- If a whole shelf has already been photographed, the system asks whether to keep the old reading or replace it. It never keeps both.
- Matti enters the number of shelves when setting up a bookcase, and the system shows which shelves are still missing.

**Why:** It works the same way for a whole bookcase and for one new photo later. Matti sees the shelf names before saving, so a mistake by the shelf finder can be noticed.

**Alternatives considered:**
- Photos added in order from top to bottom, numbered by the system. Less to confirm, but one missed shelf shifts all the numbers after it. The shelf finder missed a board in one of the new photos of d-2.
- The system recognises the same books in two photos. Nothing to pick, but the new photos of bookcase d share only cut-off shelves, so every photo would have to include an extra whole shelf.

**Consequences:**
- One confirmation for every photo, about 19 for the bookcases photographed so far.
- A wrong suggestion is easy to accept, and it puts the books of two or three shelves in the wrong place.

## D15. Tall bookcases: two or three shelves per photo

**Date:** 2026-12-26

**Decision:** A photo shows two or three shelves. A tall bookcase therefore needs several photos. This replaces the "one photo per bookcase" part of D5. The rest of D5 stays: the system splits each photo into shelves, and Matti confirms before anything is saved.

- Use the phone's 1x lens, not 0.5x.
- Hold the phone level with the shelves, so crouch for the lowest ones.
- Both sides of the bookcase must be in the photo.
- Upright and landscape photos both work.

**Why:** Photos of whole tall bookcases were too weak for the lower shelves. On b-1, with seven shelves in one photo, Claude read 53% of the items on shelves 5 to 7 without doubt. On the bottom shelf of d-1 it read 10 of 33 from a 0.5x photo, and 32 of 34 from a new photo taken this way. The bottom shelf of d-2 gave 25 of 25.

**Alternatives considered:**
- One or two photos per bookcase, and closer ones of the shelves that read badly. Fewer photos at first, but Matti must go back, and a missed book can go unnoticed.
- One photo per shelf. Probably the clearest, but 42 photos for the shelves photographed so far, instead of about 19.

**Consequences:**
- The system must know which shelves each photo shows, and handle shelves that are in two photos.
- The evidence is two bottom shelves. The other shelves in the new photos of bookcase d have not been run.
- One photo per shelf is still the fallback.

## D14. Claude counts, and the system shows a summary

**Date:** 2026-12-26

**Decision:** Claude's list gives the counts. The system shows them for each bookcase: the number of books in all and on each shelf, and on which shelves there are maps, magazines or notebooks. Matti no longer counts the shelves before approving them. This replaces D12.

Example: "b-1: 241 books (35, 36, 38, 36, 16, 48, 32), map on shelf 4, notebook on shelf 7".

**Why:** In the test on b-1, Claude's number was right on all seven shelves, and four of Matti's seven counts were off. None of Matti's counts revealed a mistake by Claude.

**Alternatives considered:**
- Matti counts every shelf (D12). Independent of Claude, but a lot of work and less accurate in the test.

**Consequences:**
- There is no independent check for a missed book. Matti can notice one only from the photo, the list and the summary.
- The evidence is one bookcase, and most of its shelves are easy to see.
- Books that the photo does not show, such as those behind other books, must be added by hand.

## D13. Everything to read counts

**Date:** 2026-12-26

**Decision:** Books, magazines, maps and notebooks all belong in the catalogue, and each is stored with its kind. Magazines, maps and notebooks are not looked up in Finna or Open Library.

- One thing that can be picked up is one item, so a folder of maps is one item.
- Books in flat piles, turned the wrong way or behind other books count.
- Laptops, CDs, boxes and other objects do not.

**Why:** The rule is easy to remember, and Claude does not have to decide what to leave out. The catalogues would hardly know magazines, maps and notebooks, so a lookup would only mark them as not found.

**Alternatives considered:**
- Books and magazines only. Less to correct by hand, but a map or notebook could not be found.
- Books only. The fewest corrections, but magazines could not be found either.

**Consequences:**
- Most maps and notebooks need a name from Matti, because their spines rarely say what they are.
- Claude must be told to give the kind of each item. In the trials it was not, and it took a map for a magazine.

## D12. Matti counts the books on every shelf

**Date:** 2026-12-26

**Status:** Replaced by D14 on the same day.

**Decision:** Matti gives the number of books on each shelf before the shelf can be approved. The system compares it with the number of books on Claude's list.

**Why:** The system can mark a doubtful book (D11), but not a book it never saw. A count shows that something is missing or extra. This was Matti's idea.

**Alternatives considered:**
- Counting one bookcase first, and continuing only if it catches mistakes. Less work, but a missed book elsewhere would go unnoticed.
- An optional count. As much work as Matti likes, but it catches mistakes only where a count is given.

**Consequences:**
- It is extra work on every shelf: 42 shelves in the living room and the corridor, and the rest of the library.
- The count should be made at the shelf, so that books behind other books are noticed, and given before Claude's number is shown.
- A matching count is not proof. A missed book and one listed twice cancel each other out.

## D11. Only doubtful books are checked one by one

**Date:** 2026-12-26

**Decision:** Matti sees the shelf photo, the number of books and the list. Doubtful books are marked, and Matti fixes those. The rest of the shelf is approved at once.

A book is marked when:

- Claude was uncertain or could not read the spine
- the author is missing
- neither Finna nor Open Library has the title
- the catalogue's author or title clearly differs from the spine

Several possible editions are not a reason to mark a book. The edition stays open (D1). The catalogues add missing data, but never replace what was read from the spine without asking.

**Why:** On the shelf Matti checked, all 32 titles marked as read were right. Checking every book would have found only one missing author, which is marked anyway.

**Alternatives considered:**
- Checking every book. Safest, but 30 to 70 books on each of 60 to 100 shelves.
- Saving at once and checking doubtful books later. Fastest, but unchecked books get into the catalogue, and it conflicts with D5.

**Consequences:**
- A confident misreading can slip through. The evidence against that is one shelf of 35 books.
- The system cannot mark a book it missed, so the photo and the number of books must be easy to compare.
- The lookup must be finished before a shelf is ready to check. **Later:** it was built the other way round. A shelf is checked and saved first, and the books are looked up after that. The books that the catalogues do not know, or know differently, are then checked on the lookup page.
- The system stores the photo, Claude's original reading and why a book was marked.

## D10. Django as the web framework

**Date:** 2026-12-26

**Decision:** The web page and the catalogue are built with Django.

**Why:** Sign-in, database changes and a ready-made admin site are included. The admin site gives a basic way to correct, add and move books by hand (D8), and the sign-in prepares for going online (D7).

**Alternatives considered:**
- FastAPI. Lighter, and better for a phone app or a very interactive page, but editing pages and sign-in must be added or built.
- Flask. The smallest and easiest to understand fully, but the other parts must be picked and added one by one.

**Consequences:**
- User accounts are set up properly from the start, because changing them later is awkward. This does not mean that sign-in must be used at home.
- Confirming a shelf needs its own page, because the admin site is not made for comparing a photo with a list.
- Claude's readings and the Finna lookups are slow, so they need a way to run in the background.
- Hosting, encryption, backups and updates must still be arranged when the page goes online.

## D9. Python and SQLite

**Date:** 2026-12-26

**Decision:** The system is written in Python, and the catalogue is stored in an SQLite database.

**Why:** It has few moving parts. The catalogue is one file, which is easy to back up. Claude has an official Python library, and the test scripts are already in Python.

**Alternatives considered:**
- TypeScript. One language for the page and the server, and better for a very interactive page, but there is nothing to build on yet.
- Swift. The Mac's text recognition is built in, but there is no official Claude library and fewer ready-made parts for web pages.
- PostgreSQL. Supported by almost all hosting, but one more program to install and look after.

**Consequences:**
- The page needs some JavaScript, and the Mac's text recognition needs a small Swift program.
- SQLite needs a server that keeps files permanently. If the hosting does not, the catalogue moves to PostgreSQL when the page goes online.
- By default, SQLite's search does not match upper and lower case ä, ö and å, so the search must handle that.

## D8. What the first version does

**Date:** 2026-12-26

**Decision:** The first working version can:

- set up rooms, bookcases and shelves
- turn a bookcase photo into shelves, have Claude read them, and let Matti confirm the result
- look up missing book data in Finna and Open Library
- correct, add, move or remove a book by hand
- search for a book and list the books on a shelf
- back up the catalogue

Updating places from a photo of a reorganised shelf comes later, as do going online (D7), chat, and highlighting a book in the photo.

**Why:** It answers "where is this book?" and gives the catalogue categories, ISBNs and years from the start where the sources have them. A lookup that finds nothing can also warn of a misread title.

**Alternatives considered:**
- Without the lookup. Usable sooner, but no categories at first, and search by author and title only.
- With reorganised shelves too. That is the least certain part: in the test the Mac recognised only 24 to 28 of 32 known books.

**Consequences:**
- Until the later part exists, books are moved by hand after reorganising.
- Finna needs several seconds between requests, so the lookup should run in the background.

## D7. A web page at home first, online later

**Date:** 2026-12-26

**Status:** Partly put off by D24: the page stays at home for now. The rest still holds.

**Decision:** Books are searched on a web page. First it runs on the Mac and is used from the Mac and the phone on the home network. When the basic functions work, it is made available online.

**Why:** The page works on both devices and is the least work to build. Going online later keeps most of it, and sign-in and security do not slow down the start.

**Alternatives considered:**
- Online from the start. Works in a bookshop too, but needs sign-in, security and backups before anything can be used.
- An iPhone app. Best for taking photos and asking at the shelf, but the most work, and little of it could be reused elsewhere.
- Chat with Claude. Best for vague questions, but slower for "where is it?". It could be added later on top of the same catalogue.

**Consequences:**
- Until it is online, the Mac must be on and awake, and the page does not work away from home.
- The language, database and structure should be ones that can later move to a server.
- The Mac's text recognition (D3) runs only on a Mac, so photo reading may have to stay there when the page goes online.

## D6. One entry per title, one per physical copy

**Date:** 2026-12-26

**Decision:** Each title is stored once. Each physical copy has its own entry, linked to the title, with its place.

- Title: author, title, category, language.
- Copy: place, and the edition details (ISBN, year, publisher) when they are known.

**Why:** Two editions can be told apart, and a title or category is corrected in one place. It fits D1, because the edition can stay empty on a copy.

**Alternatives considered:**
- One full entry per physical book. Simplest, but author, title and category are repeated for each copy.
- One entry per title with a list of places. Cannot show which edition is where.

**Consequences:**
- Most titles have only one copy (two titles of about 300 in the trial had two), so the extra structure helps in few cases.
- A translation is a separate title, not a copy.
- Identical copies cannot be told apart in a photo. If one moves, the system knows that a copy moved, but not which one.

## D5. One photo per bookcase, split into shelves

**Date:** 2026-12-26

**Status:** Partly replaced by D15: a tall bookcase needs several photos. The rest still holds.

**Decision:** Matti photographs a bookcase and picks which one it is. The system splits the photo into shelves and names them from the top. Matti confirms the result before anything is saved.

**Why:** It needs far fewer photos and choices than photographing each shelf. In the Claude API trial, the two photos taken from further away, with about five shelves each, gave 94% of the books, against 96% in closer photos.

**Alternatives considered:**
- One photo per shelf, picking the name each time. Simplest to build and hardest to get wrong, but 60 to 100 photos and choices for the whole library.
- Photographing shelves in a fixed order. No picking, but one skipped shelf shifts all the names after it.

**Consequences:**
- The system must find the shelves in a photo. The shelves were cropped by hand in the trial.
- Tall bookcases need two photos, and the system must know which shelf the second one starts from.
- If automatic splitting does not work well enough, one photo per shelf is the fallback. The rest of the design stays the same.

## D4. Shelves are named by position

**Date:** 2026-12-26

**Decision:** A shelf is named by room, bookcase and shelf number counted from the top, for example "Living room, B3". A shelf is one board between two uprights. The topic, such as poetry, is kept as a separate note.

**Why:** The name itself tells where to go, and it still fits when the books are reorganised.

**Alternatives considered:**
- Topic names, such as "Poetry 2". They survive moving a bookcase, but can become wrong when books are reorganised, and they do not tell where the shelf is.
- Permanent numbers on stickers. The most reliable way to link photos to shelves, but every shelf needs a sticker, and a number alone does not tell where the shelf is.

**Consequences:**
- The bookcases in each room need letters. Matti named them on 2026-12-26 as location letter and part: a-1 to a-4, b-1, c-1, c-2, d-1 and d-2. A part is the section between two uprights, so a shelf is for example "b-1, shelf 3". The rest of the library is not named yet.
- If a bookcase is moved, or a board is added or removed, some shelves need new names. The system should therefore treat the name as a label that can be changed, not as the shelf's identity.
- The system has to be told, or work out, which shelf a photo shows.

## D3. Claude reads the first catalogue, the Mac reads re-photographed shelves

**Date:** 2026-12-26

**Partly replaced by D21:** Claude also reads shelves that are photographed again.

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
