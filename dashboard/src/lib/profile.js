export function summarize(tree, hits = []) {
  const tasks = new Map()
  let stacks = 0
  function visit(node, parent) {
    const marker = node.name.startsWith('<task>') ? node.name : parent
    let count = node.value
    for (const child of node.children) {
      count -= child.value
      visit(child, marker)
    }
    if (count <= 0) return
    stacks++
    if (marker) tasks.set(marker, (tasks.get(marker) ?? 0) + count)
  }
  visit(tree)
  const suspects = new Map()
  for (const hit of hits) {
    const marker = hit.stack.findLast(frame => frame.startsWith('<task>'))
    if (!marker) continue
    if (!suspects.has(marker)) suspects.set(marker, new Set())
    suspects.get(marker).add(hit.leaf_function)
  }
  return { stacks, tasks: [...tasks].map(([marker, count]) => ({
    marker, count, share: count * 100 / tree.value, candidates: [...(suspects.get(marker) ?? [])]
  })).sort((a,b) => b.count - a.count) }
}
