"""Fail on the async rules of ADR 0011 that ruff has no rule for."""

import ast
import sys
from collections.abc import Iterator
from pathlib import Path

PACKAGE = Path(__file__).resolve().parent.parent / 'tail_cw'
LOOP_BOUND = {'Semaphore', 'Lock', 'Event', 'Condition', 'BoundedSemaphore', 'Queue'}


def _called_name(node: ast.Call) -> str:
    return node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, 'id', '')


def _asks_for_a_thread(node: ast.Call) -> bool:
    return _called_name(node) in {'run_worker', 'work'} and any(
        keyword.arg == 'thread' and not (isinstance(keyword.value, ast.Constant) and keyword.value.value is False)
        for keyword in node.keywords
    )


def _is_loop_bound_primitive(node: ast.stmt) -> bool:
    value = node.value if isinstance(node, ast.Assign | ast.AnnAssign) else None
    return (
        isinstance(value, ast.Call)
        and isinstance(value.func, ast.Attribute)
        and value.func.attr in LOOP_BOUND
        and isinstance(value.func.value, ast.Name)
        and value.func.value.id == 'asyncio'
    )


def violations(path: Path) -> Iterator[str]:
    """Yield one message per rule broken in ``path``."""
    tree = ast.parse(path.read_text(encoding='utf-8'))
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and _asks_for_a_thread(node):
            yield f'{path}:{node.lineno}: thread workers cannot be cancelled mid-request; use an async worker'
        if isinstance(node, ast.Attribute) and node.attr == 'call_from_thread':
            yield f'{path}:{node.lineno}: an async worker runs on the message loop; call_from_thread is never needed'
    for node in tree.body:
        if _is_loop_bound_primitive(node):
            yield f'{path}:{node.lineno}: module-level asyncio primitives bind to one loop; build them inside it'


def main() -> int:
    """Check every module in the package, returning the process exit code."""
    messages = [message for path in sorted(PACKAGE.rglob('*.py')) for message in violations(path)]
    sys.stderr.write(''.join(f'{message}\n' for message in messages))
    return 1 if messages else 0


if __name__ == '__main__':
    sys.exit(main())
