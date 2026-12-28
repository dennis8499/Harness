"""Resolve project imports and explicit class inheritance without importing the product."""

import ast
from collections import ChainMap, defaultdict


def modules(path):
    name = path[:-3].replace("/", ".").removesuffix(".__init__")
    yield name
    if name.startswith("src."):
        yield name[4:]


def _assigned(target, value):
    """Associate each name with its RHS, including sequence unpacking."""
    if not isinstance(target, (ast.Tuple, ast.List)):
        yield target, value
        return
    items = target.elts
    star = next((i for i, item in enumerate(items) if isinstance(item, ast.Starred)), len(items))
    literal = isinstance(value, (ast.Tuple, ast.List)) and not any(isinstance(v, ast.Starred) for v in value.elts)
    for i, item in enumerate(items):
        if i == star:
            end = i + 1 - len(items)
            key = ast.Slice(lower=ast.Constant(i), upper=ast.Constant(end) if end else None)
            item = item.value
        else:
            key = ast.Constant(i if i < star else i - len(items))
        if literal and (star == len(items) == len(value.elts)
                        or star < len(items) <= len(value.elts) + 1):
            if i == star:
                part = ast.List(elts=value.elts[i:end or None], ctx=ast.Load())
            else:
                part = value.elts[key.value]
        else:
            part = ast.Subscript(value=value, slice=key, ctx=ast.Load())
        yield from _assigned(item, part)


_LOADERS = ("import_module", "__import__", "run_module", "run_path",
            "SourceFileLoader", "spec_from_file_location")


class _Aliases(dict):
    """Imported names and methods bound to a list before a later call."""

    def __init__(self):
        super().__init__()
        self.bound = {}
        self.epochs = {}
        self.variants = {}
        self.public = {}
        self.constants = {}
        self.parameters = {}
        self.expanded = {}
        self.indexed = {}
        self.containers = {}
        self.prior_defaults = {}
        self.call_views = {}
        self.earlier_inputs = set()
        self.earlier_members = {}
        self.setter_values = set()
        self.branches = {}

    def with_constants(self, args, values):
        from copy import copy

        aliases = copy(self)
        aliases.constants = self.constants.copy()
        for arg in (*args.posonlyargs, *args.args, *args.kwonlyargs):
            if arg.arg in values:
                for node in self.parameters.get(arg, ()):
                    aliases.constants[node] = values[arg.arg]
        return aliases

    def method(self, func):
        func = self.indexed.get(func, func)
        if isinstance(func, ast.Attribute):
            return func.value, func.attr
        return func, self.bound.get(func)

    def argument(self, node, position, keyword):
        """Read one input from this call, including fixed *args and **kwargs."""
        call = self.expanded.get(node, node)
        # A wrapper can forward only **kwargs through f(*args, **kwargs).
        # An unresolved star is not a positional value and cannot obscure
        # a keyword explicitly supplied in a valid call.
        value = next((kw.value for kw in call.keywords if kw.arg == keyword), None)
        if value is None and position < len(call.args):
            if any(isinstance(v, ast.Starred) for v in call.args[:position + 1]):
                return None
            value = call.args[position]
        value = self.indexed.get(value, value)
        return self.constants.get(value, value)

    def redirect(self, node, func):
        """A forwarded call keeps the caller's argument expansion."""
        call = self.expanded.get(node, node)
        return ast.Call(func=func, args=call.args, keywords=call.keywords)


PATH_METHODS = {"insert", "append", "extend", "remove", "pop", "sort", "reverse", "clear", "copy"}


def _runtime_guard(test, bindings, aliases):
    """Only fold constants and type guards whose imports are still in scope."""
    if isinstance(test, ast.Constant):
        return bool(test.value)
    if isinstance(test, ast.Name):
        ref = bindings.get(test.id)
        if isinstance(ref, ast.Constant) and isinstance(ref.value, bool):
            return ref.value
        if ref == "typing.TYPE_CHECKING" or aliases.get(ref) == "typing.TYPE_CHECKING":
            return False
    if (isinstance(test, ast.Attribute) and test.attr == "TYPE_CHECKING"
            and isinstance(test.value, ast.Name) and bindings.get(test.value.id) == "typing"):
        return False
    if isinstance(test, ast.UnaryOp) and isinstance(test.op, ast.Not):
        value = _runtime_guard(test.operand, bindings, aliases)
        return None if value is None else not value
    if isinstance(test, ast.BoolOp):
        stop = isinstance(test.op, ast.Or)
        for part in test.values:
            value = _runtime_guard(part, bindings, aliases)
            if value is None or value == stop:
                return value
        return not stop
    if (isinstance(test, ast.Compare) and len(test.ops) == 1
            and isinstance(test.ops[0], (ast.Is, ast.IsNot, ast.Eq, ast.NotEq))
            and isinstance(test.comparators[0], ast.Constant) and isinstance(test.comparators[0].value, bool)
            and isinstance(test.left, (ast.Name, ast.Attribute))):
        value = _runtime_guard(test.left, bindings, aliases)
        if value is not None:
            return (value == test.comparators[0].value) == isinstance(test.ops[0], (ast.Is, ast.Eq))


