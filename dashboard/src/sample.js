// Illustrative inclusive counts, independent of the recorded captures.
function frame(name, value, color, children = []) {
  return { name, value, color, children }
}

export const routes = [
  frame('block', 4200, '#ff987e', [
    frame('time.sleep', 4090, '#ffb49a'),
  ]),
  frame('slow_json', 3300, '#ffc46e', [
    frame('json.loads', 3200, '#ffd38c', [
      frame('JSONDecoder.decode', 2780, '#ffe1aa', [
        frame('raw_decode', 2480, '#ffecbf'),
      ]),
    ]),
  ]),
  frame('cpu', 2700, '#7dd4c1', [
    frame('sum', 2600, '#97e3d1', [
      frame('<genexpr>', 2100, '#b4eedf'),
    ]),
  ]),
  frame('thread_work', 1500, '#a7b9fe', [
    frame('Thread.start', 900, '#bdcbff'),
    frame('poll', 600, '#ccd7ff'),
  ]),
  frame('ok', 300, '#dcc1fa'),
]

export const sample = frame('target_app.py', 12000, '#91acc5', [
  frame('event_loop', 12000, '#acc6dd', [
    frame('handle_request', 12000, '#c2d9ed', routes),
  ]),
])
