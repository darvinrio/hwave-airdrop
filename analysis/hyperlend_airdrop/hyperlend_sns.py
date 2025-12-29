import polars as pl
import seaborn as sns
import matplotlib.pyplot as plt
from loguru import logger

ratio_df = pl.scan_csv("./output/hyperlend/5_ratio.csv").collect().sort("epoch")
logger.info(ratio_df)

sns.set_theme(style="dark", font="monospace")

fig, ax1 = plt.subplots(figsize=(12, 6))

x = ratio_df['epoch'].to_numpy()
width = 0.35

# left axis 1 - use matplotlib bar, not seaborn barplot
bars1 = ax1.bar(
    x = x - width/2, 
    height = ratio_df['totalPoints'].to_numpy(), 
    width=width,
    label='Total Hyperlend Points',
    color=sns.color_palette()[0],
    alpha=0.8
)

# right axis
ax2 = ax1.twinx()
bars2 = ax2.bar(
    x = x + width/2, 
    height = ratio_df['hwhype_invariant'].to_numpy(), 
    width=width,
    label='hwHYPE Invariant Points',
    color=sns.color_palette()[1],
    alpha=0.8
)

# right axis 2
ax3 = ax1.twinx()
ax3.spines['right'].set_position(('outward', 60))
line = ax3.plot(
    x, 
    ratio_df['ratio'].to_numpy(), 
    label='Ratio',
    color=sns.color_palette()[3],
    linewidth=2.5,
    marker='o',
    markersize=6
)

# labels
ax1.set_xlabel('Epoch', fontsize=12, fontweight='bold')
ax1.set_ylabel('Total Hyperlend Points', fontsize=11, color=sns.color_palette()[0])
ax2.set_ylabel('hwHYPE Invariant Points', fontsize=11, color=sns.color_palette()[1])
ax3.set_ylabel('Ratio', fontsize=11, color=sns.color_palette()[3])

# axes
ax1.tick_params(axis='y', labelcolor=sns.color_palette()[0])
ax2.tick_params(axis='y', labelcolor=sns.color_palette()[1])
ax3.tick_params(axis='y', labelcolor=sns.color_palette()[3])

# Set x-axis ticks to show epoch values
ax1.set_xticks(x)
# ax1.set_xticklabels(x, rotation=45 if len(x) > 15 else 0)

# legend - combine all three
lines_labels = [ax1.get_legend_handles_labels(), 
                ax2.get_legend_handles_labels(),
                ax3.get_legend_handles_labels()]
lines, labels = [sum(lol, []) for lol in zip(*lines_labels)]
ax1.legend(lines, labels, loc='upper left', framealpha=0.9)

plt.title('Total Points & HWHype Invariant (Bars) vs Ratio (Line)', 
          fontsize=14, fontweight='bold', pad=20)

plt.tight_layout()
plt.savefig("./analysis/hyperlend_airdrop/viz/ratio.png", dpi=100, bbox_inches='tight')
