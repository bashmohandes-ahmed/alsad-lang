"""مترجم بايت‌كود وآلة افتراضية خاصة بلغة الصاد.

الصاد ← بايت‌كود (.sadbc) ← آلة افتراضية بمكدس (stack VM)،
بدون المرور بـ Python كمترجم وسيط لتنفيذ البرنامج نفسه.
"""
from __future__ import annotations

import hashlib
import os
import struct
from typing import Any, Callable

from .core import (Env, Interpreter, Parser, SadError, check_type, display,
                   find_sad_module, make_stdlib, tokenize, type_name)

MAGIC = b"SADBC\x01"

OPCODES = [
    "LOAD_CONST", "LOAD_FAST", "LOAD_CELL", "LOAD_DEREF", "LOAD_GLOBAL",
    "STORE_FAST", "STORE_CELL", "STORE_DEREF", "STORE_GLOBAL",
    "POP", "DUP", "BUILD_LIST", "BUILD_DICT",
    "BINARY", "UNARY_NOT", "UNARY_NEG",
    "JUMP", "JUMP_IF_FALSE", "JUMP_IF_TRUE",
    "CALL", "RETURN", "MAKE_FUNCTION", "MAKE_CLASS",
    "LOAD_ATTR", "STORE_ATTR", "LOAD_INDEX", "STORE_INDEX",
    "GET_ITER", "FOR_ITER", "SETUP_TRY", "POP_TRY", "THROW", "RERAISE",
    "IMPORT_MODULE", "IMPORT_FILE", "CHECK_TYPE", "AWAIT", "FOR_INIT", "FOR_NEXT",
]
OP = {name: i for i, name in enumerate(OPCODES)}


class Cell:
    __slots__ = ("value",)

    def __init__(self, value=None):
        self.value = value


class Code:
    __slots__ = ("name", "params", "locals", "freevars", "cell_slots",
                 "consts", "instructions", "is_async", "param_types", "ret_type")

    def __init__(self, name="<وحدة>"):
        self.name = name
        self.params: list[str] = []
        self.locals: list[str] = []
        self.freevars: list[str] = []
        self.cell_slots: set[int] = set()
        self.consts: list[Any] = []
        self.instructions: list[tuple[int, Any]] = []
        self.is_async = False
        self.param_types: list = []
        self.ret_type = None

    def add_const(self, value) -> int:
        for i, existing in enumerate(self.consts):
            if type(existing) is type(value) and existing == value and not isinstance(value, Code):
                return i
        self.consts.append(value)
        return len(self.consts) - 1


class VMFunction:
    __slots__ = ("code", "closure", "globals")

    def __init__(self, code, closure, globals_):
        self.code, self.closure, self.globals = code, closure, globals_


class VMClass:
    __slots__ = ("name", "base", "methods")

    def __init__(self, name, base, methods):
        self.name, self.base, self.methods = name, base, methods

    def find_method(self, name):
        cls = self
        while cls is not None:
            if name in cls.methods:
                return cls.methods[name]
            cls = cls.base
        return None


class VMInstance:
    __slots__ = ("cls", "fields")

    def __init__(self, cls):
        self.cls, self.fields = cls, {}


class VMBoundMethod:
    __slots__ = ("instance", "fn")

    def __init__(self, instance, fn):
        self.instance, self.fn = instance, fn


class VMTask:
    __slots__ = ("fn", "args", "done", "result")

    def __init__(self, fn, args):
        self.fn, self.args, self.done, self.result = fn, args, False, None


class VMThrow(Exception):
    def __init__(self, value):
        self.value = value
        super().__init__(display(value))


# ---------------------------------------------------------------- compiler
class Scope:
    def __init__(self, parent=None, is_module=False):
        self.parent = parent
        self.is_module = is_module
        self.locals: dict[str, int] = {}
        self.freevars: list[str] = []
        self.consts: set[str] = set()

    def declare(self, name):
        if name not in self.locals:
            self.locals[name] = len(self.locals)
        return self.locals[name]


def _collect_locals(statements, scope: Scope):
    for stmt in statements:
        kind = stmt[0]
        if kind in ("let", "func", "class"):
            scope.declare(stmt[2])
            if kind == "let" and stmt[5]:
                scope.consts.add(stmt[2])
        elif kind == "for":
            scope.declare(stmt[2])
            _collect_locals(stmt[6], scope)
        elif kind == "foreach":
            scope.declare(stmt[2])
            _collect_locals(stmt[4], scope)
        elif kind == "if":
            _collect_locals(stmt[3], scope)
            _collect_locals(stmt[4], scope)
        elif kind == "while":
            _collect_locals(stmt[3], scope)
        elif kind == "try":
            _collect_locals(stmt[2], scope)
            scope.declare(stmt[3])
            _collect_locals(stmt[4], scope)
            _collect_locals(stmt[5], scope)
        elif kind == "import":
            if "/" not in stmt[2] and not stmt[2].endswith(".sad"):
                scope.declare(stmt[2])


