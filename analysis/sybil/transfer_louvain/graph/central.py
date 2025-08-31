from typing import List
from networkx import DiGraph
import polars as pl
import networkx as nx


def export_central_nodes_csv(
    G: DiGraph,
    distribution_addresses: List[str] = [],
    output_file="central_nodes_analysis.csv",
    top_n=50,
):
    """
    Export a CSV of nodes with the most connections to distribution addresses.
    Useful for identifying central nodes like swap pools that might need filtering.

    Parameters:
    - G: NetworkX graph
    - distribution_addresses: set/list of addresses in the distribution
    - output_file: filename for CSV output
    - top_n: number of top nodes to include in the export

    Returns:
    - polars DataFrame with the analysis results
    """
    distribution_addresses = set(distribution_addresses)

    print(
        f"Analyzing connections to {len(distribution_addresses)} distribution addresses..."
    )

    node_metrics = []

    for node in G.nodes():
        # Get ALL edges connected to this node (both incoming and outgoing)
        in_edges = list(G.in_edges(node, data=True))
        out_edges = list(G.out_edges(node, data=True))
        
        # Combine all edges
        all_edges = in_edges + out_edges

        # Extract unique neighbors from edges (both directions)
        neighbors = set()
        for u, v, _ in all_edges:
            # Add the other node (not the current node)
            other_node = u if v == node else v
            neighbors.add(other_node)

        # Count connections to distribution addresses
        dist_connections = len(neighbors.intersection(distribution_addresses))

        # Count total connections (degree considering both directions)
        total_connections = len(neighbors)

        # Calculate ratio of distribution connections to total connections
        dist_ratio = dist_connections / max(total_connections, 1)

        # Get total transaction weight from all edges (both directions)
        dist_weight = 0
        total_weight = 0

        for u, v, edge_data in all_edges:
            weight = edge_data.get("weight", 0)
            total_weight += weight

            # Check if this edge connects to a distribution address
            other_node = u if v == node else v
            if other_node in distribution_addresses:
                dist_weight += weight

        # Check if this node is itself a distribution address
        is_distribution = node in distribution_addresses

        node_metrics.append(
            {
                "address": node,
                "total_connections": total_connections,
                "dist_connections": dist_connections,
                "dist_connection_ratio": round(dist_ratio, 4),
                "total_weight": round(total_weight, 2),
                "dist_weight": round(dist_weight, 2),
                "dist_weight_ratio": round(dist_weight / max(total_weight, 1), 4),
                "is_distribution_address": is_distribution,
                "centrality_score": round(
                    dist_connections
                    * dist_ratio
                    * (dist_weight / max(total_weight, 1)),
                    4,
                ),
            }
        )

    # Convert to polars DataFrame and sort by distribution connections
    df = pl.DataFrame(node_metrics)
    df = df.sort(["dist_connections", "centrality_score"], descending=[True, True])

    # Take top N results
    df_top = df.head(top_n)

    # Save to CSV
    df_top.write_csv(output_file)

    print(f"\nCentral nodes analysis exported to: {output_file}")
    print(f"Top nodes by distribution connections:")
    print(
        df_top.select(
            [
                "address",
                "total_connections",
                "dist_connections",
                "dist_connection_ratio",
                "is_distribution_address",
            ]
        ).head(10)
    )

    return df_top
