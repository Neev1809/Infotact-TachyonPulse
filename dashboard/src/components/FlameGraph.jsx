import { useEffect, useRef, useState } from 'react'
import { select } from 'd3'
import flamegraph from 'd3-flame-graph'

export default function FlameGraph({ tree }) {
  const container = useRef(null)
  const chart = useRef(null)
  const [frame, setFrame] = useState(null)

  useEffect(() => {
    const host = container.current
    let width = 0
    const resize = new ResizeObserver(() => {
      if (!host.clientWidth || width === host.clientWidth) return
      width = host.clientWidth
      chart.current?.destroy()
      const graph = flamegraph()
        .width(width).cellHeight(36).transitionDuration(180)
        .selfValue(false).sort(false)
        .setColorMapper(node => node.data.color ?? '#9edbd4')
        .onHover(node => setFrame(node.data))
      chart.current = graph
      // The library stores zoom state on its input hierarchy.
      select(host).datum(structuredClone(tree)).call(graph)
    })
    resize.observe(host)
    return () => {
      resize.disconnect()
      chart.current?.destroy()
      chart.current = null
      host.replaceChildren()
    }
  }, [tree])

  return <section aria-label="Flamegraph">
    <div className="toolbar">
      <span>Hover for samples · Click a frame to zoom</span>
      <button onClick={() => { chart.current?.resetZoom(); setFrame(null) }}>Reset zoom</button>
    </div>
    <div ref={container} onMouseLeave={() => setFrame(null)} />
    <div className="detail">
      <code>{frame?.name ?? tree.name}</code>
      <span>{(frame ?? tree).value.toLocaleString('en-US')} samples</span>
      <strong>{tree.value ? (100 * (frame ?? tree).value / tree.value).toFixed(1) : 0}%</strong>
    </div>
  </section>
}
