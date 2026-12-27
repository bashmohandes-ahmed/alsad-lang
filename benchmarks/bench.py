"""Benchmark: Al-Sad interpreter vs Al-Sad fast (compiled to Python) vs Python."""
import time

from alsad import run_fast, run_source

FIB_SAD = """
دالة فيب(ن) {
    إذا ن < 2 { ارجع ن }
    ارجع فيب(ن - 1) + فيب(ن - 2)
}
اطبع(فيب(20))
"""
LOOP_SAD = """
عرّف المجموع = 0
كرر i من 1 إلى 200000 {
    المجموع = المجموع + i
}
اطبع(المجموع)
"""


def fib_py(n):
    return n if n < 2 else fib_py(n - 1) + fib_py(n - 2)


def loop_py():
    total = 0
    for i in range(1, 200001):
        total += i
    return total


def bench(label, fn, repeat=3):
    best = min(_time(fn) for _ in range(repeat))
    print(f"{label:34s} {best * 1000:9.1f} ms")
    return best


def _time(fn):
    start = time.perf_counter()
    fn()
    return time.perf_counter() - start


if __name__ == "__main__":
    sink = lambda s: None
    print("== Fibonacci(20) ==")
    bench("Python", lambda: fib_py(20))
    bench("Al-Sad fast (--سريع)", lambda: run_fast(FIB_SAD, out=sink))
    bench("Al-Sad interpreter", lambda: run_source(FIB_SAD, out=sink))
    print("== Loop sum 1..200000 ==")
    bench("Python", loop_py)
    bench("Al-Sad fast (--سريع)", lambda: run_fast(LOOP_SAD, out=sink))
    bench("Al-Sad interpreter", lambda: run_source(LOOP_SAD, out=sink))
