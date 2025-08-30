import networkx as nx
import nx_altair as nxa
import altair as alt
import polars as pl

chart_width = 1000
chart_height = 800

def visualize_with_nx_altair(G, partition):
    """
    Create interactive network visualization with community coloring using nx_altair.
    
    Usage:
    ```
    viz = visualize_with_nx_altair(G, communities)
    viz.interactive()  # Makes it zoomable and pannable
    ```
    """
    # Add community data to nodes
    for node in G.nodes():
        G.nodes[node]['community'] = partition.get(node, 0)
        G.nodes[node]['degree'] = G.degree(node)
    
    # Calculate layout
    pos = nx.spring_layout(G, k=0.15, iterations=50)
    
    # Disable max rows for large datasets
    alt.data_transformers.disable_max_rows()
    
    # Create the visualization
    viz = nxa.draw_networkx(
        G, 
        pos=pos,
        node_color='community',           # Color by Louvain communities
        node_size='degree',              # Size by node degree
        node_tooltip=['community', 'degree'],  # Interactive tooltips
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


