import base64
import hashlib
import json
import os
import tkinter as tk
from datetime import datetime
from tkinter import filedialog, messagebox, scrolledtext

from Crypto.Cipher import DES3
from Crypto.Util.Padding import pad, unpad
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes


class CryptoManager:
    def __init__(self):
        self.current_key = None
        self.current_algorithm = None
        self.keys_file = "keys_storage.json"
        self.load_keys_storage()

    def load_keys_storage(self):
        """Load stored keys from file"""
        if os.path.exists(self.keys_file):
            try:
                with open(self.keys_file, "r") as f:
                    self.keys_storage = json.load(f)
            except:
                self.keys_storage = {}
        else:
            self.keys_storage = {}

    def save_keys_storage(self):
        """Save keys to storage file"""
        with open(self.keys_file, "w") as f:
            json.dump(self.keys_storage, f, indent=4)

    def generate_key(self, algorithm):
        """Generate a random key for specified algorithm"""
        if algorithm == "AES":
            # Generate 256-bit key for AES
            key = os.urandom(32)
            self.current_key = base64.b64encode(key).decode("utf-8")
        elif algorithm == "TripleDES":
            # Generate 24-byte key for TripleDES
            key = os.urandom(24)
            self.current_key = base64.b64encode(key).decode("utf-8")
        else:
            raise ValueError("Unsupported algorithm")

        self.current_algorithm = algorithm
        return self.current_key

    def save_current_key(self, session_name):
        """Save current key with session name"""
        if self.current_key and self.current_algorithm:
            self.keys_storage[session_name] = {
                "algorithm": self.current_algorithm,
                "key": self.current_key,
                "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }
            self.save_keys_storage()
            return True
        return False

    def load_key(self, session_name):
        """Load a previously saved key"""
        if session_name in self.keys_storage:
            key_data = self.keys_storage[session_name]
            self.current_key = key_data["key"]
            self.current_algorithm = key_data["algorithm"]
            return True
        return False

    def get_saved_sessions(self):
        """Get list of saved key sessions"""
        return list(self.keys_storage.keys())

    def aes_encrypt(self, plaintext, encoding="utf-8"):
        """Encrypt using AES"""
        if not self.current_key:
            raise ValueError("No key selected")

        key = base64.b64decode(self.current_key)
        iv = os.urandom(16)

        # Convert text to bytes with specified encoding
        plaintext_bytes = plaintext.encode(encoding)

        # Add padding
        padder = padding.PKCS7(128).padder()
        padded_data = padder.update(plaintext_bytes) + padder.finalize()

        # Encrypt
        cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())
        encryptor = cipher.encryptor()
        ciphertext = encryptor.update(padded_data) + encryptor.finalize()

        # Combine IV and ciphertext
        result = base64.b64encode(iv + ciphertext).decode("utf-8")
        return result

    def aes_decrypt(self, ciphertext, encoding="utf-8"):
        """Decrypt using AES"""
        if not self.current_key:
            raise ValueError("No key selected")

        key = base64.b64decode(self.current_key)
        data = base64.b64decode(ciphertext)
        iv = data[:16]
        ciphertext_bytes = data[16:]

        # Decrypt
        cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())
        decryptor = cipher.decryptor()
        decrypted_padded = decryptor.update(ciphertext_bytes) + decryptor.finalize()

        # Remove padding
        unpadder = padding.PKCS7(128).unpadder()
        decrypted = unpadder.update(decrypted_padded) + unpadder.finalize()

        # Convert bytes to string with specified encoding
        return decrypted.decode(encoding)

    def tripledes_encrypt(self, plaintext, encoding="utf-8"):
        """Encrypt using TripleDES"""
        if not self.current_key:
            raise ValueError("No key selected")

        key = base64.b64decode(self.current_key)
        iv = os.urandom(8)

        # Convert text to bytes with specified encoding
        plaintext_bytes = plaintext.encode(encoding)

        # Add padding
        padded_data = pad(plaintext_bytes, DES3.block_size)

        # Encrypt
        cipher = DES3.new(key, DES3.MODE_CBC, iv)
        ciphertext = cipher.encrypt(padded_data)

        # Combine IV and ciphertext
        result = base64.b64encode(iv + ciphertext).decode("utf-8")
        return result

    def tripledes_decrypt(self, ciphertext, encoding="utf-8"):
        """Decrypt using TripleDES"""
        if not self.current_key:
            raise ValueError("No key selected")

        key = base64.b64decode(self.current_key)
        data = base64.b64decode(ciphertext)
        iv = data[:8]
        ciphertext_bytes = data[8:]

        # Decrypt
        cipher = DES3.new(key, DES3.MODE_CBC, iv)
        decrypted_padded = cipher.decrypt(ciphertext_bytes)

        # Remove padding
        decrypted = unpad(decrypted_padded, DES3.block_size)

        # Convert bytes to string with specified encoding
        return decrypted.decode(encoding)

    def encrypt(self, plaintext, encoding="utf-8"):
        """Encrypt using current algorithm"""
        if self.current_algorithm == "AES":
            return self.aes_encrypt(plaintext, encoding)
        elif self.current_algorithm == "TripleDES":
            return self.tripledes_encrypt(plaintext, encoding)
        else:
            raise ValueError("No algorithm selected")

    def decrypt(self, ciphertext, encoding="utf-8"):
        """Decrypt using current algorithm"""
        if self.current_algorithm == "AES":
            return self.aes_decrypt(ciphertext, encoding)
        elif self.current_algorithm == "TripleDES":
            return self.tripledes_decrypt(ciphertext, encoding)
        else:
            raise ValueError("No algorithm selected")


class CryptoApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Crypto Tool - AES & TripleDES")
        self.root.geometry("800x700")

        self.crypto = CryptoManager()
        self.current_encoding = "utf-8"

        self.setup_ui()

    def setup_ui(self):
        # Algorithm selection frame
        algo_frame = tk.LabelFrame(
            self.root, text="Algorithm Selection", padx=5, pady=5
        )
        algo_frame.pack(fill="x", padx=5, pady=5)

        self.algo_var = tk.StringVar(value="AES")
        tk.Radiobutton(
            algo_frame,
            text="AES (256-bit)",
            variable=self.algo_var,
            value="AES",
            command=self.change_algorithm,
        ).pack(side="left", padx=5)
        tk.Radiobutton(
            algo_frame,
            text="TripleDES (168-bit)",
            variable=self.algo_var,
            value="TripleDES",
            command=self.change_algorithm,
        ).pack(side="left", padx=5)

        # Key management frame
        key_frame = tk.LabelFrame(self.root, text="Key Management", padx=5, pady=5)
        key_frame.pack(fill="x", padx=5, pady=5)

        tk.Button(key_frame, text="Generate New Key", command=self.generate_key).pack(
            side="left", padx=5
        )
        tk.Button(key_frame, text="Save Current Key", command=self.save_key).pack(
            side="left", padx=5
        )

        # Key selection
        key_select_frame = tk.Frame(key_frame)
        key_select_frame.pack(side="left", padx=10)

        tk.Label(key_select_frame, text="Load Key:").pack(side="left")
        self.key_combo = tk.ttk.Combobox(key_select_frame, state="readonly", width=20)
        self.key_combo.pack(side="left", padx=5)
        tk.Button(key_select_frame, text="Load", command=self.load_key).pack(
            side="left", padx=2
        )
        self.refresh_key_list()

        # Encoding selection
        encoding_frame = tk.LabelFrame(self.root, text="Text Encoding", padx=5, pady=5)
        encoding_frame.pack(fill="x", padx=5, pady=5)

        self.encoding_var = tk.StringVar(value="utf-8")
        tk.Radiobutton(
            encoding_frame,
            text="UTF-8",
            variable=self.encoding_var,
            value="utf-8",
            command=self.change_encoding,
        ).pack(side="left", padx=5)
        tk.Radiobutton(
            encoding_frame,
            text="Windows-1251 (Cyrillic)",
            variable=self.encoding_var,
            value="windows-1251",
            command=self.change_encoding,
        ).pack(side="left", padx=5)
        tk.Radiobutton(
            encoding_frame,
            text="KOI8-R",
            variable=self.encoding_var,
            value="koi8-r",
            command=self.change_encoding,
        ).pack(side="left", padx=5)

        # Input/Output frames
        input_frame = tk.LabelFrame(self.root, text="Input", padx=5, pady=5)
        input_frame.pack(fill="both", expand=True, padx=5, pady=5)

        self.input_text = scrolledtext.ScrolledText(input_frame, height=8)
        self.input_text.pack(fill="both", expand=True)

        input_buttons = tk.Frame(input_frame)
        input_buttons.pack(fill="x", pady=5)
        tk.Button(
            input_buttons, text="Load from File", command=self.load_from_file
        ).pack(side="left", padx=5)
        tk.Button(
            input_buttons,
            text="Clear",
            command=lambda: self.input_text.delete(1.0, tk.END),
        ).pack(side="left", padx=5)

        # Operation buttons
        op_frame = tk.Frame(self.root)
        op_frame.pack(fill="x", padx=5, pady=5)

        tk.Button(
            op_frame,
            text="Encrypt",
            command=self.encrypt_text,
            bg="lightblue",
            font=("Arial", 10, "bold"),
        ).pack(side="left", padx=5, expand=True, fill="x")
        tk.Button(
            op_frame,
            text="Decrypt",
            command=self.decrypt_text,
            bg="lightgreen",
            font=("Arial", 10, "bold"),
        ).pack(side="left", padx=5, expand=True, fill="x")

        # Output frame
        output_frame = tk.LabelFrame(self.root, text="Output", padx=5, pady=5)
        output_frame.pack(fill="both", expand=True, padx=5, pady=5)

        self.output_text = scrolledtext.ScrolledText(output_frame, height=8)
        self.output_text.pack(fill="both", expand=True)

        output_buttons = tk.Frame(output_frame)
        output_buttons.pack(fill="x", pady=5)
        tk.Button(output_buttons, text="Save to File", command=self.save_to_file).pack(
            side="left", padx=5
        )
        tk.Button(
            output_buttons, text="Copy to Input", command=self.copy_to_input
        ).pack(side="left", padx=5)

        # Status bar
        self.status_bar = tk.Label(
            self.root, text="Ready", relief=tk.SUNKEN, anchor=tk.W
        )
        self.status_bar.pack(fill="x", padx=5, pady=2)

    def change_algorithm(self):
        self.crypto.current_algorithm = self.algo_var.get()
        self.update_status(f"Algorithm changed to {self.crypto.current_algorithm}")

    def change_encoding(self):
        self.current_encoding = self.encoding_var.get()
        self.update_status(f"Encoding changed to {self.current_encoding}")

    def generate_key(self):
        algo = self.algo_var.get()
        key = self.crypto.generate_key(algo)
        self.update_status(f"New {algo} key generated: {key[:20]}...")
        messagebox.showinfo(
            "Key Generated", f"New {algo} key has been generated.\nKey (base64): {key}"
        )

    def save_key(self):
        session_name = tk.simpledialog.askstring(
            "Save Key", "Enter session name for this key:"
        )
        if session_name:
            if self.crypto.save_current_key(session_name):
                self.refresh_key_list()
                self.update_status(f"Key saved as '{session_name}'")
                messagebox.showinfo("Success", f"Key saved as '{session_name}'")
            else:
                messagebox.showerror("Error", "No key to save")

    def load_key(self):
        session_name = self.key_combo.get()
        if session_name:
            if self.crypto.load_key(session_name):
                self.algo_var.set(self.crypto.current_algorithm)
                self.update_status(
                    f"Loaded key from '{session_name}' ({self.crypto.current_algorithm})"
                )
                messagebox.showinfo("Success", f"Key loaded from '{session_name}'")
            else:
                messagebox.showerror("Error", "Failed to load key")

    def refresh_key_list(self):
        sessions = self.crypto.get_saved_sessions()
        self.key_combo["values"] = sessions
        if sessions:
            self.key_combo.set(sessions[0])

    def load_from_file(self):
        filename = filedialog.askopenfilename(title="Select file to load")
        if filename:
            try:
                with open(filename, "r", encoding=self.current_encoding) as f:
                    content = f.read()
                self.input_text.delete(1.0, tk.END)
                self.input_text.insert(1.0, content)
                self.update_status(f"Loaded from {filename}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load file: {str(e)}")

    def save_to_file(self):
        content = self.output_text.get(1.0, tk.END).strip()
        if content:
            filename = filedialog.asksaveasfilename(
                title="Save output to file", defaultextension=".txt"
            )
            if filename:
                try:
                    with open(filename, "w", encoding=self.current_encoding) as f:
                        f.write(content)
                    self.update_status(f"Saved to {filename}")
                except Exception as e:
                    messagebox.showerror("Error", f"Failed to save file: {str(e)}")
        else:
            messagebox.showwarning("Warning", "No output to save")

    def copy_to_input(self):
        content = self.output_text.get(1.0, tk.END).strip()
        if content:
            self.input_text.delete(1.0, tk.END)
            self.input_text.insert(1.0, content)
            self.update_status("Copied output to input")

    def encrypt_text(self):
        if not self.crypto.current_key:
            messagebox.showwarning("Warning", "Please generate or load a key first")
            return

        plaintext = self.input_text.get(1.0, tk.END).strip()
        if not plaintext:
            messagebox.showwarning("Warning", "No input text to encrypt")
            return

        try:
            ciphertext = self.crypto.encrypt(plaintext, self.current_encoding)
            self.output_text.delete(1.0, tk.END)
            self.output_text.insert(1.0, ciphertext)
            self.update_status("Text encrypted successfully")
        except Exception as e:
            messagebox.showerror("Error", f"Encryption failed: {str(e)}")

    def decrypt_text(self):
        if not self.crypto.current_key:
            messagebox.showwarning("Warning", "Please generate or load a key first")
            return

        ciphertext = self.input_text.get(1.0, tk.END).strip()
        if not ciphertext:
            messagebox.showwarning("Warning", "No input text to decrypt")
            return

        try:
            plaintext = self.crypto.decrypt(ciphertext, self.current_encoding)
            self.output_text.delete(1.0, tk.END)
            self.output_text.insert(1.0, plaintext)
            self.update_status("Text decrypted successfully")
        except Exception as e:
            messagebox.showerror("Error", f"Decryption failed: {str(e)}")

    def update_status(self, message):
        self.status_bar.config(text=message)
        self.root.after(3000, lambda: self.status_bar.config(text="Ready"))


def main():
    try:
        import tkinter.ttk as ttk

        root = tk.Tk()
        app = CryptoApp(root)
        root.mainloop()
    except ImportError as e:
        print(
            "Required modules not found. Please install cryptography and pycryptodome:"
        )
        print("pip install cryptography pycryptodome")
        print(f"Error: {e}")


if __name__ == "__main__":
    main()
