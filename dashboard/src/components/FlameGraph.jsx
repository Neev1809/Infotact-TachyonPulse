import { useEffect, useRef, useState } from 'react'
import { select } from 'd3'
import flamegraph from 'd3-flame-graph'

function matchesFrame(node, term) {
  if (typeof term === 'string') return node.data.name.toLowerCase().includes(term)
  if (node.depth === 0 || node.depth > term.length) return false
  for (let frame = node; frame.parent; frame = frame.parent) {
    if (frame.data.name !== term[frame.depth - 1]) return false
  }
  return true
}

export default function FlameGraph({ tree, search, path }) {
  const container = useRef(null)
  const chart = useRef(null)
  const [frame, setFrame] = useState(null)
  const [matches, setMatches] = useState(0)
  const query = useRef('')

  useEffect(() => {
    query.current = path ?? search.trim().toLowerCase()
    const graph = chart.current
    if (!graph) return
    if (path) graph.resetZoom()
    if (query.current) graph.search(query.current)
    else graph.clear()
  }, [search, path])

  useEffect(() => {
    const host = container.current
    let width = 0
    const resize = new ResizeObserver(() => {
      if (!host.clientWidth || width === host.clientWidth) return
      width = host.clientWidth
      chart.current?.destroy()
      const graph = flamegraph()
        .width(width).cellHeight(20).transitionDuration(100)
        .selfValue(false).sort(false)
        .setSearchMatch(matchesFrame)
        .setSearchHandler(found => setMatches(found.length))
        .setColorMapper(node => {
          if (node.highlight) return '#ff63b3'
          if ('delta' in node.data) {
            if (!node.data.significant) return '#d5dce4'
            return node.data.delta > 0 ? '#ff937c' : '#72d5c4'
          }
          const name = node.data.name
          if (name.startsWith('target_app.py:')) return '#ffb37d'
          if (name.startsWith('<task>')) return '#b6acf9'
          return ['#93c4df', '#a2dcd5', '#bbd6ee', '#8fd5c8'][node.depth % 4]
        })
        .onHover(node => setFrame(node.data))
      chart.current = graph
      // The library stores zoom state on its input hierarchy.
      select(host).datum(structuredClone(tree)).call(graph)
      if (query.current) graph.search(query.current)
    })
    resize.observe(host)
    return () => {
      resize.disconnect()
      chart.current?.destroy()
      chart.current = null
      host.replaceChildren()
    }
  }, [tree])

  return <>
    <div className="toolbar">
      <span>{path || search.trim() ? matches + ' matching frames' : 'Hover for samples · Click to zoom'}</span>
      <button onClick={() => { chart.current?.resetZoom(); setFrame(null) }}>Reset zoom</button>
    </div>
    <div className="detail">
      <code>{frame?.name ?? tree.name}</code>
      {'delta' in tree && <span>{(frame ?? tree).before} → </span>}
      <span>{(frame ?? tree).value.toLocaleString('en-US')} samples</span>
      <strong>{tree.value ? (100 * (frame ?? tree).value / tree.value).toFixed(1) : 0}%</strong>
    </div>
    <div ref={container} onMouseLeave={() => setFrame(null)} />
  </>
}
