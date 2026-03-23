import struct
from typing import Optional, Union


class MiyaguchiPreneelHash:
    def __init__(self, block_cipher, block_size: int, hash_size: int = None):

        self.cipher = block_cipher
        self.block_size = block_size
        self.hash_size = hash_size or block_size

        # Initial hash value (H0) - all zeros
        self.initial_hash = bytes(block_size)

    def _pad_message(self, message: bytes) -> bytes:
        """
        Pad the message according to Merkle-Damgård padding.
        """
        # Calculate padding length
        msg_len = len(message)
        padding_len = (self.block_size - (msg_len % self.block_size)) % self.block_size

        if padding_len == 0:
            padding_len = self.block_size

        # Padding: 0x80 followed by zeros
        padding = bytes([0x80]) + bytes(padding_len - 1)

        # Append message length in bits (64-bit integer)
        msg_bits = msg_len * 8
        length_bytes = msg_bits.to_bytes(8, byteorder="big")

        return message + padding

    def _process_block(self, h: bytes, message_block: bytes) -> bytes:
        """
        Process one block using Miyaguchi-Preneel construction.
        H_new = E_{H_old}(M) XOR M XOR H_old
        """
        # Convert bytes to integers for XOR operations
        h_int = int.from_bytes(h, byteorder="big")
        m_int = int.from_bytes(message_block, byteorder="big")

        # Encrypt message block using current hash value as key
        encrypted = self.cipher.encrypt(message_block, h)
        encrypted_int = int.from_bytes(encrypted, byteorder="big")

        # Apply Miyaguchi-Preneel formula
        result_int = encrypted_int ^ m_int ^ h_int

        # Convert back to bytes
        result = result_int.to_bytes(self.block_size, byteorder="big")

        return result

    def hash(self, message: Union[str, bytes]) -> bytes:

        # Convert string to bytes if needed
        if isinstance(message, str):
            message = message.encode("utf-8")

        # Pad the message
        padded_message = self._pad_message(message)

        # Split into blocks
        blocks = [
            padded_message[i : i + self.block_size]
            for i in range(0, len(padded_message), self.block_size)
        ]

        # Process last block to include length
        last_block_index = len(blocks) - 1
        msg_bits = len(message) * 8

        # Ensure the last block contains the length
        if len(blocks[last_block_index]) < self.block_size:
            # This shouldn't happen with proper padding
            pass

        current_hash = self.initial_hash

        for i, block in enumerate(blocks):
            if i == last_block_index:
                # Add length to the last block
                # Create a copy of the block
                block_list = list(block)

                # Add length at the end (last 8 bytes)
                length_bytes = msg_bits.to_bytes(8, byteorder="big")

                # Overwrite last 8 bytes of the block with length
                if len(block_list) >= 8:
                    for j in range(8):
                        block_list[-(8 - j)] = length_bytes[j]

                block = bytes(block_list)

            current_hash = self._process_block(current_hash, block)

        # Truncate to desired hash size if needed
        if self.hash_size < self.block_size:
            return current_hash[: self.hash_size]

        return current_hash


class SimpleBlockCipher:
    def __init__(self, block_size: int = 16):

        self.block_size = block_size

    def encrypt(self, plaintext: bytes, key: bytes) -> bytes:

        if len(plaintext) != self.block_size or len(key) != self.block_size:
            raise ValueError(f"Plaintext and key must be {self.block_size} bytes")

        # Convert to integers for XOR
        plain_int = int.from_bytes(plaintext, byteorder="big")
        key_int = int.from_bytes(key, byteorder="big")

        # Simple mixing: XOR and add some diffusion
        result_int = plain_int ^ key_int

        # Add some rotation for better diffusion (still not secure!)
        result_int = ((result_int << 8) | (result_int >> (self.block_size * 8 - 8))) & (
            (1 << (self.block_size * 8)) - 1
        )

        return result_int.to_bytes(self.block_size, byteorder="big")


