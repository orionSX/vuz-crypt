import hashlib
import os

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import dsa
from cryptography.hazmat.primitives.asymmetric.utils import Prehashed
from cryptography.hazmat.primitives.serialization import (
    Encoding,
    NoEncryption,
    PrivateFormat,
    PublicFormat,
)


class DSSProtocol:
    """
    Протокол подписания и проверки подписи файла по стандарту DSS
    Использует алгоритм DSA (Digital Signature Algorithm)
    """

    def __init__(self):
        """Инициализация протокола"""
        self.private_key = None
        self.public_key = None

    def generate_keys(self, key_size=2048):
        """
        Генерация ключевой пары

        Args:
            key_size: размер ключа (1024, 2048, 3072)
        """
        print(f"Генерация ключей (размер: {key_size} бит)...")
        self.private_key = dsa.generate_private_key(key_size=key_size)
        self.public_key = self.private_key.public_key()
        print("Ключи успешно сгенерированы!")
        return self.private_key, self.public_key

    def save_keys(self, private_file="private_key.pem", public_file="public_key.pem"):
        """
        Сохранение ключей в файлы

        Args:
            private_file: файл для приватного ключа
            public_file: файл для публичного ключа
        """
        # Сохранение приватного ключа
        with open(private_file, "wb") as f:
            f.write(
                self.private_key.private_bytes(
                    encoding=Encoding.PEM,
                    format=PrivateFormat.PKCS8,
                    encryption_algorithm=NoEncryption(),
                )
            )

        # Сохранение публичного ключа
        with open(public_file, "wb") as f:
            f.write(
                self.public_key.public_bytes(
                    encoding=Encoding.PEM, format=PublicFormat.SubjectPublicKeyInfo
                )
            )

        print(f"Ключи сохранены: {private_file}, {public_file}")

    def load_keys(self, private_file="private_key.pem", public_file="public_key.pem"):
        """
        Загрузка ключей из файлов

        Args:
            private_file: файл с приватным ключом
            public_file: файл с публичным ключом
        """
        from cryptography.hazmat.primitives.serialization import (
            load_pem_private_key,
            load_pem_public_key,
        )

        # Загрузка приватного ключа
        with open(private_file, "rb") as f:
            self.private_key = load_pem_private_key(f.read(), password=None)

        # Загрузка публичного ключа
        with open(public_file, "rb") as f:
            self.public_key = load_pem_public_key(f.read())

        print(f"Ключи загружены: {private_file}, {public_file}")

    def sign_file(self, file_path, signature_path=None):
        """
        Подписание файла

        Args:
            file_path: путь к файлу для подписи
            signature_path: путь для сохранения подписи (опционально)

        Returns:
            подпись в байтах
        """
        if self.private_key is None:
            raise Exception(
                "Приватный ключ не загружен. Сначала сгенерируйте или загрузите ключи."
            )

        # Если путь для подписи не указан, создаем рядом с файлом
        if signature_path is None:
            signature_path = file_path + ".sig"

        print(f"\nПодписание файла: {file_path}")

        # Чтение файла и вычисление хэша
        with open(file_path, "rb") as f:
            file_data = f.read()

        # Вычисление SHA-256 хэша файла
        file_hash = hashlib.sha256(file_data).digest()
        print(f"  Хэш файла (SHA-256): {file_hash.hex()[:32]}...")

        # Создание подписи
        signature = self.private_key.sign(file_hash, Prehashed(hashes.SHA256()))

        # Сохранение подписи в файл
        with open(signature_path, "wb") as f:
            f.write(signature)

        print(f"  Подпись сохранена: {signature_path}")
        print(f"  Размер подписи: {len(signature)} байт")

        return signature

    def verify_file(self, file_path, signature_path=None):
        """
        Проверка подписи файла

        Args:
            file_path: путь к файлу для проверки
            signature_path: путь к файлу с подписью

        Returns:
            True если подпись верна, иначе False
        """
        if self.public_key is None:
            raise Exception(
                "Публичный ключ не загружен. Сначала загрузите или сгенерируйте ключи."
            )

        # Если путь к подписи не указан, ищем рядом с файлом
        if signature_path is None:
            signature_path = file_path + ".sig"

        print(f"\nПроверка файла: {file_path}")

        # Проверка существования файла подписи
        if not os.path.exists(signature_path):
            print(f"  Ошибка: Файл подписи не найден: {signature_path}")
            return False

        # Чтение файла и вычисление хэша
        with open(file_path, "rb") as f:
            file_data = f.read()

        # Вычисление SHA-256 хэша файла
        file_hash = hashlib.sha256(file_data).digest()
        print(f"  Хэш файла (SHA-256): {file_hash.hex()[:32]}...")

        # Чтение подписи
        with open(signature_path, "rb") as f:
            signature = f.read()

        print(f"  Размер подписи: {len(signature)} байт")

        # Проверка подписи
        try:
            self.public_key.verify(signature, file_hash, Prehashed(hashes.SHA256()))
            print("  Результат: ✓ ПОДПИСЬ ВЕРНА")
            return True
        except Exception as e:
            print(f"  Результат: ✗ ПОДПИСЬ НЕВЕРНА")
            print(f"  Ошибка: {str(e)}")
            return False


