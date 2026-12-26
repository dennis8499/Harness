"""Closed, side-effect-free Python fragment. Prove callees by expansion, never by assuming contracts."""

import ast
from catalog import local, require, signature, strict
from contracts import MATH_ERRORS, OPS
from paths import save_task


def prove(ctx, key, z, unsafe=(), edit=None):
    root, index, funcs, opts = ctx
    f = funcs[key]
    if z is None or f["lang"] != "py" or not f["rules"]:
        return None
    deps = {}
    constraints = []
    budget = 4096
    path = f["path"]
    depth = opts["recursion_bound"]

    def check(guard, kind, k, needed=False):
        require(len(constraints) < 256, "proof limit")
        solver = z.Solver()
        solver.set(timeout=1000)
        solver.add(guard)
        formula = solver.sexpr()
        result = solver.check()
        require(result != z.unknown, "unknown")
        if result == z.unsat:
            constraints.append(dict(fn=k, kind=kind, formula=formula))
            return True
        require(not needed, "unproved")
        return False

    def branch(cond, yes, no, g, k):
        require(z.is_bool(cond), "guard")
        pos, neg = z.And(g, cond), z.And(g, z.Not(cond))
        if check(pos, "unreachable", k):
            return no(neg)
        if check(neg, "unreachable", k):
            return yes(pos)
        a, b = yes(pos), no(neg)
        require(a.sort() == b.sort(), "branch type")
        return z.If(cond, a, b)

    def invoke(k, args, guard, stack):
        fn = funcs[k]
        require(
            k not in unsafe
            and not fn["gaps"]
            and not fn.get("incomplete")
            and not fn.get("fixture")
            and fn["direct"]
            and fn["rules"]
            and not fn["effects"]
            and not fn["owner"]
            and fn["path"] == path
            and stack.count(k) <= depth,
            "unsupported call",
        )
        node = definitions[fn["name"]]
        require(
            node.lineno == fn["line"]
            and not node.decorator_list
            and not node.args.vararg
            and not node.args.kwarg
            and not node.args.kwonlyargs
            and not node.args.defaults
            and not node.args.posonlyargs
            and len(args) == len(fn["p"]) == len(node.args.args),
            "signature",
        )
        for a, v, (name, t) in zip(node.args.args, args, fn["p"]):
            require(
                a.arg == name
                and isinstance(a.annotation, ast.Name)
                and a.annotation.id == t
                and ((t == "int" and z.is_int(v)) or (t == "bool" and z.is_bool(v))),
                "typed domain",
            )
        env = dict(zip(fn["inputs"], args))
        deps[k] = dict(
            rules=fn["rules"],
            source=index["files"][path]["sha256"],
            graph=signature(fn["steps"]),
            domain=fn["p"],
        )

        def expr(n, g, rule=False):
            nonlocal budget
            budget -= 1
            require(budget >= 0, "proof budget")

            def ev(x, cond=g):
                return expr(x, cond, rule)

            if isinstance(n, ast.Name):
                return env[n.id]
            if isinstance(n, ast.Constant) and type(n.value) in (int, bool):
                return (z.IntVal if type(n.value) == int else z.BoolVal)(n.value)
            if isinstance(n, ast.UnaryOp):
                v = ev(n.operand)
                if isinstance(n.op, ast.USub) and z.is_int(v):
                    return -v
                if isinstance(n.op, ast.Not) and z.is_bool(v):
                    return z.Not(v)
            if isinstance(n, ast.BinOp) and type(n.op) in OPS:
                a, b = ev(n.left), ev(n.right)
                require(z.is_int(a) and z.is_int(b), "integer arithmetic")
                return OPS[type(n.op)](a, b)
            if isinstance(n, ast.Compare) and len(n.ops) == 1:
                a, b = ev(n.left), ev(n.comparators[0])
                require(
                    a.sort() == b.sort() and (z.is_int(a) or isinstance(n.ops[0], (ast.Eq, ast.NotEq))),
                    "comparison type",
                )
                return OPS[type(n.ops[0])](a, b)
            if isinstance(n, ast.BoolOp):
                vals = [ev(x) for x in n.values]
                require(all(z.is_bool(x) for x in vals), "boolean")
                return (z.And if isinstance(n.op, ast.And) else z.Or)(*vals)
            if isinstance(n, ast.IfExp):
                return branch(ev(n.test), lambda h: ev(n.body, h), lambda h: ev(n.orelse, h), g, k)
            if (
                not rule
                and isinstance(n, ast.Call)
                and isinstance(n.func, ast.Name)
                and not n.keywords
                and n.func.id not in env
            ):
                children = [
                    i
                    for i, child in funcs.items()
                    if child["path"] == path and child["name"] == n.func.id and not child["owner"]
                ]
                require(
                    len(children) == 1 and any(x.get("targets") == children for x in fn["steps"]),
                    "unresolved dispatch",
                )
                return invoke(children[0], [ev(x) for x in n.args], g, stack + [k])
            raise ValueError("not pure")

        def block(nodes, g):
            first, *rest = nodes
            if isinstance(first, ast.Return) and not rest:
                return expr(first.value, g)
            require(isinstance(first, ast.If), "non-return statement")

            def continuation(body):
                return body if body and isinstance(body[-1], ast.Return) else body + rest

            return branch(
                expr(first.test, g),
                lambda h: block(continuation(first.body), h),
                lambda h: block(continuation(first.orelse), h),
                g,
                k,
            )

        actual = block(node.body, guard)
        conditions = []
        for i, r in enumerate(fn["rules"]):
            require(
                "expect" in r
                and not any(a in r for a in ("observe", "cases", "template", "raises", "assert")),
                "unsupported contract",
            )
            when = expr(ast.parse(r.get("when", "True"), mode="eval").body, guard, True)
            require(z.is_bool(when), "precondition")
            conditions.append(when)
            domain = z.And(guard, when)
            if check(domain, "inapplicable", k):
                require(stack, "vacuous root rule")
                continue
            expected = expr(ast.parse(r["expect"], mode="eval").body, domain, True)
            require(actual.sort() == expected.sort(), "output type")
            check(z.And(domain, actual != expected), "contract/" + str(i), k, True)
        check(z.And(guard, z.Not(z.Or(*conditions))), "preconditions", k, True)
        return actual

    try:
        source = local(root, path).read_text("utf-8-sig")
        if edit:
            p, a, b, value = edit
            require(p == path, "edit")
            source = source[:a] + value + source[b:]
        definitions = {}
        for n in ast.parse(source).body:
            if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant):
                continue
            require(
                isinstance(n, ast.FunctionDef)
                and n.name not in definitions
                and not n.decorator_list
                and not n.args.defaults
                and not any(n.args.kw_defaults)
                and all(
                    isinstance(x, (ast.Name, ast.Constant))
                    for x in [
                        *(a.annotation for a in n.args.args if a.annotation),
                        *([n.returns] if n.returns else []),
                    ]
                ),
                "module",
            )
            definitions[n.name] = n
        args = [{"int": z.Int, "bool": z.Bool}[t](name) for name, t in f["p"]]
        invoke(key, args, z.BoolVal(True), [])
        cert = dict(
            target=key,
            solver=z.get_version_string(),
            domain=f["p"],
            assumptions=["Python int/bool", "closed module", "no dynamic rebinding"],
            dependencies=deps,
            constraints=constraints,
            groups=f["candidates"],
            loop_bound=opts["loop_bound"],
            recursion_bound=depth,
            edit=edit,
            rules=list(range(len(f["rules"]))),
        )
        return dict(cert, id=signature(cert))
    except (*MATH_ERRORS, z.Z3Exception, AttributeError):
        return None


