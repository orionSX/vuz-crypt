import math
import time
from collections import Counter
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
from scipy.special import gammaincc


class LFSR:
    """Линейный регистр сдвига с обратной связью"""

    def __init__(self, polynomial: List[int], initial_state: List[int]):
        self.poly = polynomial
        self.state = initial_state.copy()
        self.degree = len(initial_state)

    def next_bit(self) -> int:
        new_bit = 0
        for tap in self.poly:
            if tap < self.degree:
                new_bit ^= self.state[tap]

        output = self.state[-1]
        self.state = [new_bit] + self.state[:-1]
        return output

    def generate_sequence(self, length: int) -> List[int]:
        sequence = []
        for _ in range(length):
            sequence.append(self.next_bit())
        return sequence


class NonlinearCombiner:
    """Нелинейный усложнитель для 3 аргументов"""

    def __init__(self, lfsrs: List[LFSR], truth_table: List[int]):
        self.lfsrs = lfsrs
        self.truth_table = truth_table

    def next_bit(self) -> int:
        bits = [lfsr.next_bit() for lfsr in self.lfsrs]
        index = bits[0] * 4 + bits[1] * 2 + bits[2]
        return self.truth_table[index]

    def generate_sequence(self, length: int) -> List[int]:
        sequence = []
        for _ in range(length):
            sequence.append(self.next_bit())
        return sequence


class MersenneTwister:
    """Вихрь Мерсена MT19937"""

    def __init__(self, seed: int = 5489):
        self.w = 32
        self.n = 624
        self.m = 397
        self.r = 31
        self.a = 0x9908B0DF
        self.u = 11
        self.d = 0xFFFFFFFF
        self.s = 7
        self.b = 0x9D2C5680
        self.t = 15
        self.c = 0xEFC60000
        self.l = 18
        self.f = 1812433253

        self.MT = [0] * self.n
        self.index = self.n
        self.lower_mask = (1 << self.r) - 1
        self.upper_mask = (1 << self.w) - 1 - self.lower_mask

        self.seed_mt(seed)

    def seed_mt(self, seed: int):
        self.MT[0] = seed
        for i in range(1, self.n):
            self.MT[i] = (
                self.f * (self.MT[i - 1] ^ (self.MT[i - 1] >> (self.w - 2))) + i
            ) & ((1 << self.w) - 1)

    def twist(self):
        for i in range(self.n):
            x = (self.MT[i] & self.upper_mask) | (
                self.MT[(i + 1) % self.n] & self.lower_mask
            )
            xA = x >> 1
            if x % 2 != 0:
                xA ^= self.a
            self.MT[i] = self.MT[(i + self.m) % self.n] ^ xA
        self.index = 0

    def next_number(self) -> int:
        if self.index >= self.n:
            self.twist()

        y = self.MT[self.index]
        y ^= (y >> self.u) & self.d
        y ^= (y << self.s) & self.b
        y ^= (y << self.t) & self.c
        y ^= y >> self.l

        self.index += 1
        return y & ((1 << self.w) - 1)

    def generate_sequence(self, length: int) -> List[int]:
        sequence = []
        bits_needed = length

        while bits_needed > 0:
            num = self.next_number()
            for i in range(min(32, bits_needed)):
                sequence.append((num >> i) & 1)
            bits_needed -= 32

        return sequence[:length]


def monkey_test(sequence: List[int], block_size: int = 4) -> Tuple[float, bool, float]:
    """
    Обезьяний тест (Monkey Test)
    Проверяет равномерность распределения блоков фиксированной длины
    """
    start_time = time.time()
    n = len(sequence)
    num_blocks = n // block_size

    if num_blocks < 10:
        return 0.0, False, time.time() - start_time

    blocks = []
    for i in range(num_blocks):
        val = 0
        for j in range(block_size):
            val = (val << 1) | sequence[i * block_size + j]
        blocks.append(val)

    freq = Counter(blocks)
    expected = num_blocks / (1 << block_size)

    chi_square = 0
    for v in range(1 << block_size):
        observed = freq.get(v, 0)
        chi_square += (observed - expected) ** 2 / expected

    df = (1 << block_size) - 1
    critical_values = {4: 24.996, 8: 282.0, 16: 0}  # Для α=0.05

    p_value = gammaincc(df / 2.0, chi_square / 2.0)
    passed = chi_square <= critical_values.get(block_size, 1000)

    return p_value, passed, time.time() - start_time


