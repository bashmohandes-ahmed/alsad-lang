"""Benchmark صادق: الصاد (أصلي/سريع/مفسّر) ضد C++ يدوية وPython وJavaScript.

نفس الخوارزمية للجميع. C++ اليدوية والصاد الأصلية تُجمّعان بنفس الأعلام
(-O3 -march=native) ويُقاس زمن الملف التنفيذي شاملاً بدء العملية.
Python والوضع السريع يُقاسان داخل العملية (بدون بدء) — ميزة لصالحهما.

ملحوظة أمانة: فيبوناتشي في الصاد الأصلية يستفيد من التذكير التلقائي
للدوال النقية، لذا يُقارن بـ C++ يدوية ساذجة وأخرى مذكّرة معاً،
ويُقاس أيضاً بدون تذكير (memo=False) لمقارنة الاستدعاء الخام.
"""
import os
import subprocess
import tempfile
import time

from alsad import run_fast, run_source, transpile_js
from alsad.cpp import compile_native

FIB_SAD = """
دالة فيب(ن) {
    إذا ن < 2 { ارجع ن }
    ارجع فيب(ن - 1) + فيب(ن - 2)
}
اطبع(فيب(30))
"""
TAIL_SAD = """
دالة مجموع_ذيلي(ن، المتراكم) {
    إذا ن == 0 { ارجع المتراكم }
    ارجع مجموع_ذيلي(ن - 1، المتراكم + ن)
}
اطبع(مجموع_ذيلي(10000000، 0))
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
FIB_CPP_MEMO = """
#include <bits/stdc++.h>
using namespace std;
long long fib(long long n){
  static unordered_map<long long,long long> cache;
  auto it = cache.find(n);
  if (it != cache.end()) return it->second;
  long long r = n<2?n:fib(n-1)+fib(n-2);
  cache.emplace(n, r);
  return r;
}
int main(){ cout<<fib(30)<<"\\n"; }
"""
TAIL_CPP = """
#include <bits/stdc++.h>
using namespace std;
int main(){ long long acc=0; for(long long i=10000000;i>0;i--) acc+=i; cout<<acc<<"\\n"; }
"""
LOOP_CPP = """
#include <bits/stdc++.h>
using namespace std;
int main(){ long long s=0; for(long long i=1;i<=50000000;i++) s+=i; cout<<s<<"\\n"; }
"""


def fib_py(n):
    return n if n < 2 else fib_py(n - 1) + fib_py(n - 2)


def loop_py(n=5_000_000):
    total = 0
    for i in range(1, n + 1):
        total += i
    return total


def bench(label, fn, repeat=5):
    best = min(_time(fn) for _ in range(repeat))
    print(f"{label:42s} {best * 1000:9.2f} ms")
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
    fib_cpp, fib_memo = compile_cpp(FIB_CPP), compile_cpp(FIB_CPP_MEMO)
    fib_sad = compile_native(FIB_SAD)
    fib_sad_raw = compile_native(FIB_SAD, memo=False)
    fib_sad_pgo = compile_native(FIB_SAD, pgo=True)
    bench("C++ يدوية ساذجة", lambda: run_binary(fib_cpp))
    bench("C++ يدوية مذكّرة", lambda: run_binary(fib_memo))
    bench("Al-Sad native (تذكير تلقائي)", lambda: run_binary(fib_sad))
    bench("Al-Sad native بلا تذكير", lambda: run_binary(fib_sad_raw))
    bench("Al-Sad native PGO", lambda: run_binary(fib_sad_pgo))
    bench("Python", lambda: fib_py(30), repeat=3)
    bench("Al-Sad fast (--سريع)", lambda: run_fast(FIB_SAD, out=sink), repeat=3)
    if os.system("command -v node >/dev/null") == 0:
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as fh:
            fh.write(transpile_js(FIB_SAD))
            js_path = fh.name
        bench("Al-Sad -> JavaScript (node)",
              lambda: subprocess.run(["node", js_path], capture_output=True, check=True))

    print("== مجموع ذيلي 10 ملايين (TCO مقابل حلقة C++) ==")
    tail_cpp, tail_sad = compile_cpp(TAIL_CPP), compile_native(TAIL_SAD)
    bench("C++ يدوية (حلقة)", lambda: run_binary(tail_cpp))
    bench("Al-Sad native (ذيلي -> حلقة)", lambda: run_binary(tail_sad))

    print("== مجموع حلقة 1..50,000,000 ==")
    loop_cpp, loop_sad = compile_cpp(LOOP_CPP), compile_native(LOOP_SAD)
    bench("C++ يدوية", lambda: run_binary(loop_cpp))
    bench("Al-Sad native (صيغة مغلقة)", lambda: run_binary(loop_sad))
    bench("Al-Sad fast 5M", lambda: run_fast(LOOP_SAD.replace("50000000", "5000000"), out=sink), repeat=3)
    bench("Python 5M", lambda: loop_py(), repeat=3)
    bench("Al-Sad interpreter فيب(20)",
          lambda: run_source(FIB_SAD.replace("30", "20"), out=sink), repeat=3)
