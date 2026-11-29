# Contrato de la API. Las coordenadas van como [lon, lat].

from typing import Annotated

from pydantic import BaseModel, Field

MAX_ENTREGAS = 10

Coordenada = Annotated[float, Field(allow_inf_nan=False)]
LngLat = tuple[Coordenada, Coordenada]


class HealthResponse(BaseModel):
    status: str


class ErrorResponse(BaseModel):
    """Error 422 de POST /api/route."""

    detail: str


class RouteRequest(BaseModel):
    """Cuerpo de POST /api/route."""

    origin: LngLat = Field(description="Punto de partida [lon, lat]")
    deliveries: list[LngLat] = Field(
        min_length=1, max_length=MAX_ENTREGAS, description="Entregas [lon, lat], de 1 a 10"
    )

    model_config = {
        "json_schema_extra": {
            "examples": [{"origin": [-76.99, -12.14], "deliveries": [[-76.98, -12.15], [-77.0, -12.12]]}]
        }
    }


class Leg(BaseModel):
    """Camino por calles entre dos paradas seguidas."""

    coords: list[LngLat]
    distance_m: float


class RouteResponse(BaseModel):
    """Respuesta de POST /api/route."""

    order: list[int] = Field(
        description="Orden de visita. Empieza en 0 (el origen); deliveries[i] aparece como i + 1"
    )
    legs: list[Leg] = Field(description="Un tramo por entrega, en el orden de visita")
    total_distance_m: float
    exec_ms: float = Field(description="Tiempo de Dijkstra + backtracking, en milisegundos")
    states_explored: int = Field(description="Rutas parciales que exploró el backtracking")


class GraphResponse(BaseModel):
    """Respuesta de GET /api/graph."""

    nodes: list[LngLat] = Field(description="Intersecciones; la posición en la lista es el índice del nodo")
    edges: list[tuple[int, int]] = Field(
        description="Tramos de calle dirigidos [u, v] (índices de nodes). Una calle de doble sentido son dos aristas"
    )
