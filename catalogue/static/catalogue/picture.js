// Marking bookcases on a picture of a room. Positions are fractions of its width and height.
const data = JSON.parse(document.getElementById('picture-data').textContent)
const stage = document.getElementById('stage')
const svg = stage.querySelector('svg')
const form = document.getElementById('outline-form')
const hint = document.getElementById('hint')
const [save, again, remove] = ['save', 'again', 'remove'].map((id) => document.getElementById(id))
// Bookcase id: { corners: top left, top right, bottom right, bottom left; lines between shelves }
const marked = data.marked
let active = null // The bookcase that is being marked.
let clicked = [] // Its corners so far, before there are four.
let changed = false

const limit = (value, low, high) => Math.min(Math.max(value, low), high)
const between = (a, b, part) => [a[0] + (b[0] - a[0]) * part, a[1] + (b[1] - a[1]) * part]
const evenLines = (count) => Array.from({ length: count - 1 }, (_, i) => (i + 1) / count)
const outdated = (bookcase) => marked[bookcase.id] && marked[bookcase.id].lines.length !== bookcase.shelves - 1

// Put the corners in order, whatever the order of the clicks.
function inOrder(corners) {
  const [x, y] = [0, 1].map((i) => corners.reduce((sum, corner) => sum + corner[i], 0) / 4)
  const angle = (corner) => Math.atan2(corner[1] - y, corner[0] - x)
  const around = [...corners].sort((p, q) => angle(p) - angle(q))
  // Now they go clockwise. Start from the one that puts the top up and the left side left.
  const turns = around.map((_, i) => [...around.slice(i), ...around.slice(0, i)])
  const wrong = ([a, b, c, d]) => a[1] + b[1] - c[1] - d[1] + a[0] + d[0] - b[0] - c[0]
  return turns.reduce((best, turn) => (wrong(turn) < wrong(best) ? turn : best))
}

function place(event) {
  const area = stage.getBoundingClientRect()
  return [
    limit((event.clientX - area.left) / area.width, 0, 1),
    limit((event.clientY - area.top) / area.height, 0, 1),
  ]
}

// The two ends of a line between the shelves.
const ends = ({ corners: [a, b, c, d] }, part) => [between(a, d, part), between(b, c, part)]

// How far down the bookcase a point is, from 0 to 1.
function depth(outline, [x, y]) {
  let low = 0, high = 1
  for (let i = 0; i < 30; i++) {
    const middle = (low + high) / 2
    const [left, right] = ends(outline, middle)
    const height = left[1] + (right[1] - left[1]) * limit((x - left[0]) / (right[0] - left[0]), 0, 1)
    if (height < y) low = middle
    else high = middle
  }
  return (low + high) / 2
}

function shape(name, points, isActive) {
  const element = document.createElementNS('http://www.w3.org/2000/svg', name)
  if (name === 'polygon') element.setAttribute('points', points.map((p) => p.join()).join(' '))
  else {
    const [[x1, y1], [x2, y2]] = points
    for (const [key, value] of Object.entries({ x1, y1, x2, y2 })) element.setAttribute(key, value)
  }
  if (isActive) element.classList.add('active')
  svg.append(element)
}

function put(element, [x, y]) {
  Object.assign(element.style, { left: `${x * 100}%`, top: `${y * 100}%` })
  stage.append(element)
}

function tip(text, point) {
  const element = document.createElement('span')
  element.className = 'tip'
  element.textContent = text
  put(element, point)
}

// A dot that can be dragged, or moved with the arrow keys.
function dot(kind, index, label, where, moveTo) {
  const button = document.createElement('button')
  button.type = 'button'
  button.className = `dot ${kind}`
  button.dataset.key = `${kind}${index}`
  button.setAttribute('aria-label', `${label}. Move it with the arrow keys.`)
  put(button, where())
  const move = (point) => {
    moveTo(point)
    changed = true
    drawShapes()
    placeDots()
  }
  button.addEventListener('pointerdown', (event) => {
    event.preventDefault()
    button.focus({ preventScroll: true })
    button.setPointerCapture(event.pointerId)
    const drag = (e) => move(place(e))
    button.addEventListener('pointermove', drag)
    const stop = () => {
      button.removeEventListener('pointermove', drag)
      settle()
    }
    button.addEventListener('pointerup', stop, { once: true })
    button.addEventListener('pointercancel', stop, { once: true })
  })
  button.addEventListener('keydown', (event) => {
    const step = { ArrowUp: [0, -1], ArrowLeft: [-1, 0], ArrowDown: [0, 1], ArrowRight: [1, 0] }[event.key]
    if (!step) return
    event.preventDefault()
    const size = event.shiftKey ? 0.01 : 0.002
    const [x, y] = where()
    move([limit(x + step[0] * size, 0, 1), limit(y + step[1] * size, 0, 1)])
  })
  button.addEventListener('keyup', (event) => { if (event.key.startsWith('Arrow')) settle() })
  button.update = () => Object.assign(button.style, { left: `${where()[0] * 100}%`, top: `${where()[1] * 100}%` })
}

