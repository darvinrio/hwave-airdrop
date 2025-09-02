from loguru import logger
import polars as pl
from sklearn.cluster import DBSCAN
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler

from analysis.sybil.balance_clustering.vis import (
    visualize_activity,
    visualize_balances,
    visualize_cluster_activity,
    visualize_cluster_activity_summary,
    visualize_clusters,
    visualize_facets,
)
from analysis.sybil.balance_louvain.community import create_features
from analysis.sybil.helpers.load import load_hist_data, pivot_data


df = load_hist_data()
df = df.filter(pl.col("protocol_sub_protocol").str.contains("pendleyt"))
df_pivot = pivot_data(df)
# logger.info(df_pivot.head())
logger.info(f"pivoted df shape: {df_pivot.shape}")


feat_df = create_features(df_pivot)
logger.info(f"feature df shape: {feat_df.shape}")

# Step 2: Feature Engineering and Normalization
# Extract feature matrix (exclude address column)
feature_cols = [col for col in df_pivot.columns if col != "wallet_address"]
X = df_pivot.select(feature_cols).to_numpy()
addresses = df_pivot.select("wallet_address").to_numpy().flatten()

# Normalize features to handle different token scales
scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

logger.debug(f"Feature matrix shape: {X_scaled.shape}")
logger.debug(f"Sample of normalized data:\n{X_scaled[:3, :5]}")  # First 3 addresses,

# Step 3: Optional Dimensionality Reduction (Recommended for better clustering)
# Reduce to capture 95% of variance while improving clustering performance
# pca = PCA(n_components=0.95, random_state=42)
# X_pca = pca.fit_transform(X_scaled)

# logger.debug(f"PCA reduced dimensions: {X_pca.shape[1]}")
# logger.debug(f"Variance explained: {pca.explained_variance_ratio_.sum():.3f}")

# Step 4: DBSCAN Clustering for Sybil Detection
# Fine-tune eps (distance threshold) and min_samples for sybil detection
dbscan = DBSCAN(
    eps=0.01,  # Lower values = tighter clusters (more strict sybil detection)
    min_samples=5,  # Minimum addresses needed to form a sybil cluster
    metric="euclidean",
)
cluster_labels = dbscan.fit_predict(X_scaled)

# Create results DataFrame
results_df = pl.DataFrame({"address": addresses, "cluster": cluster_labels})
results_df.write_csv("analysis/sybil/balance_clustering/dbscan_clusters.csv")

print(
    f"Number of clusters found: {len(set(cluster_labels)) - (1 if -1 in cluster_labels else 0)}"
)
print(f"Number of noise points (legitimate addresses): {sum(cluster_labels == -1)}")
print(f"Number of potential sybil addresses: {sum(cluster_labels != -1)}")

visualize_clusters(X_scaled, addresses, cluster_labels)
visualize_balances(df, results_df)
visualize_facets(df, results_df)
visualize_cluster_activity(results_df)
visualize_cluster_activity_summary(results_df)

# for cluster_id in set(cluster_labels):
#     if cluster_id == -1:
#         continue  # Skip noise
#     # logger.info(f"Visualizing activity for cluster {cluster_id}")
#     visualize_activity(results_df, cluster_id=cluster_id)
