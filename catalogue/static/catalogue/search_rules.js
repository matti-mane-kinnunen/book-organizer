/* The search of the search file (D40). It must find the same books, in the same order and for the
   same reasons as search() and why_found() in services.py. The tests compare the two. */
'use strict';

const PLAIN_LETTERS = { 'ł': 'l', 'ø': 'o', 'đ': 'd', 'æ': 'ae', 'œ': 'oe', 'ı': 'i', 'ß': 'ss', 'ς': 'σ' };

// The same as normalise() in text.py.
function normalise(text) {
  return text.toLowerCase().normalize('NFKD').replace(/\p{M}/gu, '')
    .replace(/[łøđæœıßς]/g, (letter) => PLAIN_LETTERS[letter])
    .replace(/['’‘`´]/g, '')
    .replace(/[^\p{L}\p{N}_]+/gu, ' ').trim();
}

const startsWord = (text, word) => ` ${text}`.includes(` ${word}`);

// Returns the copies where every word starts a word, and those where one is inside a longer word.
function findCopies(data, query) {
  const words = normalise(query).split(' ').filter(Boolean);
  const isbn = words.join('').toUpperCase();
  const found = { best: [], inside: [] };
  if (!words.length) return found;
  for (const copy of data.copies) {
    const categories = copy.categories.map((id) => data.categories[id]);
    const texts = [copy.text, ...categories.map((category) => category.text)];
    const sameIsbn = copy.isbn.includes(isbn);
    if (sameIsbn || words.every((word) => texts.some((text) => startsWord(text, word)))) {
      found.best.push({ copy, reasons: [] });
    } else if (words.every((word) => texts.some((text) => text.includes(word)))) {
      found.inside.push({ copy, reasons: whyFound(copy, categories, texts, words) });
    }
  }
  return found;
}

function whyFound(copy, categories, texts, words) {
  const reasons = new Set();
  for (const word of words) {
    if (texts.some((text) => startsWord(text, word))) continue;
    const places = [];
    for (const [label, text] of [['title', copy.name], ['author', copy.author]]) {
      for (const part of text.split(/\s+/)) {
        if (normalise(part).includes(word)) places.push(`${label}: ${part}`);
      }
    }
    for (const category of categories) {
      if (category.text.includes(word)) places.push(`${category.kind}: ${category.name}`);
    }
    if (places.length) reasons.add(places[0]);
  }
  return [...reasons];
}
