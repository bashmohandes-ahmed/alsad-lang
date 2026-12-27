"""Benchmark صادق: الصاد (أصلي C++ / سريع / مفسّر) ضد C++ يدوية وPython.

نفس الخوارزمية للجميع. C++ اليدوية والصاد الأصلية تُجمّعان بنفس الأعلام
(-O3 -march=native) ويُقاس زمن تشغيل الملف التنفيذي شاملاً بدء العملية.
Python والوضع السريع يُقاسان داخل العملية (بدون بدء) — ميزة لصالحهما.
المفسّر يُقاس على حمل أصغر لأنه أبطأ بكثير.
"""
import os
import subprocess
import tempfile
import time

from alsad import run_fast, run_source
from alsad.cpp import compile_native

FIB_SAD = """
دالة فيب(ن) {
    إذا ن < 2 { ارجع ن }
    ارجع فيب(ن - 1) + فيب(ن - 2)
}
اطبع(فيب(30))
"""
LOOP_SAD = """
عرّف المجموع = 0
كرر i من 1 إلى 50000000 {
    المجموع = المجموع + i
}
اطبع(المجموع)
"""
FIB_CPP = """
#include <bits/stdc++.h>
using namespace std;
long long fib(long long n){ return n<2?n:fib(n-1)+fib(n-2); }
int main(){ cout<<fib(30)<<"\\n"; }
"""
LOOP_CPP = """
#include <bits/stdc++.h>
using namespace std;
int main(){ long long s=0; for(long long i=1;i<=50000000;i++) s+=i; cout<<s<<"\\n"; }
"""


def fib_py(n):
    return n if n < 2 else fib_py(n - 1) + fib_py(n - 2)


def loop_py(n=50_000_000):
    total = 0
    for i in range(1, n + 1):
        total += i
    return total


def bench(label, fn, repeat=5):
    best = min(_time(fn) for _ in range(repeat))
    print(f"{label:34s} {best * 1000:9.1f} ms")
    return best


def _time(fn):
    start = time.perf_counter()
    fn()
    return time.perf_counter() - start


def compile_cpp(source: str) -> str:
    folder = tempfile.mkdtemp()
    src = os.path.join(folder, "bench.cpp")
    binary = os.path.join(folder, "bench")
    with open(src, "w") as fh:
        fh.write(source)
    subprocess.run(["g++", "-O3", "-march=native", "-std=c++17", src, "-o", binary],
                   check=True, capture_output=True)
    return binary


def run_binary(binary):
    subprocess.run([binary], capture_output=True, check=True)


if __name__ == "__main__":
    sink = lambda s: None
    print("== Fibonacci(30) — استدعاء ذاتي ==")
    fib_cpp_bin = compile_cpp(FIB_CPP)
    fib_sad_bin = compile_native(FIB_SAD)
    bench("C++ يدوية (-O3 -march=native)", lambda: run_binary(fib_cpp_bin))
    bench("Al-Sad native (--أصلي)", lambda: run_binary(fib_sad_bin))
    bench("Python", lambda: fib_py(30))
    bench("Al-Sad fast (--سريع)", lambda: run_fast(FIB_SAD, out=sink))
    bench("Al-Sad interpreter فيب(20)", lambda: run_source(FIB_SAD.replace("30", "20"), out=sink), repeat=3)

    print("== مجموع حلقة 1..50,000,000 ==")
    loop_cpp_bin = compile_cpp(LOOP_CPP)
    loop_sad_bin = compile_native(LOOP_SAD)
    bench("C++ يدوية (-O3 -march=native)", lambda: run_binary(loop_cpp_bin))
    bench("Al-Sad native (--أصلي)", lambda: run_binary(loop_sad_bin))
    bench("Al-Sad fast (--سريع) 5M", lambda: run_fast(LOOP_SAD.replace("50000000", "5000000"), out=sink), repeat=3)
    bench("Python 5M", lambda: loop_py(5_000_000), repeat=3)
    bench("Al-Sad interpreter 200k",
          lambda: run_source(LOOP_SAD.replace("50000000", "200000"), out=sink), repeat=3)