def count_ones_test(sequence: List[int]) -> Tuple[float, bool, float]:
    """
    Тест на подсчет единиц
    Проверяет, что количество единиц близко к половине длины
    """
    start_time = time.time()
    n = len(sequence)
    ones = sum(sequence)

    # Критерий хи-квадрат с одной степенью свободы
    chi_square = ((2 * ones - n) ** 2) / n
    p_value = gammaincc(0.5, chi_square / 2.0)
    passed = chi_square <= 3.841  # Критическое значение для α=0.05

    return p_value, passed, time.time() - start_time


def parking_lot_test(
    sequence: List[int], car_length: float = 0.5, trials: int = 500
) -> Tuple[float, bool, float]:
    """
    Тест на парковку
    Симулирует парковку автомобилей на отрезке [0,1]
    """
    start_time = time.time()

    # Преобразуем биты в числа с плавающей точкой
    n = len(sequence)
    num_points = n // 32

    if num_points < 10:
        return 0.0, False, time.time() - start_time

    floats = []
    for i in range(num_points):
        val = 0
        for j in range(32):
            val = (val << 1) | sequence[i * 32 + j]
        floats.append(val / (1 << 32))

    # Симуляция парковки
    def simulate_parking(positions):
        intervals = []
        for x in positions:
            if x + car_length > 1.0:
                continue
            conflict = False
            for left, right in intervals:
                if not (x + car_length <= left or x >= right):
                    conflict = True
                    break
            if not conflict:
                intervals.append((x, x + car_length))
        return len(intervals)

    parked = simulate_parking(floats)

    # Вычисляем ожидаемое среднее для данного количества точек
    # Используем эмпирическую формулу
    expected_parked = num_points * 0.5  # Приблизительно
    std_dev = math.sqrt(num_points) * 0.2

    z_score = (parked - expected_parked) / std_dev if std_dev > 0 else 0
    passed = abs(z_score) < 2.0

    return z_score, passed, time.time() - start_time


def generate_all_sequences() -> Tuple[List[List[int]], List[str], List[str], List[int]]:
    """
    Генерирует все необходимые последовательности:
    - 5 генераторов
    - 3 длины (100, 1000, 10000)
    - 5 различных ПСП для каждой комбинации
    Итого: 5 * 3 * 5 = 75 последовательностей
    """
    sequences = []
    names = []
    generator_types = []
    lengths = []

    # Примитивные многочлены

    poly6 = [6, 1, 0]
    # Многочлен 10 степени: x^10 + x^3 + 1 (маска: 10000001001)
    poly10 = [10, 3, 0]

    poly14 = [14, 10, 6, 1, 0]

    # Начальные состояния
    init6 = [1, 1, 1, 1, 1, 1]
    init10 = [1, 0, 1, 0, 1, 0, 1, 0, 1, 0]
    init14 = [1, 1, 0, 0, 1, 1, 0, 0, 1, 1, 0, 0, 1, 1]

    # Создаем генераторы
    lfsr6_gen = LFSR(poly6, init6)
    lfsr10_gen = LFSR(poly10, init10)
    lfsr14_gen = LFSR(poly14, init14)

    # Нелинейный усложнитель
    # Используем нелинейную функцию: a XOR b XOR c XOR (a AND b) XOR (b AND c)
    truth_table = [0, 1, 1, 0, 1, 0, 1, 1]
    nl_combiner = NonlinearCombiner(
        [
            LFSR(poly6, [1, 0, 1, 0, 1, 0]),
            LFSR(poly10, [0, 1, 0, 1, 0, 1, 0, 1, 0, 1]),
            LFSR(poly14, [1, 1, 0, 0, 1, 1, 0, 0, 1, 1, 0, 0, 1, 1]),
        ],
        truth_table,
    )

    # Вихрь Мерсена
    mt_gen = MersenneTwister(12345)

    generators = [
        (lfsr6_gen, "LFSR-6"),
        (lfsr10_gen, "LFSR-10"),
        (lfsr14_gen, "LFSR-14"),
        (nl_combiner, "Nonlinear-3"),
        (mt_gen, "Mersenne"),
    ]

    length_values = [100, 1000, 10000]

    for generator, gen_name in generators:
        for length in length_values:
            for i in range(5):
                # Сброс состояния для каждого нового набора
                if isinstance(generator, MersenneTwister):
                    generator.seed_mt(12345 + i * 1000 + length)
                elif isinstance(generator, LFSR):
                    if "LFSR-6" in gen_name:
                        generator.state = init6.copy()
                    elif "LFSR-10" in gen_name:
                        generator.state = init10.copy()
                    elif "LFSR-14" in gen_name:
                        generator.state = init14.copy()
                elif isinstance(generator, NonlinearCombiner):
                    generator.lfsrs[0].state = [1, 0, 1, 0, 1, 0]
                    generator.lfsrs[1].state = [0, 1, 0, 1, 0, 1, 0, 1, 0, 1]
                    generator.lfsrs[2].state = [
                        1,
                        1,
                        0,
                        0,
                        1,
                        1,
                        0,
                        0,
                        1,
                        1,
                        0,
                        0,
                        1,
                        1,
                    ]

                seq = generator.generate_sequence(length)
                sequences.append(seq)
                names.append(f"{gen_name}-{length}-{i + 1}")
                generator_types.append(gen_name)
                lengths.append(length)

    return sequences, names, generator_types, lengths


