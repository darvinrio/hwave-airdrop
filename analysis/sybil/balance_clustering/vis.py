from loguru import logger
from numpy import size
from sklearn.manifold import TSNE
import polars as pl
import altair as alt

chart_width = 500
chart_height = 300


def visualize_clusters(X_pca, addresses, cluster_labels):
    """
    Visualize clusters using t-SNE or UMAP.

    Args
    ----
    X_pca : np.ndarray
        PCA-reduced feature matrix.
    addresses : np.ndarray
        Array of wallet addresses.
    cluster_labels : np.ndarray
        Cluster labels from DBSCAN.

    Returns
    -------
    None
        Displays a scatter plot of the clusters.
    """
    # Choose between t-SNE and UMAP for dimensionality reduction
    # Here we use t-SNE for better separation in small datasets
    # Reduce to 2D for visualization
    tsne = TSNE(n_components=2, random_state=42, perplexity=30)
    coords_2d = tsne.fit_transform(X_pca)  # Use your PCA-reduced data

    # Create visualization DataFrame
    viz_df = pl.DataFrame(
        {
            "x": coords_2d[:, 0],
            "y": coords_2d[:, 1],
            "address": addresses,
            "cluster": cluster_labels,
            "is_sybil": (cluster_labels != -1),
        }
    )

    scatter = (
        alt.Chart(viz_df)
        .mark_circle(size=60)
        .encode(
            x=alt.X("x", axis=alt.Axis(title="t-SNE Component 1")),
            y=alt.Y("y", axis=alt.Axis(title="t-SNE Component 2")),
            color=alt.Color("cluster:N", legend=alt.Legend(title="Cluster ID")),
            tooltip=["address", "cluster", "is_sybil"],
        )
        .properties(
            title="Sybil Address Clusters (t-SNE Visualization)", width=800, height=600
        )
    )

    scatter.save("analysis/sybil/balance_clustering/html/cluster_viz.html")


