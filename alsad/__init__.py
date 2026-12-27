"""لغة الصاد (Al-Sad) — لغة برمجة عربية سهلة وقوية."""
from .checker import check_types
from .compiler import compile_source, run_fast
from .core import Interpreter, SadError, run_source, tokenize
from .cpp import compile_native, run_native, transpile_cpp
from .server import Request, Response, WebServer
from .web import element, generate_html, transpile_js

__version__ = "0.3.0"
__all__ = ["Interpreter", "SadError", "run_source", "tokenize", "compile_source",
           "run_fast", "check_types", "transpile_cpp", "compile_native", "run_native",
           "transpile_js", "generate_html", "element", "WebServer", "Request", "Response",
           "__version__"]