def _used_names(statements, bound: set[str], out: set[str]):
    """أسماء حرة تستخدمها دوال متداخلة (لتحديد الخلايا)."""
    def expr(e):
        if isinstance(e, list):
            for item in e:
                expr(item)
            return
        if not isinstance(e, tuple) or not e:
            return
        if e[0] == "var" and len(e) > 2 and isinstance(e[2], str):
            if e[2] not in bound:
                out.add(e[2])
            return
        for part in e[1:]:
            expr(part)

    def collect_into(stmts, bound):
        tmp = Scope()
        _collect_locals(stmts, tmp)
        bound.update(tmp.locals)

    def block(stmts, bound):
        for stmt in stmts:
            kind = stmt[0]
            if kind == "func":
                inner = set(bound) | {p for p, _ in stmt[3]}
                collect_into(stmt[4], inner)
                block(stmt[4], inner)
            elif kind == "class":
                for method in stmt[4]:
                    inner = set(bound) | {p for p, _ in method[3]}
                    collect_into(method[4], inner)
                    block(method[4], inner)
            else:
                for part in stmt[2:]:
                    if isinstance(part, tuple):
                        expr(part)
                    elif isinstance(part, list) and part and isinstance(part[0], tuple):
                        block(part, bound)

    block(statements, bound)


