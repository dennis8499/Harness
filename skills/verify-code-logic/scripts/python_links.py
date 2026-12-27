"""Resolve project imports and explicit class inheritance without importing the product."""

import ast
from collections import defaultdict


def modules(path):
    name = path[:-3].replace("/", ".").removesuffix(".__init__")
    yield name
    if name.startswith("src."):
        yield name[4:]


class PythonLinks:
    def __init__(self, files):
        self.files = defaultdict(set)
        for path in files:
            for name in modules(path):
                self.files[name].add(path)
        self.imports = defaultdict(set)
        self.parents = defaultdict(set)
        self.methods = {}

    def scan(self, path, tree):
        package = path.split("/")[:-1]
        aliases = {}
        top_level = set(tree.body)
        local_classes = {node.name for node in tree.body if isinstance(node, ast.ClassDef)}
        deps = self.imports[path]

        def include(name):
            while name:
                deps.update(self.files.get(name, ()))
                name = name.rpartition(".")[0]

        # Loading a submodule also executes the package initializers.
        include(".".join(package))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                depth = len(package) - node.level + 1
                parts = package[:depth] if node.level else []
                prefix = ".".join(filter(None, (*parts, node.module)))
                include(prefix)
                for item in node.names:
                    full = ".".join(filter(None, (prefix, item.name)))
                    include(full)
                    if node in top_level:
                        alias = item.asname or item.name
                        aliases[alias] = full
                        # A public import can be the next step between a base name
                        # and its definition, e.g. package/__init__.py re-exports.
                        origins = self.files.get(prefix, ())
                        if len(origins) == 1 and item.name != "*" and alias not in local_classes:
                            self.parents[path, alias].add((next(iter(origins)), item.name))
            elif isinstance(node, ast.Import):
                for item in node.names:
                    include(item.name)
                    if node in top_level and item.asname:
                        aliases[item.asname] = item.name
            elif isinstance(node, ast.Call) and (
                getattr(node.func, "id", "") in ("__import__", "import_module")
                or getattr(node.func, "attr", "") == "import_module"
            ):
                # An arbitrary module name can depend on any local Python source.
                for paths in self.files.values():
                    deps.update(paths)

        for cls in tree.body:
            if not isinstance(cls, ast.ClassDef):
                continue
            for base in cls.bases:
                base = base.value if isinstance(base, ast.Subscript) else base
                name = ast.unparse(base)
                head, dot, tail = name.partition(".")
                module, _, symbol = (aliases.get(head, head) + dot + tail).rpartition(".")
                paths = self.files.get(module, ()) if module else {path}
                if len(paths) == 1:
                    self.parents[path, cls.name].add((next(iter(paths)), symbol))
            for method in cls.body:
                if isinstance(method, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    self.methods[path, cls.name, method.name] = method

    @staticmethod
    def closure(edges, start):
        pending, seen = [start], {start}
        while pending:
            for item in edges.get(pending.pop(), ()):
                if item not in seen:
                    seen.add(item)
                    pending.append(item)
        return seen - {start}

    def dependencies(self, path):
        return sorted(self.closure(self.imports, path))

    def implements(self, declaration, candidate):
        base = (declaration["path"], declaration["owner"])
        owner = (candidate["path"], candidate["owner"])
        if base not in self.closure(self.parents, owner):
            return False
        name = declaration["name"]
        a, b = self.methods.get((*base, name)), self.methods.get((*owner, name))
        if a is None or b is None or type(a) is not type(b):
            return False
        if any(ast.unparse(d).split(".")[-1] == "abstractmethod" for d in b.decorator_list):
            return False
        return method_signature(a) == method_signature(b)


def method_signature(method):
    args = method.args
    decorators = {ast.unparse(d).split(".")[-1] for d in method.decorator_list}
    skip = 0 if "staticmethod" in decorators else 1

    def annotation(value):
        return ast.unparse(value) if value is not None else None

    positional = [*args.posonlyargs, *args.args]
    return (
        decorators & {"classmethod", "staticmethod"},
        [(None if i < len(args.posonlyargs) else p.arg, annotation(p.annotation))
         for i, p in enumerate(positional) if i >= skip],
        len(args.defaults),
        [(p.arg, annotation(p.annotation), d is None) for p, d in zip(args.kwonlyargs, args.kw_defaults)],
        (args.vararg is not None, annotation(args.vararg.annotation) if args.vararg else None),
        (args.kwarg is not None, annotation(args.kwarg.annotation) if args.kwarg else None),
        annotation(method.returns),
    )
