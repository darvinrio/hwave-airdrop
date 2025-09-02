from loguru import logger
import polars as pl

from analysis.sybil.source_louvain.create import create_weighted_edges
from analysis.sybil.transfer_louvain.graph.central import export_central_nodes_csv
from analysis.sybil.transfer_louvain.graph.create import create_graph_from_polars
from analysis.sybil.transfer_louvain.graph.filter import (
    filter_graph_by_addresses,
    filter_graph_by_community_size,
)
from analysis.sybil.transfer_louvain.graph.louvain import run_louvain_detection
from analysis.sybil.transfer_louvain.viz.main import visualize


dist_df = pl.read_csv(
    "export/final_distributed_summary.csv", infer_schema_length=0
).filter(
    ((pl.col("defi_wave").cast(pl.Float64)) > 10000)
    | ((pl.col("total_referred_wave").cast(pl.Float64)) > 10000)
)

df = (
    pl.read_csv(
        "analysis/sybil/data_helpers/csv/hyperevm_etherscan_funding_sources.csv",
        infer_schema_length=0,
    )
    .rename(
        {
            "fundingAddress": "sender",
            "address": "receiver",
            "value": "amt",
        }
    )
    .cast({"amt": pl.Float64})
)


# weighted edges df
weighted_edges = create_weighted_edges(df)
logger.info("Weighted edges shape:", weighted_edges.shape)

# nx digraph from weighted edges df
G = create_graph_from_polars(weighted_edges, min_weight_threshold=0)


# community detection
communities, modularity_score = run_louvain_detection(G, resolution=1)
communities_df = pl.DataFrame(
    {"address": list(communities.keys()), "community": list(communities.values())}
).with_columns(
    pl.col("address").count().over("community").alias("member_count"),
)
communities_df.write_csv("analysis/sybil/source_louvain/csv/louvain_communities.csv")

filter_list = dist_df.select("wallet_address").to_series().to_list()
G_filtered = filter_graph_by_addresses(G, filter_list, label="airdrop_recipient")

SYBIL_THRESHOLD = 4
G_sybil, sybil_communities = filter_graph_by_community_size(
    G_filtered, communities, min_size=SYBIL_THRESHOLD
)

central_nodes_df = export_central_nodes_csv(
    G_sybil,
    filter_list,
    output_file="analysis/sybil/source_louvain/csv/central_nodes_analysis.csv",
    top_n=100,
)

# G_subset =get_sample_subgraph(G, n_nodes=500)
# print(G_subset)
visualize(
    G_sybil,
    communities=sybil_communities,
    output_file="analysis/sybil/source_louvain/html/graph.html",
)
