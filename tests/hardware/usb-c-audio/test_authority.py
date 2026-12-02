"""Exercise the production HTTP authority classifier without loading services."""
import ast
from pathlib import Path


def test_controls_require_launcher_issued_token():
    root = Path(__file__).resolve().parents[3]
    tree = ast.parse((root / 'services/nuxel-bridge/src/api.py').read_text())
    names = {'AUTHORITY_RPC_NAMESPACES', 'AUTHORITY_RPC_VERBS'}
    nodes = [node for node in tree.body if
             isinstance(node, ast.FunctionDef) and node.name == '_is_authority_rpc' or
             isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id in names for t in node.targets)]
    scope = {}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), '<authority>', 'exec'), scope)
    for verb in ('status', 'play', 'pause', 'answer', 'hangup'):
        assert scope['_is_authority_rpc']({'namespace': 'lock-controls', 'verb': verb})
