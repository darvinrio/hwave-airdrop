from typing import Dict
import community
from networkx import DiGraph
from pyvis.network import Network
from analysis.sybil.transfer_louvain.viz.constants import physics_options


def visualize(
    G: DiGraph,
    communities: Dict[str, int] = None,
    output_file: str = "graph.html",
):
    N = Network(
        height="800px",
        width="100%",
        bgcolor="#222222",
        font_color="white",
        filter_menu=True,
        select_menu=True,
        cdn_resources="remote",
    )
    if communities is None:
        communities = {node: -1 for node in G.nodes}
    community_colors = generate_community_colors(communities)

    for node in G.nodes:
        is_node_airdrop = G.nodes[node].get("is_airdrop_recipient", False)
        # node_community = communities.get(node, -1)
        node_community = G.nodes[node].get("community", -1)
        node_title = f"Node: {node} Community: {node_community}"
        node_color = community_colors.get(node_community, "#999999")  # Default gray
        node_shape = "diamond" if is_node_airdrop else "dot"
        N.add_node(
            node,
            title=node_title,
            label=node,
            shape=node_shape,
            color=node_color,
            community=node_community,
        )

    for edge in G.edges(data=True):
        src, dst, attr = edge
        weight = attr.get("weight", 1)
        token = attr.get("token", "N/A")
        edge_title = f"Edge: {src} -> {dst} Token: {token}"
        N.add_edge(
            src, dst, value=weight, title=edge_title, color="#ffffff", token=token
        )

    N.set_options(physics_options)
    N.save_graph(output_file)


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
