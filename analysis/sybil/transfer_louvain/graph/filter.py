from typing import List
from networkx import DiGraph
import networkx as nx


def filter_graph_by_addresses(
    G: DiGraph, target_addresses: List[str], label="target"
) -> DiGraph:
    """
    Filter a graph to only include edges where at least one node is in the target addresses list.
    Also adds a node attribute to mark which nodes are in the target list.

    Parameters:
    - G: NetworkX graph
    - target_addresses: list of addresses to filter by
    - label: string label for the node attribute (e.g., "distribution", "suspicious")

    Returns:
    - G_filtered: NetworkX graph with only relevant edges and nodes
    """

    target_set = set(target_addresses)

    print(f"Filtering graph by {len(target_set)} {label} addresses...")
    print(f"Original graph: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")

    # Find edges where at least one node is in target_addresses
    edges_to_keep = []
    for u, v, data in G.edges(data=True):
        if u in target_set or v in target_set:
            edges_to_keep.append((u, v, data))

    # Create new graph with filtered edges
    G_filtered = nx.DiGraph()
    G_filtered.add_edges_from(edges_to_keep)

    # Add node attributes to mark target addresses
    for node in G_filtered.nodes():
        # bool indicating if node is in target addresses
        G_filtered.nodes[node][f"is_{label}"] = node in target_set
        # add label attribute for visualization
        G_filtered.nodes[node][f"{label}_label"] = (
            label if node in target_set else "other"
        )

    print(
        f"Filtered graph: {G_filtered.number_of_nodes()} nodes, {G_filtered.number_of_edges()} edges"
    )
    print(
        f"Nodes marked as {label}: {sum(1 for n in G_filtered.nodes() if G_filtered.nodes[n].get(f'is_{label}', False))}"
    )

    return G_filtered