def python_aliases(tree, values=None, assignments=None, *, earlier=None, arguments=None):
    """Map each name to an explicit import without leaking between scopes."""
    def bind(node, bindings):
        ref = bindings.get(node.id)
        # Capturing the builtin in a default or passing it to a helper has
        # the same dependency effect as spelling builtins.__import__.
        if ref is None and node.id == "__import__":
            ref = "builtins.__import__"
        if isinstance(ref, tuple):
            ref, aliases.bound[node] = ref
        if isinstance(ref, ast.AST) and ref in literals:
            literals[node] = literals[ref]
            if isinstance(literals[node], ast.Constant):
                aliases.constants[node] = literals[node]
        elif isinstance(ref, ast.arg):
            aliases.parameters.setdefault(ref, []).append(node)
        elif isinstance(ref, str):
            aliases[node] = ref
        elif ref is not None:
            if isinstance(ref, ast.Constant):
                aliases.constants[node] = ref
            elif isinstance(ref, ast.alias):
                aliases[node] = aliases[ref]
            elif ref in aliases:
                aliases[node] = aliases[ref]
            elif isinstance(ref, ast.Attribute):
                original = python_name(ref, aliases)
                if original == "sys.path" or original.partition(".")[0] in modules:
                    aliases[node] = original
            if isinstance(ref, (ast.Tuple, ast.List, ast.Dict, ast.Call, ast.BinOp)):
                literals[node] = ref
            if values is not None:
                values[node] = ref

    def shadow(name):
        if name == "__import__":
            # Do not fall through to the builtin after a local definition.
            bindings[name] = ""
        else:
            bindings.pop(name, None)

    def record(stmt, name):
        if stmt in top and earlier is None:
            history.setdefault(name, []).append((stmt, bindings.get(name)))

    def file_input(ref):
        item = _literal(ref, literals)
        if values:
            item = values.get(item, item)
        return (isinstance(item, ast.Call)
                and (python_loader(item, aliases) in ("spec_from_file_location", "SourceFileLoader")
                     or python_name(item.func, aliases) in ("importlib.util.module_from_spec",
                                                            "importlib.util.spec_from_loader"))
                or isinstance(item, ast.Attribute) and item.attr in ("loader", "__loader__", "__spec__",
                                                                     "exec_module", "load_module",
                                                                     "get_source", "get_code"))

    def import_effect(ref, paths):
        if file_input(ref):
            return True
        # Container members can refer to a previously bound path literal.
        if isinstance(ref, ast.Name):
            ref = _literal(ref, literals)
        if paths and (
                isinstance(ref, ast.Constant) and isinstance(ref.value, str)
                or isinstance(ref, ast.BinOp) and isinstance(ref.op, (ast.Div, ast.Add))
                or isinstance(ref, ast.Attribute) and ref.attr == "parent"
                or isinstance(ref, ast.Subscript) and isinstance(ref.value, ast.Attribute) and ref.value.attr == "parents"
                or isinstance(ref, ast.Call) and (
                    isinstance(ref.func, ast.Name) and ref.func.id in ("Path", "str")
                    or isinstance(ref.func, ast.Attribute) and ref.func.attr in (
                        "joinpath", "resolve", "absolute", "as_posix", "__fspath__", "with_name"))):
            return True
        if isinstance(ref, (ast.Dict, ast.List, ast.Tuple)):
            leaves, _ = _container_items(ref, literals)
            return any(import_effect(value, paths) for value in leaves.values()
                       if not isinstance(value, (ast.Dict, ast.List, ast.Tuple)))
        if isinstance(ref, tuple):
            ref = ref[0]
        if isinstance(ref, ast.Call):
            ref = ref.func
        name = ref if isinstance(ref, str) else python_name(ref, aliases)
        return (name == "sys" or name.startswith("sys.path") or name.rpartition(".")[2] in _LOADERS
                or isinstance(ref, ast.alias) or "." in name and name.partition(".")[0] in modules)

    aliases, modules = _Aliases(), set()
    spreads, containers, literals = [], [], {}
    parents, states, snapshots, defaults = {}, {}, {}, {}
    nested_reads = {}
    class_states = {}
    member_epochs = None

    def input_key(item):
        nonlocal member_epochs
        item = aliases.constants.get(item, item)
        if isinstance(item, ast.Name) and values and item not in aliases.bound:
            item = values.get(item, item)
        if isinstance(item, ast.Constant):
            return type(item.value), item.value
        if (isinstance(item, ast.Attribute) and item.attr in PATH_METHODS
                and python_name(item.value, aliases) == "sys.path"):
            return ast.Attribute, input_key(item.value), item.attr
        if (isinstance(item, ast.Attribute) and isinstance(item.value, ast.Name)
                and aliases.get(item.value) in modules):
            if member_epochs is None:
                member_epochs = _member_epochs(tree)
            times, unknown = member_epochs
            if item.attr not in unknown:
                return ast.Attribute, aliases[item.value], item.attr, times.get(item, 0)
        return item

    def watch(frame, base, key):
        # A write in this frame only changes the environment of its
        # descendants. Local reads already use the current statement.
        while frame in parents:
            frame = parents[frame]
            if base in states[frame]:
                nested_reads.setdefault(frame, defaultdict(set))[base].add(key)
    scopes = [(tree, {})]
    while scopes:
        scope, inherited = scopes.pop()
        history, top = {}, set(scope.body) if isinstance(scope.body, list) else set()
        pending = len(scopes)
        bindings = inherited.copy()
        state = class_states.get(scope, states.get(parents.get(scope), {}))
        view = ChainMap(state, literals) if state else literals
        setters = {}
        if isinstance(scope, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            for param in ast.iter_child_nodes(scope.args):
                if isinstance(param, ast.arg):
                    if param.arg == "sys" or param.arg in _LOADERS:
                        # A formal name alone does not identify a standard
                        # module or loader. An explicit argument can do so.
                        bindings[param.arg] = ""
                    else:
                        bindings[param.arg] = param
            if arguments:
                # A captured receiver may belong to a different module.
                # Its aliases are determined by the caller.
                for param, value in arguments.get(scope, {}).items():
                    received = value[0] if isinstance(value, tuple) else value
                    if isinstance(received, (ast.alias, ast.Name, ast.Attribute)):
                        aliases[received] = "sys.path"
                    bindings[param] = value
                # Shared subcontainers have one set of synthetic names.
                subtree = [v for v in arguments.get(scope, {}).values() if isinstance(v, (ast.Tuple, ast.Dict))]
                bound_nodes = set()
                while subtree:
                    item = subtree.pop()
                    if item not in bound_nodes:
                        bound_nodes.add(item)
                        if isinstance(item, ast.Name):
                            bind(item, bindings)
                        else:
                            subtree.extend(ast.iter_child_nodes(item))
        # Decorators and default arguments run in the defining frame.
        nodes = ([scope.body] if isinstance(scope, ast.Lambda) else list(reversed(scope.body)))
        while nodes:
            node = nodes.pop()
            if isinstance(node, tuple):
                # Record a direct alias or a copy only after reading its RHS.
                stmt, name, expr = node
                if name is None and expr is None:
                    # Materialize the keys of shallow copies at construction.
                    # Their values retain any references to nested objects.
                    members = _mapping_values(stmt, view)
                    if members or _empty_mapping(stmt, view):
                        literals[stmt] = _mapping(members)
                    continue
                # Defer writes until both the target and its new value
                # have been resolved. Earlier call sites keep their view.
                if isinstance(name, (ast.Subscript, ast.Call, ast.AugAssign)):
                    if isinstance(expr, ast.FunctionDef):
                        name, expr = _setter_call(name, expr)
                        if name is None:
                            continue
                        aliases.setter_values.add(expr)
                    edit = _container_edit(name, expr, literals, view)
                    if edit:
                        base, updated = edit
                        state = {**state, base: updated}
                        view = ChainMap(state, literals)
                    continue
                if name is None:
                    if scope in parents:
                        obj, key = _item_access(expr)
                        base = _literal(obj, literals)
                        if isinstance(base, (ast.List, ast.Dict)):
                            watch(scope, base, _mapping_key(key, view))
                    part = _indexed(expr, view)
                    if part is not None:
                        aliases.indexed[expr] = literals[expr] = part
                        if isinstance(part, ast.Constant) or part in aliases.constants:
                            aliases.constants[expr] = aliases.constants.get(part, part)
                        resolved = python_name(part, aliases)
                        if resolved:
                            aliases[expr] = resolved
                        if values is not None:
                            values[expr] = values.get(part, part)
                    continue
                if isinstance(expr, ast.Subscript) and expr not in aliases.indexed:
                    part = _indexed(expr, view)
                    if part is not None:
                        aliases.indexed[expr] = part
                expr = aliases.indexed.get(expr, expr)
                original = python_name(expr, aliases)
                obj, method = aliases.method(expr)
                if method in PATH_METHODS:
                    bindings[name] = aliases.indexed.get(obj, obj), method
                elif (original in modules or original == "__import__" or forwarded_loader(original)
                      or original == "typing.TYPE_CHECKING" and (
                          aliases.get(expr) == original or isinstance(expr, ast.Attribute)
                          and aliases.get(expr.value) == "typing")):
                    bindings[name] = original
                elif expr in literals:
                    bindings[name] = literals[expr]
                elif isinstance(expr, (ast.Dict, ast.Constant)):
                    literals[expr] = bindings[name] = expr
                elif (original == "sys.path"
                        or values is not None and (expr in values or expr in aliases or isinstance(
                            expr, (ast.List, ast.Tuple, ast.Subscript, ast.Call, ast.Attribute, ast.BinOp)))):
                    bindings[name] = expr
                else:
                    shadow(name)
                record(stmt, name)
                continue
            if isinstance(node, ast.If):
                take = _runtime_guard(node.test, bindings, aliases)
                if take is not None:
                    aliases.branches[node] = node.body if take else node.orelse
                    nodes.extend(reversed(aliases.branches[node]))
                    continue
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef)):
                if not isinstance(node, ast.Lambda):
                    shadow(node.name)
                    setters.pop(node.name, None)
                    if (isinstance(node, ast.FunctionDef) and not node.decorator_list and len(node.body) == 1
                            and isinstance(node.body[0], ast.Assign) and len(node.body[0].targets) == 1
                            and isinstance(node.body[0].targets[0], ast.Subscript)):
                        setters[node.name] = node
                if not isinstance(node, ast.ClassDef):
                    # Defaults read the defining scope before a later
                    # rebind, not the callee's eventual globals.
                    if node.args.defaults or any(node.args.kw_defaults):
                        containers.append(node.args)
                        owner = scope
                        while isinstance(owner, ast.ClassDef) and owner in parents:
                            owner = parents[owner]
                        defaults[node.args] = owner
                    nodes.extend(reversed(list(python_arguments(node.args))))
                if isinstance(node, ast.ClassDef):
                    # A class body runs immediately, including method defaults.
                    class_states[node] = state
                    nodes.extend(reversed(node.bases + node.keywords))
                if not isinstance(node, ast.Lambda):
                    nodes.extend(reversed(node.decorator_list))
                parents[node] = scope
                scopes.append((node, bindings))
                continue
            if (isinstance(node, ast.Dict) and None in node.keys
                    or isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr)
                    or isinstance(node, ast.Call) and (
                        isinstance(node.func, ast.Name) and node.func.id == "dict"
                        or isinstance(node.func, ast.Attribute) and node.func.attr == "copy")):
                nodes.append((node, None, None))
            if isinstance(node, ast.Call):
                snapshots[node] = (scope, state)
                if isinstance(node.func, ast.Name) and node.func.id in setters and node.func.id not in bindings:
                    nodes.append((node, node, setters[node.func.id]))
                if isinstance(node.func, ast.Attribute) and node.func.attr in (
                        "update", "setdefault", "pop", "clear", "append", "extend", "insert", "reverse", "remove"):
                    nodes.append((node, node, None))
            if isinstance(node, ast.Call) and any(
                    isinstance(bindings.get(expr.id) if isinstance(expr, ast.Name) else expr,
                               (ast.Dict, ast.Tuple, ast.List, ast.Call, ast.BinOp, ast.Subscript, ast.Starred))
                    for expr in python_arguments(node)):
                containers.append(node)
            if isinstance(node, ast.Call) and (
                    any(isinstance(expr, (ast.Starred, ast.Subscript)) or _mapping_read(expr) for expr in node.args)
                    or any(item.arg is None or isinstance(item.value, ast.Subscript) or _mapping_read(item.value)
                           for item in node.keywords)):
                spreads.append(node)
            if (isinstance(node, ast.Subscript) and isinstance(node.ctx, ast.Load) or _mapping_read(node)):
                # pop and setdefault return the value at this point. Read
                # it before updating the caller's view of the dictionary.
                nodes.append((None, None, node))
            if isinstance(node, ast.Import):
                for item in node.names:
                    name = item.name if item.asname else item.name.partition(".")[0]
                    bindings[item.asname or name] = name
                    modules.update((name, item.name))
                    record(node, item.asname or name)
            elif isinstance(node, ast.ImportFrom):
                prefix = "." * node.level + (node.module + "." if node.module else "")
                for item in node.names:
                    if item.name == "*":
                        # Keep the known public loader names in a stdlib
                        # wildcard import. No import of the project is needed.
                        for full in sorted(_STANDARD_LOADERS | {"importlib.util.module_from_spec",
                                                                "importlib.util.spec_from_loader"}):
                            package, _, member = full.rpartition(".")
                            if package + "." == prefix and not member.startswith("_"):
                                bindings[member] = full
                                record(node, member)
                        continue
                    aliases[item] = prefix + item.name
                    bindings[item.asname or item.name] = item
                    record(node, item.asname or item.name)
            elif isinstance(node, (ast.Assign, ast.AnnAssign)) and node.value:
                targets = node.targets if isinstance(node, ast.Assign) else (node.target,)
                pairs = [pair for item in targets for pair in _assigned(item, node.value)]
                if assignments is not None:
                    assignments[node] = pairs
                nodes.extend((node, t.id if isinstance(t, ast.Name) else t, value)
                             for t, value in reversed(pairs) if isinstance(t, (ast.Name, ast.Subscript)))
            elif isinstance(node, ast.Subscript) and isinstance(node.ctx, ast.Del):
                nodes.append((node, node, None))
            elif isinstance(node, ast.AugAssign) and isinstance(node.target, ast.Name):
                bind(node.target, bindings)
                if isinstance(node.op, ast.BitOr):
                    nodes.append((node, node, node.value))
            elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
                bind(node, bindings)
            nodes.extend(reversed(list(ast.iter_child_nodes(node))))
        if isinstance(scope, ast.ClassDef) and scope in parents:
            # The class body has finished. Methods read the enclosing
            # state when called, even though their defaults were bound above.
            state = states[parents[scope]]
        states[scope] = earlier.get((scope,), state) if earlier else state
        # Nested scopes read module names when invoked. Only a rebinding
        # involving a loader or search list needs more than one environment.
        if scope is tree:
            for key, ref in bindings.items():
                suffix = ""
                if isinstance(ref, tuple):
                    ref, method = ref
                    suffix = "." + method
                name = ref if isinstance(ref, str) else python_name(ref, aliases)
                if name:
                    aliases.public[key] = name + suffix
        if earlier:
            bindings.update(earlier.get(scope, {}))
        elif len(scopes) > pending:
            repeated = {k for k, group in history.items() if len(group) > 1}
            if repeated:
                changes = _rebindings(tree, scopes[pending:], history, repeated, state, input_key,
                                       import_effect, assignments is not None)
                current, previous = {}, None
                for stmt in scope.body:
                    if stmt in changes:
                        current.update(changes[stmt])
                        delta = {key: ref for key, ref in current.items() if ref != bindings.get(key)}
                        # Repeated switches between the same bindings share
                        # one analysis. Distinct saved list expressions remain
                        # distinct even if they happen to have equal contents.
                        key = (scope, tuple(delta.items())) if delta else None
                        if key == previous:
                            continue
                        previous = aliases.epochs[stmt] = key
                        if key:
                            aliases.variants[key] = {scope: delta}
    if earlier is None:
        for site in containers:
            frame = defaults.get(site) or snapshots[site][0]
            if frame in parents:
                pending = list(python_arguments(site))
                seen = set()
                while pending:
                    expr = pending.pop()
                    if isinstance(expr, ast.Starred):
                        expr = expr.value
                    base = _literal(expr, literals)
                    if base in seen:
                        continue
                    seen.add(base)
                    if isinstance(base, (ast.Dict, ast.List)):
                        watch(frame, base, _UNPACK)
                    if isinstance(base, ast.Dict):
                        pending.extend(base.values)
                    elif isinstance(base, (ast.List, ast.Tuple)):
                        pending.extend(base.elts)
        if nested_reads:
            _call_views(aliases, states, snapshots, nested_reads, literals, input_key)
    if spreads:
        if values:
            literals.update(values)
        for node in spreads:
            state = snapshots[node][1]
            view = ChainMap(state, literals) if state else literals
            aliases.expanded[node] = _expand_call(node, view, aliases.indexed)

    # A default keeps its container, so a later key assignment can affect
    # the next call. Explicit arguments use the contents at the call itself.
    for site in containers:
        owner = defaults.get(site)
        state = states[owner] if owner else snapshots[site][1]
        view = ChainMap(state, literals) if state else literals
        if (values is not None and isinstance(site, ast.Call) and site.args
                and python_name(site.func, aliases) == "sys.modules.update"):
            # A stored mapping may have been edited since its assignment.
            values[site.args[0]] = _mapping(_mapping_values(site.args[0], view))
        for expr in python_arguments(aliases.expanded.get(site, site)):
            if owner and expr in aliases.indexed:
                aliases.expanded.setdefault(site, site)
                expr = aliases.indexed[expr]
            if not isinstance(_literal(expr, view), (ast.List, ast.Tuple, ast.Dict, ast.Call, ast.BinOp)):
                continue
            packed = _container_items(expr, view)
            items = list(packed[0].values())
            prior = {}
            if owner and state:
                by_state = {}
                for call, (frame, before) in snapshots.items():
                    if frame is not owner or state is before:
                        continue
                    if id(before) not in by_state:
                        saved = _container_items(expr, ChainMap(before, literals))
                        by_state[id(before)] = saved
                        items.extend(saved[0].values())
                    prior[aliases.expanded.get(call, call)] = by_state[id(before)]
            if (any(name == "sys" or name.startswith("sys.path") or forwarded_loader(name)
                    or "." in name and name.partition(".")[0] in modules
                    for name in (python_name(item, aliases) for item in items))
                    or any(python_path_copy(item, aliases) or file_input(item) for item in items)
                    or items and all(isinstance(_literal(item, view), ast.Constant) for item in items)):
                aliases.containers[expr] = packed
                aliases.expanded.setdefault(site, site)
                for call, old in prior.items():
                    if old != packed:
                        aliases.prior_defaults[call, expr] = old
                        aliases.earlier_members.setdefault(expr, {}).update(dict.fromkeys(old[0].values()))
    return aliases


