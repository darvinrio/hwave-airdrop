import networkx as nx
import nx_altair as nxa
import altair as alt
import polars as pl

chart_width = 1000
chart_height = 800

def visualize_with_nx_altair(G, partition, filter_communities=None):
    """
    Create interactive network visualization with community coloring using nx_altair.
    Shows address (node ID) in the hover tooltip.
    
    Parameters:
    - G: NetworkX graph
    - partition: dict mapping node -> community ID
    - filter_communities: list/set of community IDs to include; if None, plots all communities
    
    Returns:
    - Interactive Altair chart of the network with address tooltips
    """
    
    # Create a copy of the graph to avoid modifying the original
    G_filtered = G.copy()
    
    # Filter nodes by community if specified
    if filter_communities is not None:
        # Convert to set for faster lookup
        filter_set = set(filter_communities)
        
        # Get nodes to remove (those not in specified communities)
        nodes_to_remove = [
            node for node in G_filtered.nodes() 
            if partition.get(node) not in filter_set
        ]
        
        # Remove filtered nodes
        G_filtered.remove_nodes_from(nodes_to_remove)
        
        print(f"Filtered to {len(filter_communities)} communities: "
              f"{G_filtered.number_of_nodes()} nodes, {G_filtered.number_of_edges()} edges")
    
    # Add community, degree, and address data to remaining nodes
    for node in G_filtered.nodes():
        G_filtered.nodes[node]['community'] = str(partition.get(node, 0))
        G_filtered.nodes[node]['degree'] = G_filtered.degree(node)
        G_filtered.nodes[node]['address'] = str(node)  # Store address as string for tooltip
    
    # Calculate layout for filtered graph
    pos = nx.spring_layout(G_filtered, k=0.15, iterations=50)
    
    # Disable max rows for large datasets
    alt.data_transformers.disable_max_rows()
    
    # Create the visualization with address in tooltip
    viz = nxa.draw_networkx(
        G_filtered, 
        pos=pos,
        node_color='community',           # Color by Louvain communities
        node_size='degree',              # Size by node degree
        node_tooltip=['address', 'community', 'degree'],  # Include address in tooltip
        edge_color='gray',
        # node_opacity=0.8,
        # edge_opacity=0.3
    ).properties(
        width=chart_width,
        height=chart_height,
        title='Network'
    )
    
    return viz

def create_network_dashboard(G, partition, df):
    """
    Create an interactive dashboard with network and supporting charts.
    
    Usage:
    >>> dashboard = create_network_dashboard(G, communities, df)
    >>> dashboard.show()
    """
    # Main network visualization
    viz = visualize_with_nx_altair(G, partition)
    
    # Community size bar chart
    community_sizes = {}
    for node, comm in partition.items():
        community_sizes[comm] = community_sizes.get(comm, 0) + 1
    
    comm_df = pl.DataFrame([
        {'community': comm, 'size': size} 
        for comm, size in community_sizes.items()
    ])
    
    bars = alt.Chart(comm_df).mark_bar().encode(
        x=alt.X('community:O', title='Community ID'),
        y=alt.Y('size:Q', title='Number of Nodes'),
        color=alt.Color('community:N', legend=None),
        tooltip=['community:O', 'size:Q']
    ).properties(
        width=chart_width,
        height=chart_height,
        title='Community Sizes'
    )
    
    # Transaction volume by community (if you have the original df)
    # This would require joining your original transaction data with communities
    
    # Combine visualizations
    dashboard = alt.vconcat(
        viz.interactive(),
        bars
    ).resolve_scale(
        color='independent'
    )
    
    return dashboard