def visualize_balances(
    df: pl.DataFrame, cluster_df: pl.DataFrame, filter_cluster_id: int = None
):
    """
    Visualize balance distributions across clusters.

    Args
    ----
    df : pl.DataFrame
        Original transaction DataFrame.
    cluster_df : pl.DataFrame
        DataFrame with address and cluster labels.

    Returns
    -------
    None
        Displays a bar chart of average balances per cluster.
    """
    sybil_df = cluster_df.filter(pl.col("cluster") > 0)

    if filter_cluster_id is not None:
        sybil_df = sybil_df.filter(
            pl.col("cluster") == filter_cluster_id,
        )
    # sybil_df = sybil_df.filter(
    #     pl.col("cluster") == 16,
    # )
    merged_df = df.join(
        sybil_df,
        left_on=pl.col("wallet_address").str.to_lowercase(),
        right_on=pl.col("address").str.to_lowercase(),
        how="inner",
    )

    point_summary = merged_df.group_by("wallet_address", "cluster").agg(
        [
            pl.col("wave").sum().alias("total_wave"),
            pl.col("latest_balance").mean().alias("mean_balance"),
            pl.col("date").min().alias("first_seen"),
            pl.col("date").max().alias("last_seen"),
        ]
    )

    point_summary = point_summary.filter(pl.col("last_seen") < pl.datetime(2025, 8, 28))

    selection = alt.selection_point(fields=["cluster"], bind="legend")

    first_seen_chart = (
        alt.Chart(point_summary)
        .mark_point()
        .encode(
            # x=alt.X('total_wave:Q', axis=alt.Axis(title='Total wave'), scale=alt.Scale(type='log')),
            x=alt.X("first_seen:T", axis=alt.Axis(title="Date First Seen")),
            y=alt.Y(
                "mean_balance:Q", axis=alt.Axis(title="Average Balance")
            ),  # , scale=alt.Scale(type='log')),
            color=alt.Color("cluster:N", legend=alt.Legend(title="Cluster ID")),
            tooltip=[
                "total_wave",
                "mean_balance",
                "cluster",
                "wallet_address",
                "last_seen",
                "first_seen",
            ],
            opacity=alt.when(selection).then(alt.value(1)).otherwise(alt.value(0)),
        )
        .properties(title="First Seen", width=chart_width, height=chart_height)
    ).add_params(selection)
    last_seen_chart = (
        alt.Chart(point_summary)
        .mark_point()
        .encode(
            # x=alt.X('total_wave:Q', axis=alt.Axis(title='Total wave'), scale=alt.Scale(type='log')),
            x=alt.X("last_seen:T", axis=alt.Axis(title="Date Last Seen")),
            y=alt.Y(
                "mean_balance:Q", axis=alt.Axis(title="Average Balance")
            ),  # , scale=alt.Scale(type='log')),
            color=alt.Color("cluster:N", legend=alt.Legend(title="Cluster ID")),
            tooltip=[
                "total_wave",
                "mean_balance",
                "cluster",
                "wallet_address",
                "last_seen",
                "first_seen",
            ],
            opacity=alt.when(selection).then(alt.value(1)).otherwise(alt.value(0)),
        )
        .properties(title="Last seen", width=chart_width, height=chart_height)
    ).add_params(selection)

    first_last_seen_chart = (
        alt.Chart(point_summary)
        .mark_point(
            # size=
        )
        .encode(
            # x=alt.X('total_wave:Q', axis=alt.Axis(title='Total wave'), scale=alt.Scale(type='log')),
            x=alt.X("first_seen:T", axis=alt.Axis(title="Date First Seen")),
            y=alt.X("last_seen:T", axis=alt.Axis(title="Date Last Seen")),
            # size=alt.Size("mean_balance:Q", axis=alt.Axis(title="Average Balance"), scale=alt.Scale(type='log')),
            color=alt.Color("cluster:N", legend=alt.Legend(title="Cluster ID")),
            tooltip=[
                "total_wave",
                "mean_balance",
                "cluster",
                "wallet_address",
                "last_seen",
                "first_seen",
            ],
            opacity=alt.when(selection).then(alt.value(1)).otherwise(alt.value(0)),
        )
        .properties(
            title="First seen v Last seen", width=chart_width, height=chart_height
        )
    ).add_params(selection)

    charts = (
        alt.vconcat(
            alt.hconcat(first_seen_chart, last_seen_chart), first_last_seen_chart
        )
        .resolve_scale(y="shared")
        .properties(
            title=alt.Title(
                text=f"Cluster Balances",
                subtitle=f"Ignore cluster -1 and 0. Ignore addresses last seen on Aug 28, 2025.",
            ),
        )
    )

    charts.save("analysis/sybil/balance_clustering/html/cluster_balance_viz.html")