def _member_epochs(tree):
    """Two reads of the same module member can share work between replacements."""
    versions, times, unknown = defaultdict(int), {}, set()
    for stmt in tree.body:
        # Python evaluates the RHS before storing the new member. A write
        # inside a deferred body has no fixed place in this statement order.
        targets = (stmt.targets if isinstance(stmt, (ast.Assign, ast.Delete)) else
                   [stmt.target] if isinstance(stmt, (ast.AnnAssign, ast.AugAssign)) else [])
        for part in ast.walk(stmt):
            if isinstance(part, ast.Attribute):
                if isinstance(part.ctx, ast.Load):
                    if part.attr in versions:
                        times[part] = versions[part.attr]
                elif part not in targets:
                    unknown.add(part.attr)
        for target in targets:
            if isinstance(target, ast.Attribute):
                versions[target.attr] += 1
    return times, unknown


def _os_names(tree, history):
    """An unshadowed os.path call cannot change the module search list."""
    names = {key for key, group in history.items() if all(ref == "os" for _, ref in group)}
    if names:
        for part in ast.walk(tree):
            if isinstance(part, ast.Name) and not isinstance(part.ctx, ast.Load):
                names.discard(part.id)
            elif isinstance(part, ast.arg):
                names.discard(part.arg)
            elif isinstance(part, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                names.discard(part.name)
            elif isinstance(part, ast.ImportFrom) or isinstance(part, ast.Import):
                for item in part.names:
                    if not isinstance(part, ast.Import) or item.name != "os":
                        names.discard(item.asname or item.name.partition(".")[0])
    return names


def _path_consumer(tree, calls, returns, ordinary):
    """Check whether a nested call can receive or return a rebound literal path."""
    if not (calls or returns):
        return False
    for part in ast.walk(tree):
        if returns and (isinstance(part, ast.Attribute) and part.attr == "path"
                        and not (isinstance(part.value, ast.Name) and part.value.id in ordinary)
                        or isinstance(part, ast.alias) and part.name == "path"):
            return True
        if isinstance(part, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and part.name in calls:
            return True
        if isinstance(part, ast.arg) and part.arg in calls:
            return True
        if isinstance(part, ast.alias) and (part.asname or part.name.partition(".")[0]) in calls:
            return True
        if isinstance(part, ast.Name) and isinstance(part.ctx, ast.Store) and part.id in calls:
            return True
    return False


def _rebindings(tree, children, history, repeated, state, key, effect, paths):
    """Group equivalent inputs to nested scopes, keeping mutable objects distinct."""
    uses = defaultdict(list)
    slots = {}
    calls, nested_paths, returns = set(), False, False
    ordinary = _os_names(tree, history) if paths else set()
    for node, _ in children:
        for part in ast.walk(node):
            if isinstance(part, ast.Name) and isinstance(part.ctx, ast.Load) and part.id in repeated:
                uses[part.id].append(part)
            elif isinstance(part, ast.Subscript) and isinstance(part.ctx, ast.Load):
                slots[part.value] = _mapping_key(part.slice, {})
            elif isinstance(part, (ast.Return, ast.Lambda)):
                returns = True
            elif (isinstance(part, ast.Attribute) and part.attr == "path"
                  and not (isinstance(part.value, ast.Name) and part.value.id in ordinary)):
                nested_paths = True
            elif isinstance(part, ast.Call) and (part.args or part.keywords):
                target = part.func
                while isinstance(target, ast.Attribute):
                    target = target.value
                if isinstance(target, ast.Name) and target.id not in _LOADERS:
                    calls.add(target.id)
                else:
                    nested_paths = True
    if not uses:
        return {}
    path_inputs = paths and (nested_paths or _path_consumer(tree, calls - ordinary, returns, ordinary))

    def inputs(ref, keys):
        if ref not in state and _UNPACK not in keys:
            if isinstance(ref, ast.Dict) and all(isinstance(k, ast.Constant) for k in ref.keys):
                members = {k.value: v for k, v in zip(ref.keys, ref.values)}
                return tuple(members.get(k) for k in keys)
            if (isinstance(ref, (ast.List, ast.Tuple)) and not any(isinstance(v, ast.Starred) for v in ref.elts)
                    and all(isinstance(k, int) and -len(ref.elts) <= k < len(ref.elts) for k in keys)):
                return tuple(ref.elts[k] for k in keys)
        return (ref,)

    changes = {}
    for name, nodes in uses.items():
        keys = tuple(dict.fromkeys(slots.get(n, _UNPACK) for n in nodes))
        group = [(stmt, ref, inputs(ref, keys)) for stmt, ref in history[name]]
        if not any(effect(item, path_inputs) for _, _, items in group for item in items):
            continue
        seen = {}
        for stmt, ref, items in reversed(group):
            if isinstance(ref, ast.Dict) and ref not in state and items == (ref,):
                # A whole mapping passed to another function may be read
                # through any key. Never merge independent list copies.
                signature = tuple((key(k), key(v)) for k, v in zip(ref.keys, ref.values))
            elif (isinstance(ref, (ast.List, ast.Tuple)) and ref not in state and items == (ref,)
                  and any(isinstance(v, ast.Attribute) for v in ref.elts)):
                signature = tuple(map(key, ref.elts))
            else:
                signature = tuple(map(key, items))
            shared = seen.setdefault((type(ref), signature), ref)
            changes.setdefault(stmt, {})[name] = shared
    return changes


def python_name(node, aliases):
    if isinstance(node, ast.alias) or node in aliases:
        return aliases.get(node, "")
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if node in aliases:
        return ".".join([aliases[node], *reversed(parts)])
    if not isinstance(node, ast.Name):
        return ""
    return ".".join([node.id, *reversed(parts)])


def python_path_copy(expr, aliases):
    """Recognize a separate search list used as a return value or argument."""
    if isinstance(expr, (ast.List, ast.Tuple)):
        return any(isinstance(item, ast.Starred) and python_name(item.value, aliases) == "sys.path"
                   for item in expr.elts)
    if isinstance(expr, ast.Call):
        if isinstance(expr.func, ast.Attribute) and expr.func.attr == "copy":
            return python_name(expr.func.value, aliases) == "sys.path"
        return (len(expr.args) == 1 and python_name(expr.func, aliases) in ("list", "tuple")
                and python_name(expr.args[0], aliases) == "sys.path")
    return (isinstance(expr, ast.Subscript) and isinstance(expr.slice, ast.Slice)
            and python_name(expr.value, aliases) == "sys.path")

def python_path_change(node, aliases, refs=None):
    """Recognize writes to sys.path or a saved search list and keep the target."""
    def search_list(expr):
        return python_name(expr, aliases) == "sys.path" or refs and expr in refs

    def list_index(key):
        # A string subscript or pop(key, default) identifies dictionary
        # access even if the receiver was copied from another module.
        return not isinstance(key, ast.Constant) or isinstance(key.value, int)

    if isinstance(node, ast.Call):
        target, method = aliases.method(node.func)
        if method and search_list(target):
            # Keep the original expression as the key for pop's result.
            original = node
            node = aliases.expanded.get(node, node)
            if method == "insert" and len(node.args) == 2:
                return method, node.args[0], node.args[1], target
            if method in ("append", "extend", "remove") and node.args:
                return method, None, node.args[0], target
            if (method == "pop" and not node.keywords and len(node.args) <= 1
                    and (not node.args or list_index(node.args[0]))):
                return method, node.args[0] if node.args else None, original, target
            if method == "sort" and all(kw.arg == "reverse" for kw in node.keywords):
                return method, None, node.keywords[0].value if node.keywords else None, target
            if method in ("reverse", "clear"):
                return method, None, None, target
    # Each deletion targets its own list. Walking subscript nodes also
    # preserves left-to-right order inside a tuple or list of targets.
    if (isinstance(node, ast.Subscript) and isinstance(node.ctx, ast.Del)
            and list_index(node.slice) and search_list(node.value)):
        return "delete", node.slice, None, node.value
    if isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)) and node.value:
        augment = None
        if isinstance(node, ast.AugAssign):
            augment = "repeat" if isinstance(node.op, ast.Mult) else "add"
        for target in node.targets if isinstance(node, ast.Assign) else (node.target,):
            if isinstance(target, ast.Subscript) and list_index(target.slice) and search_list(target.value):
                return augment or "slice", target.slice, node.value, target.value
            if isinstance(target, (ast.Tuple, ast.List)):
                for item, value in _assigned(target, node.value):
                    change = python_path_change(ast.Assign(targets=[item], value=value), aliases, refs)
                    if change:
                        return change
            if search_list(target):
                return augment or "assign", None, node.value, target


