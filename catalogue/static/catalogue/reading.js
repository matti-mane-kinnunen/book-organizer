// Correcting Claude's list for one shelf.
const items = document.getElementById('items')
const form = document.getElementById('items-form')
const viewer = document.getElementById('viewer')
const template = document.getElementById('new-item')
const total = form.elements['form-TOTAL_FORMS']

// Whether the page has corrections that are not saved. A list that came back from saving has.
let changed = 'unsaved' in form.dataset
form.addEventListener('input', () => { changed = true })
form.addEventListener('change', () => { changed = true })
form.addEventListener('submit', () => { changed = false })
window.addEventListener('beforeunload', (event) => { if (changed) event.preventDefault() })

const isRemoved = (item) => item.querySelector('.delete').checked

function number() {
  let n = 0
  for (const item of items.children) {
    const removed = isRemoved(item)
    item.classList.toggle('removed', removed)
    item.querySelector('summary .number').textContent = removed ? '–' : ++n
    item.querySelector('.remove').textContent = removed ? 'Put back' : 'Not on the shelf'
  }
  ;[...items.children].forEach((item, i) => { item.querySelector('.order').value = i + 1 })
  document.getElementById('count').textContent = n
}

function insert(before) {
  const holder = document.createElement('ol')
  holder.innerHTML = template.innerHTML.replaceAll('__prefix__', total.value)
  total.value = Number(total.value) + 1
  const item = holder.firstElementChild
  items.insertBefore(item, before)
  item.querySelector('details').open = true
  changed = true
  number()
  item.querySelector('input[name$=-name]').focus()
}

items.addEventListener('click', (event) => {
  const item = event.target.closest('.item')
  if (!item) return
  if (event.target.matches('.insert')) insert(item.nextElementSibling)
  if (event.target.matches('.remove')) {
    const box = item.querySelector('.delete')
    box.checked = !box.checked
    changed = true
    number()
  }
})
document.getElementById('insert-first').addEventListener('click', () => insert(items.firstElementChild))

// Show the chosen book on the line, or the text if it is another book.
items.addEventListener('change', (event) => {
  if (!event.target.name.endsWith('-match')) return
  const item = event.target.closest('.item')
  const chosen = event.target.selectedOptions?.[0] ?? event.target
  for (const field of ['name', 'author']) {
    item.querySelector(`summary .${field}`).textContent =
      chosen.dataset[field] ?? item.querySelector(`input[name$="-${field}"]`).value
  }
})

items.addEventListener('input', (event) => {
  const item = event.target.closest('.item')
  for (const field of ['name', 'author']) {
    if (event.target.name.endsWith(`-${field}`)) item.querySelector(`summary .${field}`).textContent = event.target.value
  }
})

// Scroll the photo to about the place of the item. Items lying flat come last, so it is only a guess.
items.addEventListener('focusin', (event) => {
  const item = event.target.closest('.item')
  const share = [...items.children].indexOf(item) / Math.max(1, items.children.length - 1)
  viewer.scrollTo({ left: share * viewer.scrollWidth - viewer.clientWidth / 2, behavior: 'smooth' })
})

// Enter moves on instead of saving a half-checked list.
form.addEventListener('keydown', (event) => {
  if (event.key === 'Enter' && event.target.matches('input')) event.preventDefault()
})
number()
