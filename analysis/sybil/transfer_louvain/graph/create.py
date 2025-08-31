import networkx as nx
import polars as pl


def create_graph_from_polars(weighted_edges: pl.DataFrame, min_weight_threshold=0) -> nx.DiGraph:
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
