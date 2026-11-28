// Tipos del contrato con el backend (POST /api/route y GET /api/graph).
// Todas las coordenadas van en orden [lon, lat], el mismo que usa MapLibre.

export type LngLat = [number, number]

/** Cuerpo de POST /api/route. Entre 1 y 10 entregas. */
export interface RouteRequest {
  origin: LngLat
  deliveries: LngLat[]
}

/** Un tramo de la ruta: el camino por calles entre dos paradas consecutivas. */
export interface RouteLeg {
  coords: LngLat[]
  distance_m: number
}

/** Respuesta de POST /api/route. */
export interface RouteResponse {
  /**
   * Orden óptimo de visita. Empieza en 0 (el origen); la entrega `deliveries[i]` del
   * request aparece como `i + 1`. Ej.: [0, 2, 1] = origen → 2.ª entrega → 1.ª entrega.
   */
  order: number[]
  /** Un tramo por entrega, en el mismo orden que `order`. La ruta es abierta: no vuelve al origen. */
  legs: RouteLeg[]
  total_distance_m: number
  exec_ms: number
  states_explored: number
}

/** Respuesta de GET /api/graph: el grafo vial de Surco que usan los algoritmos. */
export interface GraphResponse {
  /** Intersecciones; la posición en la lista es el índice del nodo */
  nodes: LngLat[]
  /** Tramos de calle dirigidos [u, v] (índices de `nodes`). Una calle de doble sentido son dos aristas. */
  edges: [number, number][]
}