def python_loader(node, aliases, *, possible=False):
    if isinstance(node, ast.Call):
        name = python_name(node.func, aliases)
        if possible:
            # Recheck uncertain callers conservatively, but do not replace
            # a project function by a loader just because its name matches.
            member = name.rpartition(".")[2] or getattr(node.func, "attr", "")
            return member if member in _LOADERS else None
        return name if name == "__import__" else forwarded_loader(name)


_STANDARD_LOADERS = {
    "runpy.run_module", "runpy.run_path", "builtins.__import__", "importlib.import_module",
    "importlib.machinery.SourceFileLoader", "importlib.util.spec_from_file_location",
}


def forwarded_loader(name):
    return name.rpartition(".")[2] if name in _STANDARD_LOADERS else None


def _absolute(path, name):
    level = len(name) - len(name.lstrip("."))
    if level:
        parts = path.split("/")[:-level]
        name = ".".join(filter(None, [*parts, name[level:]]))
    return name


def _literal(expr, values):
    visited = set()
    while isinstance(expr, (ast.Name, ast.Subscript)) and expr in values and expr not in visited:
        visited.add(expr)
        value = values[expr]
        if not isinstance(value, ast.AST):
            break
        expr = value
    if isinstance(expr, (ast.Dict, ast.List, ast.Call, ast.BinOp)):
        return values.get(expr, expr)
    return expr