class Compiler:
    def __init__(self):
        self.code = Code()
        self.scope = Scope(is_module=True)
        self.loops: list[dict] = []

    def emit(self, op, arg=None):
        self.code.instructions.append((OP[op], arg))
        return len(self.code.instructions) - 1

    def patch(self, at, target=None):
        op, _ = self.code.instructions[at]
        self.code.instructions[at] = (op, len(self.code.instructions) if target is None else target)

    def resolve(self, name):
        scope = self.scope
        if scope.is_module:
            return ("global", name)
        if name in scope.locals:
            slot = scope.locals[name]
            return ("cell" if slot in self.code.cell_slots else "fast", slot)
        chain = []
        parent = scope.parent
        while parent is not None and not parent.is_module:
            if name in parent.locals or name in parent.freevars:
                for mid in chain:
                    if name not in mid.freevars:
                        mid.freevars.append(name)
                if name not in scope.freevars:
                    scope.freevars.append(name)
                return ("deref", scope.freevars.index(name))
            chain.append(parent)
            parent = parent.parent
        return ("global", name)

    def load_var(self, name):
        kind, arg = self.resolve(name)
        self.emit({"fast": "LOAD_FAST", "cell": "LOAD_CELL",
                   "deref": "LOAD_DEREF", "global": "LOAD_GLOBAL"}[kind], arg)

    def store_var(self, name, line=None):
        if not self.scope.is_module and name in self.scope.consts:
            raise SadError(f"لا يمكن تغيير الثابت: {name}", line)
        kind, arg = self.resolve(name)
        self.emit({"fast": "STORE_FAST", "cell": "STORE_CELL",
                   "deref": "STORE_DEREF", "global": "STORE_GLOBAL"}[kind], arg)

    def compile_module(self, statements) -> Code:
        self.block(statements)
        self.emit("LOAD_CONST", self.code.add_const(None))
        self.emit("RETURN")
        self.code.locals = []
        return self.code

    def compile_function(self, stmt) -> Code:
        outer_code, outer_scope, outer_loops = self.code, self.scope, self.loops
        code = Code(stmt[2])
        code.params = [p for p, _ in stmt[3]]
        code.param_types = [t for _, t in stmt[3]]
        code.ret_type = stmt[5]
        code.is_async = stmt[6]
        scope = Scope(parent=outer_scope)
        for param in code.params:
            scope.declare(param)
        _collect_locals(stmt[4], scope)
        code.locals = [None] * len(scope.locals)
        for name, slot in scope.locals.items():
            code.locals[slot] = name
        used: set[str] = set()
        _used_names(stmt[4], set(code.params), used)
        code.cell_slots = {scope.locals[n] for n in used if n in scope.locals}
        self.code, self.scope, self.loops = code, scope, []
        for pname, ptype in stmt[3]:
            if ptype:
                self.load_var(pname)
                self.emit("CHECK_TYPE", (ptype, stmt[1], pname))
                self.emit("POP")
        self.block(stmt[4])
        self.emit("LOAD_CONST", code.add_const(None))
        if code.ret_type:
            self.emit("CHECK_TYPE", (code.ret_type, stmt[1], f"نتيجة {code.name}"))
        self.emit("RETURN")
        code.freevars = list(scope.freevars)
        self.code, self.scope, self.loops = outer_code, outer_scope, outer_loops
        return code

    def block(self, statements):
        for stmt in statements:
            self.stmt(stmt)

    def stmt(self, stmt):
        kind, line = stmt[0], stmt[1]
        if kind == "let":
            self.expr(stmt[3])
            if stmt[4]:
                self.emit("CHECK_TYPE", (stmt[4], line, stmt[2]))
            if self.scope.is_module and stmt[5]:
                self.emit("DUP")
                self.store_var(stmt[2], line)
                self.emit("LOAD_CONST", self.code.add_const("__ثابت__:" + stmt[2]))
                self.emit("STORE_GLOBAL", "__ثابت__:" + stmt[2])
            else:
                self.store_var(stmt[2], line)
        elif kind == "assign":
            target = stmt[2]
            if target[0] == "var":
                self.expr(stmt[3])
                self.store_var(target[2], line)
            elif target[0] == "attr":
                self.expr(target[2])
                self.expr(stmt[3])
                self.emit("STORE_ATTR", target[3])
            else:
                self.expr(target[2])
                self.expr(target[3])
                self.expr(stmt[3])
                self.emit("STORE_INDEX")
        elif kind == "greeting":
            self.load_var("اطبع")
            self.emit("LOAD_CONST", self.code.add_const("وعليكم السلام ورحمة الله وبركاته" if stmt[2] else "وعليكم السلام"))
            self.emit("CALL", 1)
            self.emit("POP")
        elif kind == "expr":
            self.expr(stmt[2])
            self.emit("POP")
        elif kind == "func":
            fn_code = self.compile_function(stmt)
            self.emit("MAKE_FUNCTION", self.code.add_const(fn_code))
            self.store_var(stmt[2], line)
        elif kind == "class":
            if stmt[3]:
                self.load_var(stmt[3])
            else:
                self.emit("LOAD_CONST", self.code.add_const(None))
            method_names = []
            for method in stmt[4]:
                method_names.append(method[2])
                fn_code = self.compile_function(method)
                self.emit("MAKE_FUNCTION", self.code.add_const(fn_code))
            self.emit("MAKE_CLASS", (stmt[2], tuple(method_names)))
            self.store_var(stmt[2], line)
        elif kind == "if":
            self.expr(stmt[2])
            jump_else = self.emit("JUMP_IF_FALSE")
            self.emit("POP")
            self.block(stmt[3])
            if stmt[4]:
                jump_end = self.emit("JUMP")
                self.patch(jump_else)
                self.emit("POP")
                self.block(stmt[4])
                self.patch(jump_end)
            else:
                jump_end = self.emit("JUMP")
                self.patch(jump_else)
                self.emit("POP")
                self.patch(jump_end)
        elif kind == "while":
            start = len(self.code.instructions)
            self.expr(stmt[2])
            jump_end = self.emit("JUMP_IF_FALSE")
            self.emit("POP")
            loop = {"breaks": [], "continue": start}
            self.loops.append(loop)
            self.block(stmt[3])
            self.loops.pop()
            self.emit("JUMP", start)
            self.patch(jump_end)
            self.emit("POP")
            for at in loop["breaks"]:
                self.patch(at)
        elif kind == "for":
            self.expr(stmt[3])
            self.expr(stmt[4])
            self.expr(stmt[5])
            self.emit("FOR_INIT")
            start = len(self.code.instructions)
            for_next = self.emit("FOR_NEXT")
            self.store_var(stmt[2], line)
            loop = {"breaks": [], "continue": start, "pop_on_break": True}
            self.loops.append(loop)
            self.block(stmt[6])
            self.loops.pop()
            self.emit("JUMP", start)
            self.patch(for_next)
            for at in loop["breaks"]:
                self.patch(at)
        elif kind == "foreach":
            self.expr(stmt[3])
            self.emit("GET_ITER")
            start = len(self.code.instructions)
            for_iter = self.emit("FOR_ITER")
            self.store_var(stmt[2], line)
            loop = {"breaks": [], "continue": start, "pop_on_break": True}
            self.loops.append(loop)
            self.block(stmt[4])
            self.loops.pop()
            self.emit("JUMP", start)
            self.patch(for_iter)
            for at in loop["breaks"]:
                self.patch(at)
        elif kind == "try":
            setup = self.emit("SETUP_TRY")
            self.block(stmt[2])
            self.emit("POP_TRY")
            if stmt[5]:
                self.block(stmt[5])
            jump_end = self.emit("JUMP")
            self.patch(setup)
            if stmt[4]:
                self.store_var(stmt[3], line)
                self.block(stmt[4])
                if stmt[5]:
                    self.block(stmt[5])
            else:
                if stmt[5]:
                    self.block(stmt[5])
                self.emit("RERAISE")
            self.patch(jump_end)
        elif kind == "throw":
            self.expr(stmt[2])
            self.emit("THROW")
        elif kind == "return":
            if stmt[2]:
                self.expr(stmt[2])
            else:
                self.emit("LOAD_CONST", self.code.add_const(None))
            if self.code.ret_type:
                self.emit("CHECK_TYPE", (self.code.ret_type, line, f"نتيجة {self.code.name}"))
            self.emit("RETURN")
        elif kind == "break":
            if self.loops[-1].get("pop_on_break"):
                self.emit("POP")
            at = self.emit("JUMP")
            self.loops[-1]["breaks"].append(at)
        elif kind == "continue":
            loop = self.loops[-1]
            if loop.get("continue") is not None:
                self.emit("JUMP", loop["continue"])
            else:
                at = self.emit("JUMP")
                loop["continues"].append(at)
        elif kind == "import":
            target = stmt[2]
            if "/" in target or target.endswith(".sad"):
                self.emit("IMPORT_FILE", target)
                self.emit("POP")
            else:
                self.emit("IMPORT_MODULE", target)
                self.store_var(target, line)
        else:
            raise SadError(f"عبارة غير مدعومة في البايت‌كود: {kind}", line)

    def expr(self, expr):
        kind, line = expr[0], expr[1]
        if kind == "lit":
            self.emit("LOAD_CONST", self.code.add_const(expr[2]))
        elif kind == "var":
            self.load_var(expr[2])
        elif kind == "list":
            for item in expr[2]:
                self.expr(item)
            self.emit("BUILD_LIST", len(expr[2]))
        elif kind == "dict":
            for key, value in expr[2]:
                self.expr(key)
                self.expr(value)
            self.emit("BUILD_DICT", len(expr[2]))
        elif kind == "not":
            self.expr(expr[2])
            self.emit("UNARY_NOT")
        elif kind == "neg":
            self.expr(expr[2])
            self.emit("UNARY_NEG")
        elif kind == "and":
            self.expr(expr[2])
            jump = self.emit("JUMP_IF_FALSE")
            self.emit("POP")
            self.expr(expr[3])
            self.patch(jump)
        elif kind == "or":
            self.expr(expr[2])
            jump = self.emit("JUMP_IF_TRUE")
            self.emit("POP")
            self.expr(expr[3])
            self.patch(jump)
        elif kind == "index":
            self.expr(expr[2])
            self.expr(expr[3])
            self.emit("LOAD_INDEX")
        elif kind == "attr":
            self.expr(expr[2])
            self.emit("LOAD_ATTR", expr[3])
        elif kind == "await":
            self.expr(expr[2])
            self.emit("AWAIT")
        elif kind == "call":
            self.expr(expr[2])
            for arg in expr[3]:
                self.expr(arg)
            self.emit("CALL", len(expr[3]))
        elif kind == "bin":
            self.expr(expr[3])
            self.expr(expr[4])
            self.emit("BINARY", expr[2])
        else:
            raise SadError(f"تعبير غير مدعوم في البايت‌كود: {kind}", line)


