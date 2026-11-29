from itertools import permutations

import pytest
from fastapi.testclient import TestClient

from app.dijkstra import matriz_distancias
from app.graph import nodo_mas_cercano
from app.main import app

ORIGEN = [-76.99, -12.14]
# Puntos de Surco a menos de 250 m de una intersección
ENTREGAS = [[-76.975, -12.13], [-76.995, -12.11], [-76.985, -12.142]]


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


# ---------- Validación del contrato ----------


def test_rechaza_sin_entregas(client):
    respuesta = client.post("/api/route", json={"origin": ORIGEN, "deliveries": []})
    assert respuesta.status_code == 422


def test_rechaza_mas_de_10_entregas(client):
    respuesta = client.post("/api/route", json={"origin": ORIGEN, "deliveries": [ENTREGAS[0]] * 11})
    assert respuesta.status_code == 422


def test_rechaza_coordenadas_mal_formadas(client):
    respuesta = client.post("/api/route", json={"origin": [-76.99], "deliveries": ENTREGAS})
    assert respuesta.status_code == 422


@pytest.mark.parametrize("valor", ["1e309", "-1e309", "NaN", "Infinity"])
def test_rechaza_coordenadas_no_finitas(client, valor):
    cuerpo = '{"origin": [-76.99, -12.14], "deliveries": [[%s, -12.15]]}' % valor
    respuesta = client.post("/api/route", content=cuerpo, headers={"Content-Type": "application/json"})
    assert respuesta.status_code == 422
    # detail es un texto para el usuario y no repite el valor recibido
    detalle = respuesta.json()["detail"]
    assert isinstance(detalle, str)
    assert valor not in detalle


def test_rechaza_un_cuerpo_mal_formado(client):
    respuesta = client.post("/api/route", content='{"origin": ', headers={"Content-Type": "application/json"})
    assert respuesta.status_code == 422
    assert isinstance(respuesta.json()["detail"], str)


def test_openapi_documenta_el_422_con_detail_de_texto(client):
    spec = client.get("/openapi.json").json()
    referencia = spec["paths"]["/api/route"]["post"]["responses"]["422"]["content"]["application/json"]["schema"]["$ref"]
    esquema = spec["components"]["schemas"][referencia.rsplit("/", 1)[-1]]
    assert esquema["properties"]["detail"]["type"] == "string"


# ---------- Cálculo de la ruta ----------


def test_devuelve_una_ruta_valida(client):
    respuesta = client.post("/api/route", json={"origin": ORIGEN, "deliveries": ENTREGAS})
    assert respuesta.status_code == 200
    ruta = respuesta.json()

    # El orden empieza en el origen y visita cada entrega una sola vez
    assert ruta["order"][0] == 0
    assert sorted(ruta["order"]) == list(range(len(ENTREGAS) + 1))

    # Un tramo por entrega; la distancia total es la suma de los tramos
    assert len(ruta["legs"]) == len(ENTREGAS)
    assert ruta["total_distance_m"] == pytest.approx(sum(leg["distance_m"] for leg in ruta["legs"]))

    # Cada tramo empieza donde terminó el anterior
    for anterior, siguiente in zip(ruta["legs"], ruta["legs"][1:]):
        assert anterior["coords"][-1] == siguiente["coords"][0]

    assert ruta["exec_ms"] >= 0
    assert ruta["states_explored"] > 0


def test_una_sola_entrega(client):
    respuesta = client.post("/api/route", json={"origin": ORIGEN, "deliveries": [ENTREGAS[0]]})
    assert respuesta.status_code == 200
    assert respuesta.json()["order"] == [0, 1]


def test_rechaza_un_punto_fuera_de_surco(client):
    miraflores = [-77.03, -12.12]
    respuesta = client.post("/api/route", json={"origin": ORIGEN, "deliveries": [ENTREGAS[0], miraflores]})
    assert respuesta.status_code == 422
    # Nombra la entrega con la misma letra que tiene en el mapa
    assert respuesta.json()["detail"].startswith("La entrega B")


def test_el_orden_es_el_de_menor_distancia(client):
    ruta = client.post("/api/route", json={"origin": ORIGEN, "deliveries": ENTREGAS}).json()

    # Fuerza bruta sobre la misma matriz: ninguna permutación es más corta que la respuesta
    grafo = client.app.state.grafo
    puntos = [nodo_mas_cercano(grafo, lon, lat)[0] for lon, lat in [ORIGEN, *ENTREGAS]]
    D, _ = matriz_distancias(grafo.G, puntos)
    minima = min(sum(D[a][b] for a, b in zip((0, *p), p)) for p in permutations(range(1, len(puntos))))
    assert ruta["total_distance_m"] == pytest.approx(minima)


def test_entregas_en_el_mismo_punto(client):
    # Caen en el mismo nodo: el tramo entre ellas mide 0 y no es un error
    respuesta = client.post("/api/route", json={"origin": ORIGEN, "deliveries": [ENTREGAS[0], ENTREGAS[0]]})
    assert respuesta.status_code == 200
    distancias = [leg["distance_m"] for leg in respuesta.json()["legs"]]
    assert 0 in distancias
