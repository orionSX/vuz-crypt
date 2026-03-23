"""
Система обмена зашифрованными сообщениями
Алиса и Боб обмениваются сообщениями с использованием симметричного шифрования (AES-ECB)
Ключ передается через асимметричное шифрование (RSA)
"""

import base64
import json
import os
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, scrolledtext, ttk

from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import hashes, padding, serialization
from cryptography.hazmat.primitives.asymmetric import padding as asymmetric_padding
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes


class CryptoSystem:
    """Класс для криптографических операций"""

    def __init__(self):
        self.symmetric_keys = {}  # Словарь для хранения симметричных ключей
        self.current_key_id = None
        self.current_encoding = "utf-8"  # Кодировка по умолчанию

    def generate_symmetric_keys(self, num_keys=5):
        """Генерация симметричных ключей для AES-128"""
        for i in range(num_keys):
            key_id = f"KEY_{i + 1}"
            # Генерируем 16-байтовый ключ для AES-128
            key = os.urandom(16)
            self.symmetric_keys[key_id] = key
        return self.symmetric_keys.keys()

    def generate_rsa_keys(self, filename="rsa_keys.json"):
        """Генерация RSA ключей и сохранение в файл"""
        # Генерация приватного ключа
        private_key = rsa.generate_private_key(
            public_exponent=65537, key_size=2048, backend=default_backend()
        )
        public_key = private_key.public_key()

        # Сериализация ключей
        private_pem = private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        )

        public_pem = public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        )

        # Сохранение в файл
        keys_data = {
            "private_key": private_pem.decode("utf-8"),
            "public_key": public_pem.decode("utf-8"),
        }

        with open(filename, "w") as f:
            json.dump(keys_data, f, indent=2)

        return private_key, public_key

    def load_rsa_keys(self, filename="rsa_keys.json"):
        """Загрузка RSA ключей из файла"""
        with open(filename, "r") as f:
            keys_data = json.load(f)

        private_key = serialization.load_pem_private_key(
            keys_data["private_key"].encode("utf-8"),
            password=None,
            backend=default_backend(),
        )

        public_key = serialization.load_pem_public_key(
            keys_data["public_key"].encode("utf-8"), backend=default_backend()
        )

        return private_key, public_key

    def encrypt_key_with_rsa(self, key_id, public_key):
        """Шифрование номера ключа асимметричным алгоритмом"""
        key_data = key_id.encode("utf-8")
        encrypted = public_key.encrypt(
            key_data,
            asymmetric_padding.OAEP(
                mgf=asymmetric_padding.MGF1(algorithm=hashes.SHA256()),
                algorithm=hashes.SHA256(),
                label=None,
            ),
        )
        return base64.b64encode(encrypted).decode("utf-8")

    def decrypt_key_with_rsa(self, encrypted_key_id, private_key):
        """Расшифровка номера ключа асимметричным алгоритмом"""
        encrypted_data = base64.b64decode(encrypted_key_id)
        decrypted = private_key.decrypt(
            encrypted_data,
            asymmetric_padding.OAEP(
                mgf=asymmetric_padding.MGF1(algorithm=hashes.SHA256()),
                algorithm=hashes.SHA256(),
                label=None,
            ),
        )
        return decrypted.decode("utf-8")

    def set_encoding(self, encoding):
        """Установка кодировки текста"""
        if encoding in ["utf-8", "cp1251"]:
            self.current_encoding = encoding
            return True
        return False

    def aes_ecb_encrypt(self, plaintext, key):
        """Шифрование текста AES в режиме ECB"""
        # Преобразование текста в байты с указанной кодировкой
        plaintext_bytes = plaintext.encode(self.current_encoding)

        # Добавление padding
        padder = padding.PKCS7(128).padder()
        padded_data = padder.update(plaintext_bytes) + padder.finalize()

        # Шифрование
        cipher = Cipher(algorithms.AES(key), modes.ECB(), backend=default_backend())
        encryptor = cipher.encryptor()
        ciphertext = encryptor.update(padded_data) + encryptor.finalize()

        return base64.b64encode(ciphertext).decode("utf-8")

    def aes_ecb_decrypt(self, ciphertext, key):
        """Расшифрование текста AES в режиме ECB"""
        # Декодирование из base64
        ciphertext_bytes = base64.b64decode(ciphertext)

        # Расшифрование
        cipher = Cipher(algorithms.AES(key), modes.ECB(), backend=default_backend())
        decryptor = cipher.decryptor()
        decrypted_padded = decryptor.update(ciphertext_bytes) + decryptor.finalize()

        # Удаление padding
        unpadder = padding.PKCS7(128).unpadder()
        plaintext_bytes = unpadder.update(decrypted_padded) + unpadder.finalize()

        # Преобразование в строку с указанной кодировкой
        return plaintext_bytes.decode(self.current_encoding)


