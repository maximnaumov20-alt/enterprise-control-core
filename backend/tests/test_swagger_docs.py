from fastapi.testclient import TestClient

from app.main import app


def test_swagger_ui_uses_same_origin_assets_and_external_initializer() -> None:
    client = TestClient(app)

    response = client.get("/docs")

    assert response.status_code == 200
    assert 'href="/swagger-ui/swagger-ui.css"' in response.text
    assert 'href="/swagger-ui/favicon-32x32.png"' in response.text
    assert 'src="/swagger-ui/swagger-ui-bundle.js" defer' in response.text
    assert 'src="/docs/swagger-initializer.js" defer' in response.text
    assert "<script>" not in response.text
    assert "onload=" not in response.text
    assert "cdn.jsdelivr.net" not in response.text

    initializer = client.get("/docs/swagger-initializer.js")

    assert initializer.status_code == 200
    assert initializer.headers["content-type"].startswith("application/javascript")
    assert 'url: "/openapi.json"' in initializer.text
    assert "SwaggerUIBundle.SwaggerUIStandalonePreset" in initializer.text
