"""Convert collapsed profiler output to inclusive flamegraph nodes."""

from collections.abc import Iterable


def folded_to_tree(lines: Iterable[str]) -> dict:
    """Merge semicolon-separated paths in input order under a synthetic root.

    Skip rows missing a frame or a positive decimal count. Frame names may
    contain spaces. Samples ending at an internal node count toward that node
    and its ancestors only.
    """
    root = {"name": "root", "value": 0, "children": []}
    # Index each parent's children separately, keeping the output JSON-ready.
    children = {}
    for line in lines:
        fields = line.rsplit(None, 1)
        if len(fields) != 2 or not fields[1].isdecimal():
            continue
        frames = [name.strip() for name in fields[0].split(";")]
        try:
            count = int(fields[1])
        except ValueError:  # Python limits the length of integer strings.
            continue
        if not count or not all(frames):
            continue
        node = root
        node["value"] += count
        for name in frames:
            siblings = children.setdefault(id(node), {})
            if name not in siblings:
                child = {"name": name, "value": 0, "children": []}
                siblings[name] = child
                node["children"].append(child)
            node = siblings[name]
            node["value"] += count
    return root
