/* The page of the search file (D40). The search itself is in search_rules.js. */
'use strict';

const data = JSON.parse(document.getElementById('catalogue-data').textContent);
const input = document.querySelector('.search input');
const results = document.getElementById('results');
const count = document.getElementById('count');
const dialog = document.querySelector('dialog');
const STEP = 100;

// One address for each picture, so that the browser reads it only once.
for (const picture of Object.values(data.pictures)) {
  const bytes = Uint8Array.from(atob(picture.jpeg), (letter) => letter.charCodeAt(0));
  picture.url = URL.createObjectURL(new Blob([bytes], { type: 'image/jpeg' }));
  delete picture.jpeg;
}

function make(tag, attributes = {}, ...children) {
  const element = document.createElement(tag);
  for (const [name, value] of Object.entries(attributes)) element.setAttribute(name, value);
  element.append(...children);
  return element;
}

// The picture of the room, darker outside the shelf. The same as _where.html.
function showWhere(where, alt) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  for (const [name, value] of [['viewBox', '0 0 1 1'], ['preserveAspectRatio', 'none'], ['aria-hidden', 'true']]) {
    svg.setAttribute(name, value);
  }
  const shade = document.createElementNS(svg.namespaceURI, 'path');
  shade.setAttribute('fill-rule', 'evenodd');
  shade.setAttribute('d', `M0,0H1V1H0Z M${where.points}Z`);
  const outline = document.createElementNS(svg.namespaceURI, 'polygon');
  outline.setAttribute('points', where.points);
  svg.append(shade, outline);
  const image = make('img', { src: data.pictures[where.picture].url, alt });
  return make('span', { class: 'where' }, image, svg);
}

function row({ copy, reasons }) {
  const title = make('td', {}, make('strong', {}, copy.name));
  if (copy.kind) title.append(' ', make('span', { class: 'tag' }, copy.kind));
  for (const reason of reasons) title.append(make('br'), make('span', { class: 'dim' }, reason));
  const place = make('td');
  if (copy.shelf) {
    const where = data.shelves[copy.shelf].where;
    const button = make('button', { type: 'button', class: 'place' }, copy.place);
    if (where) button.append(make('span', { class: 'thumb' }, showWhere(where, 'Show on the picture')));
    button.addEventListener('click', () => open(copy));
    place.append(button);
  } else {
    place.append(copy.place);
  }
  return make('tr', {}, title, make('td', {}, copy.author), place);
}

function open(copy) {
  const shelf = data.shelves[copy.shelf];
  const parts = [make('h1', {}, copy.name)];
  if (copy.author) parts.push(make('p', {}, copy.author));
  parts.push(make('p', {}, make('strong', {}, copy.place)));
  if (shelf.about) parts.push(make('p', { class: 'dim' }, `${shelf.bookcase}: ${shelf.about}`));
  if (shelf.where) {
    const picture = data.pictures[shelf.where.picture];
    const name = make('span', { class: 'name' }, shelf.where.exact ? shelf.name : shelf.bookcase);
    name.style.cssText = `${shelf.where.side}; top: ${shelf.where.top}`;
    if (!shelf.where.exact) {
      parts.push(make('p', { class: 'message' }, 'The shelf is not known on the picture, so the whole bookcase is shown.'));
    }
    parts.push(make('div', { class: 'large' }, showWhere(shelf.where, picture.name), name));
  } else {
    parts.push(make('p', { class: 'message' }, 'This bookcase is not marked on any picture.'));
  }
  dialog.querySelector('div').replaceChildren(...parts);
  dialog.showModal();
  dialog.scrollTop = 0;
}

function list(found, shown) {
  const table = make('table');
  table.append(...found.slice(0, shown).map(row));
  if (found.length <= shown) return [table];
  const more = make('button', { type: 'button', class: 'quiet' }, `Show more (${found.length - shown} left)`);
  more.addEventListener('click', () => {
    table.append(...found.slice(shown, shown + STEP).map(row));
    shown += STEP;
    more.textContent = `Show more (${found.length - shown} left)`;
    if (found.length <= shown) more.remove();
  });
  return [table, make('p', {}, more)];
}

function search() {
  const { best, inside } = findCopies(data, input.value);
  const total = best.length + inside.length;
  results.replaceChildren();
  if (best.length) results.append(...list(best, STEP));
  if (inside.length) results.append(make('h2', {}, 'Found inside a longer word'), ...list(inside, STEP));
  if (total) count.textContent = `${total} found.`;
  else if (normalise(input.value)) count.textContent = 'No book matches all of these words. Try fewer words, or only the author.';
  else count.textContent = 'Type a title, an author, a category or an ISBN. A part of a word is enough.';
}

input.addEventListener('input', search);
document.querySelector('.search').addEventListener('submit', (event) => {
  event.preventDefault();
  search();
});
dialog.querySelector('button').addEventListener('click', () => dialog.close());
// A click outside the window closes it.
dialog.addEventListener('click', (event) => {
  if (event.target === dialog) dialog.close();
});
search();
