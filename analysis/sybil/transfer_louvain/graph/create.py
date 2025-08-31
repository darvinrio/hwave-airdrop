import networkx as nx
import polars as pl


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


def create_graph_from_polars(
    weighted_edges: pl.DataFrame, min_weight_threshold=0
) -> nx.DiGraph:
    """
    Create a NetworkX directed graph from Polars dataframe without converting to pandas.
    """
    G = nx.DiGraph()

    # Filter edges by minimum weight if desired
    if min_weight_threshold > 0:
        filtered_edges = weighted_edges.filter(pl.col("weight") >= min_weight_threshold)
    else:
        filtered_edges = weighted_edges

    # Add edges directly from Polars iteration
    for row in filtered_edges.iter_rows(named=True):
        G.add_edge(
            row["sender"],
            row["receiver"],
            weight=row["weight"],
            transaction_count=row["transaction_count"],
        )

    print(
        f"Graph created with {G.number_of_nodes()} nodes and {G.number_of_edges()} edges"
    )
    return G
