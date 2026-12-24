import { RE2JS } from 're2js'

export function filterTree(root, { query = '', regex, sensitive, filter }) {
  let match
  try {
    if (regex && query.length > 128) throw new Error('Use at most 128 characters.')
    const pattern = regex && RE2JS.compile(query, sensitive ? 0 : RE2JS.CASE_INSENSITIVE)
    const needle = sensitive ? query : query.toLowerCase()
    match = name => regex ? pattern.test(name) : (sensitive ? name : name.toLowerCase()).includes(needle)
  } catch (error) {
    return { tree: root, error: 'Invalid regex. ' + error.message }
  }

  function walk(node, ancestor, isRoot = false) {
    const hit = !isRoot && !!query && match(node.name)
    const include = ancestor || hit || !query
    const children = node.children.map(child => walk(child, include)).filter(Boolean)
    const self = node.value - node.children.reduce((sum, child) => sum + child.value, 0)
    const value = children.reduce((sum, child) => sum + child.value, 0) +
      (include || !filter ? self : 0)
    if (!isRoot && !value) return null
    return { ...node, hit, value, children }
  }
  return { tree: walk(root, false, true) }
}
