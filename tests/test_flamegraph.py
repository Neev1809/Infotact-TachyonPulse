from tachyonpulse.flamegraph import folded_to_tree


def test_single_stack():
    assert folded_to_tree(["main;read file 42"]) == {
        "name": "root", "value": 42, "children": [
            {"name": "main", "value": 42, "children": [
                {"name": "read file", "value": 42, "children": []}
            ]}
        ]
    }


def test_shared_prefix_repeated_leaf_and_self_samples():
    tree = folded_to_tree(iter(["a;b;c 2", "a;b;d 4", "a;b;c 1", "a;b 5"]))
    a, = tree["children"]
    b, = a["children"]
    assert tree["value"] == a["value"] == b["value"] == 12
    assert [(n["name"], n["value"]) for n in b["children"]] == [("c", 3), ("d", 4)]


def test_empty():
    assert folded_to_tree([]) == {"name": "root", "value": 0, "children": []}


def test_bad_rows_do_not_add_partial_nodes():
    invalid = ["", "no count", "a;;b 9", "a -1", "a 0", "x 1.5", " 42"]
    assert folded_to_tree(invalid + ["b 1"]) == folded_to_tree(["b 1"])


def test_same_name_different_parents():
    tree = folded_to_tree(["main;run 2", "worker;run 3"])
    assert [n["children"][0]["value"] for n in tree["children"]] == [2, 3]
