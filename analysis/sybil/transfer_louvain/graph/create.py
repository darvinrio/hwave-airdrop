import random
import token
import networkx as nx
from networkx import DiGraph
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
    # weighted_edges = df.group_by(["sender", "receiver"]).agg(
    #     pl.col("amt").sum().alias("weight"),
    #     pl.col("txs").sum().alias("transaction_count"),
    # )
    weighted_edges = df.group_by(["sender", "receiver", "symbol"]).agg(
        pl.lit(1).alias("weight"),
        # pl.col("txs").sum().alias("transaction_count"),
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
            token=row["symbol"],
            # transaction_count=row["transaction_count"],
        )

    print(
        f"Graph created with {G.number_of_nodes()} nodes and {G.number_of_edges()} edges"
    )
    return G


def get_sample_subgraph(G: DiGraph, n_nodes=15, high_degree_ratio=0.3, seed=None):
    """Mix of high-degree nodes and random nodes for better connectivity"""
    if seed:
        random.seed(seed)

    all_nodes = list(G.nodes())
    if len(all_nodes) <= n_nodes:
        return G

    # Get some high-degree nodes
    n_high_degree = int(n_nodes * high_degree_ratio)
    high_degree_nodes = sorted(all_nodes, key=G.degree, reverse=True)[:n_high_degree]

    # Get remaining nodes randomly
    n_random = n_nodes - n_high_degree
    remaining_nodes = [n for n in all_nodes if n not in high_degree_nodes]
    random_nodes = random.sample(remaining_nodes, min(n_random, len(remaining_nodes)))

    # Combine
    sampled_nodes = high_degree_nodes + random_nodes
    subset_G = G.subgraph(sampled_nodes).copy()

    return subset_G
