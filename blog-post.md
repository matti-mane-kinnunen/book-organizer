# Where is that book?

*27 December 2026*

I have a few thousand books at home, in no particular order. I know I own a book, but not where it is. Scanning every barcode would take far too long, so I asked Claude, Anthropic's AI model, a question: could it recognise books from photos of their spines?

We tested before building anything. In the largest trial Claude identified 294 of 310 items by its own count, and it marked the ones it was unsure about. I checked one shelf against the real books, and every title it had read with confidence was right. That was good enough to start.

## What it does

I photograph two or three shelves at a time. The program finds the shelves, Claude reads the spines, and I check the doubtful ones before saving. Each book is then looked up in Finna, the Finnish library search service, and in Open Library, which adds a library class and often the language.

After that I can search by title, author or subject. The answer is a place, such as "c-1, shelf 2, no. 6", and the shelf lights up on a picture of the room. When books have moved, I photograph the shelf again, and the program works out what stayed, what came from another shelf and what is missing.

To find a book on another laptop, I press a button and get the whole search as one file. It opens in a browser, with the room pictures, and needs no installation or internet connection.

The catalogue now has 2,460 items in 14 bookcases, nearly all of them books. About 90% of the books were found in the library databases. Reading the shelves cost about seven dollars.

## How it was made

The first notes are from noon on 26 December. The first shelf was in the catalogue that evening, and the room pictures were working by two in the morning. We took one question at a time: Claude laid out the options, I chose, and the choice went into a decision log with its reasons. There are now 40 decisions, and some replaced earlier ones. I first planned to count the books on every shelf to check Claude's work. When our numbers differed, Claude's were right, so now Claude counts.

The second day was for filling the shelves and finishing the program. I added 1,600 of the 2,460 items that day, and the last bookcases went in without a problem. In between came a page of statistics, which also shows which countries my authors come from. I also had another Claude review all the code. I picked twelve things to correct from what it found, and they were done the same day.

The search file came last. I wanted the other laptops at home to find books too, without paying for a server. Claude suggested a single file, and also gave me the case against it: the search had to be written a second time, and the two could start to disagree. So it ran 1,858 searches with both, and the results were the same.

All this, the program and the books together, took me about 20 hours. That is a book every 30 seconds, and I could not even have typed the titles that fast.

## Who did what

**I** brought the problem, the books and the photos. I made the decisions, checked the readings against real shelves and used the program from the first evening. Several of the best features were my ideas: categories from Finna, a holding shelf for missing books, the room picture, and searching on the other laptops. I also found bugs that tests had missed, such as a search for "SFY" that also returned a book on quantum field theory.

**Claude** had two jobs. As the developer, it ran the trials, compared the alternatives, and wrote the code, the tests and the documentation. Inside the finished program, it reads the spines. It also made mistakes, such as a list of rooms that didn't open in my browser, and fixed them when I reported them.

## What it can't do yet

- Books can be added on one Mac only. The other laptops have a copy of the search, which gets old until I make a new file. I haven't tried it on a phone, and paid hosting isn't worth it for one user.
- It only knows what the latest photo showed. If I move a book and don't photograph the shelf or correct it by hand, the catalogue is wrong.
- Thin, dark or hidden spines are hard to read, and the shelf frames often need correcting by hand.
- It usually doesn't know which edition I have, because the spine rarely says.
- About 150 books weren't found in either database, and some 40 are waiting for me to check them.
- I check only the books Claude is unsure about, so some wrong titles have probably slipped through.
- The shelf photos are sent to Anthropic for reading, so that part is neither offline nor free.

Still, the original question has an answer. I type a name, and a shelf lights up, now on more than one laptop.
