import { useState } from 'react'
import FlameGraph from './components/FlameGraph'
import { routes, sample } from './sample'

export default function App() {
  const [tree, setTree] = useState(sample)
  return <>
    <header><div>
      <svg width="36" height="32" viewBox="0 0 36 32" aria-hidden="true">
        <path d="M1 17h8l5-12 7 23 5-16 3 5h6" fill="none" stroke="#5ce0c6" strokeWidth="3" strokeLinejoin="round"/>
      </svg>
      TachyonPulse <small>Static demo</small>
    </div></header>
    <main>
      <div className="intro">
        <div><h1>Request flamegraph</h1>
        <p>Frame width shows the share of samples in each call path.</p></div>
        <select aria-label="Profile scope" value={tree.name}
          onChange={event => setTree(routes.find(r => r.name === event.target.value) ?? sample)}>
          <option value={sample.name}>All handlers</option>
          {routes.map(r => <option key={r.name}>{r.name}</option>)}
        </select>
      </div>
      <FlameGraph key={tree.name} tree={tree} />
      <h2>Handler breakdown</h2>
      <p>Inclusive counts from the full example profile · 12,000 samples</p>
      <section className="rows">
        {routes.map(r => {
          const share = (r.value * 100 / sample.value).toFixed(1) + '%'
          return <button key={r.name} aria-pressed={tree === r}
            onClick={() => setTree(tree === r ? sample : r)}>
            <code>{r.name}</code>
            <span className="track"><i style={{ width: share, background: r.color }} /></span>
            <span>{r.value.toLocaleString('en-US')}</span><strong>{share}</strong>
          </button>
        })}
      </section>
    </main>
  </>
}
