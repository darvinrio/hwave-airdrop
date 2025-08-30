from sklearn.manifold import TSNE
import polars as pl
import altair as alt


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

    scatter.save("analysis/sybil/balance_clustering/cluster_viz.html")


def visualize_balances(df: pl.DataFrame, cluster_df: pl.DataFrame):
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
    sybil_df = cluster_df.filter(pl.col("cluster") > 1)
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
        ]
    )

    line_chart = (
        alt.Chart(point_summary)
        .mark_point()
        .encode(
            # x=alt.X('total_wave:Q', axis=alt.Axis(title='Total wave'), scale=alt.Scale(type='log')),
            x=alt.X("first_seen:T", axis=alt.Axis(title="Date First Seen")),
            y=alt.Y(
                "mean_balance:Q", axis=alt.Axis(title="Average Balance")
            ),  # , scale=alt.Scale(type='log')),
            color=alt.Color("cluster:N", legend=alt.Legend(title="Cluster ID")),
            tooltip=["total_wave", "mean_balance", "cluster", "wallet_address"],
        )
        .properties(title="Points by Cluster", width=800, height=400)
    )

    line_chart.save("analysis/sybil/balance_clustering/cluster_balance_viz.html")
