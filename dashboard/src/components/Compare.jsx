import { useEffect, useState } from 'react'
import SearchGraph from './SearchGraph'
import ExportReport from './ExportReport'
import { useFile, useSearch } from '../lib/settings'

export default function Compare({ files, request, failure }) {
  const [before, setBefore] = useFile('before', files.includes('demo-before.txt') ? 'demo-before.txt' : files[0], files)
  const [after, setAfter] = useFile('after', files.includes('demo-after.txt') ? 'demo-after.txt' : files[1] ?? files[0], files)
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [search, setSearch] = useSearch()
  const [inclusive, setInclusive] = useState(false)

  useEffect(() => {
    const controller = new AbortController()
    request('diff?' + new URLSearchParams({ before, after }), controller.signal)
      .then(result => { if (!controller.signal.aborted) setData(result) })
      .catch(e => {
        if (!controller.signal.aborted) setError(e.message.startsWith('Expected folded')
          ? 'Files have no samples' : failure(e))
      })
    return () => controller.abort()
  }, [before, after, request, failure])

  function selector(title, current, update) {
    return <label>{title} <select aria-label={title} value={current} onChange={e => {
      if (e.target.value === current) return
      setData(null)
      setSearch('')
      setError('')
      update(e.target.value)
    }}>
      {files.map(name => <option key={name}>{name}</option>)}
    </select></label>
  }

  const rows = data && (inclusive ? data.inclusive :
    [...data.regressions, ...data.improvements, ...data.new, ...data.removed, ...data.noise]
      .filter(row => !row.basis))
  return <>
    <div className="intro">
      <div><h1>Compare profiles</h1>
        <p>{data && data.before_total + ' → ' + data.after_total + ' samples · '}Width shows the after share.</p>
      </div>
      <div className="controls">
        {selector('Before', before, setBefore)}
        {selector('After', after, setAfter)}
        {data && <ExportReport file={before} compare={after} />}
      </div>
    </div>
    {error ? <section role="alert">{error}</section> :
      !data ? <section role="status">Loading comparison…</section> :
      !data.before_total || !data.after_total ? <section>Files have no samples</section> :
      <div className="layout comparison">
        <section>
          <p className="legend"><b>Regression</b> <b>Improvement</b> <b>Within noise</b></p>
          <SearchGraph tree={data.tree} search={search} setSearch={setSearch} />
        </section>
        <section>
          <div className="toolbar"><h2>Function changes</h2>
            <select aria-label="Attribution" value={inclusive ? 'inclusive' : 'self'}
              onChange={e => setInclusive(e.target.value === 'inclusive')}>
              <option value="self">Self</option><option value="inclusive">Inclusive</option>
            </select>
          </div>
          <p>Click a function to search. Removed paths have zero width.</p>
          <div className="results"><table>
            <thead><tr><th>Function</th><th>Before</th><th>After</th><th>Δ pp</th><th>Samples</th></tr></thead>
            <tbody>{rows.map(row => <tr key={row.name} onClick={() => setSearch(search === row.name ? '' : row.name)}
              className={row.significant ? row.label : 'noise'}>
              <td><button aria-pressed={search === row.name}>{row.name}</button>
                <small>{!row.before_samples ? 'New · ' : !row.after_samples ? 'Removed · ' : ''}{row.label}</small>
              </td>
              <td>{row.before_pct.toFixed(2)}%</td><td>{row.after_pct.toFixed(2)}%</td>
              <td>{row.delta_pct_points > 0 ? '+' : ''}{row.delta_pct_points.toFixed(2)}</td>
              <td>{row.before_samples} → {row.after_samples}</td>
            </tr>)}</tbody>
          </table></div>
        </section>
      </div>}
  </>
}
