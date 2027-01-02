import { useMemo } from 'react'
import { summarize } from '../lib/profile'

export default function Tasks({ tree, hits, inspect, example }) {
  const { tasks } = useMemo(() => summarize(tree, hits), [tree, hits])
  if (!tasks.length) return <section className="empty">
    <h2>No task markers in this capture</h2>
    <p>Choose a profile captured with <code>--async-aware</code> to see task names and sample shares.</p>
    {example && <button className="primary" onClick={example}>Open recorded example</button>}
  </section>
  return <section className="results tasks">
    <h2>Async tasks</h2>
    <p>Each sample counts toward its innermost task. Select a task to find it in the graph. A match alone cannot confirm a stall.</p>
    <table><thead><tr><th>Task marker</th><th>Samples</th><th>Share</th><th>Possible blocker</th></tr></thead>
      <tbody>{tasks.map(row => <tr key={row.marker}>
        <td><button onClick={() => inspect(row.marker)}>{row.marker}</button></td>
        <td>{row.count.toLocaleString()}</td><td>{row.share.toFixed(2)}%</td>
        <td>{row.candidates.join(', ') || '—'}</td>
      </tr>)}</tbody>
    </table>
  </section>
}