def compile_bytecode(source: str) -> Code:
    return Compiler().compile_module(Parser(tokenize(source)).parse())


# ------------------------------------------------------------------- VM
class VM:
    def __init__(self, out: Callable[[str], None] | None = None, input_fn=input,
                 base_dir: str | None = None):
        self.out = out or (lambda s: print(s))
        self.input_fn = input_fn
        self.base_dir = base_dir or os.getcwd()
        self._modules: dict[str, dict] = {}
        self.globals = self._make_globals()

    def _make_globals(self) -> dict:
        interp = Interpreter(out=self.out, input_fn=self.input_fn, base_dir=self.base_dir)
        globals_ = dict(interp.globals.values)
        globals_["طبق"] = lambda fn, lst: [self.call(fn, [x]) for x in lst]
        globals_["صفّي"] = lambda fn, lst: [x for x in lst if self.call(fn, [x])]
        globals_["صفي"] = globals_["صفّي"]
        globals_["اختزل"] = self._reduce
        globals_["اطبع"] = lambda *a: self.out(" ".join(self._display(x) for x in a))
        globals_["نص"] = self._display
        globals_["نوع"] = lambda v: (v.cls.name if isinstance(v, VMInstance)
                                     else "صنف" if isinstance(v, VMClass)
                                     else "مهمة" if isinstance(v, VMTask)
                                     else type_name(v))
        return globals_

    def _display(self, value) -> str:
        if isinstance(value, VMInstance):
            return f"<{value.cls.name}>"
        if isinstance(value, VMClass):
            return f"<صنف {value.name}>"
        if isinstance(value, VMTask):
            return "<مهمة>"
        if isinstance(value, list):
            return "[" + "، ".join(f'"{v}"' if isinstance(v, str) else self._display(v)
                                    for v in value) + "]"
        if isinstance(value, dict):
            return "{" + "، ".join(
                f'"{k}": {self._display(v)}' if isinstance(k, str)
                else f"{self._display(k)}: {self._display(v)}"
                for k, v in value.items()) + "}"
        return display(value)

    def _reduce(self, fn, lst, start=None):
        items = list(lst)
        acc = start if start is not None else items.pop(0)
        for item in items:
            acc = self.call(fn, [acc, item])
        return acc

    def run_source(self, source: str):
        return self.execute(compile_bytecode(source), self.globals)

    def run_code(self, code: Code):
        return self.execute(code, self.globals)

    def call(self, fn, args):
        if isinstance(fn, VMBoundMethod):
            return self.call(fn.fn, [fn.instance, *args])
        if isinstance(fn, VMClass):
            instance = VMInstance(fn)
            init = fn.find_method("إنشاء") or fn.find_method("انشاء")
            if init is not None:
                self.call(init, [instance, *args])
            elif args:
                raise SadError(f"الصنف {fn.name} لا يأخذ معاملات")
            return instance
        if isinstance(fn, VMFunction):
            if len(args) != len(fn.code.params):
                raise SadError(f"الدالة {fn.code.name} تتوقع {len(fn.code.params)} معاملاً، وصلها {len(args)}")
            if fn.code.is_async:
                return VMTask(fn, args)
            return self._run_frame(fn.code, fn.closure, fn.globals,
                                   self._slots(fn.code, args))
        if callable(fn):
            try:
                return fn(*args)
            except (SadError, VMThrow):
                raise
            except Exception as exc:
                raise SadError(str(exc))
        raise SadError("هذا ليس دالة يمكن استدعاؤها")

    @staticmethod
    def _slots(code: Code, args=()):
        if code.cell_slots:
            slots = [Cell() if i in code.cell_slots else None
                     for i in range(len(code.locals))]
            for i, arg in enumerate(args):
                if i in code.cell_slots:
                    slots[i].value = arg
                else:
                    slots[i] = arg
            return slots
        slots = [None] * len(code.locals)
        slots[:len(args)] = args
        return slots

    def execute(self, code: Code, globals_: dict):
        return self._run_frame(code, (), globals_, self._slots(code))

    def _import_module(self, name, globals_):
        lib = make_stdlib().get(name)
        if lib is not None:
            return lib
        path = find_sad_module(name, self.base_dir)
        if path is None:
            raise SadError(f"وحدة غير موجودة: {name}")
        if path in self._modules:
            return self._modules[path]
        exports: dict = {}
        self._modules[path] = exports
        module_globals = self._make_globals()
        old = self.base_dir
        self.base_dir = os.path.dirname(path)
        try:
            with open(path, encoding="utf-8") as fh:
                self.execute(compile_bytecode(fh.read()), module_globals)
        finally:
            self.base_dir = old
        builtins = self._make_globals()
        exports.update({k: v for k, v in module_globals.items()
                        if k not in builtins and not k.startswith("__ثابت__:")})
        return exports

    def _import_file(self, target, globals_):
        path = target if os.path.isabs(target) else os.path.join(self.base_dir, target)
        if not os.path.exists(path) and not path.endswith(".sad"):
            path += ".sad"
        if not os.path.exists(path):
            raise SadError(f"وحدة غير موجودة: {target}")
        old = self.base_dir
        self.base_dir = os.path.dirname(os.path.realpath(path))
        try:
            with open(path, encoding="utf-8") as fh:
                self.execute(compile_bytecode(fh.read()), globals_)
        finally:
            self.base_dir = old
        return None

    def _run_frame(self, code: Code, closure, globals_, slots):
        instructions = code.instructions
        consts = code.consts
        stack: list = []
        append, pop = stack.append, stack.pop
        handlers: list = []
        pc = 0
        while pc < len(instructions):
            op, arg = instructions[pc]
            pc += 1
            try:
                if op == 0:    # LOAD_CONST
                    append(consts[arg])
                elif op == 1:  # LOAD_FAST
                    append(slots[arg])
                elif op == 2:  # LOAD_CELL
                    append(slots[arg].value)
                elif op == 3:  # LOAD_DEREF
                    append(closure[arg].value)
                elif op == 4:  # LOAD_GLOBAL
                    try:
                        append(globals_[arg])
                    except KeyError:
                        raise SadError(f"متغير غير معرّف: {arg}")
                elif op == 5:  # STORE_FAST
                    slots[arg] = pop()
                elif op == 6:  # STORE_CELL
                    slots[arg].value = pop()
                elif op == 7:  # STORE_DEREF
                    closure[arg].value = pop()
                elif op == 8:  # STORE_GLOBAL
                    if "__ثابت__:" + arg in globals_ and arg in globals_:
                        raise SadError(f"لا يمكن تغيير الثابت: {arg}")
                    globals_[arg] = pop()
                elif op == 9:  # POP
                    pop()
                elif op == 10:  # DUP
                    append(stack[-1])
                elif op == 11:  # BUILD_LIST
                    if arg:
                        items = stack[-arg:]
                        del stack[-arg:]
                        append(list(items))
                    else:
                        append([])
                elif op == 12:  # BUILD_DICT
                    result = {}
                    if arg:
                        items = stack[-2 * arg:]
                        del stack[-2 * arg:]
                        for i in range(0, len(items), 2):
                            result[items[i]] = items[i + 1]
                    append(result)
                elif op == 13:  # BINARY
                    right = pop()
                    left = pop()
                    if arg == "+":
                        append(display(left) + display(right)
                               if isinstance(left, str) or isinstance(right, str)
                               else left + right)
                    elif arg == "-":
                        append(left - right)
                    elif arg == "*":
                        append(left * right)
                    elif arg == "<":
                        append(left < right)
                    elif arg == "<=":
                        append(left <= right)
                    elif arg == ">":
                        append(left > right)
                    elif arg == ">=":
                        append(left >= right)
                    elif arg == "==":
                        append(left == right)
                    elif arg == "!=":
                        append(left != right)
                    else:
                        append(self._binary(arg, left, right))
                elif op == 14:
                    append(not pop())
                elif op == 15:
                    append(-pop())
                elif op == 16:  # JUMP
                    pc = arg
                elif op == 17:  # JUMP_IF_FALSE (يبقي القيمة)
                    if not stack[-1]:
                        pc = arg
                elif op == 18:  # JUMP_IF_TRUE
                    if stack[-1]:
                        pc = arg
                elif op == 19:  # CALL
                    if arg:
                        args = stack[-arg:]
                        del stack[-arg:]
                    else:
                        args = []
                    fn = pop()
                    if type(fn) is VMFunction and not fn.code.is_async:
                        if len(args) != len(fn.code.params):
                            raise SadError(f"الدالة {fn.code.name} تتوقع {len(fn.code.params)} معاملاً، وصلها {len(args)}")
                        append(self._run_frame(fn.code, fn.closure, fn.globals,
                                               self._slots(fn.code, list(args))))
                    else:
                        append(self.call(fn, list(args)))
                elif op == 20:  # RETURN
                    return pop() if stack else None
                elif op == 21:  # MAKE_FUNCTION
                    fn_code = consts[arg]
                    cells = []
                    for free in fn_code.freevars:
                        if free in code.locals:
                            slot = code.locals.index(free)
                            cells.append(slots[slot] if slot in code.cell_slots
                                         else Cell(slots[slot]))
                        else:
                            idx = code.freevars.index(free)
                            cells.append(closure[idx])
                    append(VMFunction(fn_code, tuple(cells), globals_))
                elif op == 22:  # MAKE_CLASS
                    name, method_names = arg
                    methods = {}
                    fns = stack[-len(method_names):] if method_names else []
                    if method_names:
                        del stack[-len(method_names):]
                    for mname, mfn in zip(method_names, fns):
                        methods[mname] = mfn
                    base = pop()
                    if base is not None and not isinstance(base, VMClass):
                        raise SadError(f"{name}: الصنف الأب ليس صنفاً")
                    append(VMClass(name, base, methods))
                elif op == 23:  # LOAD_ATTR
                    obj = pop()
                    append(self._load_attr(obj, arg))
                elif op == 24:  # STORE_ATTR
                    value = pop()
                    obj = pop()
                    if isinstance(obj, VMInstance):
                        obj.fields[arg] = value
                    elif isinstance(obj, dict):
                        obj[arg] = value
                    else:
                        raise SadError("لا يمكن إسناد خاصية إلى هذه القيمة")
                elif op == 25:  # LOAD_INDEX
                    index = pop()
                    obj = pop()
                    try:
                        append(obj[index])
                    except Exception:
                        raise SadError("فهرس خارج النطاق أو غير صالح")
                elif op == 26:  # STORE_INDEX
                    value = pop()
                    index = pop()
                    obj = pop()
                    try:
                        obj[index] = value
                    except Exception:
                        raise SadError("فهرس غير صالح للإسناد")
                elif op == 27:  # GET_ITER
                    obj = pop()
                    append(iter(obj.keys() if isinstance(obj, dict) else obj))
                elif op == 28:  # FOR_ITER
                    try:
                        append(next(stack[-1]))
                    except StopIteration:
                        pop()
                        pc = arg
                elif op == 29:  # SETUP_TRY
                    handlers.append((arg, len(stack)))
                elif op == 30:  # POP_TRY
                    handlers.pop()
                elif op == 31:  # THROW
                    raise VMThrow(pop())
                elif op == 32:  # RERAISE
                    raise VMThrow(pop())
                elif op == 33:  # IMPORT_MODULE
                    append(self._import_module(arg, globals_))
                elif op == 34:  # IMPORT_FILE
                    append(self._import_file(arg, globals_))
                elif op == 35:  # CHECK_TYPE
                    type_name_, line, name = arg
                    check_type(stack[-1], type_name_, line, name)
                elif op == 36:  # AWAIT
                    value = pop()
                    if isinstance(value, VMTask):
                        if not value.done:
                            fn = value.fn
                            value.result = self._run_frame(
                                fn.code, fn.closure, fn.globals,
                                self._slots(fn.code, value.args))
                            value.done = True
                        append(value.result)
                    else:
                        append(value)
                elif op == 37:  # FOR_INIT: [start, end, step] -> state
                    step = pop()
                    end = pop()
                    start = pop()
                    if step == 0:
                        raise SadError("خطوة التكرار لا يمكن أن تكون صفراً")
                    append([start, end, step])
                elif op == 38:  # FOR_NEXT
                    state = stack[-1]
                    current, end, step = state
                    if (current > end) if step > 0 else (current < end):
                        pop()
                        pc = arg
                    else:
                        state[0] = current + step
                        append(current)
                else:
                    raise SadError(f"تعليمة بايت‌كود غير معروفة: {op}")
            except (VMThrow, SadError) as exc:
                if not handlers:
                    raise
                handler_pc, depth = handlers.pop()
                del stack[depth:]
                append(exc.value if isinstance(exc, VMThrow) else str(exc))
                pc = handler_pc
        return None

    @staticmethod
    def _load_attr(obj, attr):
        if isinstance(obj, VMInstance):
            if attr in obj.fields:
                return obj.fields[attr]
            method = obj.cls.find_method(attr)
            if method is not None:
                return VMBoundMethod(obj, method)
            raise SadError(f"لا توجد خاصية {attr} في {obj.cls.name}")
        if isinstance(obj, dict):
            if attr in obj:
                return obj[attr]
            raise SadError(f"لا يوجد مفتاح {attr}")
        raise SadError(f"لا توجد خاصية {attr} في {type_name(obj)}")

    @staticmethod
    def _binary(op, left, right):
        try:
            if op == "+":
                if isinstance(left, str) or isinstance(right, str):
                    return display(left) + display(right)
                return left + right
            if op == "-":
                return left - right
            if op == "*":
                return left * right
            if op == "/":
                if right == 0:
                    raise SadError("القسمة على صفر غير ممكنة")
                result = left / right
                return int(result) if float(result).is_integer() else result
            if op == "%":
                if right == 0:
                    raise SadError("القسمة على صفر غير ممكنة")
                return left % right
            if op == "**":
                return left ** right
            if op == "==":
                return left == right
            if op == "!=":
                return left != right
            if op == "<":
                return left < right
            if op == ">":
                return left > right
            if op == "<=":
                return left <= right
            if op == ">=":
                return left >= right
        except SadError:
            raise
        except Exception:
            raise SadError(f"لا يمكن تنفيذ {op} على {display(left)} و {display(right)}")
        raise SadError(f"عامل غير معروف: {op}")