class AESBlockCipherWrapper:
    def __init__(self):
        """Initialize AES cipher wrapper."""
        try:
            from Crypto.Cipher import AES

            self.AES = AES
            self.has_aes = True
        except ImportError:
            print(
                "Warning: pycryptodome not installed. Using simple cipher for demonstration."
            )
            print("Install pycryptodome with: pip install pycryptodome")
            self.has_aes = False

    def encrypt(self, plaintext: bytes, key: bytes) -> bytes:

        if not self.has_aes:
            simple_cipher = SimpleBlockCipher(16)
            return simple_cipher.encrypt(plaintext, key)

        if len(plaintext) != 16:
            raise ValueError("Plaintext must be 16 bytes for AES")

        if len(key) not in [16, 24, 32]:
            raise ValueError("Key must be 16, 24, or 32 bytes for AES")

        # Use AES in ECB mode for block cipher
        cipher = self.AES.new(key, self.AES.MODE_ECB)
        return cipher.encrypt(plaintext)


def demo_hash_function():
    """Demonstrate the hash function with various inputs."""

    print("=" * 60)
    print("Miyaguchi-Preneel Hash Function Demonstration")
    print("=" * 60)

    block_cipher = AESBlockCipherWrapper()
    block_size = 16  # 128 bits

    hash_func = MiyaguchiPreneelHash(block_cipher, block_size)

    test_messages = [
        "",
        "Hello",
        "Hello World",
        "The quick brown fox jumps over the lazy dog",
        "1234567890" * 10,  # Longer message
    ]

    print("\nHash values (hex):")
    print("-" * 60)

    for msg in test_messages:
        hash_value = hash_func.hash(msg)
        print(f"Message: {msg[:50]}{'...' if len(msg) > 50 else ''}")
        print(f"Hash: {hash_value.hex()}")
        print()

    print("\nAvalanche Effect Demonstration:")
    print("-" * 60)

    msg1 = "Hello World"
    msg2 = "Hello World!"

    hash1 = hash_func.hash(msg1)
    hash2 = hash_func.hash(msg2)

    print(f"Message 1: {msg1}")
    print(f"Hash 1: {hash1.hex()}")
    print(f"\nMessage 2: {msg2}")
    print(f"Hash 2: {hash2.hex()}")

    diff_bits = 0
    for b1, b2 in zip(hash1, hash2):
        diff_bits += bin(b1 ^ b2).count("1")

    print(f"\nBit difference: {diff_bits} / {len(hash1) * 8}")
    print(f"Percentage: {diff_bits / (len(hash1) * 8) * 100:.1f}%")


def main():
    """Main function to run the hash function."""

    print("Miyaguchi-Preneel Hash Function")
    print("=" * 60)

    # Choose cipher type
    print("\nSelect block cipher:")
    print("1. Simple demonstration cipher (insecure)")
    print("2. AES cipher (requires pycryptodome)")

    choice = input("\nYour choice (1 or 2): ").strip()

    if choice == "2":
        try:
            block_cipher = AESBlockCipherWrapper()
            if not block_cipher.has_aes:
                print("AES not available. Falling back to simple cipher.")
                block_cipher = SimpleBlockCipher(16)
            else:
                print("Using AES cipher")
        except:
            print("Error initializing AES. Using simple cipher.")
            block_cipher = SimpleBlockCipher(16)
    else:
        print("Using simple demonstration cipher")
        block_cipher = SimpleBlockCipher(16)

    # Create hash function
    hash_func = MiyaguchiPreneelHash(block_cipher, 16)

    while True:
        print("\n" + "=" * 60)
        print("Options:")
        print("1. Hash a message")
        print("2. Demo with test messages")
        print("3. Exit")

        option = input("\nSelect option (1-3): ").strip()

        if option == "1":
            message = input("\nEnter message to hash: ")
            hash_value = hash_func.hash(message)
            print(f"\nMessage: {message}")
            print(f"Hash (hex): {hash_value.hex()}")
            print(f"Hash (bytes): {hash_value}")

        elif option == "2":
            demo_hash_function()

        elif option == "3":
            print("\nGoodbye!")
            break

        else:
            print("Invalid option. Please try again.")


if __name__ == "__main__":
    main()
