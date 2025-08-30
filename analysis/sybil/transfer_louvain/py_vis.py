from pyvis.network import Network
import networkx as nx

def visualize_with_pyvis(G, partition, filter_communities=None, 
                        output_file="network.html", height="800px", width="100%"):
    """
    Create interactive network visualization with community coloring using PyVis.
    Saves as standalone HTML file for live server deployment.
    
    Parameters:
    - G: NetworkX graph
    - partition: dict mapping node -> community ID
    - filter_communities: list/set of community IDs to include; if None, plots all
    - output_file: filename for HTML output
    - height/width: dimensions of the visualization
    
    Returns:
    - PyVis Network object (also saves HTML file)
    """
    
    # Create a copy of the graph to avoid modifying the original
    G_filtered = G.copy()
    
    # Filter nodes by community if specified
    if filter_communities is not None:
        filter_set = set(filter_communities)
        nodes_to_remove = [
            node for node in G_filtered.nodes() 
            if partition.get(node) not in filter_set
        ]
        G_filtered.remove_nodes_from(nodes_to_remove)
        print(f"Filtered to {len(filter_communities)} communities: "
              f"{G_filtered.number_of_nodes()} nodes, {G_filtered.number_of_edges()} edges")
    
    # Create PyVis network
    net = Network(
        height=height,
        width=width,
        bgcolor="#222222",
        font_color="white",
        select_menu=True,      # Adds node selection menu
        filter_menu=True,      # Adds filtering controls
        neighborhood_highlight=True  # Highlights neighbors on click
    )
    
    # Set physics layout for better interactivity
    net.barnes_hut(gravity=-8000, central_gravity=0.3, spring_length=100, 
                   spring_strength=0.001, damping=0.09)
    
    # Add nodes with community-based coloring
    community_colors = generate_community_colors(partition, filter_communities)
    
    for node in G_filtered.nodes():
        community = partition.get(node, 0)
        degree = G_filtered.degree(node)
        
        net.add_node(
            node,
            label=str(node),
            title=f"Node: {node}<br>Community: {community}<br>Degree: {degree}",
            color=community_colors.get(community, "#97c2fc"),
            size=min(10 + degree * 2, 50),  # Size based on degree, capped at 50
            physics=True
        )
    
    # Add edges
    for edge in G_filtered.edges(data=True):
        source, target = edge[0], edge[1]
        weight = edge[2].get('weight', 1)
        
        net.add_edge(
            source, 
            target, 
            width=min(weight/1000, 5),  # Scale edge width by weight
            physics=True,
            smooth=True
        )
    
    # Save as HTML
    net.save_graph(output_file)
    print(f"Network saved as {output_file}")
    print(f"Open with live server or directly in browser")
    
    return net

def generate_community_colors(partition, filter_communities=None):
    """Generate distinct colors for each community."""
    communities = set(partition.values())
    if filter_communities:
        communities = communities.intersection(set(filter_communities))
    
    # Use a colorful palette
    colors = [
        "#FF6B6B", "#4ECDC4", "#45B7D1", "#96CEB4", "#FFEAA7", 
        "#DDA0DD", "#98D8C8", "#F7DC6F", "#BB8FCE", "#85C1E9",
        "#F8C471", "#82E0AA", "#F1948A", "#85C1E9", "#D2B4DE",
        "#AED6F1", "#A3E4D7", "#D5DBDB", "#FADBD8", "#D6EAF8"
    ]
    
    community_colors = {}
    for i, community in enumerate(sorted(communities)):
        community_colors[community] = colors[i % len(colors)]
    
    return community_colors
