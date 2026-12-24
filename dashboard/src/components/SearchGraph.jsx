import { useMemo, useState } from 'react'
import FlameGraph from './FlameGraph'
import { filterTree } from '../lib/filterTree'

export default function SearchGraph({ tree, search, setSearch, path }) {
  const [options, setOptions] = useState({})
  function change(key, value) {
    setOptions(old => ({ ...old, [key]: value }))
  }
  const result = useMemo(() => filterTree(tree, { ...options, query: search }), [tree, options, search])
  return <>
    <input type="search" placeholder="Search frames…" aria-label="Search frames"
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
      <button onClick={() => { setSearch(''); setOptions({}) }}>Clear</button>
    </div>
    {result.error && <p role="alert">{result.error}</p>}
    {result.tree.value ? <FlameGraph tree={result.tree} search={search} path={path} /> :
      <p>No matching stacks.</p>}
  </>
}