def visualize_activity(cluster_df: pl.DataFrame, cluster_id: int):

    activity_df = (
        pl.concat(
            [
                pl.read_csv(
                    "cache/transfers/hwhlp_activity.csv",
                    infer_schema_length=0,
                    truncate_ragged_lines=True,
                ),
                pl.read_csv(
                    "cache/transfers/hwhype_activity.csv",
                    infer_schema_length=0,
                    truncate_ragged_lines=True,
                ),
            ]
        )
        .with_columns(
            [
                pl.col("timestamp").str.to_datetime("%Y-%m-%d %H:%M:%S%.3f"),
                pl.col("new_balance").cast(pl.Decimal(None, 8)).cast(pl.Float64),
            ]
        )
        .with_columns(
            [pl.col("timestamp").rank("dense").over("account").alias("tx_order")]
        )
        .with_columns(
            [
                (
                    pl.col("tx_order").cast(pl.String) + "_" + pl.col("protocol_id")
                ).alias("protocol_tx_order")
            ]
        )
    )
    merged_df = activity_df.join(
        cluster_df.filter(pl.col("cluster") == cluster_id),
        left_on=pl.col("account").str.to_lowercase(),
        right_on=pl.col("address").str.to_lowercase(),
        how="inner",
    )

    # logger.debug(f"merged df: {merged_df.head(5)}")

    selection = alt.selection_point(fields=["protocol_tx_order"], bind="legend")

    scatter_chart = (
        alt.Chart(merged_df)
        .mark_point(
            filled=True,
            size=30,
            opacity=0.7,
            stroke="black",
            strokeWidth=0.5,
        )
        .encode(
            x=alt.X(
                "timestamp:T",
                axis=alt.Axis(title="timestamp"),
                scale=alt.Scale(type="log"),
            ),
            y=alt.Y(
                "new_balance:Q", axis=alt.Axis(title="New Balance")
            ),  # , scale=alt.Scale(type='log')),
            # color=alt.Color("account:N", legend=alt.Legend(title="Account")),
            color=alt.Color("protocol_tx_order:N", legend=alt.Legend(title="Order")),
            tooltip=[
                "timestamp",
                "new_balance",
                "protocol_id",
                "trigger_event",
                "account",
            ],
            opacity=alt.when(selection).then(alt.value(1)).otherwise(alt.value(0)),
        )
        .properties(
            title=f"Activity Over Time for Cluster {cluster_id}",
            width=chart_width,
            height=chart_height,
        )
        .add_params(selection)
    )

    order_chart = (
        alt.Chart(merged_df)
        .mark_point(
            filled=True,
            size=30,
            opacity=0.7,
            stroke="black",
            strokeWidth=0.5,
        )
        .encode(
            x=alt.X(
                "tx_order:O",
                axis=alt.Axis(title="Transaction Order"),
            ),
            y=alt.Y(
                "new_balance:Q", axis=alt.Axis(title="New Balance")
            ),  # , scale=alt.Scale(type='log')),
            # color=alt.Color("account:N", legend=alt.Legend(title="Account")),
            color=alt.Color("protocol_tx_order:N", legend=alt.Legend(title="Order")),
            tooltip=[
                "timestamp",
                "new_balance",
                "protocol_id",
                "trigger_event",
                "account",
            ],
            opacity=alt.when(selection).then(alt.value(1)).otherwise(alt.value(0)),
        )
        .properties(
            title=f"Activity by Order for Cluster {cluster_id}",
            width=chart_width,
            height=chart_height,
        )
        .add_params(selection)
    )

    chart = alt.vconcat(scatter_chart, order_chart).resolve_scale(color="independent")

    chart.save(
        f"analysis/sybil/balance_clustering/html/cluster/{cluster_id}_activity_viz.html"
    )


