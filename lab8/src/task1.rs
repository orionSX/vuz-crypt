fn generate_sequence(x0: u32, a: u32, c: u32, m: u32, count: usize) {
    let mut sequence = Vec::with_capacity(count + 1);
    sequence.push(x0);

    for i in 0..count {
        let next = (a * sequence[i] + c) % m;
        sequence.push(next);
    }

    println!("Индекс | Значение");
    println!("-------+----------");
    for (i, &value) in sequence.iter().enumerate() {
        println!("{:6} | {:8}", i, value);
    }
}

pub fn solve_task_1() {
    println!("Генерация псевдослучайных последовательностей (линейный конгруэнтный метод)\n");

    println!("Последовательность 1: Xn+1 = (6*Xn + 7) mod 100, X0 = 4");
    generate_sequence(4, 6, 7, 100, 20);

    println!("==================================");

    println!("Последовательность 2: Xn+1 = (4*Xn + 5) mod 9, X0 = 4");
    generate_sequence(4, 4, 5, 9, 20);
}
