mod task1;
use task1::solve_task_1;
// fn main() {
//     solve_task_1();
// }
use std::collections::VecDeque;

/// Генератор Фибоначчи с запаздываниями (Lagged Fibonacci Generator)
///
/// X_n = (X_{n-j} + X_{n-k}) mod m, где j < k
struct FibonacciGenerator {
    state: VecDeque<u32>, // Очередь для хранения последних k значений
    j: usize,             // Меньшее запаздывание
    k: usize,             // Большее запаздывание
    m: u32,               // Модуль
}

impl FibonacciGenerator {
    /// Создает новый генератор с заданными параметрами
    ///
    /// # Аргументы
    /// * `seed` - начальные значения для заполнения состояния
    /// * `j` - меньшее запаздывание (должно быть < k)
    /// * `k` - большее запаздывание
    /// * `m` - модуль
    fn new(seed: Vec<u32>, j: usize, k: usize, m: u32) -> Result<Self, String> {
        if seed.len() < k {
            return Err(format!(
                "Недостаточно начальных значений: нужно {}, дано {}",
                k,
                seed.len()
            ));
        }
        if j >= k {
            return Err(format!("j должно быть меньше k: j={}, k={}", j, k));
        }
        if j == 0 || k == 0 {
            return Err("Запаздывания должны быть положительными".to_string());
        }

        let mut state = VecDeque::with_capacity(k);
        for &val in seed.iter().take(k) {
            state.push_back(val % m);
        }

        Ok(FibonacciGenerator { state, j, k, m })
    }

    /// Генерирует следующее число в последовательности
    fn next(&mut self) -> u32 {
        // Получаем значения с запаздываниями
        let x_j = self.state[self.state.len() - self.j];
        let x_k = self.state[self.state.len() - self.k];

        // Вычисляем новое значение
        let next_val = (x_j + x_k) % self.m;

        // Обновляем состояние
        self.state.pop_front();
        self.state.push_back(next_val);

        next_val
    }

    /// Возвращает текущее состояние генератора
    fn get_state(&self) -> &VecDeque<u32> {
        &self.state
    }
}

/// Различные варианты операций для генератора Фибоначчи
enum FibonacciOperation {
    Add, // Сложение
    Sub, // Вычитание
    Mul, // Умножение
    Xor, // Исключающее ИЛИ
}

/// Расширенный генератор с разными операциями
struct AdvancedFibonacciGenerator {
    state: VecDeque<u32>,
    j: usize,
    k: usize,
    m: u32,
    operation: FibonacciOperation,
}

impl AdvancedFibonacciGenerator {
    fn new(
        seed: Vec<u32>,
        j: usize,
        k: usize,
        m: u32,
        operation: FibonacciOperation,
    ) -> Result<Self, String> {
        if seed.len() < k {
            return Err(format!(
                "Недостаточно начальных значений: нужно {}, дано {}",
                k,
                seed.len()
            ));
        }
        if j >= k {
            return Err(format!("j должно быть меньше k: j={}, k={}", j, k));
        }

        let mut state = VecDeque::with_capacity(k);
        for &val in seed.iter().take(k) {
            state.push_back(val % m);
        }

        Ok(AdvancedFibonacciGenerator {
            state,
            j,
            k,
            m,
            operation,
        })
    }

    fn next(&mut self) -> u32 {
        let x_j = self.state[self.state.len() - self.j];
        let x_k = self.state[self.state.len() - self.k];

        let next_val = match self.operation {
            FibonacciOperation::Add => (x_j + x_k) % self.m,
            FibonacciOperation::Sub => (x_j + self.m - x_k) % self.m, // Безопасное вычитание
            FibonacciOperation::Mul => (x_j * x_k) % self.m,
            FibonacciOperation::Xor => (x_j ^ x_k) % self.m,
        };

        self.state.pop_front();
        self.state.push_back(next_val);

        next_val
    }
}

