from loguru import logger
from cchecksum import to_checksum_address


def safe_checksum_address(address):
    """
    Safely convert address to checksum format with comprehensive validation.
    """
    try:
        if not isinstance(address, str):
            return str(address)

        # Check if it looks like an Ethereum address
        if (
            address.startswith("0x")
            and len(address) == 42
            and all(c in "0123456789abcdefABCDEF" for c in address[2:])
        ):
            return to_checksum_address(address)
        else:
            # Non-EVM address (Solana, Bitcoin, etc.)
            logger.warning(f"Non-EVM address detected: {address}")
            # # only return evm address
            # return address

    except ValueError as e:
        # Invalid address format
        logger.warning(f"Invalid address format {address}: {e}")
        # return address
    except Exception as e:
        # Any other unexpected error
        logger.error(f"Unexpected error processing address {address}: {e}")
        # return address
