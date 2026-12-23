import pytest

from compas.datastructures import Tree, TreeNode
from compas.data import json_dumps, json_loads

# =============================================================================
# Fixtures
# =============================================================================


@pytest.fixture
def simple_tree():
    # A basic fixture for a simple tree
    root = TreeNode(name="root")
    branch1 = TreeNode(name="branch1")
    branch2 = TreeNode(name="branch2")
    leaf1_1 = TreeNode(name="leaf1_1")
    leaf1_2 = TreeNode(name="leaf1_2")
    leaf2_1 = TreeNode(name="leaf2_1")
    leaf2_2 = TreeNode(name="leaf2_2")

    tree = Tree()
    tree.add(root)
    tree.add(branch1, parent=root)
    tree.add(branch2, parent=root)
    tree.add(leaf1_1, parent=branch1)
    tree.add(leaf1_2, parent=branch1)
    tree.add(leaf2_1, parent=branch2)
    tree.add(leaf2_2, parent=branch2)
    return tree


# =============================================================================
# Basics
# =============================================================================


def test_treenode_initialization():
    node = TreeNode(name="test")
    assert node.name == "test"
    assert node.parent is None
    assert node.tree is None
    assert len(node.children) == 0


def test_tree_initialization():
    tree = Tree(name="test")
    assert tree.name == "test"
    assert tree.root is None


def test_empty_tree():
    tree = Tree()
    assert tree.root is None
    assert len(list(tree.nodes)) == 0
    assert len(list(tree.leaves)) == 0
    assert list(tree.traverse()) == []
    assert tree.get_hierarchy_string() == ""


# =============================================================================
# TreeNode Properties
# =============================================================================


def test_treenode_properties(simple_tree):
    root = simple_tree.root
    branch1, branch2 = list(root.children)
    leaf1_1, leaf1_2 = list(branch1.children)
    leaf2_1, leaf2_2 = list(branch2.children)

    assert root.is_root is True
    assert root.is_leaf is False
    assert root.is_branch is False

    assert branch1.is_root is False
    assert branch1.is_leaf is False
    assert branch1.is_branch is True

    assert branch2.is_root is False
    assert branch2.is_leaf is False
    assert branch2.is_branch is True

    assert leaf1_1.is_root is False
    assert leaf1_1.is_leaf is True
    assert leaf1_1.is_branch is False

    assert leaf1_2.is_root is False
    assert leaf1_2.is_leaf is True
    assert leaf1_2.is_branch is False

    assert leaf2_1.is_root is False
    assert leaf2_1.is_leaf is True
    assert leaf2_1.is_branch is False

    assert leaf2_2.is_root is False
    assert leaf2_2.is_leaf is True
    assert leaf2_2.is_branch is False


# =============================================================================
# Tree Properties
# =============================================================================


def test_tree_properties(simple_tree):
    nodes = list(simple_tree.nodes)
    leaves = list(simple_tree.leaves)

    assert len(nodes) == 7
    assert len(leaves) == 4


# =============================================================================
# Tree Traversal
# =============================================================================


def test_tree_traversal(simple_tree):
    nodes = [node.name for node in simple_tree.traverse(strategy="depthfirst", order="preorder")]
    assert nodes == ["root", "branch1", "leaf1_1", "leaf1_2", "branch2", "leaf2_1", "leaf2_2"]

    nodes = [node.name for node in simple_tree.traverse(strategy="depthfirst", order="postorder")]
    assert nodes == ["leaf1_1", "leaf1_2", "branch1", "leaf2_1", "leaf2_2", "branch2", "root"]

    nodes = [node.name for node in simple_tree.traverse(strategy="breadthfirst")]
    assert nodes == ["root", "branch1", "branch2", "leaf1_1", "leaf1_2", "leaf2_1", "leaf2_2"]


def test_tree_invalid_traversal(simple_tree):
    with pytest.raises(ValueError):
        list(simple_tree.traverse(strategy="unknown"))

    with pytest.raises(ValueError):
        list(simple_tree.traverse(order="unknown"))


def test_treenode_ancestors_and_descendants(simple_tree):
    branch1 = simple_tree.get_node_by_name("branch1")
    leaf1_1 = simple_tree.get_node_by_name("leaf1_1")

    assert [node.name for node in leaf1_1.ancestors] == ["branch1", "root"]
    assert [node.name for node in branch1.descendants] == ["leaf1_1", "leaf1_2"]


# =============================================================================
# Tree Manipulation
# =============================================================================


def test_tree_add_node(simple_tree):
    branch2 = simple_tree.get_node_by_name("branch2")
    branch2.add(TreeNode(name="test"))

    assert len(list(branch2.children)) == 3
    assert len(list(simple_tree.nodes)) == 8


