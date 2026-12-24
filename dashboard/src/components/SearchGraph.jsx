import { useEffect, useMemo, useRef, useState } from 'react'
import { parameter, saveSettings } from '../lib/settings'
import FlameGraph from './FlameGraph'
import { filterTree } from '../lib/filterTree'

export default function SearchGraph({ tree, search, setSearch, path }) {
  const input = useRef(null)
  const [options, setOptions] = useState(() => ({
    regex: parameter('regex') === '1', sensitive: parameter('case') === '1',
    filter: parameter('filter') === '1',
    minimum: Math.min(100, Math.max(0, Number(parameter('min')) || 0)) || ''
  }))
  useEffect(() => {
    saveSettings({ q: search, regex: Number(!!options.regex), case: Number(!!options.sensitive),
      filter: Number(!!options.filter), min: options.minimum })
  }, [search, options])
  useEffect(() => {
    function shortcut(e) {
      if (e.metaKey || e.ctrlKey || e.altKey || e.isComposing) return
      const editing = e.target.matches('input,select,textarea') || e.target.isContentEditable
      if (editing && e.target !== input.current) return
      if (e.key === '/' && !editing) {
        e.preventDefault()
        input.current.focus()
      } else if (e.key === 'Escape') {
        e.preventDefault()
        setSearch('')
        setOptions({})
      }
    }
    document.addEventListener('keydown', shortcut)
    return () => document.removeEventListener('keydown', shortcut)
  }, [setSearch])
  function change(key, value) {
    setOptions(old => ({ ...old, [key]: value }))
  }
  const result = useMemo(() => filterTree(tree, { ...options, query: search }), [tree, options, search])
  return <>
    <input ref={input} type="search" placeholder="Search frames…  / to focus · Esc to clear" aria-label="Search frames"
      value={search} onChange={e => setSearch(e.target.value)} />
    <div className="filters">
      <select aria-label="Search mode" value={options.filter ? 'Filter' : 'Highlight'}
        onChange={e => change('filter', e.target.value === 'Filter')}>
        <option>Highlight</option><option>Filter</option>
      </select>
      {['sensitive', 'regex'].map(key => <label key={key}>
        <input type="checkbox" checked={!!options[key]} onChange={e => change(key, e.target.checked)} />
        {key === 'regex' ? 'Regex' : 'Match case'}
      </label>)}
      <label>Min % <input type="number" min="0" max="100" step="any" value={options.minimum ?? ''}
        placeholder="0" onChange={e => change('minimum', e.target.value === '' ? '' :
          Math.min(100, Math.max(0, Number(e.target.value))))} /></label>
      <button onClick={() => { setSearch(''); setOptions({}) }}>Clear</button>
    </div>
    {result.error && <p role="alert">{result.error}</p>}
    {!result.error && <p>{result.stacks} {result.stacks === 1 ? 'stack matches' : 'stacks match'} · {result.percent.toFixed(2)}% of all samples</p>}
    {result.tree.value ? <FlameGraph tree={result.tree} search={search} path={path} /> :
      <p>No matching stacks.</p>}
  </>
}