def run_tests(
    sequences: List[List[int]],
    names: List[str],
    generator_types: List[str],
    lengths: List[int],
) -> pd.DataFrame:
    """
    Запускает все тесты для каждой последовательности
    """
    results = []

    total = len(sequences)
    for idx, (seq, name, gen_type, length) in enumerate(
        zip(sequences, names, generator_types, lengths)
    ):
        print(f"Тестирование {idx + 1}/{total}: {name}")

        row = {"Generator": gen_type, "Length": length, "FullName": name}

        # Обезьяний тест
        p_val, passed, t_time = monkey_test(seq, block_size=4)
        row["Monkey_pvalue"] = p_val
        row["Monkey_passed"] = 1 if passed else 0
        row["Monkey_time"] = t_time

        # Тест на подсчет единиц
        p_val, passed, t_time = count_ones_test(seq)
        row["Ones_pvalue"] = p_val
        row["Ones_passed"] = 1 if passed else 0
        row["Ones_time"] = t_time

        # Тест на парковку
        z_score, passed, t_time = parking_lot_test(seq)
        row["Parking_zscore"] = z_score
        row["Parking_passed"] = 1 if passed else 0
        row["Parking_time"] = t_time

        results.append(row)

    return pd.DataFrame(results)


def main():
    print("=" * 80)
    print("ГЕНЕРАЦИЯ ПСЕВДОСЛУЧАЙНЫХ ПОСЛЕДОВАТЕЛЬНОСТЕЙ")
    print("=" * 80)
    print("Генераторы:")
    print("  1. LFSR-6 (примитивный многочлен 6 степени)")
    print("  2. LFSR-10 (примитивный многочлен 10 степени)")
    print("  3. LFSR-14 (примитивный многочлен 14 степени)")
    print("  4. Nonlinear-3 (нелинейный усложнитель на 3 LFSR)")
    print("  5. Mersenne (вихрь Мерсена MT19937)")
    print("\nДлины последовательностей: 100, 1000, 10000 бит")
    print("По 5 различных ПСП для каждой комбинации")
    print("=" * 80)

    print("\nГенерация последовательностей...")
    sequences, names, generator_types, lengths = generate_all_sequences()

    print(f"\nСгенерировано {len(sequences)} последовательностей")
    print("Запуск статистических тестов...")
    print("  - Обезьяний тест (Monkey Test)")
    print("  - Тест на подсчет единиц (Count Ones Test)")
    print("  - Тест на парковку (Parking Lot Test)")

    results_df = run_tests(sequences, names, generator_types, lengths)

    print("\n" + "=" * 80)
    print("РЕЗУЛЬТАТЫ ТЕСТИРОВАНИЯ")
    print("=" * 80)

    # Сводная таблица по генераторам и длинам
    summary = (
        results_df.groupby(["Generator", "Length"])
        .agg(
            {
                "Monkey_passed": "mean",
                "Monkey_time": "mean",
                "Ones_passed": "mean",
                "Ones_time": "mean",
                "Parking_passed": "mean",
                "Parking_time": "mean",
            }
        )
        .round(4)
    )

    # Преобразуем в проценты для наглядности
    summary_display = summary.copy()
    summary_display["Monkey_passed"] = summary_display["Monkey_passed"] * 100
    summary_display["Ones_passed"] = summary_display["Ones_passed"] * 100
    summary_display["Parking_passed"] = summary_display["Parking_passed"] * 100

    print("\nСводная таблица (процент пройденных тестов и среднее время):")
    print(summary_display.to_string())

    print("\n" + "=" * 80)
    print("ДЕТАЛЬНЫЕ РЕЗУЛЬТАТЫ ПО КАЖДОМУ ТЕСТУ")
    print("=" * 80)

    # Результаты по тестам
    for test_name in ["Monkey", "Ones", "Parking"]:
        print(f"\n--- {test_name} Test ---")
        pivot = pd.pivot_table(
            results_df,
            values=f"{test_name}_passed",
            index="Generator",
            columns="Length",
            aggfunc="mean",
        )
        pivot = pivot * 100
        print(pivot.to_string())

        print(f"\nВремя выполнения ({test_name}):")
        time_pivot = pd.pivot_table(
            results_df,
            values=f"{test_name}_time",
            index="Generator",
            columns="Length",
            aggfunc="mean",
        )
        print(time_pivot.to_string())

    print("\n" + "=" * 80)
    print("ВЫВОДЫ")
    print("=" * 80)

    # Общий анализ по генераторам
    print("\n--- Анализ по типам генераторов ---")
    gen_analysis = (
        results_df.groupby("Generator")
        .agg(
            {
                "Monkey_passed": "mean",
                "Ones_passed": "mean",
                "Parking_passed": "mean",
                "Monkey_time": "mean",
                "Ones_time": "mean",
                "Parking_time": "mean",
            }
        )
        .round(4)
    )
    gen_analysis["Monkey_passed"] *= 100
    gen_analysis["Ones_passed"] *= 100
    gen_analysis["Parking_passed"] *= 100
    print(gen_analysis.to_string())

    # Анализ по длинам
    print("\n--- Анализ по длинам последовательностей ---")
    len_analysis = (
        results_df.groupby("Length")
        .agg(
            {
                "Monkey_passed": "mean",
                "Ones_passed": "mean",
                "Parking_passed": "mean",
                "Monkey_time": "mean",
                "Ones_time": "mean",
                "Parking_time": "mean",
            }
        )
        .round(4)
    )
    len_analysis["Monkey_passed"] *= 100
    len_analysis["Ones_passed"] *= 100
    len_analysis["Parking_passed"] *= 100
    print(len_analysis.to_string())

    # Рейтинг генераторов
    print("\n--- Рейтинг генераторов (по среднему проценту прохождения) ---")
    gen_rating = results_df.groupby("Generator").agg(
        {"Monkey_passed": "mean", "Ones_passed": "mean", "Parking_passed": "mean"}
    )
    gen_rating["average"] = gen_rating.mean(axis=1)
    gen_rating = gen_rating.sort_values("average", ascending=False)
    gen_rating[["Monkey_passed", "Ones_passed", "Parking_passed", "average"]] *= 100
    print(gen_rating.to_string())

    best_gen = gen_rating.index[0]
    worst_gen = gen_rating.index[-1]
    print(f"\nЛучший генератор: {best_gen}")
    print(
        f"  - Средний процент прохождения: {gen_rating.loc[best_gen, 'average']:.1f}%"
    )
    print(f"  - Monkey Test: {gen_rating.loc[best_gen, 'Monkey_passed']:.1f}%")
    print(f"  - Ones Test: {gen_rating.loc[best_gen, 'Ones_passed']:.1f}%")
    print(f"  - Parking Test: {gen_rating.loc[best_gen, 'Parking_passed']:.1f}%")

    print(f"\nХудший генератор: {worst_gen}")
    print(
        f"  - Средний процент прохождения: {gen_rating.loc[worst_gen, 'average']:.1f}%"
    )

    # Анализ времени выполнения
    print("\n--- Анализ времени выполнения тестов ---")
    time_analysis = (
        results_df.groupby("Length")
        .agg({"Monkey_time": "mean", "Ones_time": "mean", "Parking_time": "mean"})
        .round(4)
    )
    print(time_analysis.to_string())

    # Сохраняем результаты
    results_df.to_csv("test_results_detailed.csv", index=False)
    summary.to_csv("test_results_summary.csv")
    print(
        "\nРезультаты сохранены в 'test_results_detailed.csv' и 'test_results_summary.csv'"
    )

    print("\n" + "=" * 80)
    print("ТЕСТИРОВАНИЕ ЗАВЕРШЕНО")
    print("=" * 80)


if __name__ == "__main__":
    main()