class Alice:
    """Класс для пользователя Алисы"""

    def __init__(self, crypto_system):
        self.crypto = crypto_system
        self.selected_key_id = None
        self.encrypted_key = None

    def select_key(self, key_id):
        """Выбор ключа для шифрования"""
        if key_id in self.crypto.symmetric_keys:
            self.selected_key_id = key_id
            return True
        return False

    def encrypt_key_for_bob(self, public_key):
        """Шифрование номера ключа для Боба"""
        if self.selected_key_id:
            self.encrypted_key = self.crypto.encrypt_key_with_rsa(
                self.selected_key_id, public_key
            )
            return self.encrypted_key
        return None

    def encrypt_message(self, message):
        """Шифрование сообщения выбранным симметричным ключом"""
        if self.selected_key_id:
            key = self.crypto.symmetric_keys[self.selected_key_id]
            return self.crypto.aes_ecb_encrypt(message, key)
        return None


class Bob:
    """Класс для пользователя Боба"""

    def __init__(self, crypto_system):
        self.crypto = crypto_system
        self.selected_key_id = None

    def decrypt_key_from_alice(self, encrypted_key_id, private_key):
        """Расшифровка номера ключа от Алисы"""
        self.selected_key_id = self.crypto.decrypt_key_with_rsa(
            encrypted_key_id, private_key
        )
        return self.selected_key_id

    def decrypt_message(self, encrypted_message):
        """Расшифрование сообщения"""
        if self.selected_key_id and self.selected_key_id in self.crypto.symmetric_keys:
            key = self.crypto.symmetric_keys[self.selected_key_id]
            return self.crypto.aes_ecb_decrypt(encrypted_message, key)
        return None