def visualize_facets(
    df: pl.DataFrame, cluster_df: pl.DataFrame, filter_cluster_id: int = None
):

    sybil_df = cluster_df.filter(pl.col("cluster") > 0)

    if filter_cluster_id is not None:
        sybil_df = sybil_df.filter(
            pl.col("cluster") == filter_cluster_id,
        )
    # sybil_df = sybil_df.filter(
    #     pl.col("cluster") == 16,
    # )
    merged_df = df.join(
        sybil_df,
        left_on=pl.col("wallet_address").str.to_lowercase(),
        right_on=pl.col("address").str.to_lowercase(),
        how="inner",
    )

    point_summary = (
        merged_df.group_by("wallet_address", "cluster")
        .agg(
            [
                pl.col("wave").sum().alias("total_wave"),
                pl.col("latest_balance").mean().alias("mean_balance"),
                pl.col("date").min().alias("first_seen"),
                pl.col("date").max().alias("last_seen"),
            ]
        )
        .with_columns(
            pl.col("wallet_address").count().over("cluster").alias("cluster_size"),
        )
        .with_columns(
            (
                pl.col("cluster").cast(pl.String)
                + pl.lit(" size: ")
                + pl.col("cluster_size").cast(pl.String)
            ).alias("cluster_label"),
        )
    )

    scheme = "purpleblue"
    # Basic scatter, assuming columns: first_seen, mean_balance, cluster, wallet_address, etc.
    facet_chart = (
        alt.Chart(point_summary)
        .mark_point(filled=True)
        .encode(
            x=alt.X("first_seen:T", axis=alt.Axis(title="first seen")),
            # y=alt.Y("mean_balance:Q", axis=alt.Axis(title="avg Balance")),
            y=alt.Y("last_seen:T", axis=alt.Axis(title="last seen")),
            color=alt.Color("mean_balance:Q", scale=alt.Scale(scheme=scheme)),
            size=alt.Size(
                "mean_balance:Q", title="Avg Balance", scale=alt.Scale(range=[10, 100])
            ),
            # color=alt.Color("cluster:N", legend=None),
            tooltip=[
                "wallet_address",
                "cluster",
                "mean_balance",
                "first_seen",
                "last_seen",
            ],
            facet=alt.Facet("cluster_label:N", title="Cluster ID", columns=3),
        )
        .properties(
            title="Wallets Grouped by Cluster (Faceted View)",
            width=300,  # adjust as desired
            height=200,
        )
        .resolve_scale(y="independent", x="independent")
    )
    facet_chart.save("analysis/sybil/balance_clustering/html/cluster_facet_viz.html")


def visualize_cluster_activity(cluster_df: pl.DataFrame):

    activity_df = (
        pl.concat(
            [
                pl.read_csv(
                    "cache/transfers/hwhlp_activity.csv",
                    infer_schema_length=0,
                    truncate_ragged_lines=True,
                ),
                pl.read_csv(
                    "cache/transfers/hwhype_activity.csv",
                    infer_schema_length=0,
                    truncate_ragged_lines=True,
                ),
            ]
        )
        .with_columns(
            [
                pl.col("timestamp").str.to_datetime("%Y-%m-%d %H:%M:%S%.3f"),
                pl.col("new_balance").cast(pl.Decimal(None, 8)).cast(pl.Float64),
            ]
        )
        .with_columns(
            [pl.col("timestamp").rank("dense").over("account").alias("tx_order")]
        )
        .with_columns(
            [
                (
                    pl.col("tx_order").cast(pl.String) + "_" + pl.col("protocol_id")
                ).alias("protocol_tx_order")
            ]
        )
    )

    sybil_df = cluster_df.filter(pl.col("cluster") > 0)
    merged_df = activity_df.join(
        sybil_df,
        # cluster_df.filter(pl.col("cluster") == cluster_id),
        left_on=pl.col("account").str.to_lowercase(),
        right_on=pl.col("address").str.to_lowercase(),
        how="inner",
    )

    scatter_chart = (
        alt.Chart(merged_df)
        .mark_point(
            filled=True,
            size=30,
            opacity=0.7,
            stroke="black",
            strokeWidth=0.5,
        )
        .encode(
            # x=alt.X(
            #     "timestamp:T",
            #     axis=alt.Axis(title="timestamp"),
            #     scale=alt.Scale(type="log"),
            # ),
            x=alt.X(
                "tx_order:O",
                axis=alt.Axis(title="Transaction Order"),
            ),
            y=alt.Y(
                "new_balance:Q",
                axis=alt.Axis(title="New Balance"),
                # scale=alt.Scale(type="log"),
            ),
            # color=alt.Color("account:N", legend=alt.Legend(title="Account")),
            # color=alt.Color("protocol_tx_order:N", legend=alt.Legend(title="Order")),
            color=alt.Color("protocol_id:N", legend=alt.Legend(title="Protocol")),
            tooltip=[
                "timestamp",
                "new_balance",
                "protocol_id",
                "trigger_event",
                "account",
            ],
            facet=alt.Facet("cluster:N", title="Cluster ID", columns=3),
        )
        .properties(
            title=f"Activity Over Time",
            width=300,
            height=200,
        )
        .resolve_scale(y="independent", x="independent")
    )

    scatter_chart.save(f"analysis/sybil/balance_clustering/html/all_activity_viz.html")


