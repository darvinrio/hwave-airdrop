from typing import Dict, List, Tuple
from networkx import DiGraph
import networkx as nx
import json


def filter_graph_exclude_addresses(
    G: DiGraph, exclude_addresses: List[str], label="excluded"
) -> DiGraph:
    """
    Filter a graph to EXCLUDE edges where either node is in the exclude_addresses list.
    This is the opposite of filter_graph_by_addresses - it removes connections involving the specified addresses.

    Parameters:
    - G: NetworkX graph
    - exclude_addresses: list of addresses to exclude connections from
    - label: string label for logging purposes

    Returns:
    - G_filtered: NetworkX graph with excluded edges removed
    """

    exclude_set = set(exclude_addresses)

    print(f"Filtering graph to exclude {len(exclude_set)} {label} addresses...")
    print(f"Original graph: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")

    # Find edges where neither node is in exclude_addresses
    edges_to_keep = []
    for u, v, data in G.edges(data=True):
        if u not in exclude_set and v not in exclude_set:
            edges_to_keep.append((u, v, data))

    # Create new graph with filtered edges
    G_filtered = nx.DiGraph()
    G_filtered.add_edges_from(edges_to_keep)

    # Remove isolated nodes (nodes with no remaining edges)
    isolated_nodes = [node for node in G_filtered.nodes() if G_filtered.degree(node) == 0]
    G_filtered.remove_nodes_from(isolated_nodes)

    # Add node attributes to mark excluded addresses that might still be in the graph
    for node in G_filtered.nodes():
        G_filtered.nodes[node][f"is_{label}"] = node in exclude_set
        G_filtered.nodes[node][f"{label}_label"] = (
            label if node in exclude_set else "included"
        )

    print(
        f"Filtered graph: {G_filtered.number_of_nodes()} nodes, {G_filtered.number_of_edges()} edges"
    )
    print(f"Edges involving {label} addresses removed")

    return G_filtered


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


def filter_nodes_by_label_and_degree(
    G: DiGraph, label_attribute: str, min_degree: int = 2
) -> DiGraph:
    """
    Filter out nodes that are not marked with a specific label and do not have more than one edge.
    This removes low-connectivity nodes that lack important markers.

    Parameters:
    - G: NetworkX graph
    - label_attribute: name of the node attribute to check for labels
    - min_degree: minimum degree threshold (default 2, meaning more than one edge)

    Returns:
    - G_filtered: NetworkX graph with filtered nodes removed
    """
    
    print(f"Filtering nodes by label '{label_attribute}' and minimum degree {min_degree}...")
    print(f"Original graph: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")
    
    # Identify nodes to remove: those without the label AND with low degree
    nodes_to_remove = []
    labeled_nodes = 0
    high_degree_nodes = 0
    
    for node in G.nodes():
        has_label = G.nodes[node].get(label_attribute) is not None
        has_sufficient_degree = G.degree(node) >= min_degree
        
        if has_label:
            labeled_nodes += 1
        if has_sufficient_degree:
            high_degree_nodes += 1
            
        # Remove node if it lacks BOTH label AND sufficient degree
        if not has_label and not has_sufficient_degree:
            nodes_to_remove.append(node)
    
    # Create filtered graph
    G_filtered = G.copy()
    G_filtered.remove_nodes_from(nodes_to_remove)
    
    print(f"Nodes with label '{label_attribute}': {labeled_nodes}")
    print(f"Nodes with degree >= {min_degree}: {high_degree_nodes}")
    print(f"Nodes removed (no label AND low degree): {len(nodes_to_remove)}")
    print(f"Filtered graph: {G_filtered.number_of_nodes()} nodes, {G_filtered.number_of_edges()} edges")
    
    return G_filtered


def filter_graph_by_community_size(
    G: DiGraph, communities: Dict[str, int], min_size: int = 4
) -> Tuple[DiGraph, Dict[str, int]]:
    """
    Filter a graph to only include nodes that belong to communities of at least min_size.
    Also adds a node attribute to mark which nodes are in the target communities.
    Parameters:
    - G: NetworkX graph
    - communities: dict mapping node -> community ID
    - min_size: minimum community size to include
    Returns:
    - G_filtered: NetworkX graph with only relevant edges and nodes
    """

    community_sizes = {}
    for node in G.nodes():
        community_id = communities.get(node)
        if community_id is not None:
            G.nodes[node]["community"] = community_id
            if community_id not in community_sizes:
                community_sizes[community_id] = 1
            else:
                community_sizes[community_id] += 1
        else:
            G.nodes[node]["community"] = -1

    # Identify communities that meet the size threshold
    valid_community_ids = [
        community_id
        for community_id, size in community_sizes.items()
        if size >= min_size and community_id != -1
    ]
    valid_communities = {
        node: comm_id
        for node, comm_id in communities.items()
        if comm_id in valid_community_ids
    }

    print(f"Filtering graph to communities with at least {min_size} members...")
    print(f"Original graph: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")
    print(f"Communities meeting size threshold: {len(valid_community_ids)}")

    # Create new graph with nodes in valid communities
    nodes_to_keep = [
        n for n in G.nodes() if G.nodes[n].get("community") in valid_community_ids
    ]
    G_filtered = G.subgraph(nodes_to_keep).copy()
    print(
        f"Filtered graph: {G_filtered.number_of_nodes()} nodes, {G_filtered.number_of_edges()} edges"
    )
    return G_filtered, valid_communities