def run_bytecode(source: str, out=None, input_fn=input, base_dir=None):
    vm = VM(out=out, input_fn=input_fn, base_dir=base_dir)
    return vm.run_source(source)


# ------------------------------------------------------------ .sadbc format
class _Writer:
    def __init__(self):
        self.buf = bytearray()

    def uvarint(self, value: int):
        while True:
            byte = value & 0x7F
            value >>= 7
            if value:
                self.buf.append(byte | 0x80)
            else:
                self.buf.append(byte)
                return

    def zigzag(self, value: int):
        self.uvarint((value << 1) ^ (value >> 63) if value >= 0 else ((-value << 1) - 1))

    def text(self, value: str):
        data = value.encode("utf-8")
        self.uvarint(len(data))
        self.buf += data

    def value(self, v):
        if v is None:
            self.buf.append(0)
        elif v is True:
            self.buf.append(1)
        elif v is False:
            self.buf.append(2)
        elif isinstance(v, int):
            self.buf.append(3)
            self.zigzag(v)
        elif isinstance(v, float):
            self.buf.append(4)
            self.buf += struct.pack(">d", v)
        elif isinstance(v, str):
            self.buf.append(5)
            self.text(v)
        elif isinstance(v, (tuple, list)):
            self.buf.append(6)
            self.uvarint(len(v))
            for item in v:
                self.value(item)
        elif isinstance(v, Code):
            self.buf.append(7)
            self.code(v)
        else:
            raise SadError(f"لا يمكن حفظ ثابت من نوع {type(v).__name__} في .sadbc")

    def code(self, code: Code):
        self.text(code.name)
        self.buf.append(1 if code.is_async else 0)
        self.value(code.ret_type)
        self.uvarint(len(code.params))
        for param, ptype in zip(code.params, code.param_types or [None] * len(code.params)):
            self.text(param)
            self.value(ptype)
        self.uvarint(len(code.locals))
        for name in code.locals:
            self.text(name or "")
        self.uvarint(len(code.freevars))
        for name in code.freevars:
            self.text(name)
        self.uvarint(len(code.cell_slots))
        for slot in sorted(code.cell_slots):
            self.uvarint(slot)
        self.uvarint(len(code.consts))
        for const in code.consts:
            self.value(const)
        self.uvarint(len(code.instructions))
        for op, arg in code.instructions:
            self.buf.append(op)
            self.value(arg)


