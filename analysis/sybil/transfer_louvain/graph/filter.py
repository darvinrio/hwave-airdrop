
from networkx import Graph


def filter_graph_by_addresses(G:Graph, target_addresses, label="target"):
    """
    Filter a graph to only include edges where at least one node is in the target addresses list.
    Also adds a node attribute to mark which nodes are in the target list.
    
    Parameters:
    - G: NetworkX graph
    - target_addresses: list, set, or polars DataFrame with addresses to filter by
    - label: string label for the node attribute (e.g., "distribution", "suspicious")
    
    Returns:
    - G_filtered: NetworkX graph with only relevant edges and nodes
    - target_set: set of target addresses for reference
    """
    import networkx as nx
    
    # Convert target_addresses to set
    if hasattr(target_addresses, 'columns'):  # polars DataFrame
        if 'wallet_address' in target_addresses.columns:
            target_set = set(target_addresses['wallet_address'].to_list())
        elif 'address' in target_addresses.columns:
            target_set = set(target_addresses['address'].to_list())
        else:
            # Use first column
            first_col = target_addresses.columns[0]
            target_set = set(target_addresses[first_col].to_list())
    elif hasattr(target_addresses, '__iter__') and not isinstance(target_addresses, str):
        try:
            target_set = set(target_addresses)
        except TypeError:
            # If it's not directly convertible to set, try to extract values
            target_set = set(list(target_addresses))
    else:
        raise ValueError("target_addresses must be a list, set, or DataFrame")
    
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
        G_filtered.nodes[node][f'is_{label}'] = node in target_set
        G_filtered.nodes[node][f'{label}_label'] = label if node in target_set else 'other'
    
    print(f"Filtered graph: {G_filtered.number_of_nodes()} nodes, {G_filtered.number_of_edges()} edges")
    print(f"Nodes marked as {label}: {sum(1 for n in G_filtered.nodes() if G_filtered.nodes[n].get(f'is_{label}', False))}")
    
    return G_filtered, target_set