_UNPACK = object()


def _mapping_key(expr, values):
    """Keep constant dictionary keys distinct from sequence indices and **."""
    expr = _literal(expr, values)
    if isinstance(expr, ast.Constant):
        return expr.value
    if isinstance(expr, (ast.UnaryOp, ast.Tuple, ast.BinOp)):
        try:
            key = ast.literal_eval(expr)
            hash(key)
            return key
        except (TypeError, ValueError, OverflowError, RecursionError):
            pass
    return _UNPACK


def _mapping_values(expr, values):
    """Expand known keys right to left, preserving Python dictionary equality."""
    pending = [(_UNPACK, expr)]
    result, seen = {}, set()
    while pending:
        key, item = pending.pop()
        if key is not _UNPACK:
            result.setdefault(key, item)
            continue
        item = _literal(item, values)
        if item in seen:
            continue
        seen.add(item)
        if isinstance(item, ast.Dict):
            for k, v in zip(item.keys, item.values):
                if k is None:
                    pending.append((_UNPACK, v))
                else:
                    key = _mapping_key(k, values)
                    if key is not _UNPACK:
                        pending.append((key, v))
        elif isinstance(item, ast.BinOp) and isinstance(item.op, ast.BitOr):
            pending.extend(((_UNPACK, item.left), (_UNPACK, item.right)))
        elif isinstance(item, ast.Call):
            if isinstance(item.func, ast.Name) and item.func.id == "dict" and len(item.args) <= 1:
                pending.extend((_UNPACK, arg) for arg in item.args)
                pending.extend((kw.arg if kw.arg is not None else _UNPACK, kw.value) for kw in item.keywords)
            elif isinstance(item.func, ast.Attribute) and item.func.attr == "copy" and not item.args:
                pending.append((_UNPACK, item.func.value))
    return result


