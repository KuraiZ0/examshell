"""Progressive hints derived from an exercise's reference solution.

Each call to `hint` reveals one more level, from a vague nudge to a code
skeleton, without ever printing the full solution. Hand-written hints can be
added to subject.json as `"hints": ["...", ...]` (or `{"en": [...], "fr": [...]}`)
and are shown before the generated ones.
"""
import ast

_BUILTINS_OF_NOTE = {
    "sorted", "sum", "min", "max", "any", "all", "zip", "enumerate",
    "reversed", "range", "len", "set", "dict", "abs", "divmod", "ord", "chr",
    "map", "filter", "int", "str", "list", "tuple",
}


def _approach(tree, func_name):
    feats = []
    nodes = list(ast.walk(tree))
    if any(isinstance(n, ast.Call) and getattr(n.func, "id", None) == func_name
           for n in nodes):
        feats.append("recursion (the function calls itself)")
    if any(isinstance(n, (ast.For, ast.While)) for n in nodes):
        loops = sum(isinstance(n, (ast.For, ast.While)) for n in nodes)
        feats.append("a loop" if loops == 1 else f"{loops} loops (nested or sequential)")
    if any(isinstance(n, (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp))
           for n in nodes):
        feats.append("a comprehension / generator expression")
    if any(isinstance(n, (ast.Dict, ast.DictComp)) for n in nodes):
        feats.append("a dictionary (mapping / counting)")
    if any(isinstance(n, (ast.Set, ast.SetComp)) for n in nodes):
        feats.append("a set (membership / uniqueness)")
    if any(isinstance(n, ast.Subscript) and isinstance(n.slice, ast.Slice) for n in nodes):
        feats.append("slicing")
    imports = sorted({a.name for n in nodes if isinstance(n, (ast.Import, ast.ImportFrom))
                      for a in n.names})
    if imports:
        feats.append("from the standard library: " + ", ".join(imports))
    calls = sorted({n.func.id for n in nodes if isinstance(n, ast.Call)
                    and isinstance(n.func, ast.Name) and n.func.id in _BUILTINS_OF_NOTE})
    if calls:
        feats.append("built-ins: " + ", ".join(calls))
    if not feats:
        return "The reference solution is short and direct: no loop needed."
    return "The reference solution uses:\n" + "\n".join(f"  - {f}" for f in feats)


def _edge_cases(func):
    guards = []
    for stmt in func.body:
        if (isinstance(stmt, ast.If) and stmt.body
                and isinstance(stmt.body[-1], (ast.Return, ast.Raise))):
            guards.append(f"  - if {ast.unparse(stmt.test)}: handle it early")
    if not guards:
        return "Edge cases: re-read the examples, especially empty or single-element inputs."
    return "Edge cases handled up front by the reference:\n" + "\n".join(guards)


class _Blank(ast.NodeTransformer):
    """Keep control flow, hide the expressions."""

    def _dots(self):
        return ast.Expr(ast.Constant(...))

    def generic_visit(self, node):
        super().generic_visit(node)
        return node

    def visit_Assign(self, node):
        targets = ", ".join(ast.unparse(t) for t in node.targets)
        return ast.parse(f"{targets} = ...").body[0]

    visit_AugAssign = visit_AnnAssign = lambda self, node: ast.parse(
        f"{ast.unparse(node.target)} = ...").body[0]

    def visit_Return(self, node):
        return ast.Return(ast.Constant(...)) if node.value else node

    def visit_Expr(self, node):
        return self._dots()

    def visit_If(self, node):
        self.generic_visit(node)
        node.test = ast.Name("<condition>")
        return node

    def visit_While(self, node):
        self.generic_visit(node)
        node.test = ast.Name("<condition>")
        return node

    def visit_For(self, node):
        self.generic_visit(node)
        node.iter = ast.Name("<iterable>")
        return node


def _skeleton(tree):
    tree = _Blank().visit(ast.parse(ast.unparse(tree)))
    return "Skeleton of the reference (expressions hidden):\n\n" + ast.unparse(tree)


def _custom(subject, lang):
    h = subject.get("hints")
    if isinstance(h, dict):
        h = h.get(lang) or h.get("en") or []
    return list(h or [])


def build_hints(subject, solution_src, lang="en"):
    hints = _custom(subject, lang)
    if not solution_src:
        return hints
    try:
        tree = ast.parse(solution_src)
    except SyntaxError:
        return hints
    funcs = [n for n in tree.body if isinstance(n, ast.FunctionDef)]
    name = funcs[0].name if funcs else ""
    hints.append(_approach(tree, name))
    if funcs:
        hints.append(_edge_cases(funcs[0]))
    hints.append(_skeleton(tree))
    return hints
