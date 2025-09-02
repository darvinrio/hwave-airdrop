import polars as pl
import networkx as nx


def create_features(df: pl.DataFrame) -> pl.DataFrame:
    """Create features for clustering."""
    df = df.with_columns(
        pl.sum_horizontal(pl.all().exclude("wallet_address")).alias("total_wave"),
        pl.sum_horizontal(pl.all().exclude("wallet_address").cast(pl.Boolean)).alias(
            "active_days"
        ),
    )
    # logger.info(df.head())
    return df


def create_graph_from_similarity(wallets, similarity_matrix, threshold=0.5):
    """
    Creates a NetworkX graph where edges represent similarity above threshold
    """
    G = nx.Graph()
    G.add_nodes_from(wallets)

    n = len(wallets)
    for i in range(n):
        for j in range(i + 1, n):
            similarity = similarity_matrix[i][j]
            if similarity > threshold:  # Only add edge if similarity is above threshold
                G.add_edge(wallets[i], wallets[j], weight=similarity)

    return G
