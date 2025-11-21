import os
import hashlib
import json
from pathlib import Path
import polars as pl
from typing import List, Tuple


def hash_leaf(wallet_address: str, wei_value: int) -> str:
    """
    Create a hash for a leaf node using wallet address and wei value.

    Args:
        wallet_address: The wallet address string
        wei_value: The wei value as integer

    Returns:
        Hexadecimal string hash of the leaf
    """
    leaf_data = f"{wallet_address}{wei_value}"
    return hashlib.sha256(leaf_data.encode("utf-8")).hexdigest()


def hash_internal_node(left_hash: str, right_hash: str) -> str:
    """
    Create a hash for an internal node by combining two child hashes.

    Args:
        left_hash: Hash of the left child
        right_hash: Hash of the right child

    Returns:
        Hexadecimal string hash of the internal node
    """
    combined = left_hash + right_hash
    return hashlib.sha256(combined.encode("utf-8")).hexdigest()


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

    # Generate leaf hashes and store leaf data
    leaves = []
    leaf_data_list = []

    for idx, row in enumerate(df.iter_rows(named=True)):
        wallet_address = str(row["wallet_address"])
        wei_value = int(row["wei_value"])

        # Generate leaf hash
        leaf_hash = hash_leaf(wallet_address, wei_value)
        leaves.append(leaf_hash)

        # Prepare leaf data for storage
        leaf_data = {
            "index": idx,
            "wallet_address": wallet_address,
            "wei_value": wei_value,
            "leaf_hash": leaf_hash,
        }
        leaf_data_list.append(leaf_data)

        # Store leaf data in individual file
        leaf_filename = os.path.join(
            folder_path / "leaves", f"leaf_{idx:06d}_{wallet_address}.json"
        )
        with open(leaf_filename, "w") as f:
            json.dump(leaf_data, f, indent=2)

    # Store all leaves summary
    summary_data = {"total_leaves": len(leaves), "leaves": leaf_data_list}
    summary_filename = os.path.join(folder_path, "leaves_summary.json")
    with open(summary_filename, "w") as f:
        json.dump(summary_data, f, indent=2)

    # Build Merkle tree
    current_level = leaves.copy()

    while len(current_level) > 1:
        next_level = []

        # Handle odd number of nodes by duplicating the last one
        if len(current_level) % 2 == 1:
            current_level.append(current_level[-1])

        # Pair up nodes and create parent nodes
        for i in range(0, len(current_level), 2):
            left_hash = current_level[i]
            right_hash = current_level[i + 1]
            parent_hash = hash_internal_node(left_hash, right_hash)
            next_level.append(parent_hash)

        current_level = next_level

    # Return the Merkle root
    merkle_root: str = current_level[0] if current_level else "None"

    # Store merkle root
    root_data = {
        "merkle_root": merkle_root,
        "total_leaves": len(leaves),
        "tree_height": len(leaves).bit_length() - 1 if len(leaves) > 0 else 0,
    }
    root_filename = os.path.join(folder_path, "merkle_root.json")
    with open(root_filename, "w") as f:
        json.dump(root_data, f, indent=2)

    return merkle_root


# Example usage function
def example_usage():
    """
    Example of how to use the Merkle tree generator.
    """
    # Create sample data
    sample_data = {
        "wallet_address": [
            "0x742D35Cc6634C0532925a3b8D61eC64a9D9c5A64",
            "0x8ba1f109551bD432803012645Hac136c",
            "0x1234567890ABCDEF1234567890ABCDEF12345678",
        ],
        "wei_value": [1000000000000000000, 2500000000000000000, 500000000000000000],
    }

    # Create Polars DataFrame
    df = pl.DataFrame(sample_data)

    # Generate Merkle root and store leaves
    folder_path = "./merkle_leaves"
    merkle_root = generate_merkle_root_and_store_leaves(df, folder_path)

    print(f"Merkle Root: {merkle_root}")
    print(f"Leaf files stored in: {folder_path}")

    return merkle_root


# Uncomment to run example
# if __name__ == "__main__":
#     example_usage()