def _call_views(aliases, states, snapshots, reads, literals, input_key):
    """Only revisit a nested read if an observable member changes."""
    def token(value):
        if value is not None and not isinstance(value, ast.Constant):
            observed.add(value)
        return input_key(value)

    def shape(frame, state):
        view = ChainMap(state, literals)
        result = []
        for base, keys in reads[frame].items():
            if isinstance(base, ast.Dict):
                items = _mapping_values(base, view)
                if _UNPACK not in keys:
                    result.append(tuple(token(items.get(key)) for key in keys))
                    continue
            leaves, links = _container_items(base, view)
            result.append((tuple((k, token(v)) for k, v in leaves.items()), links))
        return tuple(result)

    # Consecutive calls with the same inputs can share a view. Keep
    # snapshots here, not a full analysis of the file per update.
    observed, final, previous = set(), {}, {}
    for call, (frame, before) in snapshots.items():
        if frame not in reads or before is states[frame]:
            continue
        if frame not in final:
            final[frame] = shape(frame, states[frame])
            observed.clear()
        last = previous.get(frame)
        if not last or last[0] is not before:
            current = shape(frame, before)
            if current != final[frame]:
                aliases.earlier_inputs.update(observed)
            observed.clear()
            active = last[2] if last and last[1] == current else {(frame,): before}
            previous[frame] = before, current, active
        _, current, active = previous[frame]
        if current != final[frame]:
            aliases.call_views[call] = active


def _empty_mapping(node, values):
    # An empty copied dictionary can receive its first item later.
    # A copy of a search list must retain its original type.
    if isinstance(node, ast.Dict):
        return True
    if isinstance(node, ast.BinOp):
        source = node.left
    elif isinstance(node.func, ast.Name):
        return node.func.id == "dict"
    else:
        source = node.func.value
    return isinstance(_literal(source, values), ast.Dict)


def _mapping(members):
    return ast.Dict(keys=[ast.Constant(k) for k in members], values=list(members.values()))


def _setter_call(site, function):
    """Bind a direct, single item assignment to the caller's container."""
    args = function.args
    params = args.posonlyargs + args.args
    supplied = dict(zip((p.arg for p in params), site.args))
    supplied.update((kw.arg, kw.value) for kw in site.keywords if kw.arg is not None)
    stmt = function.body[0]
    target = stmt.targets[0]
    if not isinstance(target.value, ast.Name) or target.value.id not in supplied:
        return None, None

    def actual(expr):
        return supplied.get(expr.id, expr) if isinstance(expr, ast.Name) else expr

    return ast.Subscript(value=actual(target.value), slice=actual(target.slice), ctx=ast.Store()), actual(stmt.value)


