import os

import gostcrypto


def hash_streebog(data: bytes, hash_size: str = "streebog512") -> str:
    """
    Compute Streebog hash (GOST R 34.11-2012)

    Args:
        data: Input data as bytes
        hash_size: Either 'streebog256' or 'streebog512'

    Returns:
        Hexadecimal hash digest
    """
    hash_obj = gostcrypto.gosthash.new(hash_size, data=data)
    return hash_obj.hexdigest()


# Example: Hash arbitrary 500-bit data
# Generate 500 bits = 62.5 bytes -> use 63 bytes (504 bits) for simplicity
input_data = os.urandom(63)  # 504 bits
print(f"Input data (hex): {input_data.hex()}")
print(f"Input size: {len(input_data) * 8} bits")

# Compute Streebog-512 hash
hash_512 = hash_streebog(input_data, "streebog512")
print(f"Streebog-512 hash: {hash_512}")

# Compute Streebog-256 hash
hash_256 = hash_streebog(input_data, "streebog256")
print(f"Streebog-256 hash: {hash_256}")
