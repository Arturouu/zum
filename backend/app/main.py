import math
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from .dijkstra import get_route, matriz_distancias
from .graph import cargar_grafo, nodo_mas_cercano
from .schemas import MAX_ENTREGAS, ErrorResponse, GraphResponse, HealthResponse, Leg, RouteRequest, RouteResponse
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


@app.exception_handler(RequestValidationError)
async def pedido_invalido(request: Request, exc: RequestValidationError) -> JSONResponse:
    # El manejador por defecto incluye el valor recibido (input), y si es inf o NaN
    # json.dumps falla al armar la respuesta: el 422 se convertía en 500
    if any(e["type"] == "finite_number" for e in exc.errors()):
        detalle = "Las coordenadas deben ser números finitos."
    else:
        detalle = (
            "El pedido no es válido: hacen falta un punto de partida y de 1 a "
            f"{MAX_ENTREGAS} entregas, cada una como [lon, lat]."
        )
    return JSONResponse(status_code=422, content={"detail": detalle})


@app.get("/api/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="ok")


@app.get("/api/graph", response_model=GraphResponse)
def grafo_vial(request: Request) -> GraphResponse:
    """Nodos y aristas del grafo de Surco, para la capa "Ver grafo" del mapa."""
    grafo = request.app.state.grafo
    return GraphResponse(
        nodes=grafo.coords,
        edges=[(u, v) for u, adyacentes in enumerate(grafo.G) for v, _ in adyacentes],
    )


@app.post(
    "/api/route",
    response_model=RouteResponse,
    responses={422: {"model": ErrorResponse, "description": "Pedido inválido o punto fuera de Surco"}},
)
def calcular_ruta(pedido: RouteRequest, request: Request) -> RouteResponse:
    """
    Calcula el orden de visita con la menor distancia total: sale del origen, pasa por
    todas las entregas y termina en la última (ruta abierta, no vuelve al origen).
    """
    grafo = request.app.state.grafo

    # 1. Ubicar cada punto en su intersección más cercana: puntos = [origen, entrega 1, ...]
    #    En el mapa las entregas se marcan con letras (A, B, C...), así que el error usa la letra
    nombres = ["El punto de partida"] + [f"La entrega {chr(ord('A') + i)}" for i in range(len(pedido.deliveries))]
    puntos = []
    for nombre, (lon, lat) in zip(nombres, [pedido.origin, *pedido.deliveries]):
        nodo, distancia = nodo_mas_cercano(grafo, lon, lat)
        if distancia > MAX_DISTANCIA_A_CALLE_M:
            raise HTTPException(status_code=422, detail=f"{nombre} está fuera de Surco o lejos de una calle.")
        puntos.append(nodo)

    # 2. Dijkstra desde cada punto y backtracking con poda (lo único que mide exec_ms)
    inicio = time.perf_counter()
    D, paths = matriz_distancias(grafo.G, puntos)
    orden, total, estados = ruta_optima(D)
    exec_ms = (time.perf_counter() - inicio) * 1000

    # El grafo es fuertemente conexo, pero si algún par de puntos no tuviera camino
    # (math.inf en D) no habría ninguna ruta completa
    if math.isinf(total):
        raise HTTPException(status_code=422, detail="No hay un camino por calles que una todos los puntos.")

    # 3. Un tramo por cada par de paradas consecutivas, reconstruido calle por calle
    legs = [
        Leg(coords=[grafo.coords[v] for v in get_route(paths[a], puntos[b])], distance_m=D[a][b])
        for a, b in zip(orden, orden[1:])
    ]

    return RouteResponse(
        order=orden,
        legs=legs,
        total_distance_m=total,
        exec_ms=exec_ms,
        states_explored=estados,
    )