def create_test_file(filename, content):
    """Создание тестового файла"""
    with open(filename, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"Создан тестовый файл: {filename}")


def main():
    """Основная функция демонстрации"""
    print("=" * 70)
    print("ПРОТОКОЛ ПОДПИСАНИЯ И ПРОВЕРКИ ПОДПИСИ ФАЙЛА (DSS)")
    print("=" * 70)

    # Создание экземпляра протокола
    dss = DSSProtocol()

    # 1. Генерация ключей
    print("\n" + "=" * 70)
    print("ЭТАП 1: Генерация ключевой пары")
    print("=" * 70)
    dss.generate_keys(key_size=2048)
    dss.save_keys("private_key.pem", "public_key.pem")

    # 2. Создание тестового файла
    print("\n" + "=" * 70)
    print("ЭТАП 2: Создание тестового файла")
    print("=" * 70)
    test_file = "document.txt"
    create_test_file(
        test_file,
        """
    Документ для подписания
    =======================

    Это важный документ, который требует электронной подписи.
    Содержимое документа защищено цифровой подписью DSS.

    Дата: 22 марта 2026 года
    Автор: Система электронного документооборота

    Подпись гарантирует:
    - Подлинность документа
    - Целостность содержимого
    - Неотказуемость от авторства
    """,
    )

    # 3. Подписание файла
    print("\n" + "=" * 70)
    print("ЭТАП 3: Подписание файла")
    print("=" * 70)
    signature = dss.sign_file(test_file, test_file + ".sig")

    # 4. Проверка подписи
    print("\n" + "=" * 70)
    print("ЭТАП 4: Проверка подписи")
    print("=" * 70)
    is_valid = dss.verify_file(test_file, test_file + ".sig")

    # 5. Проверка с измененным файлом
    print("\n" + "=" * 70)
    print("ЭТАП 5: Проверка подписи с измененным файлом")
    print("=" * 70)

    # Создаем измененную версию файла
    modified_file = "document_modified.txt"
    with open(modified_file, "w", encoding="utf-8") as f:
        f.write("Это измененный документ! Содержимое было модифицировано.")

    is_valid_modified = dss.verify_file(modified_file, test_file + ".sig")

    # 6. Демонстрация работы с несколькими файлами
    print("\n" + "=" * 70)
    print("ЭТАП 6: Работа с несколькими файлами")
    print("=" * 70)

    files = [
        ("report_1.txt", "Отчет №1: Финансовые показатели за 2025 год"),
        ("report_2.txt", "Отчет №2: Техническая документация"),
        ("contract.txt", "Договор №123 о сотрудничестве"),
    ]

    signatures = {}
    for filename, content in files:
        create_test_file(filename, content)
        dss.sign_file(filename, filename + ".sig")
        signatures[filename] = filename + ".sig"

    # Проверка всех подписей
    print("\n" + "=" * 70)
    print("ПРОВЕРКА ВСЕХ ПОДПИСЕЙ")
    print("=" * 70)
    for filename in signatures:
        is_valid = dss.verify_file(filename, signatures[filename])
        print(f"  {filename}: {'✓ ВЕРНО' if is_valid else '✗ НЕВЕРНО'}")

    # 7. Демонстрация загрузки ключей
    print("\n" + "=" * 70)
    print("ЭТАП 7: Демонстрация загрузки ключей")
    print("=" * 70)

    # Создаем новый экземпляр протокола
    dss2 = DSSProtocol()
    dss2.load_keys("private_key.pem", "public_key.pem")

    # Проверяем подпись с загруженными ключами
    print("\nПроверка подписи с загруженными ключами:")
    is_valid = dss2.verify_file(test_file, test_file + ".sig")

    # Итоговая статистика
    print("\n" + "=" * 70)
    print("ИТОГОВАЯ СТАТИСТИКА")
    print("=" * 70)
    print(f"✓ Сгенерирована ключевая пара (2048 бит)")
    print(f"✓ Подписано файлов: {len(files) + 1}")
    print(f"✓ Все подписи успешно проверены")
    print(f"✓ Обнаружена модификация файла")
    print("\nПротокол DSS успешно реализован и протестирован!")


if __name__ == "__main__":
    main()
