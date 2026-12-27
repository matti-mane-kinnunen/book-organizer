// Marking the shelves on a photo. Positions are fractions of the photo's width and height.
const data = JSON.parse(document.getElementById('check-data').textContent)
const stage = document.getElementById('stage')
const list = document.getElementById('shelves')
const first = document.getElementById('first')
const form = document.getElementById('layout-form')
const layout = { left: data.layout.left ?? 0, right: data.layout.right ?? 1, shelves: data.layout.shelves ?? [] }
const SMALLEST = 0.03
const again = new Set()

const limit = (value, low, high) => Math.min(Math.max(value, low), high)

function move(shelf, side, value) {
  if (side === 'left') layout.left = limit(value, 0, layout.right - 0.05)
  else if (side === 'right') layout.right = limit(value, layout.left + 0.05, 1)
  else if (side === 'top') shelf.top = limit(value, 0, shelf.bottom - SMALLEST)
  else shelf.bottom = limit(value, shelf.top + SMALLEST, 1)
}

function handle(shelf, side, label) {
  const button = document.createElement('button')
  const across = side === 'left' || side === 'right'
  button.type = 'button'
  button.className = `handle ${side}`
  button.setAttribute('aria-label', `Move the ${side} of ${label}. Use the arrow keys.`)
  button.addEventListener('pointerdown', (event) => {
    event.preventDefault()
    button.focus()
    button.setPointerCapture(event.pointerId)
    const drag = (e) => {
      const area = stage.getBoundingClientRect()
      move(shelf, side, across ? (e.clientX - area.left) / area.width : (e.clientY - area.top) / area.height)
      position()
    }
    button.addEventListener('pointermove', drag)
    const stop = () => button.removeEventListener('pointermove', drag)
    button.addEventListener('pointerup', stop, { once: true })
    button.addEventListener('pointercancel', stop, { once: true })
  })
  button.addEventListener('keydown', (event) => {
    const step = { ArrowUp: -1, ArrowLeft: -1, ArrowDown: 1, ArrowRight: 1 }[event.key]
    if (!step) return
    event.preventDefault()
    const now = across ? layout[side] : shelf[side]
    move(shelf, side, now + step * (event.shiftKey ? 0.02 : 0.004))
    position()
  })
  return button
}

let frames = []

function position() {
  layout.shelves.forEach((shelf, i) => {
    Object.assign(frames[i].style, {
      left: `${layout.left * 100}%`, width: `${(layout.right - layout.left) * 100}%`,
      top: `${shelf.top * 100}%`, height: `${(shelf.bottom - shelf.top) * 100}%`,
    })
  })
}

function draw() {
  layout.shelves.sort((a, b) => a.top + a.bottom - b.top - b.bottom)
  frames.forEach((frame) => frame.remove())
  frames = []
  list.replaceChildren()
  layout.shelves.forEach((shelf, i) => {
    const number = Number(first.value) + i
    const exists = number in data.states
    const name = `${data.bookcase}, shelf ${number}`

    const frame = document.createElement('div')
    frame.className = `frame${i % 2 ? ' other' : ''}`
    const label = document.createElement('span')
    label.textContent = exists ? name : `${name} (new)`
    frame.append(label, ...['top', 'bottom', 'left', 'right'].map((side) => handle(shelf, side, name)))
    stage.append(frame)
    frames.push(frame)

    const row = document.createElement('li')
    const title = document.createElement('strong')
    title.textContent = name
    row.append(title)
    if (!exists) {
      const note = document.createElement('span')
      note.textContent = `New shelf. ${data.bookcase} now has ${Object.keys(data.states).length}, so this one is added when you send the photo.`
      const add = document.createElement('input')
      add.type = 'hidden'
      add.name = 'add'
      add.value = number
      row.append(note, add)
    }
    if (data.states[number]) {
      const choice = document.createElement('label')
      const box = document.createElement('input')
      box.type = 'checkbox'
      box.name = 'replace'
      box.value = number
      box.checked = again.has(number)
      box.addEventListener('change', () => { box.checked ? again.add(number) : again.delete(number) })
      choice.append(box, ` Read it again. It ${data.states[number]}.`)
      row.append(choice)
    }
    const remove = document.createElement('button')
    remove.type = 'button'
    remove.className = 'quiet'
    remove.textContent = 'Remove frame'
    remove.setAttribute('aria-label', `Remove the frame of ${name}`)
    remove.addEventListener('click', () => { layout.shelves.splice(i, 1); draw() })
    row.append(remove)
    list.append(row)
  })
  position()
  const n = layout.shelves.length
  document.getElementById('send').disabled = n === 0
  document.getElementById('cost').textContent = n
    ? `Reading ${n} shel${n === 1 ? 'f' : 'ves'} costs about $${(n * data.estimate).toFixed(2)}.`
    : 'No shelves were found. Add a frame for each shelf.'
}

document.getElementById('add').addEventListener('click', () => {
  // Below the last frame if there is room, otherwise in the middle.
  const last = layout.shelves.at(-1)
  const height = last ? last.bottom - last.top : 0.3
  const top = last && last.bottom < 0.9 ? last.bottom : last ? 0.35 : 0.1
  layout.shelves.push({ top, bottom: Math.min(1, top + height) })
  draw()
})
first.addEventListener('change', draw)
form.addEventListener('submit', () => { form.elements.layout.value = JSON.stringify(layout) })
draw()
