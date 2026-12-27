"""لغة الصاد (Al-Sad) — لغة برمجة عربية سهلة."""
from .compiler import compile_source, run_fast
from .core import Interpreter, SadError, run_source, tokenize

__version__ = "0.1.0"
__all__ = ["Interpreter", "SadError", "run_source", "tokenize", "compile_source", "run_fast", "__version__"]
