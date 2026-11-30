from fastapi.testclient import TestClient

from app.main import app


def test_devuelve_el_grafo_de_surco():
    with TestClient(app) as client:
        respuesta = client.get("/api/graph")
    assert respuesta.status_code == 200
    grafo = respuesta.json()

    # Los mismos números del informe: 3854 intersecciones y 9008 tramos dirigidos
    assert len(grafo["nodes"]) == 3854
    assert len(grafo["edges"]) == 9008
    assert all(0 <= u < 3854 and 0 <= v < 3854 for u, v in grafo["edges"])
