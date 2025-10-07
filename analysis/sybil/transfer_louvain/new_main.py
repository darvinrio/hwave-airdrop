from loguru import logger
import polars as pl

from analysis.sybil.transfer_louvain.analyze import analyze_communities
from analysis.sybil.transfer_louvain.graph.central import export_central_nodes_csv
from analysis.sybil.transfer_louvain.graph.filter import (
    filter_graph_by_addresses,
    filter_graph_by_community_size,
    filter_nodes_by_label_and_degree,
)
from analysis.sybil.transfer_louvain.graph.create import (
    create_graph_from_polars,
    create_weighted_edges,
    get_sample_subgraph,
)
from analysis.sybil.transfer_louvain.graph.louvain import run_louvain_detection
from analysis.sybil.transfer_louvain.ignore_list import ignore_contract_list
from analysis.sybil.transfer_louvain.viz.main import visualize


dist_df = pl.read_csv(
    "export/final_distributed_summary.csv", infer_schema_length=0
).filter(
    ((pl.col("defi_wave").cast(pl.Float64)) > 10000)
    | ((pl.col("total_referred_wave").cast(pl.Float64)) > 10000)
)

logger.info(f"filter list shape: {len(ignore_contract_list)}")

# df = pl.concat([
#     pl.read_csv("cache/transfers/agg_transfers.csv"),
#     pl.read_csv("cache/transfers/hype_agg_transfers.csv"),
# ])
df = (pl.read_csv("cache/transfers/agg_transfers.csv"),)
df = pl.read_csv("cache/transfers/hype_agg_transfers.csv")
# logger.info(f"loaded: {df.head(5)}")
# logger.info(f"shape: {df.shape}")
allowed_symbols = ["YT-hwHYPE", "YT-hwHLP", "hwHYPE", "hwHLP"]
df = df.filter(
    ~(pl.col("sender").is_in(ignore_contract_list)),
    ~(pl.col("receiver").is_in(ignore_contract_list)),
    # ~(pl.col("")),
    # pl.col("symbol").is_in(allowed_symbols),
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
communities_df.write_csv("analysis/sybil/transfer_louvain/csv/louvain_communities.csv")

filter_list = dist_df.select("wallet_address").to_series().to_list()
G_filtered = filter_graph_by_addresses(G, filter_list, label="airdrop_recipient")

SYBIL_THRESHOLD = 4
G_sybil, sybil_communities = filter_graph_by_community_size(
    G_filtered, communities, min_size=SYBIL_THRESHOLD
)

G_trimmed = filter_nodes_by_label_and_degree(
    G_sybil, label_attribute="airdrop_recipient", min_degree=2
)
# G_trimmed = G_sybil

central_nodes_df = export_central_nodes_csv(
    G_trimmed,
    filter_list,
    output_file="analysis/sybil/transfer_louvain/csv/central_nodes_analysis.csv",
    top_n=100,
)

# G_subset =get_sample_subgraph(G, n_nodes=500)
# print(G_subset)
visualize(
    G_trimmed,
    communities=sybil_communities,
    output_file="analysis/sybil/transfer_louvain/html/graph.html",
)