const placeDots = () => stage.querySelectorAll('.dot').forEach((button) => button.update())

// After a corner has been dragged past another one, put the corners in order again.
function settle() {
  const focused = document.activeElement?.dataset?.key
  marked[active.id].corners = inOrder(marked[active.id].corners)
  draw()
  if (focused) stage.querySelector(`[data-key="${focused}"]`)?.focus({ preventScroll: true })
}

// The lines and names, which change all the time while something is dragged.
function drawShapes() {
  svg.replaceChildren()
  stage.querySelectorAll('.tip').forEach((element) => element.remove())
  for (const bookcase of data.bookcases) {
    const outline = marked[bookcase.id]
    if (!outline) continue
    const isActive = bookcase === active
    shape('polygon', outline.corners, isActive)
    outline.lines.forEach((part) => shape('line', ends(outline, part), isActive))
    if (isActive) {
      const heights = [0, ...outline.lines, 1]
      heights.slice(1).forEach((lower, i) => {
        const [left, right] = ends(outline, (heights[i] + lower) / 2)
        tip(i + 1, between(left, right, 0.15))
      })
    } else {
      const [left, right] = ends(outline, 0.5)
      tip(bookcase.label, between(left, right, 0.5))
    }
  }
  if (clicked.length > 1) shape('line', clicked.slice(0, 2), true)
  if (clicked.length > 2) shape('line', clicked.slice(1, 3), true)
}

function draw() {
  stage.querySelectorAll('.dot').forEach((element) => element.remove())
  drawShapes()
  const outline = active && marked[active.id]
  if (outline) {
    const names = ['Top left', 'Top right', 'Bottom right', 'Bottom left']
    names.forEach((name, i) => {
      dot('corner', i, `${name} corner of ${active.label}`, () => outline.corners[i], (point) => { outline.corners[i] = point })
    })
    outline.lines.forEach((_, i) => {
      dot('line', i, `Line between shelves ${i + 1} and ${i + 2} of ${active.label}`,
        () => between(...ends(outline, outline.lines[i]), 0.5),
        (point) => {
          const above = outline.lines[i - 1] ?? 0, below = outline.lines[i + 1] ?? 1
          const room = Math.min(0.01, (below - above) / 4)
          outline.lines[i] = limit(depth(outline, point), above + room, below - room)
        })
    })
  }
  clicked.forEach((point, i) => tip(i + 1, point))

  const list = document.getElementById('bookcases')
  const focused = list.contains(document.activeElement) && document.activeElement.dataset.id
  list.replaceChildren(...data.bookcases.map((bookcase) => {
    const button = document.createElement('button')
    button.type = 'button'
    button.dataset.id = bookcase.id
    button.className = bookcase === active ? '' : 'quiet'
    button.setAttribute('aria-pressed', bookcase === active)
    button.textContent = `${bookcase.label}${marked[bookcase.id] ? ' ✓' : ''}`
    button.addEventListener('click', () => choose(bookcase))
    return button
  }))
  if (focused) list.querySelector(`[data-id="${focused}"]`).focus()

  const marking = active && !outline
  stage.classList.toggle('marking', Boolean(marking))
  if (marking) {
    hint.textContent = `Click the four corners of ${active.label} on the picture, ${clicked.length} of 4 done. If something is in front of a corner, click where it would be.`
  } else if (active) {
    hint.textContent = `Drag the lines of ${active.label} to the shelf boards, and the corners if they are off. Then choose the next bookcase, or save.`
  } else {
    hint.textContent = 'Choose a bookcase to mark. Leave out the ones that are not on this picture.'
  }
  again.hidden = !outline && !clicked.length
  remove.hidden = !outline
  if (active) {
    again.textContent = `Mark ${active.label} again`
    remove.textContent = `Remove ${active.label} from the picture`
  }
  save.disabled = !changed
}

function choose(bookcase) {
  active = bookcase
  clicked = []
  if (outdated(bookcase)) {
    // Shelves have been added or removed since the bookcase was marked.
    marked[bookcase.id].lines = evenLines(bookcase.shelves)
    changed = true
  }
  draw()
}

stage.addEventListener('click', (event) => {
  if (!active || marked[active.id]) return
  clicked.push(place(event))
  if (clicked.length === 4) {
    marked[active.id] = { corners: inOrder(clicked), lines: evenLines(active.shelves) }
    clicked = []
    changed = true
  }
  draw()
})
again.addEventListener('click', () => {
  if (marked[active.id]) changed = true
  delete marked[active.id]
  clicked = []
  draw()
})
remove.addEventListener('click', () => {
  delete marked[active.id]
  active = null
  changed = true
  draw()
})
form.addEventListener('submit', () => {
  // The ones whose number of shelves has changed get even lines.
  data.bookcases.filter(outdated).forEach((b) => { marked[b.id].lines = evenLines(b.shelves) })
  form.elements.outlines.value = JSON.stringify(marked)
  changed = false
})
window.addEventListener('beforeunload', (event) => { if (changed) event.preventDefault() })
draw()
