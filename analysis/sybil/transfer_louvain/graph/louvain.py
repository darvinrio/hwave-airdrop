import community as community_louvain
from networkx import DiGraph


def run_louvain_detection(G: DiGraph, resolution=1.0):
    """
    Apply Louvain community detection to identify clusters of addresses.
    """
    # Convert to undirected for community detection (combines bidirectional edges)
    G_undirected = G.to_undirected()

    # Combine weights for edges that exist in both directions
    for u, v in G_undirected.edges():
        if G.has_edge(u, v) and G.has_edge(v, u):
            combined_weight = G[u][v]["weight"] + G[v][u]["weight"]
            G_undirected[u][v]["weight"] = combined_weight

    # Run Louvain algorithm
    partition = community_louvain.best_partition(
        G_undirected,
        weight="weight",
        resolution=resolution,
        # randomize=False,
        # random_state=42
    )

    # Calculate modularity score
    modularity = community_louvain.modularity(partition, G_undirected, weight="weight")

    print(
        f"Found {len(set(partition.values()))} communities with modularity: {modularity:.4f}"
    )

    return partition, modularity
