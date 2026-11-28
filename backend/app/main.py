import math
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request

from .dijkstra import get_route, matriz_distancias
from .graph import cargar_grafo, nodo_mas_cercano
from .schemas import HealthResponse, Leg, RouteRequest, RouteResponse
from .tsp_backtracking import ruta_optima

# Un punto marcado en el mapa se ubica en el nodo (intersección) más cercano. Dentro de
# Surco hay zonas sin calles para autos (parques, el aeródromo) donde la intersección más
# cercana queda a 300-400 m, así que el límite es holgado. Más lejos que esto, el punto
# está fuera de la red vial de Surco.
MAX_DISTANCIA_A_CALLE_M = 500


@asynccontextmanager
async def lifespan(app: FastAPI):
    # El grafo se carga una sola vez al iniciar el servidor (~40 ms) y se reutiliza
    app.state.grafo = cargar_grafo()
    yield


app = FastAPI(
    title="Zum API",
    description="Orden de entregas con la menor distancia total en Santiago de Surco.",
    version="0.1.0",
    lifespan=lifespan,
)


@app.get("/api/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="ok")


@app.post("/api/route", response_model=RouteResponse)
def calcular_ruta(pedido: RouteRequest, request: Request) -> RouteResponse:
    """
    Calcula el orden de visita con la menor distancia total: sale del origen, pasa por
    todas las entregas y termina en la última (ruta abierta, no vuelve al origen).
    """
    grafo = request.app.state.grafo

    # Ubicar cada punto en su intersección más cercana: [origen, entrega 1, entrega 2, ...]
    marcados = [("de origen", pedido.origin)] + [
        (f"de la entrega {k}", punto) for k, punto in enumerate(pedido.deliveries, start=1)
    ]
    puntos = []
    for nombre, (lon, lat) in marcados:
        nodo, distancia = nodo_mas_cercano(grafo, lon, lat)
        if distancia > MAX_DISTANCIA_A_CALLE_M:
            raise HTTPException(
                status_code=422,
                detail=f"El punto {nombre} está fuera de Surco o lejos de una calle.",
            )
        puntos.append(nodo)

    # Dijkstra desde cada punto y backtracking con poda (solo esto entra en exec_ms)
    inicio = time.perf_counter()
    D, paths = matriz_distancias(grafo.G, puntos)
    if any(math.isinf(d) for fila in D for d in fila):
        # El grafo es dirigido: puede haber puntos sin camino entre sí
        raise HTTPException(status_code=422, detail="No hay un camino por calles entre todos los puntos.")
    orden, total, estados = ruta_optima(D)
    exec_ms = (time.perf_counter() - inicio) * 1000

    # Un tramo por cada par de paradas consecutivas, calle por calle
    legs = []
    for a, b in zip(orden, orden[1:]):
        nodos = get_route(paths[a], puntos[b])
        legs.append(Leg(coords=[grafo.coords[i] for i in nodos], distance_m=D[a][b]))

    return RouteResponse(
        order=orden,
        legs=legs,
        total_distance_m=total,
        exec_ms=exec_ms,
        states_explored=estados,
    )
