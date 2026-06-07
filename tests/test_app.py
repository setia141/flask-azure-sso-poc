import pytest
from unittest.mock import patch, MagicMock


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


def test_main_does_not_bind_to_all_interfaces():
    """Verify app.run is not called with host='0.0.0.0'."""
    import ast, pathlib

    source = pathlib.Path("app.py").read_text()
    tree = ast.parse(source)

    for node in ast.walk(tree):
        if not (isinstance(node, ast.If) and isinstance(node.test, ast.Compare)):
            continue
        # Find: if __name__ == '__main__':
        left = node.test.left
        if not (isinstance(left, ast.Name) and left.id == "__name__"):
            continue
        for stmt in ast.walk(ast.Module(body=node.body, type_ignores=[])):
            if not isinstance(stmt, ast.Call):
                continue
            for kw in stmt.keywords:
                if kw.arg == "host" and isinstance(kw.value, ast.Constant):
                    assert kw.value.value != "0.0.0.0", (
                        "app.run must not bind to 0.0.0.0 — use '127.0.0.1' instead."
                    )
