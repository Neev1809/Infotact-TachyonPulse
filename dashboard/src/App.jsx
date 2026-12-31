import { useEffect, useState } from 'react'
import SearchGraph from './components/SearchGraph'
import ExportReport from './components/ExportReport'
import { parameter, saveSettings, useSearch } from './lib/settings'

import Compare from './components/Compare'
import Live from './components/Live'
import Snapshots from './components/Snapshots'
import History from './components/History'

async function request(path, signal) {
  const response = await fetch('/api/' + path, { signal })
  if (!response.ok) throw new Error((await response.json()).detail)
  return response.json()
}

function failure(error) {
  return error instanceof TypeError ? 'Backend not running. Start python -m tachyonpulse serve.' : error.message
}

export default function App() {
  const [mode, setMode] = useState(() => ['Compare','Live','Snapshots','History'].includes(parameter('mode')) ? parameter('mode') : 'Single profile')
  const [files, setFiles] = useState([])
  const [file, setFile] = useState('')
  const [tree, setTree] = useState(null)
  const [error, setError] = useState('')
  const [search, setSearch] = useSearch()
  useEffect(() => { saveSettings({ mode, file: file || parameter('file') }) }, [mode, file])
  const [hits, setHits] = useState([])
  const [active, setActive] = useState(null)
  const [refresh, setRefresh] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    request('files', controller.signal).then(names => {
      if (controller.signal.aborted) return
      setFiles(names)
      if (!names.length) setError('Files have no samples. No folded profiles in evidence. Capture with --format collapsed.')
      setFile(names.includes(parameter('file')) ? parameter('file') : names[0] ?? '')
    }).catch(e => { if (!controller.signal.aborted) setError(failure(e)) })
    return () => controller.abort()
  }, [refresh])

  useEffect(() => {
    if (!file || mode !== 'Single profile') return
    const controller = new AbortController()
    const query = '?file=' + encodeURIComponent(file)
    Promise.all(['flamegraph', 'blockers'].map(route =>
      request(route + query, controller.signal))).then(([data, records]) => {
      if (controller.signal.aborted) return
      setTree(data)
      setHits(records)
    }).catch(e => { if (!controller.signal.aborted) setError(failure(e)) })
    return () => controller.abort()
  }, [file, mode])

  function choose(name) {
    setTree(null)
    setActive(null)
    setSearch(parameter('q'))
    setError('')
    setFile(name)
  }

  return <>
    <header><div>
      <svg width="36" height="32" viewBox="0 0 36 32" aria-hidden="true">
        <path d="M1 17h8l5-12 7 23 5-16 3 5h6" fill="none" stroke="#5ce0c6" strokeWidth="3" strokeLinejoin="round"/>
      </svg>
      TachyonPulse <small>Local profiles</small>
    </div></header>
    <main>
      <nav aria-label="Mode">
        {['Single profile', 'Compare', 'Live', 'Snapshots', 'History'].map(name =>
          <button key={name} aria-pressed={mode === name}
            onClick={() => { if (name !== mode) { setMode(name); if (files.length) choose(file) } }}>{name}</button>)}
        {['Single profile', 'Compare'].includes(mode) && <button onClick={() => { choose(''); setFiles([]); setRefresh(n => n + 1) }}>Refresh</button>}
      </nav>
      {mode === 'History' ? <History request={request} failure={failure} /> :
        mode === 'Snapshots' ? <Snapshots request={request} failure={failure} /> :
        mode === 'Live' ? <Live request={request} failure={failure} /> :
        mode === 'Compare' ? (error ? <section role="alert">{error}</section> :
        !files.length ? <section role="status">Loading profiles…</section> :
        <Compare files={files} request={request} failure={failure} />) : <>
      <div className="intro">
        <div><h1>Flamegraph</h1>
          <p>Width shows each call path’s share of the recorded samples.</p>
        </div>
        <div className="controls">
          <select aria-label="Evidence file" value={file} disabled={!files.length}
            onChange={e => choose(e.target.value)}>
            {files.map(name => <option key={name}>{name}</option>)}
          </select>
          {tree && <ExportReport file={file} />}
        </div>
      </div>
      {error ? <section role="alert">{error}</section> : !tree ?
        <section role="status">Loading profile…</section> :
        <div className="layout">
          <section aria-label="Profile chart">
            <SearchGraph tree={tree} search={search} path={active?.stack}
              setSearch={value => { setActive(null); setSearch(value) }} />
          </section>
          <section className="blockers">
            <h2>Likely blockers</h2>
            <p>Select a call path to highlight it. Percentages include all folded samples.</p>
            {!hits.length && <p>No matching call paths.</p>}
            <div className="list">
              {hits.map((hit, index) => <button key={index} aria-pressed={active === hit}
                onClick={() => { setSearch(''); setActive(active === hit ? null : hit) }}>
                <code>{hit.leaf_function}</code>
                <strong>{hit.percent_of_total.toFixed(2)}%</strong>
                <span>{hit.samples.toLocaleString('en-US')} samples · {hit.basis} · {hit.attribution}</span>
              </button>)}
            </div>
            {active && <><h3>Stack from leaf to root</h3>
              <ol>{[...active.stack].reverse().map((s, i) =>
                <li key={i}><code>{s}</code></li>)}</ol></>}
          </section>
        </div>}
      </>}
    </main>
  </>
}