class _Reader:
    def __init__(self, data: bytes):
        self.data, self.pos = data, 0

    def byte(self) -> int:
        if self.pos >= len(self.data):
            raise SadError("ملف .sadbc تالف: نهاية مفاجئة")
        value = self.data[self.pos]
        self.pos += 1
        return value

    def uvarint(self) -> int:
        result, shift = 0, 0
        while True:
            byte = self.byte()
            result |= (byte & 0x7F) << shift
            if not byte & 0x80:
                return result
            shift += 7
            if shift > 70:
                raise SadError("ملف .sadbc تالف: رقم كبير جداً")

    def zigzag(self) -> int:
        value = self.uvarint()
        return (value >> 1) if value % 2 == 0 else -((value + 1) >> 1)

    def text(self) -> str:
        length = self.uvarint()
        chunk = self.data[self.pos:self.pos + length]
        if len(chunk) != length:
            raise SadError("ملف .sadbc تالف: نص ناقص")
        self.pos += length
        return chunk.decode("utf-8")

    def value(self):
        tag = self.byte()
        if tag == 0:
            return None
        if tag == 1:
            return True
        if tag == 2:
            return False
        if tag == 3:
            return self.zigzag()
        if tag == 4:
            chunk = self.data[self.pos:self.pos + 8]
            if len(chunk) != 8:
                raise SadError("ملف .sadbc تالف: عدد عشري ناقص")
            self.pos += 8
            return struct.unpack(">d", chunk)[0]
        if tag == 5:
            return self.text()
        if tag == 6:
            return tuple(self.value() for _ in range(self.uvarint()))
        if tag == 7:
            return self.code()
        raise SadError("ملف .sadbc تالف: وسم ثابت غير معروف")

    def code(self) -> Code:
        code = Code(self.text())
        code.is_async = bool(self.byte())
        code.ret_type = self.value()
        for _ in range(self.uvarint()):
            code.params.append(self.text())
            code.param_types.append(self.value())
        code.locals = [self.text() for _ in range(self.uvarint())]
        code.freevars = [self.text() for _ in range(self.uvarint())]
        code.cell_slots = {self.uvarint() for _ in range(self.uvarint())}
        code.consts = [self.value() for _ in range(self.uvarint())]
        for _ in range(self.uvarint()):
            op = self.byte()
            if op >= len(OPCODES):
                raise SadError("ملف .sadbc تالف: تعليمة غير معروفة")
            code.instructions.append((op, self.value()))
        return code


