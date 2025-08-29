import polars as pl 
import networkx as nx
import numpy as np
from loguru import logger
from community import community_louvain
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import StandardScaler

from analysis.sybil.helpers.analyze import analyze_communities
from analysis.sybil.helpers.community import create_features, create_graph_from_similarity
from analysis.sybil.helpers.load import load_hist_data, pivot_data


# export PYTHONPATH=$PYTHONPATH:$(pwd)

# load data
df = load_hist_data()
# logger.info(df.head())
df = df.filter(pl.col("protocol_sub_protocol").str.contains("pendleyt"))

df_pivot = pivot_data(df)

feat_df = create_features(df_pivot)
logger.info(f"feature df shape: {feat_df.shape}")

def create_similarity_matrix(df, wallet_col="wallet_address", feature_cols=None):
    """
    Creates a similarity matrix between wallets based on their balance patterns
    """
    if feature_cols is None:
        feature_cols = [col for col in df.columns if col != wallet_col]
    
    # Extract wallet names and feature matrix
    wallets = df[wallet_col].to_list()
    features = df.select(feature_cols).to_numpy()
    
    # Standardize features (important for similarity calculations)
    scaler = StandardScaler()
    features_scaled = scaler.fit_transform(features)
    
    # Calculate cosine similarity matrix
    similarity_matrix = cosine_similarity(features_scaled)
    
    return wallets, similarity_matrix

wallets, sim_matrix = create_similarity_matrix(feat_df)
logger.info(f"similarity matrix shape: {sim_matrix.shape}")

graph = create_graph_from_similarity(wallets, sim_matrix, threshold=0.9999)
logger.info(f"\ngraph created with {graph.number_of_nodes()} nodes and {graph.number_of_edges()} edges")

partition = community_louvain.best_partition(graph=graph, weight='weight')
# logger.info(f"Communities detected:")
# for wallet, community in partition.items():
#     logger.info(f"Wallet {wallet}: Community {community}")
# Convert partition to DataFrame and save to CSV
partition_df = pl.DataFrame({
    "wallet_address": list(partition.keys()),
    "community": list(partition.values())
})
partition_df.write_csv("analysis/sybil/csv/partition.csv")

    
dist_df = (
    pl.read_csv("export/final_distributed_summary.csv", infer_schema_length=0)
    .with_columns(
        (pl.col("defi_hwave_wei").cast(pl.Decimal) / (10**18)).alias("defi_hwave"),
    )
    .select("wallet_address", "defi_hwave")
)

community_assignments, community_stats = analyze_communities(partition, dist_df)
logger.info(f"community analysis:")

community_stats.write_csv("analysis/sybil/csv/community_stats.csv")
logger.info(community_stats)