# book-organizer

A catalogue of the books at home: which books are on a shelf, and where a book is.

Version 0.1 can read shelves from photos with Claude, and you check the list before it is saved. Books are then looked up in Finna and Open Library, and can also be added, moved and removed by hand. See [DECISIONS.md](DECISIONS.md) for what has been decided and why, and [BACKLOG.md](BACKLOG.md) for what is waiting.

## Start

You need [uv](https://docs.astral.sh/uv/). The first command creates or updates the catalogue, the second starts the page at http://localhost:8000.

```bash
uv run python manage.py migrate
```

```bash
uv run python manage.py runserver
```

There is no sign-in yet, so the page opens only on the same computer.

## Reading shelves from photos

1. Add a bookcase with its number of shelves, then choose "Add a photo". Two or three shelves in one photo works best.
2. Check the frames around the shelves, and which shelf is the first one. A frame below the last shelf adds a shelf to the bookcase. Nothing has been sent anywhere so far.
3. "Read with Claude" sends the marked shelves to Anthropic. A shelf costs about $0.09 and takes about half a minute.
4. Check the marked books, compare the list with the photo, and save.

### When books have moved

Photograph the shelf again and choose "Read it again". The list is compared with the catalogue, and nothing changes before you save.

- A book that the catalogue has on another shelf moves here. The line says where it was, and you can say that it is a second copy instead.
- If a title only resembles a book on another shelf, you choose which book it is.
- Books that were not seen are listed first. Tick the ones that are still on the shelf, or choose them for the spines that could not be read. The others go to the holding shelf.
- The holding shelf also has the books you remove. They stay there until you delete them, or until a photo shows them on a shelf.
- The page of a book shows the two shelves where it was before.

This needs a Mac with Apple's developer tools (`xcode-select --install`), because the shelves are found and cut with macOS's own image tools.

### Sign in

Reading needs a Claude Console account, which is separate from claude.ai. The readings use the credits bought there.

```bash
ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
```

## Looking books up

New books are looked up by themselves after they are saved. "Open the lookup" on the first page shows how it is going, and starts it for older books.

- Finna is asked first, then Open Library. Both are free. Only titles and authors are sent, and the numbers of library classes to Finto for their names.
- A found book gets its library class as the category, and its language if it was missing. The search also finds books by Finna's genres and subject words. They are shown only under "Library catalogue info" on the page of the book, with everything else that was found. The ISBN and year are added only if the publisher on the spine has a single edition. Marks such as ff and SKS are understood; the list is in `catalogue/lookups.py`, and after adding a mark, `uv run python manage.py fill_in_editions` fills in older books. Nothing you have entered is replaced.
- If the title or author differs, or the spine has no author, the lookup page shows suggestions to choose from.
- After you correct a title or an author, the book is looked up again.

## Books of an author

In the lists of books, a click on an author shows all books of that author. Each of several authors has their own link. Books that have only the surname on the spine are listed last, under "Only the surname is known", and some of them may be by another author with the same name.

## Seeing the place on a picture

"Add a room picture" on the first page takes a picture of a room. Choose a bookcase, click its four corners, and drag the lines to the shelf boards. If the top is counted as shelf 1, include the books on it. After saving, the search and the page of a book show the shelf on the picture, and a click makes it larger.

- If a bookcase is on more than one picture, the one where it is largest is used.
- After the number of shelves changes, the whole bookcase is shown until you open the picture, choose the bookcase and save its lines again.

## Data and backups

Everything is in the `data` folder, which is not in git. "Back up now" on the front page, or this command, saves a copy of the catalogue in `data/backups`. The photos in `data/photos` are not included:

```bash
uv run python manage.py backup
```

Give a folder at the end of the command to save the copy somewhere else, such as on another disk. To restore a backup, stop the page and copy the backup over `data/catalogue.sqlite3`.

## Tests

```bash
uv run python manage.py test
```

## Where things are

- `catalogue/models.py`: what is stored
- `catalogue/services.py`: moving books, search, shelf summaries, backup
- `catalogue/photos.py`: from a photo to an approved shelf
- `catalogue/compare.py`: which books of a new list are still here, moved, new or not seen
- `catalogue/pictures.py`: where the shelves are on the pictures of rooms
- `catalogue/images.py` and `mac/shelfphoto.swift`: finding and cutting shelves, only on a Mac
- `catalogue/claude.py`: the request to Claude
- `catalogue/jobs.py`: reading in the background
- `catalogue/lookups.py`: looking books up in the background, and using the answers
- `catalogue/sources.py`: the requests to Finna, Open Library and Finto
- `catalogue/matching.py`: when a catalogue's book is the same as the one on the spine
- `catalogue/views.py`, `photo_views.py`, `picture_views.py`, `lookup_views.py`, `forms.py`, `templates`, `static`: the pages
- `accounts`: the user accounts, not used yet
