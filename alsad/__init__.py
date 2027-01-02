"""لغة الصاد (Al-Sad) — لغة برمجة عربية سهلة وقوية."""
from .checker import check_types
from .compiler import compile_source, run_fast
from .core import Interpreter, SadError, run_source, tokenize
from .cpp import compile_native, run_native, transpile_cpp
from .server import Request, Response, WebServer
from .vm import VM, compile_bytecode, disassemble, dumps_bytecode, loads_bytecode, run_bytecode, run_sadbc
from .payment import paypal_checkout_link, paypal_me_link, stripe_payment_link
from .tools import SadDebugger, format_source, init_package, install_dependencies, lint_source
from .web import element, generate_html, transpile_js

__version__ = "0.6.0"
__all__ = ["Interpreter", "SadError", "run_source", "tokenize", "compile_source",
           "run_fast", "check_types", "transpile_cpp", "compile_native", "run_native",
           "transpile_js", "generate_html", "element", "WebServer", "Request", "Response",
           "VM", "compile_bytecode", "run_bytecode", "run_sadbc", "dumps_bytecode",
           "loads_bytecode", "disassemble", "format_source", "lint_source", "SadDebugger",
           "init_package", "install_dependencies", "stripe_payment_link", "paypal_checkout_link", "paypal_me_link",
           "__version__"]