def test_treenode_add_returns_added_node():
    parent = TreeNode(name="parent")
    child = TreeNode(name="child")

    assert parent.add(child) is child


def test_adding_a_child_again_does_not_duplicate_it(simple_tree):
    branch1 = simple_tree.get_node_by_name("branch1")
    leaf = branch1.children[0]
    assert branch1.add(leaf) is leaf
    assert [child.name for child in branch1.children] == ["leaf1_1", "leaf1_2"]


def test_treenode_children_are_immutable(simple_tree):
    root = simple_tree.root

    assert isinstance(root.children, tuple)
    with pytest.raises(AttributeError):
        root.children.append(TreeNode())


def test_treenode_rejects_cycles(simple_tree):
    root = simple_tree.root
    leaf = simple_tree.get_node_by_name("leaf1_1")

    with pytest.raises(ValueError):
        leaf.add(root)


def test_treenode_rejects_implicit_reparenting(simple_tree):
    branch2 = simple_tree.get_node_by_name("branch2")
    leaf = simple_tree.get_node_by_name("leaf1_1")

    with pytest.raises(ValueError):
        branch2.add(leaf)


def test_tree_rejects_root_owned_by_another_tree(simple_tree):
    other = Tree()

    with pytest.raises(ValueError):
        other.add(simple_tree.root)


def test_tree_remove_node(simple_tree):
    branch2 = simple_tree.get_node_by_name("branch2")
    leaf2_1 = simple_tree.get_node_by_name("leaf2_1")
    branch2.remove(leaf2_1)

    assert len(list(branch2.children)) == 1
    assert len(list(simple_tree.nodes)) == 6

    root = simple_tree.root
    branch1 = simple_tree.get_node_by_name("branch1")
    root.remove(branch1)

    assert len(list(root.children)) == 1
    assert len(list(simple_tree.nodes)) == 3


# =============================================================================
# Tree Serialization
# =============================================================================


def test_tree_serialization(simple_tree):
    serialized = json_dumps(simple_tree)
    deserialized = json_loads(serialized)
    assert simple_tree.__data__ == deserialized.__data__

    test_tree_properties(deserialized)
    test_tree_traversal(deserialized)
    test_tree_add_node(deserialized)
    test_tree_remove_node(json_loads(serialized))


def test_empty_tree_from_data():
    tree = Tree.__from_data__(Tree().__data__)

    assert tree.root is None
    assert list(tree.nodes) == []


def test_tree_deserialisation_preserves_configured_node_subclass():
    class CustomNode(TreeNode["CustomNode"]):
        pass

    class CustomTree(Tree[CustomNode]):
        node_type = CustomNode

    tree = CustomTree()
    root = CustomNode(name="root")
    tree.add(root)
    tree.add(CustomNode(name="child"), parent=root)

    reconstructed = CustomTree.__from_data__(tree.__data__)

    assert isinstance(reconstructed.root, CustomNode)
    assert all(isinstance(node, CustomNode) for node in reconstructed.nodes)


def test_get_nodes_by_name(simple_tree):
    branch1 = simple_tree.get_node_by_name("branch1")
    branch1.add(TreeNode(name="duplicate"))
    branch1.add(TreeNode(name="duplicate"))

    assert len(simple_tree.get_nodes_by_name("duplicate")) == 2
    assert simple_tree.get_node_by_name("missing") is None


def test_hierarchy_max_depth(simple_tree):
    hierarchy = simple_tree.get_hierarchy_string(max_depth=1)

    assert "root" in hierarchy
    assert "branch1" in hierarchy
    assert "branch2" in hierarchy
    assert "leaf1_1" not in hierarchy


# =============================================================================
# Tree Conversion
# =============================================================================


def test_tree_to_graph(simple_tree):
    graph1 = simple_tree.to_graph()
    assert len(list(graph1.nodes())) == 7
    assert len(list(graph1.edges())) == 6
    assert graph1.has_edge((0, 1))
    assert graph1.has_edge((1, 2))
    assert graph1.has_edge((1, 3))
    assert graph1.has_edge((0, 4))
    assert graph1.has_edge((4, 5))
    assert graph1.has_edge((4, 6))

    def key_mapper(node):
        return node.name

    graph2 = simple_tree.to_graph(key_mapper)
    assert len(list(graph1.nodes())) == 7
    assert len(list(graph1.edges())) == 6
    assert graph2.has_edge(("root", "branch1"))
    assert graph2.has_edge(("branch1", "leaf1_1"))
    assert graph2.has_edge(("branch1", "leaf1_2"))
    assert graph2.has_edge(("root", "branch2"))
    assert graph2.has_edge(("branch2", "leaf2_1"))
    assert graph2.has_edge(("branch2", "leaf2_2"))
