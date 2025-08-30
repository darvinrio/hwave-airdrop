from loguru import logger
import polars as pl
import community as community_louvain

from analysis.sybil.transfer_louvain.analyze import analyze_communities
from analysis.sybil.transfer_louvain.graph import create_graph_from_polars
from analysis.sybil.transfer_louvain.patterns import identify_suspicious_patterns
from analysis.sybil.transfer_louvain.vis import visualize_with_nx_altair
import json

dist_df = pl.read_csv("export/final_distributed_summary.csv", infer_schema_length=0)

df = pl.read_csv("cache/transfers/reduced_transfers.csv")
logger.info(f"loaded: {df.head(5)}")
logger.info(f"shape: {df.shape}")


def create_weighted_edges(df:pl.DataFrame) -> pl.DataFrame:
    """
    Group transactions by sender-receiver pairs and sum amounts to create weighted edges.
    This aggregates multiple transactions between the same addresses into single weighted edges.
    """
    weighted_edges = (
        df.group_by(["sender", "receiver"])
        .agg(
            pl.col("amount").sum().alias("weight"),
            pl.col("timestamp").count().alias("transaction_count")
        )
    )
    return weighted_edges

def run_louvain_detection(G, resolution=1.0):
    """
    Apply Louvain community detection to identify clusters of addresses.
    """
    # Convert to undirected for community detection (combines bidirectional edges)
    G_undirected = G.to_undirected()
    
    # Combine weights for edges that exist in both directions
    for u, v in G_undirected.edges():
        if G.has_edge(u, v) and G.has_edge(v, u):
            combined_weight = G[u][v]['weight'] + G[v][u]['weight']
            G_undirected[u][v]['weight'] = combined_weight
    
    # Run Louvain algorithm
    partition = community_louvain.best_partition(
        G_undirected, 
        weight='weight',
        resolution=resolution,
        # randomize=False,
        # random_state=42
    )
    
    # Calculate modularity score
    modularity = community_louvain.modularity(partition, G_undirected, weight='weight')
    
    print(f"Found {len(set(partition.values()))} communities with modularity: {modularity:.4f}")
    
    return partition, modularity


# Step 1: Create weighted edges
weighted_edges = create_weighted_edges(df)
print("Weighted edges shape:", weighted_edges.shape)

# Step 2: Identify suspicious patterns
circular, high_out, high_in = identify_suspicious_patterns(df, weighted_edges)

# Step 3: Create graph (optionally filter by minimum transaction volume)
G = create_graph_from_polars(weighted_edges, min_weight_threshold=1000)

# Step 4: Run community detection
communities, modularity_score = run_louvain_detection(G, resolution=1.0)
# communities_df = pl.DataFrame({
#     "address": list(communities.keys()),
#     "community": list(communities.values())
# })
# communities_df.write_csv("analysis/sybil/transfer_louvain/louvain_communities.csv")

# # Save communities to JSON file
# with open("analysis/sybil/transfer_louvain/louvain_communities.json", "w") as f:
#     json.dump(communities, f, indent=2)

# Filter communities to only those with at least one address in distribution list
dist_addresses = set(dist_df['wallet_address'].to_list())
filtered_communities = {
    addr: community_id for addr, community_id in communities.items() 
    if addr in dist_addresses
}

# Get unique community IDs that contain distributed addresses
relevant_community_ids = set(filtered_communities.values())

# Filter the full communities dict to only include addresses from relevant communities
communities = {
    addr: community_id for addr, community_id in communities.items()
    if community_id in relevant_community_ids
}

print(f"Filtered to {len(relevant_community_ids)} communities containing distribution addresses")
print(f"Total addresses in filtered communities: {len(communities)}")


# Step 5: Analyze results
community_analysis, community_mapping = analyze_communities(communities, df)
print(community_analysis)

# Focus on larger communities for manual review
potential_sybil_communities = community_analysis.filter(pl.col("size") >= 5)
print("Potential sybil communities:", potential_sybil_communities)

# dist_df = pl.read_csv("export/final_distributed_summary.csv")
# required_clusters = communities_df.join(dist_df, left_on="address", right_on="wallet_address", how="inner")

f_list = potential_sybil_communities.filter(pl.col("size") < 16).select("community").to_series().to_list()
# dashboard = create_network_dashboard(G, communities, df)
dashboard = visualize_with_nx_altair(G, communities, filter_communities=f_list)
dashboard.save("analysis/sybil/transfer_louvain/louvain_dashboard.html")
# visualize_with_pyvis(G, communities, filter_communities=f_list, output_file="analysis/sybil/transfer_louvain/louvain_dashboard.html")
# dashboard.show()