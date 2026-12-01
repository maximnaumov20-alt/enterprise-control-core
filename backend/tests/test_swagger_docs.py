from fastapi.testclient import TestClient

from app.main import app


def test_swagger_ui_uses_same_origin_assets() -> None:
    response = TestClient(app).get("/docs")

    assert response.status_code == 200
    assert "/swagger-ui/swagger-ui-bundle.js" in response.text
    assert "/swagger-ui/swagger-ui.css" in response.text
    assert "/swagger-ui/favicon-32x32.png" in response.text
    assert "cdn.jsdelivr.net" not in response.text
