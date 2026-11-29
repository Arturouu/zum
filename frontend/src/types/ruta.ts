// Contrato con el backend. Las coordenadas van como [lon, lat]

export type LngLat = [number, number]

/** Cuerpo de POST /api/route. Entre 1 y 10 entregas. */
export interface RouteRequest {
  origin: LngLat
  deliveries: LngLat[]
}

/** Camino por calles entre dos paradas seguidas */
export interface RouteLeg {
  coords: LngLat[]
  distance_m: number
}

/** Respuesta de POST /api/route. */
export interface RouteResponse {
  /** Orden de visita. Empieza en 0 (origen) y deliveries[i] aparece como i + 1 */
  order: number[]
  /** Un tramo por entrega, en el orden de visita */
  legs: RouteLeg[]
  total_distance_m: number
  exec_ms: number
  states_explored: number
}

/** Respuesta de GET /api/graph */
export interface GraphResponse {
  /** Intersecciones; la posición en la lista es el índice del nodo */
  nodes: LngLat[]
  /** Tramos de calle dirigidos [u, v] (índices de `nodes`) */
  edges: [number, number][]
}