def certify(ctx, db, z, control):
    funcs = ctx[2]
    work = [k for k, f in funcs.items() if f["rules"] and f["lang"] == "py"]
    if not work:
        return True
    unsafe = set()
    for k in work:
        f = funcs[k]
        for (doc,) in db.execute("select record from sample where fn=? and record is not null", (k,)):
            s = strict(doc)
            if (
                s.get("unverified")
                or s.get("conflict")
                or "actual" not in s
                or not s.get("checks")
                or any(not r["match"] for r in s["checks"])
                or any(type(a).__name__ != t for a, (_, t) in zip(s["args"], f["p"]))
            ):
                unsafe.add(k)
                break
    from measure import child_observations

    for k, samples in child_observations(
        funcs, db.execute("select key,record from sample where record like '%\"calls\"%'")
    ).items():
        if any(
            s.get("unverified")
            or s.get("conflict")
            or not s.get("checks")
            or any(type(a).__name__ != t for a, (_, t) in zip(s["args"], funcs[k]["p"]))
            for s in samples
        ):
            unsafe.add(k)
    for k in work:
        f = funcs[k]
        if f.get("proof_checked"):
            continue
        if control.stopping():
            return False
        control.start("prove", k)
        cert = prove(ctx, k, z, unsafe)
        if cert:
            f["certificate"] = cert
        f["proof_checked"] = True
        save_task(db, f)
        control.commit(db)
    return True


def recheck(ctx, db, wanted, z):
    require(z is not None, "無法重新求解")
    count = 0
    for k in wanted:
        f = ctx[2][k]
        for cert in (f.get("certificate"), f.get("mutation", {}).get("proof")):
            if not cert:
                continue
            fresh = prove(ctx, k, z, edit=cert["edit"])
            require(fresh and fresh["id"] == cert["id"], "契約證明無法重建 " + k)
            count += 1
        for (doc,) in db.execute("select detail from path where fn=? and grouping='path'", (k,)):
            row = strict(doc)
            for proof in ([row] if row.get("state") == "UNREACHABLE" else []) + row.get("proofs", []):
                s = z.Solver()
                s.set(timeout=2000)
                s.from_string(proof["constraint"])
                require(s.check() == z.unsat, "路徑證明無法重驗 " + k)
                count += 1
    require(count, "沒有適用的證明")
    return count
