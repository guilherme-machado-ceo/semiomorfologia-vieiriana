from fastapi.testclient import TestClient
from semiomorfologia.api.app import app

def test_atlas_page():
    client = TestClient(app)
    response = client.get("/atlas")
    assert response.status_code == 200
    assert "Atlas Semiomorfológico" in response.text
    assert "oc0005" in response.text
    for occurrence in ("oc0005", "oc0003", "oc0002", "oc0080", "oc0088"):
        path = f"/static/atlas/{occurrence}.png"
        assert path in response.text
        asset = client.get(path)
        assert asset.status_code == 200
        assert asset.headers["content-type"] == "image/png"
        assert asset.content.startswith(b"\x89PNG\r\n\x1a\n")
    assert "frame-ancestors 'none'" in response.headers["content-security-policy"]

def test_atlas_navigation():
    response = TestClient(app).get("/")
    assert response.status_code == 200
    assert 'href="/atlas"' in response.text

def test_atlas_source_occurrence():
    response = TestClient(app).get("/static/dados/concordancia.json")
    assert response.status_code == 200
    occurrence = next(o for o in response.json()["ocorrencias"] if o["id"] == "oc0005")
    assert len(occurrence["anotacoes"]["claude"]["ramos"]) == 4
    assert occurrence["validacao"] == "nao_validado"
