from encodings.punycode import T
from pyvis.network import Network
import networkx as nx
import polars as pl


def export_central_nodes_csv(
    G, distribution_addresses, output_file="central_nodes_analysis.csv", top_n=50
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
    if distribution_addresses is None:
        distribution_addresses = set()
    elif not isinstance(distribution_addresses, set):
        distribution_addresses = set(distribution_addresses)

    print(f"Analyzing connections to {len(distribution_addresses)} distribution addresses...")

    # Calculate metrics for each node
    node_metrics = []
    
    for node in G.nodes():
        # Get all neighbors of this node
        neighbors = set(G.neighbors(node))
        
        # Count connections to distribution addresses
        dist_connections = len(neighbors.intersection(distribution_addresses))
        
        # Count total connections (degree)
        total_connections = len(neighbors)
        
        # Calculate ratio of distribution connections to total connections
        dist_ratio = dist_connections / max(total_connections, 1)
        
        # Get total transaction weight to distribution addresses
        dist_weight = 0
        total_weight = 0
        
        for neighbor in neighbors:
            edge_data = G.get_edge_data(node, neighbor, {})
            weight = edge_data.get('weight', 0)
            total_weight += weight
            
            if neighbor in distribution_addresses:
                dist_weight += weight
        
        # Check if this node is itself a distribution address
        is_distribution = node in distribution_addresses
        
        node_metrics.append({
            'address': node,
            'total_connections': total_connections,
            'dist_connections': dist_connections,
            'dist_connection_ratio': round(dist_ratio, 4),
            'total_weight': round(total_weight, 2),
            'dist_weight': round(dist_weight, 2),
            'dist_weight_ratio': round(dist_weight / max(total_weight, 1), 4),
            'is_distribution_address': is_distribution,
            'centrality_score': round(dist_connections * dist_ratio * (dist_weight / max(total_weight, 1)), 4)
        })
    
    # Convert to polars DataFrame and sort by distribution connections
    df = pl.DataFrame(node_metrics)
    df = df.sort(['dist_connections', 'centrality_score'], descending=[True, True])
    
    # Take top N results
    df_top = df.head(top_n)
    
    # Save to CSV
    df_top.write_csv(output_file)
    
    print(f"\nCentral nodes analysis exported to: {output_file}")
    print(f"Top nodes by distribution connections:")
    print(df_top.select(['address', 'total_connections', 'dist_connections', 'dist_connection_ratio', 'is_distribution_address']).head(10))
    
    return df_top


def visualize_with_pyvis(
    G,
    communities,
    filter_communities=None,
    distribution_addresses=None,
    output_file="network.html",
    height="800px",
    width="100%",
    distribution_only_connections=True,
):
    """
    Create interactive network visualization with Louvain community coloring using PyVis.
    Saves as standalone HTML file for live server deployment.

    Parameters:
    - G: NetworkX graph
    - communities: dict mapping node -> community ID (from Louvain algorithm)
    - filter_communities: list/set of community IDs to include; if None, plots all
    - distribution_addresses: set of addresses that are in the distribution list (to highlight)
    - output_file: filename for HTML output
    - height/width: dimensions of the visualization
    - distribution_only_connections: if True, only show edges/nodes where at least one node is a distribution address

    Returns:
    - PyVis Network object (also saves HTML file)
    """

    print(f"Original graph: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")
    print(f"Total communities found: {len(set(communities.values()))}")

    # Convert distribution_addresses to set if provided
    if distribution_addresses is None:
        distribution_addresses = set()
    elif not isinstance(distribution_addresses, set):
        distribution_addresses = set(distribution_addresses)

    print(f"Distribution addresses to highlight: {len(distribution_addresses)}")

    # Create a copy of the graph to avoid modifying the original
    G_filtered = G.copy()

    # Filter nodes by community if specified
    if filter_communities is not None:
        filter_set = set(filter_communities)
        nodes_to_remove = [
            node
            for node in G_filtered.nodes()
            if communities.get(node) not in filter_set
        ]
        G_filtered.remove_nodes_from(nodes_to_remove)
        print(
            f"Filtered to {len(filter_communities)} communities: "
            f"{G_filtered.number_of_nodes()} nodes, {G_filtered.number_of_edges()} edges"
        )

    # Filter to only show connections involving distribution addresses if specified
    if distribution_only_connections and distribution_addresses:
        # Keep only edges where at least one node is a distribution address
        edges_to_remove = []
        for source, target in G_filtered.edges():
            if (
                source not in distribution_addresses
                and target not in distribution_addresses
            ):
                edges_to_remove.append((source, target))

        G_filtered.remove_edges_from(edges_to_remove)

        # Remove isolated nodes (nodes with no remaining edges)
        isolated_nodes = [
            node for node in G_filtered.nodes() if G_filtered.degree(node) == 0
        ]
        G_filtered.remove_nodes_from(isolated_nodes)

        print(
            f"Filtered to distribution-connected edges only: "
            f"{G_filtered.number_of_nodes()} nodes, {G_filtered.number_of_edges()} edges"
        )

    # Create pyvis network with simplified interactive features
    net = Network(
        height="800px",
        width="100%",
        bgcolor="#222222",
        font_color="white",
        filter_menu=True,
        select_menu=True,
        cdn_resources="remote",
        # neighborhood_highlight=True,
    )

    # Use simpler physics settings
    net.barnes_hut()  # Use default settings instead of complex custom ones

    # Generate community colors
    community_colors = generate_community_colors(communities, filter_communities)
    community_stats = {}

    # Calculate community statistics
    for node in G_filtered.nodes():
        community = communities.get(node, -1)
        if community not in community_stats:
            community_stats[community] = {"nodes": 0, "total_degree": 0}
        community_stats[community]["nodes"] += 1
        community_stats[community]["total_degree"] += G_filtered.degree(node)

    # Add nodes with enhanced community visualization
    for node in G_filtered.nodes():
        community = communities.get(node, -1)
        degree = G_filtered.degree(node)
        is_distribution_address = node in distribution_addresses

        # Get node attributes from graph if they exist
        node_attrs = G_filtered.nodes.get(node, {})
        weight = node_attrs.get("weight", 1)

        # Calculate node importance within its community
        community_size = community_stats[community]["nodes"]
        avg_degree = community_stats[community]["total_degree"] / community_size
        importance = degree / max(avg_degree, 1)

        # Create detailed hover information with simple HTML formatting
        title_parts = [
            f"Address: {node}",
            "",  # Empty line for spacing
        ]

        # Add distribution status
        if is_distribution_address:
            title_parts.extend(
                [
                    "🎯 DISTRIBUTION ADDRESS",
                    "This address is in your airdrop distribution list",
                    "",
                ]
            )
        else:
            title_parts.extend(
                [
                    "Non-distribution address",
                    "Connected to distribution addresses in same community",
                    "",
                ]
            )

        title_parts.extend(
            [
                f"Community ID: {community}",
                f"Community Size: {community_size} nodes",
                f"Node Degree: {degree} connections",
                f"Importance Score: {importance:.2f}",
            ]
        )

        # Add weight information if available
        if "weight" in node_attrs:
            title_parts.append(f"Node Weight: {weight:,.2f}")

        # Add a separator and community info
        title_parts.extend(["", "Click to highlight neighbors"])  # Empty line

        title = "\n".join(title_parts)

        # Calculate node size based on degree and importance
        base_size = 15
        size_factor = min(degree * 2 + importance * 5, 40)
        node_size = base_size + size_factor

        # Visual properties for distribution vs non-distribution addresses
        if is_distribution_address:
            # Distribution addresses: Diamond shape, thick border, larger size
            node_shape = "diamond"
            border_width = 4
            border_color = "#FF4444"  # Red border for distribution addresses
            node_size = node_size + 5  # Make them slightly larger
            label_text = f"🎯C{community}"  # Add target emoji
        else:
            # Non-distribution addresses: Circle shape, thin border
            node_shape = "dot"
            border_width = 1
            border_color = "#666666"  # Gray border for non-distribution
            label_text = f"C{community}"

        net.add_node(
            node,
            label=label_text,
            title=title,
            color=community_colors.get(community, "#97c2fc"),
            size=node_size,
            shape=node_shape,
            borderWidth=border_width,
            borderColor=border_color,
            # Filterable parameter for UI
            community=community,
        )

    # Add edges with weight-based styling
    for edge in G_filtered.edges(data=True):
        source, target = edge[0], edge[1]
        edge_data = edge[2]
        weight = edge_data.get("weight", 1)
        transaction_count = edge_data.get("transaction_count", 1)

        # Different colors for intra vs inter-community edges
        source_community = communities.get(source, -1)
        target_community = communities.get(target, -1)

        if source_community == target_community:
            # Intra-community edge - use community color but lighter
            edge_color = community_colors.get(source_community, "#666666")
            edge_width = min(weight / 5000 + 1, 8)  # Thicker for intra-community
        else:
            # Inter-community edge - use neutral color
            edge_color = "#666666"
            edge_width = min(weight / 10000 + 0.5, 4)  # Thinner for inter-community

        # Create simple edge hover information without complex HTML
        edge_title_parts = [
            "Transaction Edge",
            "",
            f"From: {source}",
            f"To: {target}",
            "",
            f"Weight: {weight:,.0f}",
            f"Transaction Count: {transaction_count:,}",
            f"Avg per Transaction: {weight/max(transaction_count, 1):,.2f}",
            "",
            f"Communities: C{source_community} → C{target_community}",
            f"Type: {'Intra-community' if source_community == target_community else 'Inter-community'}",
        ]
        edge_title = "\n".join(edge_title_parts)

        net.add_edge(
            source, target, width=edge_width, color=edge_color, title=edge_title
        )

    # Set optimized physics for better performance
    net.set_options(
        """
    var options = {
      "physics": {
        "enabled": true,
        "stabilization": {
          "enabled": true,
          "iterations": 100,
          "updateInterval": 25
        },
        "barnesHut": {
          "gravitationalConstant": -8000,
          "centralGravity": 0.3,
          "springLength": 95,
          "springConstant": 0.04,
          "damping": 0.09
        }
      },
      "interaction": {
        "hover": true,
        "selectConnectedEdges": false,
        "tooltipDelay": 200
      }
    }
    """
    )

    # Save as HTML
    net.save_graph(output_file)
    print(f"Louvain community network saved as {output_file}")
    print(
        f"Communities visualized: {len(set(communities.get(node, -1) for node in G_filtered.nodes()))}"
    )
    print(f"Legend: Node labels show community ID (C#), hover for details")

    return net


def generate_community_colors(communities, filter_communities=None):
    """
    Generate distinct colors for each Louvain community.

    Parameters:
    - communities: dict mapping node -> community ID
    - filter_communities: list/set of community IDs to include; if None, uses all

    Returns:
    - dict mapping community ID -> color hex code
    """
    all_communities = set(communities.values())
    if filter_communities:
        all_communities = all_communities.intersection(set(filter_communities))

    # Expanded colorful palette with better contrast for dark backgrounds
    colors = [
        "#FF6B6B",  # Red
        "#4ECDC4",  # Teal
        "#45B7D1",  # Blue
        "#96CEB4",  # Green
        "#FFEAA7",  # Yellow
        "#DDA0DD",  # Plum
        "#98D8C8",  # Mint
        "#F7DC6F",  # Light Yellow
        "#BB8FCE",  # Light Purple
        "#85C1E9",  # Light Blue
        "#F8C471",  # Orange
        "#82E0AA",  # Light Green
        "#F1948A",  # Pink
        "#AED6F1",  # Sky Blue
        "#D2B4DE",  # Lavender
        "#A3E4D7",  # Aqua
        "#D5DBDB",  # Gray
        "#FADBD8",  # Light Pink
        "#D6EAF8",  # Pale Blue
        "#FCF3CF",  # Cream
        "#EBDEF0",  # Light Lavender
        "#E8F8F5",  # Light Mint
        "#FEF9E7",  # Light Cream
        "#EAEDED",  # Light Gray
        "#F4F6F6",  # Very Light Gray
    ]

    # Sort communities for consistent color assignment
    sorted_communities = sorted(all_communities)

    community_colors = {}
    for i, community in enumerate(sorted_communities):
        # Cycle through colors if we have more communities than colors
        color_index = i % len(colors)
        community_colors[community] = colors[color_index]

    # Add a special color for unknown/unassigned communities
    community_colors[-1] = "#999999"  # Gray for unassigned

    print(f"Generated colors for {len(community_colors)} communities")
    return community_colors


def print_community_summary(communities, G):
    """
    Print a summary of the Louvain communities for analysis.

    Parameters:
    - communities: dict mapping node -> community ID
    - G: NetworkX graph
    """
    from collections import defaultdict

    community_stats = defaultdict(
        lambda: {
            "nodes": [],
            "total_weight": 0,
            "internal_edges": 0,
            "external_edges": 0,
        }
    )

    # Gather community statistics
    for node, community in communities.items():
        if node in G:
            community_stats[community]["nodes"].append(node)

    # Calculate edge statistics
    for source, target, data in G.edges(data=True):
        if source in communities and target in communities:
            source_comm = communities[source]
            target_comm = communities[target]
            weight = data.get("weight", 1)

            if source_comm == target_comm:
                community_stats[source_comm]["internal_edges"] += 1
                community_stats[source_comm]["total_weight"] += weight
            else:
                community_stats[source_comm]["external_edges"] += 1
                community_stats[target_comm]["external_edges"] += 1

    print("\n=== Louvain Community Analysis ===")
    print(f"Total communities: {len(community_stats)}")

    # Sort by community size
    sorted_communities = sorted(
        community_stats.items(), key=lambda x: len(x[1]["nodes"]), reverse=True
    )

    for community_id, stats in sorted_communities[:10]:  # Show top 10
        nodes = stats["nodes"]
        internal = stats["internal_edges"]
        external = stats["external_edges"]
        weight = stats["total_weight"]

        density = (
            internal / max(len(nodes) * (len(nodes) - 1) / 2, 1)
            if len(nodes) > 1
            else 0
        )

        print(
            f"Community {community_id}: {len(nodes)} nodes, "
            f"{internal} internal/{external} external edges, "
            f"weight: {weight:,.0f}, density: {density:.3f}"
        )

    if len(sorted_communities) > 10:
        print(f"... and {len(sorted_communities) - 10} more communities")

    return community_stats
