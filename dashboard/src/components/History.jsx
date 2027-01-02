import { useEffect, useState } from 'react'
import SearchGraph from './SearchGraph'

function Range({ sessions, prefix, title }) {
  const [id, setId] = useState(sessions[0].id)
  const entry = sessions.find(s => s.id === id)
  const start = entry.started_at.slice(0,19)
  const end = new Date(Date.parse(entry.ended_at) + 1000).toISOString().slice(0,19)
  return <fieldset className="controls">
    <legend>{title} · UTC</legend>
    <label>Session <select name={prefix+'session'} value={id} onChange={e => setId(e.target.value)}>
      {sessions.map(s => <option key={s.id} value={s.id}>
        {s.command} · PID {s.pid} · {s.started_at.slice(0,19)} · {s.id.slice(0,6)}
      </option>)}
    </select></label>
    <label>From <input key={id+'from'} name={prefix+'from'} type="datetime-local" step="1" required defaultValue={start}/></label>
    <label>Until <input key={id+'to'} name={prefix+'to'} type="datetime-local" step="1" required defaultValue={end}/></label>
  </fieldset>
}

export default function History({request, failure}) {
  const [sessions, setSessions] = useState(null)
  const [error, setError] = useState('')
  const [compare, setCompare] = useState(false)
  const [data, setData] = useState(null)
  const [search, setSearch] = useState('')
  const [busy, setBusy] = useState(false)
  const [refresh, setRefresh] = useState(0)
  useEffect(() => {
    const controller = new AbortController()
    request('history/sessions', controller.signal).then(rows => {
      if (!controller.signal.aborted) setSessions(rows)
    }).catch(e => { if (!controller.signal.aborted) setError(failure(e)) })
    return () => controller.abort()
  }, [request, failure, refresh])

  async function submit(e) {
    e.preventDefault()
    const params = new URLSearchParams(new FormData(e.currentTarget))
    for (const [key, value] of params) {
      if (!key.endsWith('session')) params.set(key, value+'Z')
    }
    setBusy(true)
    setData(null)
    setError('')
    try {
      setData(await request('history/'+(compare ? 'compare' : 'profile')+'?'+params))
    } catch (err) { setError(failure(err)) }
    finally { setBusy(false) }
  }

  return <>
    <div className="intro"><div><h1>Profile history</h1>
      <p>Saved Live windows · Select up to 24 hours per range. The end time is excluded.</p></div>
      <button disabled={busy} onClick={() => {
        setSessions(null); setData(null); setError(''); setRefresh(n => n+1)
      }}>Refresh</button>
    </div>
    {error && <section role="alert">{error}</section>}
    {sessions?.length === 0 && <section className="empty"><h2>No saved windows yet</h2>
      <p>Start the backend with <code>tachyonpulse serve --history</code>, connect a process in Live and refresh this page.</p></section>}
    {sessions?.length > 0 && <section><form onSubmit={submit} onChange={() => setData(null)}>
      <fieldset disabled={busy}>
        <label><input type="checkbox" checked={compare} onChange={e => setCompare(e.target.checked)}/> Compare two ranges</label>
        <Range sessions={sessions} prefix="" title={compare ? 'Before' : 'Profile'}/>
        {compare && <Range sessions={sessions} prefix="other_" title="After"/>}
        <button type="submit">{busy ? 'Loading…' : compare ? 'Compare ranges' : 'View profile'}</button>
      </fieldset>
    </form></section>}
    {data && <div className="layout"><section>
      <p>{compare ? data.before_total+' → '+data.after_total+' samples · Width shows after share' : data.tree.value+' samples'}</p>
      <SearchGraph tree={data.tree} search={search} setSearch={setSearch}/>
    </section><section className="blockers">
      <h2>{compare ? 'Largest self changes' : 'Likely blockers'}</h2>
      {compare ? [...data.regressions,...data.improvements,...data.new,...data.removed,...data.noise]
        .filter(row => !row.basis).sort((a,b) => Math.abs(b.delta_pct_points)-Math.abs(a.delta_pct_points))
        .slice(0,30).map(row => <p key={row.name}>{row.name} · {row.delta_pct_points.toFixed(2)} pp · {row.label}</p>) :
        data.blockers.length ? data.blockers.map((b,i) => <p key={i}>{b.leaf_function} · {b.percent_of_total.toFixed(2)}% · {b.basis}</p>) : <p>No matching candidates.</p>}
    </section></div>}
  </>
}
