"""لغة الصاد (Al-Sad) — لغة برمجة عربية سهلة وقوية."""
from .checker import check_types
from .compiler import compile_source, run_fast
from .core import Interpreter, SadError, run_source, tokenize
from .cpp import compile_native, run_native, transpile_cpp
from .server import Request, Response, WebServer
from .vm import VM, compile_bytecode, disassemble, dumps_bytecode, loads_bytecode, run_bytecode, run_sadbc
from .web import element, generate_html, transpile_js

__version__ = "0.5.0"
__all__ = ["Interpreter", "SadError", "run_source", "tokenize", "compile_source",
           "run_fast", "check_types", "transpile_cpp", "compile_native", "run_native",
           "transpile_js", "generate_html", "element", "WebServer", "Request", "Response",
           "VM", "compile_bytecode", "run_bytecode", "run_sadbc", "dumps_bytecode",
           "loads_bytecode", "disassemble",
           "__version__"]
