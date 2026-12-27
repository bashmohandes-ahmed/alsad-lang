"""قياس أداء آلة الصاد الافتراضية مقابل المفسّر والوضع السريع.

التشغيل: PYTHONPATH=. python3 benchmarks/bench_vm.py
"""
import time

from alsad.compiler import run_fast
from alsad.core import Interpreter
from alsad.vm import VM, compile_bytecode

FIB = """
دالة فيب(ن) {
    إذا ن < 2 { ارجع ن }
    ارجع فيب(ن - 1) + فيب(ن - 2)
}
اطبع(فيب(22))
"""

LOOP = """
عرّف مجموع = 0
كرر i من 1 إلى 200000 { مجموع += i }
اطبع(مجموع)
"""


LOOP_FN = """
دالة احسب() {
    عرّف مجموع = 0
    كرر i من 1 إلى 200000 { مجموع += i }
    ارجع مجموع
}
اطبع(احسب())
"""


def best_of(fn, runs=3):
    best = float("inf")
    for _ in range(runs):
        start = time.perf_counter()
        fn()
        best = min(best, time.perf_counter() - start)
    return best * 1000


def main():
    sink = []
    for name, source in [("فيبوناتشي(22)", FIB), ("مجموع 1..200000", LOOP), ("مجموع داخل دالة", LOOP_FN)]:
        interp_ms = best_of(lambda: Interpreter(out=sink.append).run(source))
        code = compile_bytecode(source)
        vm_ms = best_of(lambda: VM(out=sink.append).run_code(code))
        fast_ms = best_of(lambda: run_fast(source, out=sink.append))
        print(f"{name}: مفسّر {interp_ms:.1f}ms | بايت‌كود VM {vm_ms:.1f}ms "
              f"| سريع (Python) {fast_ms:.1f}ms | VM أسرع من المفسّر "
              f"{interp_ms / vm_ms:.2f}x")


if __name__ == "__main__":
    main()
