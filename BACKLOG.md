# Backlog

Open questions and waiting tasks. When a question is settled, move it to [DECISIONS.md](DECISIONS.md).

## Next decision

- [ ] **What reads the shelf photos?** Options:
  1. Claude API: best reading, estimated $10–20 per 3,000 books, photos are sent to Anthropic.
  2. Mac only: free and local, but weaker reading and more manual work.
  3. Claude for the first catalogue, the Mac for re-photographed shelves. Matching on the Mac against known books is untested.

## Tasks

- [ ] Matti: spot-check the readings of one shelf from the test.
- [ ] Trial automated reading on the same five test shelves and compare it with the readings from the chat session. Waits for the decision above.
- [ ] Find a second book data source for English and German books. Finna lacked 15 of them in the test.

## Design questions for later

- [ ] How to name shelves and link a photo to its shelf.
- [ ] How to update locations when a shelf is reorganised and photographed again.
- [ ] How to store copies: the test shelves have two copies of one title and two editions of another.
- [ ] How to show and correct uncertain matches.
- [ ] How to handle books whose spines are not visible.
- [ ] How to ask where a book is (app, web page, chat or something else).
- [ ] Which language, database and platform to use.
- [ ] Whether shelf photos belong in the GitHub repository. `photos/` is not committed at the moment.

## Notes

- Finna's API refused requests after about ten quick ones. One request every 7 seconds, with four books in each, worked.