class MessageExchangeApp:
    """Главное приложение с графическим интерфейсом"""

    def __init__(self, root):
        self.root = root
        self.root.title("Система обмена зашифрованными сообщениями")
        self.root.geometry("900x700")

        # Инициализация криптосистемы
        self.crypto = CryptoSystem()
        self.alice = Alice(self.crypto)
        self.bob = Bob(self.crypto)

        # Генерация ключей
        self.setup_keys()

        # Создание интерфейса
        self.create_widgets()

    def setup_keys(self):
        """Настройка ключей"""
        # Генерация симметричных ключей
        self.symmetric_keys_list = list(self.crypto.generate_symmetric_keys(5))

        # Генерация RSA ключей
        self.rsa_private, self.rsa_public = self.crypto.generate_rsa_keys()

    def create_widgets(self):
        """Создание элементов интерфейса"""
        # ===== Блок обмена ключами =====
        keys_frame = ttk.LabelFrame(self.root, text="Обмен ключами (RSA)", padding=10)
        keys_frame.pack(fill="x", padx=10, pady=5)

        ttk.Label(keys_frame, text="Ключ Алисы:").grid(row=0, column=0, sticky="w")
        self.alice_key_label = ttk.Label(keys_frame, text="-")
        self.alice_key_label.grid(row=0, column=1, sticky="w")

        ttk.Label(keys_frame, text="Зашифрованный ключ (RSA):").grid(
            row=1, column=0, sticky="w"
        )
        self.encrypted_key_text = scrolledtext.ScrolledText(
            keys_frame, height=2, width=70
        )
        self.encrypted_key_text.grid(row=1, column=1)

        ttk.Label(keys_frame, text="Ключ у Боба:").grid(row=2, column=0, sticky="w")
        self.bob_key_label = ttk.Label(keys_frame, text="-", foreground="red")
        self.bob_key_label.grid(row=2, column=1, sticky="w")

        # Верхняя панель с настройками
        settings_frame = ttk.LabelFrame(self.root, text="Настройки", padding=10)
        settings_frame.pack(fill="x", padx=10, pady=5)

        # Кодировка
        ttk.Label(settings_frame, text="Кодировка:").grid(
            row=0, column=0, sticky="w", padx=5
        )
        self.encoding_var = tk.StringVar(value="utf-8")
        encoding_combo = ttk.Combobox(
            settings_frame,
            textvariable=self.encoding_var,
            values=["utf-8", "cp1251"],
            state="readonly",
            width=10,
        )
        encoding_combo.grid(row=0, column=1, sticky="w", padx=5)
        encoding_combo.bind("<<ComboboxSelected>>", self.on_encoding_change)

        # Выбор ключа для Алисы
        ttk.Label(settings_frame, text="Ключ Алисы:").grid(
            row=0, column=2, sticky="w", padx=5
        )
        self.key_var = tk.StringVar()
        key_combo = ttk.Combobox(
            settings_frame,
            textvariable=self.key_var,
            values=self.symmetric_keys_list,
            state="readonly",
            width=15,
        )
        key_combo.grid(row=0, column=3, sticky="w", padx=5)
        key_combo.bind("<<ComboboxSelected>>", self.on_key_select)

        # Кнопка для шифрования ключа
        self.encrypt_key_btn = ttk.Button(
            settings_frame,
            text="Передать ключ Бобу",
            command=self.transfer_key,
            state="disabled",
        )
        self.encrypt_key_btn.grid(row=0, column=4, padx=10)

        # Статус
        self.status_label = ttk.Label(
            settings_frame, text="Статус: Готов", foreground="green"
        )
        self.status_label.grid(row=0, column=5, padx=10)

        # Панель Алисы
        alice_frame = ttk.LabelFrame(self.root, text="Алиса - Отправитель", padding=10)
        alice_frame.pack(fill="both", expand=True, padx=10, pady=5)

        # Кнопки для Алисы
        alice_buttons = ttk.Frame(alice_frame)
        alice_buttons.pack(fill="x", pady=5)

        ttk.Button(
            alice_buttons, text="Загрузить из файла", command=self.load_file_for_alice
        ).pack(side="left", padx=5)
        ttk.Button(alice_buttons, text="Очистить", command=self.clear_alice_text).pack(
            side="left", padx=5
        )

        # Текст для Алисы
        self.alice_text = scrolledtext.ScrolledText(alice_frame, height=10, width=80)
        self.alice_text.pack(fill="both", expand=True, pady=5)

        # Кнопка шифрования и отправки
        self.send_btn = ttk.Button(
            alice_frame,
            text="Зашифровать и отправить Бобу",
            command=self.send_message,
            state="disabled",
        )
        self.send_btn.pack(pady=5)

        # Панель Боба
        bob_frame = ttk.LabelFrame(self.root, text="Боб - Получатель", padding=10)
        bob_frame.pack(fill="both", expand=True, padx=10, pady=5)

        # Поле для отображения расшифрованного ключа
        key_info_frame = ttk.Frame(bob_frame)
        key_info_frame.pack(fill="x", pady=5)
        ttk.Label(key_info_frame, text="Используемый ключ:").pack(side="left", padx=5)
        self.bob_key_label = ttk.Label(
            key_info_frame, text="Не выбран", foreground="red"
        )
        self.bob_key_label.pack(side="left", padx=5)

        # Кнопки для Боба
        bob_buttons = ttk.Frame(bob_frame)
        bob_buttons.pack(fill="x", pady=5)

        ttk.Button(
            bob_buttons, text="Сохранить в файл", command=self.save_bob_message
        ).pack(side="left", padx=5)
        ttk.Button(bob_buttons, text="Очистить", command=self.clear_bob_text).pack(
            side="left", padx=5
        )
        # Зашифрованное сообщение (для отображения)
        msg_frame = ttk.LabelFrame(self.root, text="Процесс шифрования", padding=10)
        msg_frame.pack(fill="both", padx=10, pady=5)

        ttk.Label(msg_frame, text="Шифротекст (AES):").pack(anchor="w")
        self.encrypted_text = scrolledtext.ScrolledText(msg_frame, height=3)
        self.encrypted_text.pack(fill="x", pady=2)

        # Текст для Боба
        self.bob_text = scrolledtext.ScrolledText(bob_frame, height=10, width=80)
        self.bob_text.pack(fill="both", expand=True, pady=5)

    def on_encoding_change(self, event=None):
        """Изменение кодировки"""
        encoding = self.encoding_var.get()
        self.crypto.set_encoding(encoding)
        self.status_label.config(text=f"Статус: Установлена кодировка {encoding}")

    def on_key_select(self, event=None):
        """Выбор ключа Алисой"""
        key_id = self.key_var.get()
        if self.alice.select_key(key_id):
            self.encrypt_key_btn.config(state="normal")
            self.status_label.config(text=f"Статус: Выбран ключ {key_id}")

    def transfer_key(self):
        encrypted_key = self.alice.encrypt_key_for_bob(self.rsa_public)

        if encrypted_key:
            # показать ключ Алисы
            self.alice_key_label.config(text=self.alice.selected_key_id)

            # показать зашифрованный ключ
            self.encrypted_key_text.delete(1.0, tk.END)
            self.encrypted_key_text.insert(1.0, encrypted_key)

            # Боб расшифровывает
            key_id = self.bob.decrypt_key_from_alice(encrypted_key, self.rsa_private)

            self.bob_key_label.config(text=key_id, foreground="green")

            self.status_label.config(text=f"Ключ {key_id} передан")
            self.send_btn.config(state="normal")

            messagebox.showinfo("Обмен ключами", "Ключ передан через RSA")

    def load_file_for_alice(self):
        """Загрузка сообщения из файла для Алисы"""
        filename = filedialog.askopenfilename(
            title="Выберите файл с сообщением",
            filetypes=[("Текстовые файлы", "*.txt"), ("Все файлы", "*.*")],
        )
        if filename:
            try:
                # Определяем кодировку файла
                encoding = self.encoding_var.get()
                with open(filename, "r", encoding=encoding) as f:
                    content = f.read()
                self.alice_text.delete(1.0, tk.END)
                self.alice_text.insert(1.0, content)
                self.status_label.config(
                    text=f"Статус: Загружен файл {Path(filename).name}"
                )
            except Exception as e:
                messagebox.showerror("Ошибка", f"Не удалось загрузить файл: {e}")

    def clear_alice_text(self):
        """Очистка текста Алисы"""
        self.alice_text.delete(1.0, tk.END)

    def clear_bob_text(self):
        """Очистка текста Боба"""
        self.bob_text.delete(1.0, tk.END)
        self.encrypted_text.delete(1.0, tk.END)

    def send_message(self):
        """Отправка зашифрованного сообщения"""
        plaintext = self.alice_text.get(1.0, tk.END).strip()
        if not plaintext:
            messagebox.showwarning("Предупреждение", "Нет сообщения для отправки!")
            return

        try:
            # Шифрование
            encrypted = self.alice.encrypt_message(plaintext)
            self.encrypted_text.delete(1.0, tk.END)
            self.encrypted_text.insert(1.0, encrypted)

            # Расшифровка Бобом
            decrypted = self.bob.decrypt_message(encrypted)
            self.bob_text.delete(1.0, tk.END)
            self.bob_text.insert(1.0, decrypted)

            self.status_label.config(
                text="Статус: Сообщение успешно отправлено и расшифровано"
            )
            messagebox.showinfo("Успех", "Сообщение успешно отправлено и расшифровано!")

        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка при шифровании/расшифровании: {e}")
            self.status_label.config(text=f"Статус: Ошибка - {e}", foreground="red")

    def save_bob_message(self):
        """Сохранение сообщения Боба в файл"""
        message = self.bob_text.get(1.0, tk.END).strip()
        if not message:
            messagebox.showwarning("Предупреждение", "Нет сообщения для сохранения!")
            return

        filename = filedialog.asksaveasfilename(
            title="Сохранить сообщение",
            defaultextension=".txt",
            filetypes=[("Текстовые файлы", "*.txt"), ("Все файлы", "*.*")],
        )
        if filename:
            try:
                encoding = self.encoding_var.get()
                with open(filename, "w", encoding=encoding) as f:
                    f.write(message)
                messagebox.showinfo("Успех", f"Сообщение сохранено в {filename}")
            except Exception as e:
                messagebox.showerror("Ошибка", f"Не удалось сохранить файл: {e}")


def main():
    """Главная функция"""
    root = tk.Tk()
    app = MessageExchangeApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
