from decimal import Decimal
import json
import os
from pathlib import Path
from loguru import logger
from multiproof import StandardMerkleTree
import polars as pl


def generate_merkle_root_and_store_leaves(
    df: pl.DataFrame, output_folder_path: str
) -> str:
    """
    Generate a Merkle root from a Polars DataFrame and store leaf data.

    Args:
        df: Polars DataFrame with 'wallet_address' and 'wei_value' columns
        folder_path: Path to folder where leaf files will be stored

    Returns:
        Merkle root hash as hexadecimal string

    Raises:
        ValueError: If DataFrame is empty or missing required columns
        OSError: If folder creation fails
    """

    folder_path = Path(output_folder_path)

    # Validate input DataFrame
    if df.is_empty():
        raise ValueError("DataFrame cannot be empty")
    else:
        df = df.sort("wallet_address")

    required_columns = {"wallet_address", "wei_value"}
    if not required_columns.issubset(df.columns):
        raise ValueError(f"DataFrame must contain columns: {required_columns}")

    # Create output folder if it doesn't exist
    try:
        os.makedirs(folder_path / "leaves", exist_ok=True)
    except OSError as e:
        raise OSError(f"Failed to create folder {folder_path}: {e}")

    values = [
        [
            x["wallet_address"],
            int(x["wei_value"].to_integral_value(rounding="ROUND_DOWN")),
        ]
        for x in df.select(["wallet_address", "wei_value"]).to_dicts()
    ]

    tree = StandardMerkleTree.of(values, ["address", "uint256"])

    file_path = folder_path / "merkle_tree.json"
    with open(file_path, "w") as file:
        json.dump(tree.to_json(), file)
    return tree.root


if __name__ == "__main__":
    sample_df = pl.DataFrame(
        {
            "wallet_address": [
                "0xaF7FD67AE6B3E25F83291D5600fBe3B776EEa4d3",
                "0x34b30004dE2a462F60909642101d8638B1D89894",
                "0xAa0E2529f9c33E3aD86346FE26FEfC4Bc635FC67",
            ],
            "wei_value": [1000, 2000, 3000],
        }
    )
    output_path = "non_existent_folder"
    r = generate_merkle_root_and_store_leaves(sample_df, output_path)
    print(r)

    n = Decimal("12345678901234567890.923456789012345678")
    n = int(n.to_integral_value(rounding="ROUND_DOWN"))
    print(n)