def dumps_bytecode(code: Code) -> bytes:
    writer = _Writer()
    writer.code(code)
    payload = bytes(writer.buf)
    return MAGIC + hashlib.sha256(payload).digest() + payload


def loads_bytecode(data: bytes) -> Code:
    if not data.startswith(MAGIC):
        raise SadError("ليس ملف بايت‌كود صاد (.sadbc) صالحاً")
    payload = data[len(MAGIC) + 32:]
    if hashlib.sha256(payload).digest() != data[len(MAGIC):len(MAGIC) + 32]:
        raise SadError("ملف .sadbc تالف: بصمة التحقق لا تطابق")
    reader = _Reader(payload)
    code = reader.code()
    if reader.pos != len(payload):
        raise SadError("ملف .sadbc تالف: بيانات زائدة")
    return code


def compile_file(source_path: str, out_path: str | None = None) -> str:
    with open(source_path, encoding="utf-8") as fh:
        code = compile_bytecode(fh.read())
    out_path = out_path or os.path.splitext(source_path)[0] + ".sadbc"
    with open(out_path, "wb") as fh:
        fh.write(dumps_bytecode(code))
    return out_path


def run_sadbc(path: str, out=None, input_fn=input):
    with open(path, "rb") as fh:
        code = loads_bytecode(fh.read())
    vm = VM(out=out, input_fn=input_fn,
            base_dir=os.path.dirname(os.path.abspath(path)))
    return vm.run_code(code)


def disassemble(code: Code, indent: int = 0) -> str:
    lines = ["  " * indent + f"== {code.name}({', '.join(code.params)}) =="]
    for i, (op, arg) in enumerate(code.instructions):
        extra = ""
        if OPCODES[op] == "LOAD_CONST":
            const = code.consts[arg]
            extra = f"  ; {const.name if isinstance(const, Code) else const!r}"
        elif arg is not None:
            extra = f"  {arg!r}"
        lines.append("  " * indent + f"{i:4d} {OPCODES[op]}{extra}")
    for const in code.consts:
        if isinstance(const, Code):
            lines.append(disassemble(const, indent + 1))
    return "\n".join(lines)
