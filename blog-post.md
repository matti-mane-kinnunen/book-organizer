# Where is that book?

*27 December 2026*

I have a few thousand books at home, in no particular order. I know I own a book, but not where it is. Scanning every barcode would take far too long, so I asked Claude, Anthropic's AI model, a question: could it recognise books from photos of their spines?

We tested before building anything. In the largest trial Claude identified 294 of 310 items by its own count, and it marked the ones it was unsure about. I checked one shelf against the real books, and every title it had read with confidence was right. That was good enough to start.

## What it does

I photograph two or three shelves at a time. The program finds the shelves, Claude reads the spines, and I check the doubtful ones before saving. Each book is then looked up in Finna, the Finnish library search service, and in Open Library, which adds a library class and often the language.

After that I can search by title, author or subject. The answer is a place, such as "c-1, shelf 2, no. 6", and the shelf lights up on a picture of the room. When books have moved, I photograph the shelf again, and the program works out what stayed, what came from another shelf and what is missing.

The catalogue now has about 1,500 books, magazines and notebooks on nine bookcases. About 90% of the books were found in the library databases. Reading the shelves cost a little over four dollars.

## How it was made

The first notes are from noon on 26 December. The first shelf was in the catalogue that evening, and the room pictures were working by two in the morning. We took one question at a time: Claude laid out the options, I chose, and the choice went into a decision log with its reasons. There are now 26 decisions, and some replaced earlier ones. I first planned to count the books on every shelf to check Claude's work. When our numbers differed, Claude's were right, so now Claude counts.

## Who did what

**I** brought the problem, the books and the photos. I made the decisions, checked the readings against real shelves and used the program from the first evening. Several of the best features were my ideas: categories from Finna, a holding shelf for missing books, and the room picture. I also found bugs that tests had missed, such as a search for "SFY" that also returned a book on quantum field theory.

**Claude** had two jobs. As the developer, it ran the trials, compared the alternatives, and wrote the code, the tests and the documentation. Inside the finished program, it reads the spines. It also made mistakes, such as a list of rooms that didn't open in my browser, and fixed them when I reported them.

## What it can't do yet

- It runs on one Mac. I can't search from my phone or away from home, and paid hosting isn't worth it for one user.
- It only knows what the latest photo showed. If I move a book and don't photograph the shelf or correct it by hand, the catalogue is wrong.
- Thin, dark or hidden spines are hard to read, and the shelf frames often need correcting by hand.
- It usually doesn't know which edition I have, because the spine rarely says.
- About 80 books weren't found in either database, and some 40 are waiting for me to check them.
- The shelf photos are sent to Anthropic for reading, so that part is neither offline nor free.

Still, the original question has an answer. I type a name, and a shelf lights up.
