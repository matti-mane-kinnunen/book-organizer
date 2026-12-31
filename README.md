# book-organizer

A catalogue of the books at home: which books are on a shelf, and where a book is.

Version 0.1 can read shelves from photos with Claude, and you check the list before it is saved. Books are then looked up in Finna and Open Library, and can also be added, moved and removed by hand. The search shows the shelf on a picture of the room, and a [search file](#searching-on-other-computers) takes it to your other computers. See [DECISIONS.md](DECISIONS.md) for what has been decided and why, [BACKLOG.md](BACKLOG.md) for what is waiting, and [TRIALS.md](TRIALS.md) for how well the reading and the lookup worked. [Where is that book?](blog-post.md) is a blog post about how the project came about.

## Setting up your own copy

This chapter is for you if you want to use the program for your own books. You should be able to open the Terminal app and paste commands into it, but you don't need to know Python. The program was made for one home, so expect a few rough edges.

### What you need

| What | What it is for | Without it |
|---|---|---|
| A Mac | Finding the shelves in a photo and cutting them out | Books can be added by hand and looked up, but photos don't work. Windows and Linux have not been tried. |
| Apple's command line tools | Contain `git`, which copies the project, and the tool that builds the photo program | You cannot copy the project or use photos |
| [uv](https://docs.astral.sh/uv/) | Installs Python and the two libraries the program uses, Django and `anthropic` | The program does not start |
| A Claude Console account with credits, and the `ant` program for signing in | Reading the book spines | Everything else works, but you type the books in yourself |
| An internet connection | Claude and the library databases | The catalogue and the search still work |

It has been used only on a Mac with an Apple chip and macOS 27. You don't need Claude Code or a paid claude.ai plan.

### What it costs

Only reading the photos costs money, about $0.09 a shelf. The first 43 shelves, about 1,500 books, cost a little over four dollars. You pay with credits bought in the [Claude Console](https://platform.claude.com). They are [separate from a claude.ai subscription](https://support.claude.com/en/articles/9876003), although some plans include some. The price is shown before you send anything.

### Steps

1. **Install Apple's tools.** Open Terminal, paste this and accept the window that opens. If they are already installed, it says so.

   ```bash
   xcode-select --install
   ```

2. **Install uv.** Afterwards, close the Terminal window and open a new one, so that it finds the new command.

   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

3. **Copy the project.** Press "Fork" at the top of this page on GitHub to get a copy of your own. Then download it to your Mac, with your GitHub name in place of `YOUR-NAME`. The second command goes into the project folder, and all later commands must be run there.

   ```bash
   git clone https://github.com/YOUR-NAME/book-organizer.git
   ```

   ```bash
   cd book-organizer
   ```

4. **Start the program** with the two commands under [Start](#start). The first one also downloads Python and the libraries, so it takes a moment the first time. You can now add a bookcase and books by hand.

5. **Set up Claude**, when you want to read photos. Create an account in the [Claude Console](https://platform.claude.com) and [buy credits](https://support.claude.com/en/articles/8977456-how-do-i-pay-for-my-api-usage) on its Billing page; a small amount is enough to begin with. Then install `ant` and sign in as told under [Sign in](#sign-in):

   ```bash
   curl -fsSL https://platform.claude.com/install/ant.sh | sh
   ```

6. **Try one shelf first**, and compare the list with the real books before you photograph the rest. [Reading shelves from photos](#reading-shelves-from-photos) tells how.

### Good to know

- **Your data stays out of GitHub.** The catalogue and the photos are in the `data` folder, which git ignores. A fork of a public project is public, so don't put photos, search files, passwords or API keys anywhere else in the project folder.
- **What is sent out:** the photos of the shelves you choose go to Anthropic, and titles and authors go to Finna and Open Library. The names of authors also go to Wikidata, if you look up their nationalities.
- **How long Anthropic keeps the photos:** normally at most 30 days. It can keep them longer if the law or its usage policy requires it, and by default it does not train its models with them. See [how long data is stored](https://privacy.claude.com/en/articles/7996866-how-long-do-you-store-my-organization-s-data) and [model training](https://privacy.claude.com/en/articles/7996868-is-my-data-used-for-model-training).
- **Only for your own computer.** There is no sign-in, so don't make the page available to others or put it on a server as it is. To find books on another computer, use a [search file](#searching-on-other-computers).
- **It is made for a home in Finland.** Books are looked up first in Finna, the Finnish library search, and the categories are Finnish library classes with Finnish names. Finna also has many books in other languages, and Open Library is asked next, but it gives no categories. To use another library, change `catalogue/sources.py`. The time zone is in `config/settings.py`.
- **Make backups.** Nothing is copied anywhere by itself. See [Data and backups](#data-and-backups).
- **Getting a newer version:** press "Sync fork" on your GitHub page and make a backup. Then stop the program with Ctrl+C, run `git pull`, and start it again with both commands.
- **You may change it.** The [license](LICENSE) is GPL 3.0: if you share a changed version, share its source code under the same license.

### If something goes wrong

| What you see | What to do |
|---|---|
| `command not found: uv` or `ant` | Open a new Terminal window. If that doesn't help, install it again and read the last lines it prints. |
| `can't open file` and `manage.py` | You are in another folder. Go to the project folder with `cd`. |
| `That port is already in use` | The program is already running, perhaps in another Terminal window. Open http://localhost:8000. |
| `no such table` | Run the first command under [Start](#start). |
| "Apple's developer tools are missing" | Do step 1. |
| "You are not signed in to Claude" | Sign in again. The sign-in ends from time to time. |

## Start

Run these in the project folder. The first command creates or updates the catalogue, the second starts the page at http://localhost:8000.

```bash
uv run python manage.py migrate
```

```bash
uv run python manage.py runserver
```

There is no sign-in yet, so the page opens only on the same computer. Other computers can use a [search file](#searching-on-other-computers).

## Reading shelves from photos

1. Add a bookcase with its number of shelves, then choose "Add a photo". Two or three shelves in one photo works best.
2. Check the frames around the shelves, and which shelf is the first one. A frame below the last shelf adds a shelf to the bookcase. Nothing has been sent anywhere so far.
3. "Read with Claude" sends the marked shelves to Anthropic. A shelf costs about $0.09 and takes about half a minute. If a shelf fails, nothing is sent again until you press "Try again".
4. Check the marked books, compare the list with the photo, and save. The browser asks if you are about to leave the page with unsaved corrections.

### When books have moved

Photograph the shelf again and choose "Read it again". The list is compared with the catalogue, and nothing changes before you save.

- A book that the catalogue has on another shelf moves here. The line says where it was, and you can say that it is a second copy instead.
- If a title only resembles a book on another shelf, you choose which book it is.
- Books that were not seen are listed first. Tick the ones that are still on the shelf, or choose them for the spines that could not be read. The others go to the holding shelf.
- The holding shelf also has the books you remove. They stay there until you delete them, or until a photo shows them on a shelf.
- The page of a book shows the two shelves where it was before.
- Only an empty bookcase can be removed. Its photos are deleted from the disk with it.

This needs a Mac with Apple's developer tools (`xcode-select --install`), because the shelves are found and cut with macOS's own image tools.

### Sign in

Reading needs a Claude Console account, which is separate from claude.ai. The readings use the credits bought there.

```bash
ant auth login
```

This opens the browser for signing in. `ant` is [Anthropic's command line program](https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart). If you already use an API key, you can set `ANTHROPIC_API_KEY` instead.

## Looking books up

New books are looked up by themselves after they are saved. "Open the lookup" on the first page shows how it is going, and starts it for older books.

- Finna is asked first, then Open Library. Both are free. Only titles and authors are sent, and the numbers of library classes to Finto for their names.
- A found book gets its library class as the category, and its language if it was missing. The search also finds books by Finna's genres and subject words. They are shown only under "Library catalogue info" on the page of the book, with everything else that was found. The ISBN and year are added only if the publisher on the spine has a single edition. Marks such as ff and SKS are understood; the list is in `catalogue/lookups.py`, and after adding a mark, `uv run python manage.py fill_in_editions` fills in older books. Nothing you have entered is replaced.
- The search finds a book by its barcode too, if the ISBN is known. Both the 10-digit and the 13-digit form work.
- If the title or author differs, or the spine has no author, the lookup page shows suggestions to choose from. If your choice turns out to be a book you already have, this one becomes another copy of it and keeps its place.
- After you correct a title or an author, the book is looked up again.

## Books of an author

In the lists of books, a click on an author shows all books of that author. Each of several authors has their own link. Books that have only the surname on the spine are listed last, under "Only the surname is known", and some of them may be by another author with the same name.

## Statistics

"Statistics" at the bottom of the first page counts the books by author, authors' nationality, language, library category, publishing decade, publisher and room, and shows how many have library info and an ISBN. Everything is counted again when the page is opened.

- The spine rarely tells the year. If the year of your edition is not known, the library records are used, but only if they are all from the same decade. The publisher works the same way.
- A book can be in several library categories, so they add up to more than the number of books. The same is true of nationalities.

The nationalities come from Wikidata, which is free. Open "Not known" in that section, or go to `/authors/countries/`, and press "Look up". Do it again after adding books by new authors.

- Only the names of the authors are sent, about 1,000 names in three minutes.
- A clear match is saved. If several people have the same name, or the person does not seem to write books, you choose the right one from a list or type the country.
- A nationality means the citizenships in Wikidata. Old states are counted as today's countries, so Goethe is German. The list is in `catalogue/countries.py`.
- To correct a country, open the author's page and click the country under the name. The lookup never changes what you have chosen or typed.

## Seeing the place on a picture

"Add a room picture" on the first page takes a picture of a room. Choose a bookcase, click its four corners, and drag the lines to the shelf boards. If the top is counted as shelf 1, include the books on it. After saving, the search and the page of a book show the shelf on the picture, and a click makes it larger.

- If a bookcase is on more than one picture, the one where it is largest is used.
- After the number of shelves changes, the whole bookcase is shown until you open the picture, choose the bookcase and save its lines again.

## Searching on other computers

"Make a search file" at the bottom of the first page saves one file, such as `Books 2026-12-27.html`, in your Downloads folder. Copy it to another computer and double-click it. It opens in the browser and needs neither this program nor an internet connection.

- It finds the same books as the search here, and a click on the place shows the shelf on the picture of the room. Nothing can be changed in it.
- It does not update itself. After adding or moving books, make a new file and replace the old one. The date is at the bottom of its page.
- If you send it through Google Drive or a similar service, download it on the other computer before opening it.
- Anyone who has the file can see your books and the pictures of your rooms. Notes about books are not in it.
- On an iPhone, the search does not work if you open the file in the Files app, because Files shows only a preview. Save the file in Google Drive and open it from there in Safari instead.
- It has been tried in Safari and Chrome on two Macs, and on an iPhone, but not on Windows or an Android phone.

## Data and backups

Everything is in the `data` folder, which is not in git. "Back up now" on the front page, or this command, saves a copy of the catalogue in `data/backups`. The photos in `data/photos` are not included:

```bash
uv run python manage.py backup
```

Give a folder at the end of the command to save the copy somewhere else, such as on another disk.

To restore a backup:

1. Stop the page with Ctrl+C.
2. Make a copy of `data/catalogue.sqlite3`, in case you want to go back to it.
3. Copy the backup over `data/catalogue.sqlite3`.
4. Start the page again with both commands under [Start](#start). The first one, `migrate`, is needed if the backup was made with an older version of the program.

The catalogue is then as it was when the backup was made. Photos added after that stay in `data/photos`, but the program does not show them.

To keep the data in another folder, or to try things out with an empty catalogue, put `BOOK_ORGANIZER_DATA` and the folder before every command. For example:

```bash
BOOK_ORGANIZER_DATA=~/test-library uv run python manage.py migrate
```

```bash
BOOK_ORGANIZER_DATA=~/test-library uv run python manage.py runserver
```

## Tests

```bash
uv run python manage.py test
```

GitHub runs the same tests on a Mac at every push, and shows the result next to the commit. The steps are in `.github/workflows/tests.yml`. In a fork, turn this on first on the "Actions" page of your copy.

## Where things are

- `catalogue/models.py`: what is stored
- `catalogue/services.py`: moving books, search, shelf summaries, backup
- `catalogue/photos.py`: from a photo to an approved shelf
- `catalogue/compare.py`: which books of a new list are still here, moved, new or not seen
- `catalogue/pictures.py`: where the shelves are on the pictures of rooms
- `catalogue/search_file.py`, with `search_rules.js` and `search_file.js` in `static`: the search file for other computers. A change to the search in `services.py` must be made in `search_rules.js` too
- `catalogue/images.py` and `mac/shelfphoto.swift`: finding and cutting shelves, only on a Mac
- `catalogue/claude.py`: the request to Claude
- `catalogue/jobs.py`: reading in the background
- `catalogue/lookups.py`: looking books up in the background, and using the answers
- `catalogue/statistics.py` and `library_classes.py`: the numbers on the statistics page, and the names of the main library classes
- `catalogue/authors.py` and `countries.py`: the authors' nationalities, and today's names of old states
- `catalogue/sources.py`: the requests to Finna, Open Library, Finto and Wikidata
- `catalogue/matching.py`: when a catalogue's book is the same as the one on the spine
- `catalogue/text.py`: comparing text, telling the authors of a book apart, and checking an ISBN
- `catalogue/views.py`, `photo_views.py`, `picture_views.py`, `lookup_views.py`, `author_views.py`, `forms.py`, `templates`, `static`: the pages
- `accounts`: the user accounts, not used yet