def _edit_members(elements, method, target, value, view):
    """Preserve element identity for a literal list passed as an argument."""
    def position(expr):
        if isinstance(expr, ast.Slice):
            return slice(*(position(part) if part is not None else None
                           for part in (expr.lower, expr.upper, expr.step)))
        return ast.literal_eval(_literal(expr, view))

    # Repeated self-extension can describe a very large collection
    # with just a few source lines. Bound expansion as for path repeats.
    if len(elements) > 65536:
        return
    updated = elements.copy()
    try:
        if method == "write":
            key = position(target.slice)
            if value is None:
                del updated[key]
            elif isinstance(key, slice):
                other = _literal(value, view)
                if not isinstance(other, (ast.List, ast.Tuple)) or len(other.elts) > 65536:
                    return
                updated[key] = other.elts
            else:
                updated[key] = value
        elif method == "pop":
            updated.pop(position(target.args[0]) if target.args else -1)
        elif method == "clear":
            updated.clear()
        elif method == "reverse":
            updated.reverse()
        elif method == "append":
            updated.append(target.args[0])
        elif method == "extend":
            other = _literal(target.args[0], view)
            if not isinstance(other, (ast.List, ast.Tuple)) or len(updated) + len(other.elts) > 65536:
                return
            updated.extend(other.elts)
        elif method == "insert":
            updated.insert(position(target.args[0]), target.args[1])
        elif method == "remove":
            item = _literal(target.args[0], view)
            if not isinstance(item, ast.Constant):
                return
            first = next(i for i, v in enumerate(elements) if isinstance(v, ast.Constant) and v.value == item.value)
            del updated[first]
        else:
            return
    except (IndexError, TypeError, ValueError, StopIteration, OverflowError):
        return
    return ast.List(elts=updated, ctx=ast.Load())


def _container_edit(target, value, literals, view):
    """Resolve fixed item writes without modifying the parsed syntax."""
    if isinstance(target, ast.Call):
        obj, method = target.func.value, target.func.attr
    elif isinstance(target, ast.AugAssign):
        obj, method = target.target, "merge"
    else:
        obj, method = target.value, "write"
    base = _literal(obj, literals)
    if isinstance(base, ast.List):
        updated = _edit_members(_literal(obj, view).elts, method, target, value, view)
        if updated is not None:
            return base, updated
        return
    if not (isinstance(base, ast.Dict)
            or isinstance(base, ast.Call) and isinstance(base.func, ast.Name) and base.func.id == "dict"):
        return
    # A sequence of fixed writes need not copy all earlier keys at
    # every statement. Reuse the preceding view as a dictionary unpack.
    if method == "write" and value is not None:
        key = _mapping_key(target.slice, view)
        if key is _UNPACK:
            return
        previous = _literal(obj, view)
        if previous is base:
            previous = _mapping(_mapping_values(base, view))
        elif (len(previous.keys) == 2 and previous.keys[0] is None
              and previous.keys[1].value == key):
            previous = previous.values[0]
        return base, ast.Dict(keys=[None, ast.Constant(key)], values=[previous, value])
    members = _mapping_values(base, view)
    if method == "update":
        if target.args:
            members.update(_mapping_values(target.args[0], view))
        for kw in target.keywords:
            if kw.arg is None:
                members.update(_mapping_values(kw.value, view))
            else:
                members[kw.arg] = kw.value
    elif method == "merge":
        members.update(_mapping_values(value, view))
    elif method == "clear":
        members.clear()
    else:
        if method != "write" and not target.args:
            return
        key = _mapping_key(target.slice if method == "write" else target.args[0], view)
        if key is _UNPACK:
            return
        if method == "setdefault":
            members.setdefault(key, target.args[1] if len(target.args) == 2 else ast.Constant(None))
        else:
            members.pop(key, None)
    return base, _mapping(members)


def _mapping_read(expr):
    return (isinstance(expr, ast.Call) and isinstance(expr.func, ast.Attribute)
            and expr.func.attr in ("get", "pop", "setdefault") and 1 <= len(expr.args) <= 2
            and not expr.keywords)


def _item_access(expr):
    if isinstance(expr, ast.Subscript):
        return expr.value, expr.slice
    return expr.func.value, expr.args[0]


def _indexed(expr, values):
    obj, index = _item_access(expr)
    base = _literal(obj, values)
    if isinstance(base, (ast.Name, ast.Attribute)):
        return
    key = _literal(index, values)
    if isinstance(expr, ast.Call):
        if isinstance(base, ast.Dict):
            member = _mapping_key(key, values)
            if member is not _UNPACK:
                fallback = expr.args[1] if len(expr.args) == 2 else None
                return _mapping_values(base, values).get(member, fallback)
        return
    if isinstance(base, (ast.Dict, ast.BinOp, ast.Call)):
        member = _mapping_key(key, values)
        if member is not _UNPACK:
            return _mapping_values(base, values).get(member)
        return
    if isinstance(base, (ast.Tuple, ast.List)) and not any(isinstance(i, ast.Starred) for i in base.elts):
        try:
            if isinstance(key, ast.Slice):
                # Lists may have been edited since their declaration.
                # Interpret their slices at the actual list read.
                if isinstance(base, ast.List):
                    return
                index = slice(*(ast.literal_eval(x) if x is not None else None
                                for x in (key.lower, key.upper, key.step)))
                return ast.Tuple(elts=base.elts[index], ctx=ast.Load())
            index = ast.literal_eval(key)
            if isinstance(index, int):
                item = base.elts[index]
                # A string fetched from a list is a snapshot of its contents
                # at the read, just like a slice. Use the evaluated path list.
                known = _literal(item, values)
                if isinstance(base, ast.List) and isinstance(known, ast.Constant) and isinstance(known.value, str):
                    return
                return item
        except (ValueError, TypeError, IndexError):
            pass


def _expand_call(node, values, indexed):
    """Retain original nodes, including the read time of saved arguments."""
    args, keywords = [], []
    pending, expanded = list(reversed(node.args)), set()
    while pending:
        item = pending.pop()
        if isinstance(item, ast.Starred):
            sequence = _literal(item.value, values)
            if isinstance(sequence, (ast.Tuple, ast.List)):
                if item in expanded:
                    return node
                expanded.add(item)
                pending.extend(reversed(sequence.elts))
                continue
        args.append(indexed.get(item, item))
    for item in node.keywords:
        if item.arg is None:
            mapping = _mapping_values(item.value, values)
            if mapping and all(isinstance(k, str) for k in mapping):
                keywords.extend(ast.keyword(arg=k, value=indexed.get(v, v)) for k, v in reversed(mapping.items()))
                continue
        keywords.append(ast.keyword(arg=item.arg, value=indexed.get(item.value, item.value)))
    return ast.Call(func=node.func, args=args, keywords=keywords)


