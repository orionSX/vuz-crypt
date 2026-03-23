import hashlib
import math
import random
from dataclasses import dataclass
from typing import Optional, Tuple


@dataclass
class Point:
    """Точка на эллиптической кривой"""

    x: int
    y: int

    def __eq__(self, other):
        if not isinstance(other, Point):
            return False
        return self.x == other.x and self.y == other.y

    def __str__(self):
        return f"({self.x}, {self.y})"


class GOST34102018:
    """
    Реализация алгоритма ГОСТ Р 34.10-2018
    Используется эллиптическая кривая, заданная параметрами:
    y^2 = x^3 + a*x + b (mod p)
    """

    def __init__(self, p: int, a: int, b: int, q: int, x_g: int, y_g: int):
        """
        Инициализация параметров кривой

        Args:
            p: модуль кривой
            a, b: коэффициенты кривой
            q: порядок базовой точки
            x_g, y_g: координаты базовой точки G
        """
        self.p = p
        self.a = a
        self.b = b
        self.q = q
        self.G = Point(x_g, y_g)

    def mod_inverse(self, a: int, m: int) -> int:
        """Нахождение обратного элемента по модулю m"""

        # Расширенный алгоритм Евклида
        def egcd(a, b):
            if a == 0:
                return (b, 0, 1)
            else:
                g, y, x = egcd(b % a, a)
                return (g, x - (b // a) * y, y)

        g, x, _ = egcd(a, m)
        if g != 1:
            raise ValueError("Обратный элемент не существует")
        return x % m

    def point_add(self, P: Point, Q: Point) -> Point:
        """
        Сложение двух точек на эллиптической кривой
        """
        if P == Q:
            return self.point_double(P)

        # Если одна из точек - бесконечность (0, 0) - особый случай
        if P.x == 0 and P.y == 0:
            return Q
        if Q.x == 0 and Q.y == 0:
            return P

        # λ = (y2 - y1) / (x2 - x1) mod p
        numerator = (Q.y - P.y) % self.p
        denominator = (Q.x - P.x) % self.p
        lambda_ = (numerator * self.mod_inverse(denominator, self.p)) % self.p

        # x3 = λ^2 - x1 - x2 mod p
        x3 = (lambda_ * lambda_ - P.x - Q.x) % self.p
        # y3 = λ*(x1 - x3) - y1 mod p
        y3 = (lambda_ * (P.x - x3) - P.y) % self.p

        return Point(x3, y3)

    def point_double(self, P: Point) -> Point:
        """
        Удвоение точки на эллиптической кривой
        """
        if P.x == 0 and P.y == 0:
            return P

        # λ = (3*x1^2 + a) / (2*y1) mod p
        numerator = (3 * P.x * P.x + self.a) % self.p
        denominator = (2 * P.y) % self.p
        lambda_ = (numerator * self.mod_inverse(denominator, self.p)) % self.p

        # x3 = λ^2 - 2*x1 mod p
        x3 = (lambda_ * lambda_ - 2 * P.x) % self.p
        # y3 = λ*(x1 - x3) - y1 mod p
        y3 = (lambda_ * (P.x - x3) - P.y) % self.p

        return Point(x3, y3)

    def scalar_mult(self, k: int, P: Point) -> Point:
        """
        Умножение точки на скаляр (двоичный метод)
        """
        result = Point(0, 0)  # Точка на бесконечности
        addend = P

        while k > 0:
            if k & 1:  # если младший бит = 1
                if result.x == 0 and result.y == 0:
                    result = addend
                else:
                    result = self.point_add(result, addend)
            addend = self.point_double(addend)
            k >>= 1

        return result

    def generate_keypair(self, d: Optional[int] = None) -> Tuple[int, Point]:
        """
        Генерация ключевой пары

        Args:
            d: секретный ключ (опционально)

        Returns:
            (секретный_ключ, открытый_ключ)
        """
        if d is None:
            # Генерация случайного секретного ключа в диапазоне [1, q-1]
            d = random.randint(1, self.q - 1)

        # Открытый ключ: Q = d * G
        Q = self.scalar_mult(d, self.G)

        return d, Q

    def hash_message(self, message: bytes) -> int:
        """
        Хэширование сообщения по ГОСТ Р 34.11-2018 (Streebog)
        В данном примере используем SHA-256 для упрощения

        В реальной реализации должен использоваться Streebog
        """
        # Для демонстрации используем SHA-256
        # В полной реализации нужно использовать ГОСТ Р 34.11-2018
        h = hashlib.sha256(message).digest()
        # Преобразуем хэш в целое число
        hash_int = int.from_bytes(h, byteorder="big")
        return hash_int % self.q

    def sign(self, message: bytes, d: int) -> Tuple[int, int]:
        """
        Создание подписи для сообщения

        Args:
            message: подписываемое сообщение
            d: секретный ключ

        Returns:
            (r, s) - компоненты подписи
        """
        # Шаг 1: Вычисление хэша сообщения
        e = self.hash_message(message)

        while True:
            # Шаг 2: Генерация случайного числа k
            k = random.randint(1, self.q - 1)

            # Шаг 3: Вычисление точки C = k * G
            C = self.scalar_mult(k, self.G)

            # Шаг 4: Вычисление r = x_C mod q
            r = C.x % self.q

            if r == 0:
                continue

            # Шаг 5: Вычисление s = (r*d + k*e) mod q
            s = (r * d + k * e) % self.q

            if s == 0:
                continue

            return (r, s)

    def verify(self, message: bytes, signature: Tuple[int, int], Q: Point) -> bool:
        """
        Проверка подписи

        Args:
            message: подписанное сообщение
            signature: (r, s) - компоненты подписи
            Q: открытый ключ

        Returns:
            True если подпись верна, иначе False
        """
        r, s = signature

        # Проверка параметров подписи
        if not (0 < r < self.q and 0 < s < self.q):
            return False

        # Шаг 1: Вычисление хэша сообщения
        e = self.hash_message(message)

        if e == 0:
            e = 1

        # Шаг 2: Вычисление v = e^(-1) mod q
        v = self.mod_inverse(e, self.q)

        # Шаг 3: Вычисление z1 = s * v mod q
        z1 = (s * v) % self.q

        # Шаг 4: Вычисление z2 = -r * v mod q
        z2 = (-r * v) % self.q

        # Шаг 5: Вычисление точки C = z1*G + z2*Q
        C1 = self.scalar_mult(z1, self.G)
        C2 = self.scalar_mult(z2, Q)
        C = self.point_add(C1, C2)

        # Шаг 6: Вычисление R = x_C mod q
        R = C.x % self.q

        # Шаг 7: Проверка равенства R = r
        return R == r


# Параметры тестовой кривой (пример для демонстрации)
# В реальном применении используются параметры, определенные в стандарте
TEST_PARAMS = {
    "p": 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F,  # p для secp256k1
    "a": 0,
    "b": 7,
    "q": 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141,
    "x_g": 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798,
    "y_g": 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8,
}


def main():
    """Пример использования"""
    print("=" * 60)
    print("Реализация ГОСТ Р 34.10-2018 (Электронная подпись)")
    print("=" * 60)

    # Инициализация криптосистемы с тестовыми параметрами
    gost = GOST34102018(**TEST_PARAMS)

    # Генерация ключевой пары
    print("\n1. Генерация ключевой пары:")
    private_key, public_key = gost.generate_keypair()
    print(f"   Секретный ключ (d): {private_key}")
    print(f"   Открытый ключ (Q): {public_key}")

    # Подписываемое сообщение
    message = b"Hello, World! This is a test message for GOST 34.10-2018 signature."
    print(f"\n2. Исходное сообщение:")
    print(f"   {message.decode()}")

    # Создание подписи
    print("\n3. Создание подписи:")
    signature = gost.sign(message, private_key)
    print(f"   Подпись (r, s): ({signature[0]}, {signature[1]})")

    # Проверка подписи
    print("\n4. Проверка подписи:")
    is_valid = gost.verify(message, signature, public_key)
    print(
        f"   Результат проверки: {'✓ Подпись верна' if is_valid else '✗ Подпись неверна'}"
    )

    # Проверка с измененным сообщением
    print("\n5. Проверка с измененным сообщением:")
    modified_message = b"Hello, World! This is a MODIFIED message."
    is_valid_modified = gost.verify(modified_message, signature, public_key)
    print(
        f"   Результат проверки: {'✓ Подпись верна' if is_valid_modified else '✗ Подпись неверна'}"
    )

    # Демонстрация работы с несколькими сообщениями
    print("\n" + "=" * 60)
    print("Демонстрация подписи нескольких сообщений")
    print("=" * 60)

    messages = [
        b"Document 1: Important contract",
        b"Document 2: Financial report",
        b"Document 3: Technical specification",
    ]

    signatures = []
    for i, msg in enumerate(messages, 1):
        sig = gost.sign(msg, private_key)
        signatures.append(sig)
        print(f"\nСообщение {i}: {msg.decode()}")
        print(f"Подпись: ({sig[0]}, {sig[1]})")

        # Проверка
        valid = gost.verify(msg, sig, public_key)
        print(f"Проверка: {'✓' if valid else '✗'}")

    print("\n" + "=" * 60)
    print("Реализация успешно завершена!")
    print("=" * 60)


if __name__ == "__main__":
    main()