def visualize_cluster_activity_summary(cluster_df: pl.DataFrame):

    activity_df = (
        pl.concat(
            [
                pl.read_csv(
                    "cache/transfers/hwhlp_activity.csv",
                    infer_schema_length=0,
                    truncate_ragged_lines=True,
                ),
                pl.read_csv(
                    "cache/transfers/hwhype_activity.csv",
                    infer_schema_length=0,
                    truncate_ragged_lines=True,
                ),
            ]
        )
        .with_columns(
            [
                pl.col("timestamp").str.to_datetime("%Y-%m-%d %H:%M:%S%.3f"),
                pl.col("new_balance").cast(pl.Decimal(None, 8)).cast(pl.Float64),
            ]
        )
        .with_columns(
            [pl.col("timestamp").rank("dense").over("account").alias("tx_order")]
        )
        .with_columns(
            [
                (
                    pl.col("tx_order").cast(pl.String) + "_" + pl.col("protocol_id")
                ).alias("protocol_tx_order")
            ]
        )
    )

    sybil_df = cluster_df.filter(pl.col("cluster") > 0)
    merged_df = activity_df.join(
        sybil_df,
        # cluster_df.filter(pl.col("cluster") == cluster_id),
        left_on=pl.col("account").str.to_lowercase(),
        right_on=pl.col("address").str.to_lowercase(),
        how="inner",
    )

    merged_summary = merged_df.group_by("cluster", "account").agg(
        [
            pl.col("timestamp").min().alias("first_seen"),
            pl.col("timestamp").max().alias("last_seen"),
            pl.col("new_balance").max().alias("max_balance"),
            pl.col("new_balance").min().alias("min_balance"),
            pl.col("tx_order").max().alias("num_transactions"),
        ]
    )
    merged_summary = merged_summary.filter(
        pl.col("last_seen") < pl.datetime(2025, 8, 28)
    )

    scatter_chart = (
        alt.Chart(merged_summary)
        .mark_point(
            filled=True,
            size=30,
            opacity=0.7,
            stroke="black",
            strokeWidth=0.5,
        )
        .encode(
            # x=alt.X(
            #     "timestamp:T",
            #     axis=alt.Axis(title="timestamp"),
            #     scale=alt.Scale(type="log"),
            # ),
            x=alt.X(
                "first_seen:T",
                axis=alt.Axis(title="First seen"),
            ),
            y=alt.Y(
                "last_seen:T",
                axis=alt.Axis(title="Last seen"),
                # scale=alt.Scale(type="log"),
            ),
            # color=alt.Color("account:N", legend=alt.Legend(title="Account")),
            # color=alt.Color("protocol_tx_order:N", legend=alt.Legend(title="Order")),
            color=alt.Color("protocol_id:N", legend=alt.Legend(title="Protocol")),
            tooltip=[
                # "first_seen",
                alt.Tooltip(
                    "first_seen:T", title="first seen", format="%Y-%m-%d %H:%M:%S"
                ),
                # "last_seen",
                alt.Tooltip(
                    "last_seen:T", title="last seen", format="%Y-%m-%d %H:%M:%S"
                ),
                "num_transactions",
                "account",
            ],
            facet=alt.Facet("cluster:N", title="Cluster ID", columns=3),
        )
        .properties(
            title=f"Activity Over Time",
            width=300,
            height=200,
        )
        .resolve_scale(y="independent", x="independent")
    )

    scatter_chart.save(
        f"analysis/sybil/balance_clustering/html/all_activity_summary_viz.html"
    )