def _container_items(expr, values):
    """Associate each leaf with its keys and tuple lengths, including nested defaults."""
    pending, leaves, visited, links = [((), expr)], {}, {}, []
    while pending:
        keys, item = pending.pop()
        data = _literal(item, values)
        if isinstance(data, (ast.List, ast.Tuple)):
            children = dict(enumerate(data.elts))
        elif isinstance(data, (ast.Dict, ast.Call, ast.BinOp)):
            children = _mapping_values(data, values)
        else:
            children = None
        if children:
            if data in visited:
                # Retain every access path without expanding a shared subtree twice.
                links.append((keys, visited[data]))
                continue
            visited[data] = keys
            for key, child in children.items():
                size = len(children) if isinstance(data, (ast.List, ast.Tuple)) else None
                pending.append(((*keys, (key, size)), child))
        elif keys:
            leaves[keys] = item
    return leaves, tuple(links)


def python_arguments(node, aliases=None):
    """Explicit inputs to a call or defaults captured when a function is defined."""
    if isinstance(node, ast.Call):
        if aliases is not None:
            node = aliases.expanded.get(node, node)
        values = (*node.args, *(item.value for item in node.keywords))
    elif isinstance(node, ast.arguments):
        values = (*node.defaults, *(expr for expr in node.kw_defaults if expr is not None))
    else:
        return
    for expr in values:
        if isinstance(node, ast.arguments) and aliases is not None:
            expr = aliases.indexed.get(expr, expr)
        yield expr
        if aliases is not None and expr in aliases.containers:
            yield from aliases.containers[expr][0].values()
            yield from aliases.earlier_members.get(expr, ())


def _uses_custom_roots(tree, aliases, path, indirect):
    """Resolve direct edits now. Keep qualified names for the export pass."""
    def remember(name):
        if "." in name:
            indirect.add(_absolute(path, name))

    for expr in aliases.earlier_inputs:
        name = python_name(expr, aliases)
        if name in ("sys", "sys.path") or forwarded_loader(name):
            return True
        remember(name)
    members = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            members.update(item for item in node.body if isinstance(item, (ast.Assign, ast.AnnAssign)))
        if (isinstance(node, (ast.Return, ast.Lambda)) or node in members
                or isinstance(node, ast.Assign) and any(isinstance(t, ast.Attribute) for t in node.targets)
                or isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Attribute)):
            value = node.body if isinstance(node, ast.Lambda) else node.value
            name = python_name(value, aliases)
            if name == "sys.path":
                return True
            remember(name)
        if python_loader(node, aliases, possible=True) or python_path_change(node, aliases):
            return True
        # A function can receive the search list, its mutating method,
        # or a loader directly. A call returning a copy is not an alias.
        if isinstance(node, (ast.Call, ast.arguments)):
            for arg in python_arguments(node, aliases):
                obj, method = aliases.method(arg)
                name = python_name(arg, aliases)
                if (name in ("sys", "sys.path") or forwarded_loader(name)
                        or python_name(obj, aliases) == "sys.path" and method in PATH_METHODS and method != "copy"):
                    return True
                remember(name)
        if isinstance(node, ast.Call):
            obj, method = aliases.method(node.func)
            if method:
                if (method in PATH_METHODS and method != "copy"
                        and python_name(obj, aliases) == "sys.path"):
                    return True
                remember(python_name(obj, aliases) + "." + method)
            else:
                remember(python_name(node.func, aliases))
        elif isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign, ast.Delete)):
            targets = node.targets if isinstance(node, (ast.Assign, ast.Delete)) else (node.target,)
            for target in targets:
                if isinstance(target, ast.Subscript):
                    target = target.value
                remember(python_name(target, aliases))
    return False


def _export_names(path, aliases, exports):
    for module in modules(path):
        for name, target in aliases.public.items():
            exports[module + "." + name].add(_absolute(path, target))


def exported_inputs(sources):
    """A passive import of sys does not change the search path."""
    exports, names = defaultdict(set), set()
    for path, aliases, arguments in sources:
        _export_names(path, aliases, exports)
        for ref in arguments:
            if ref.module and ref.function and ref.module != "sys":
                prefix = ref.module if ref.module.endswith(".") else ref.module + "."
                names.add(_absolute(path, prefix + ref.function))
    return any(_import_effects(name, exports) for name in names)


def _import_effects(name, exports):
    """A cross-file effect needs an actual export, even for familiar names."""
    pending, seen = [name], set()
    while pending:
        name = pending.pop()
        # A module may export its own name or refer back to its caller.
        key = name
        while "." in key and key not in exports:
            key = key.rpartition(".")[0]
        if key in exports and key not in seen:
            seen.add(key)
            for value in exports[key]:
                target = value + name[len(key):]
                prefix, _, method = target.rpartition(".")
                if (target in ("sys", "sys.path") or forwarded_loader(target)
                        or prefix == "sys.path" and method in PATH_METHODS and method != "copy"):
                    return True
                pending.append(target)
    return False


class PythonLinks:
    def __init__(self, files):
        self.files = defaultdict(set)
        for path in files:
            for name in modules(path):
                self.files[name].add(path)
        self.imports = defaultdict(set)
        self.parents = defaultdict(set)
        self.methods = {}
        self.exports = defaultdict(set)
        self.uses = {}

    def scan(self, path, tree):
        package = path.split("/")[:-1]
        base_aliases = {}
        aliases = python_aliases(tree, {})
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
                        base_aliases[alias] = full
                        # A public import can be the next step between a base name
                        # and its definition, e.g. package/__init__.py re-exports.
                        origins = self.files.get(prefix, ())
                        if len(origins) == 1 and item.name != "*" and alias not in local_classes:
                            self.parents[path, alias].add((next(iter(origins)), item.name))
            elif isinstance(node, ast.Import):
                for item in node.names:
                    include(item.name)
                    if node in top_level and item.asname:
                        base_aliases[item.asname] = item.name

        _export_names(path, aliases, self.exports)
        uses = set()
        for prior in [None, *aliases.variants.values()]:
            current = python_aliases(tree, {}, earlier=prior) if prior else aliases
            if _uses_custom_roots(tree, current, path, uses):
                for paths in self.files.values():
                    deps.update(paths)
                break
        else:
            if uses:
                self.uses[path] = uses

        for cls in tree.body:
            if not isinstance(cls, ast.ClassDef):
                continue
            for base in cls.bases:
                base = base.value if isinstance(base, ast.Subscript) else base
                name = ast.unparse(base)
                head, dot, tail = name.partition(".")
                module, _, symbol = (base_aliases.get(head, head) + dot + tail).rpartition(".")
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
        # All files have been scanned by the time the first closure is
        # requested. Resolve exports independently of file enumeration order.
        for owner, names in self.uses.items():
            if any(_import_effects(name, self.exports) for name in names):
                for paths in self.files.values():
                    self.imports[owner].update(paths)
        self.uses.clear()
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
