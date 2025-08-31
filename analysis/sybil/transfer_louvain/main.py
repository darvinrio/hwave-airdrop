from loguru import logger
import polars as pl
import community as community_louvain

from analysis.sybil.transfer_louvain.analyze import analyze_communities
from analysis.sybil.transfer_louvain.graph.filter import filter_graph_by_addresses
from analysis.sybil.transfer_louvain.graph.create import create_graph_from_polars
from analysis.sybil.transfer_louvain.patterns import identify_suspicious_patterns
from analysis.sybil.transfer_louvain.graph.vis import visualize_with_pyvis, export_central_nodes_csv
from analysis.sybil.transfer_louvain.graph.vis import print_community_summary
from analysis.sybil.transfer_louvain.ignore_list import ignore_contract_list

import json

dist_df = pl.read_csv(
    "export/final_distributed_summary.csv", infer_schema_length=0
).filter(
    ((pl.col("defi_wave").cast(pl.Float64)) > 10000)
    | ((pl.col("total_referred_wave").cast(pl.Float64)) > 10000)
)

df = pl.read_csv("cache/transfers/agg_transfers.csv")
logger.info(f"loaded: {df.head(5)}")
logger.info(f"shape: {df.shape}")
df = df.filter(
    ~(pl.col("sender").is_in(ignore_contract_list)),
    ~(pl.col("receiver").is_in(ignore_contract_list)),
    # ~(pl.col("")),
)


def create_weighted_edges(df: pl.DataFrame) -> pl.DataFrame:
    """
    Group transactions by sender-receiver pairs and sum amounts to create weighted edges.
    This aggregates multiple transactions between the same addresses into single weighted edges.
    """
    # weighted_edges = df.group_by(["sender", "receiver"]).agg(
    #     pl.col("amount").sum().alias("weight"),
    #     pl.col("timestamp").count().alias("transaction_count"),
    # )
    weighted_edges = df.group_by(["sender", "receiver"]).agg(
        pl.col("amt").sum().alias("weight"),
        pl.col("txs").sum().alias("transaction_count"),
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


# Step 1: Create weighted edges
weighted_edges = create_weighted_edges(df)
print("Weighted edges shape:", weighted_edges.shape)

# Step 2: Identify suspicious patterns
circular, high_out, high_in = identify_suspicious_patterns(df, weighted_edges)

# Step 3: Create graph (optionally filter by minimum transaction volume)
G = create_graph_from_polars(weighted_edges, min_weight_threshold=1000)

# Step 4: Run community detection
communities, modularity_score = run_louvain_detection(G, resolution=1.0)
communities_df = pl.DataFrame({
    "address": list(communities.keys()),
    "community": list(communities.values())
})
communities_df.write_csv("analysis/sybil/transfer_louvain/louvain_communities.csv")

# # Save communities to JSON file
# with open("analysis/sybil/transfer_louvain/louvain_communities.json", "w") as f:
#     json.dump(communities, f, indent=2)

# Filter communities to only those with at least one address in distribution list
dist_addresses = set(dist_df["wallet_address"].to_list())
filtered_communities = {
    addr: community_id
    for addr, community_id in communities.items()
    if addr in dist_addresses
}

# Get unique community IDs that contain distributed addresses
relevant_community_ids = set(filtered_communities.values())

# Filter the full communities dict to only include addresses from relevant communities
communities = {
    addr: community_id
    for addr, community_id in communities.items()
    if community_id in relevant_community_ids
}

print(
    f"Filtered to {len(relevant_community_ids)} communities containing distribution addresses"
)
print(f"Total addresses in filtered communities: {len(communities)}")


# Step 5: Analyze results
community_analysis, community_df = analyze_communities(communities, df)
print(community_analysis)

# Add distribution address count to community analysis
dist_addresses = set(dist_df["wallet_address"].to_list())

# Calculate how many distribution addresses are in each community
community_dist_counts = {}
for community_id in community_analysis["community"].to_list():
    # Get addresses for this community from the community_df
    community_addresses = set(
        community_df.filter(pl.col("community") == community_id)["address"].to_list()
    )
    dist_count = len(community_addresses.intersection(dist_addresses))
    community_dist_counts[community_id] = dist_count

# Add the distribution count column
community_analysis = community_analysis.with_columns(
    pl.Series(
        "dist_addresses_count",
        [
            community_dist_counts[cid]
            for cid in community_analysis["community"].to_list()
        ],
    )
).sort("dist_addresses_count", descending=True)

# print("Community analysis with distribution address counts:")
# print(community_analysis)

# Focus on larger communities for manual review
potential_sybil_communities = community_analysis.filter(
    pl.col("dist_addresses_count") >= 4
)
print("Potential sybil communities:", potential_sybil_communities)

# Get communities to visualize (filter to manageable size for visualization)
f_list = potential_sybil_communities.select("community").to_series().to_list()
# .filter(pl.col("size") < 16)

# Import and use the enhanced community analysis
print_community_summary(communities, G)

# Step 7: Filter graph to focus on distribution-connected nodes
print("\n=== Filtering Graph for Distribution Analysis ===")
G_filtered, dist_addresses = filter_graph_by_addresses(G, dist_df, label="distribution")

# Step 8: Export central nodes analysis (identify potential swap pools/exchanges)
print("\n=== Central Nodes Analysis ===")
central_nodes_df = export_central_nodes_csv(
    G_filtered, 
    dist_addresses, 
    output_file="analysis/sybil/transfer_louvain/central_nodes_analysis.csv",
    top_n=100
)

# Step 9: Create enhanced Louvain community visualization
print(f"\nGenerating visualization for {len(f_list)} communities...")

# Distribution addresses already defined above for highlighting
print(f"Distribution addresses to highlight: {len(dist_addresses)}")

# Use the same filtered graph for consistency between analysis and visualization
distribution_only_mode = False  # Set to False since we're using pre-filtered graph

visualize_with_pyvis(
    G_filtered,
    communities,
    filter_communities=f_list,
    distribution_addresses=dist_addresses,
    output_file="analysis/sybil/transfer_louvain/louvain_dashboard.html",
    distribution_only_connections=distribution_only_mode,
)

# print("\nVisualization complete! Key features:")
# print("- Node labels show community ID (C#)")
# print("- Node colors represent different communities")
# print("- Node sizes reflect degree centrality and community importance")
# print("- 🎯 DIAMOND NODES with RED BORDERS = Distribution addresses (your concern)")
# print("- ⚪ CIRCLE NODES with GRAY BORDERS = Non-distribution addresses")
# print("- Thick edges = intra-community, thin edges = inter-community")
# print("- Hover over nodes/edges for detailed information")
# print("- Focus on diamond nodes for sybil analysis of your airdrop recipients!")
