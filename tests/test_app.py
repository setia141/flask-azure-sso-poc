import ast
import pathlib
import pytest
from unittest.mock import patch


@pytest.fixture
def client():
    with patch("config.Config.validate", return_value=True):
        import app as app_module
        app_module.app.config["TESTING"] = True
        app_module.app.config["SECRET_KEY"] = "test-secret"
        with app_module.app.test_client() as c:
            yield c


def test_health_endpoint_returns_healthy(client):
    response = client.get("/health")
    assert response.status_code == 200
    data = response.get_json()
    assert data["status"] == "healthy"
    assert data["service"] == "Flask Azure SSO"


def _get_main_block_host(tree):
    for node in ast.walk(tree):
        if not _is_name_eq_main(node):
            continue
        for stmt in ast.walk(ast.Module(body=node.body, type_ignores=[])):
            host = _extract_host_kwarg(stmt)
            if host is not None:
                return host
    return None


def _is_name_eq_main(node):
    return (
        isinstance(node, ast.If)
        and isinstance(node.test, ast.Compare)
        and isinstance(node.test.left, ast.Name)
        and node.test.left.id == "__name__"
    )


def _extract_host_kwarg(node):
    if not isinstance(node, ast.Call):
        return None
    for kw in node.keywords:
        if kw.arg == "host" and isinstance(kw.value, ast.Constant):
            return kw.value.value
    return None


def test_main_does_not_bind_to_all_interfaces():
    tree = ast.parse(pathlib.Path("app.py").read_text())
    host = _get_main_block_host(tree)
    assert host != "0.0.0.0", "app.run must not bind to 0.0.0.0 — use '127.0.0.1' instead."