fn main() {
    println!("===============");
    println!("ГЕНЕРАТОР ФИБОНАЧЧИ С ЗАПАЗДЫВАНИЯМИ (LAGGED FIBONACCI GENERATOR)");
    println!("===============");

    // Пример 1: Классический LFG с параметрами (j=5, k=7)
    println!("===============");
    println!("ПРИМЕР 1: Классический LFG (j=5, k=7, m=2^31)");
    println!("\n===============");

    // Используем простые числа для seed (обычно берутся из другого генератора)
    let seed = vec![
        123456789, 362436069, 521288629, 88675123, 5783321, 6615241, 1144108930,
    ];

    let mut lfg = FibonacciGenerator::new(seed, 5, 7, u32::max_value()).unwrap();

    println!("Первые 20 чисел последовательности:");
    for i in 0..20 {
        let val = lfg.next();
        println!("X{:2} = {}", i + 1, val);
    }

    // Пример 2: Маленький модуль для демонстрации периода
    println!("\n{}", "═".repeat(70));
    println!("ПРИМЕР 2: Маленький модуль (j=2, k=5, m=10)");
    println!("{}", "═".repeat(70));

    let seed_small = vec![1, 3, 5, 7, 9];
    let mut lfg_small = FibonacciGenerator::new(seed_small, 2, 5, 10).unwrap();

    println!("Начальное состояние: {:?}", lfg_small.get_state());
    println!("\nПервые 30 чисел (видно повторение):");

    let mut sequence = Vec::new();
    for i in 0..30 {
        let val = lfg_small.next();
        sequence.push(val);
        print!("{:2} ", val);
        if (i + 1) % 15 == 0 {
            println!();
        }
    }

    // Поиск периода
    find_period(&sequence);

    // Пример 3: Разные операции
    println!("\n{}", "═".repeat(70));
    println!("ПРИМЕР 3: Сравнение разных операций");
    println!("{}", "═".repeat(70));

    let seed_ops = vec![2, 4, 6, 8, 10];

    // Сложение
    let mut add_gen =
        AdvancedFibonacciGenerator::new(seed_ops.clone(), 2, 5, 100, FibonacciOperation::Add)
            .unwrap();

    // Вычитание
    let mut sub_gen =
        AdvancedFibonacciGenerator::new(seed_ops.clone(), 2, 5, 100, FibonacciOperation::Sub)
            .unwrap();

    // Умножение
    let mut mul_gen =
        AdvancedFibonacciGenerator::new(seed_ops.clone(), 2, 5, 100, FibonacciOperation::Mul)
            .unwrap();

    // XOR
    let mut xor_gen =
        AdvancedFibonacciGenerator::new(seed_ops, 2, 5, 100, FibonacciOperation::Xor).unwrap();

    println!("Сравнение первых 10 чисел:");
    println!("  i | Сложение | Вычитание | Умножение | XOR");
    println!("----+----------+-----------+-----------+------");

    for i in 0..10 {
        println!(
            " {:2} | {:8} | {:9} | {:9} | {:5}",
            i + 1,
            add_gen.next(),
            sub_gen.next(),
            mul_gen.next(),
            xor_gen.next()
        );
    }

    println!("\n{}", "═".repeat(70));
    println!("ПРИМЕР 4: Распределение чисел (гистограмма)");
    println!("{}", "═".repeat(70));

    let seed_dist = vec![1, 1, 2, 3, 5, 8, 13, 21];
    let mut dist_gen = FibonacciGenerator::new(seed_dist, 3, 8, 100).unwrap();

    let mut histogram = vec![0; 10];
    for _ in 0..10000 {
        let val = dist_gen.next();
        histogram[(val / 10) as usize] += 1;
    }

    println!("Распределение 10000 чисел по модулю 100:");
    println!("Диапазон   | Частота");
    println!("-----------+----------");
    for i in 0..10 {
        let bar = "█".repeat(histogram[i] / 50);
        println!(
            "{:2}-{:2}       | {:5} {}",
            i * 10,
            i * 10 + 9,
            histogram[i],
            bar
        );
    }
}

/// Поиск периода в последовательности
fn find_period(seq: &[u32]) {
    if seq.len() < 10 {
        return;
    }

    // Ищем повторение последнего элемента
    let last = seq[seq.len() - 1];
    for i in 0..seq.len() - 5 {
        if seq[i] == last {
            // Проверяем следующие несколько элементов
            let potential_period = seq.len() - 1 - i;
            let mut matches = true;

            for j in 0..5 {
                if i + j >= seq.len() || seq.len() - 1 - j < 0 {
                    break;
                }
                if seq[i + j] != seq[seq.len() - 1 - j] {
                    matches = false;
                    break;
                }
            }

            if matches {
                println!(
                    "\nНайден период: {} (начиная с индекса {})",
                    potential_period, i
                );
                return;
            }
        }
    }
    println!("\nПериод не найден в первых {} числах", seq.len());
}
