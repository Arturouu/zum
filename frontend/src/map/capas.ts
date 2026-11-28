import type { GeoJSONSource, Map as MapaLibre } from 'maplibre-gl'
import type { GraphResponse, LngLat, RouteLeg } from '../types/ruta'
import { ANILLO_SURCO } from '../utils/geo'

// Capas propias que se dibujan sobre el estilo de OpenFreeMap.
// Hay que volver a agregarlas cada vez que cambia el estilo (evento "style.load").

const FUENTE_RUTA = 'ruta'
const FUENTE_GRAFO = 'grafo'

/** Lee un color de tokens.css para usarlo en una capa de MapLibre */
function token(nombre: string): string {
  return getComputedStyle(document.documentElement).getPropertyValue(nombre).trim()
}

/** Área con signo (fórmula del zapatero): sirve para saber el sentido de giro de un anillo */
function areaConSigno(anillo: LngLat[]): number {
  let suma = 0
  for (let i = 0, j = anillo.length - 1; i < anillo.length; j = i++) {
    suma += (anillo[j][0] - anillo[i][0]) * (anillo[j][1] + anillo[i][1])
  }
  return suma / 2
}

/**
 * Oscurece lo que está fuera de Santiago de Surco y marca el borde con una línea punteada.
 * El velo es un rectángulo enorme con el distrito como hueco (el hueco debe girar al revés).
 */
export function agregarLimiteSurco(mapa: MapaLibre, oscuro: boolean) {
  const exterior: LngLat[] = [
    [-78, -13],
    [-76, -13],
    [-76, -11],
    [-78, -11],
    [-78, -13],
  ]
  const hueco =
    Math.sign(areaConSigno(exterior)) === Math.sign(areaConSigno(ANILLO_SURCO))
      ? [...ANILLO_SURCO].reverse()
      : ANILLO_SURCO

  mapa.addSource('fuera-de-surco', {
    type: 'geojson',
    data: { type: 'Feature', properties: {}, geometry: { type: 'Polygon', coordinates: [exterior, hueco] } },
  })
  mapa.addLayer({
    id: 'fuera-de-surco',
    type: 'fill',
    source: 'fuera-de-surco',
    paint: { 'fill-color': token('--night-900'), 'fill-opacity': oscuro ? 0.35 : 0.12 },
  })

  mapa.addSource('limite-surco', {
    type: 'geojson',
    data: { type: 'Feature', properties: {}, geometry: { type: 'LineString', coordinates: ANILLO_SURCO } },
  })
  mapa.addLayer({
    id: 'limite-surco',
    type: 'line',
    source: 'limite-surco',
    layout: { 'line-join': 'round' },
    paint: { 'line-color': token('--text-secondary'), 'line-width': 2, 'line-dasharray': [3, 3] },
  })
}

/**
 * Fuente vacía + las capas "Ver grafo": aristas (líneas) y nodos (puntos) del grafo de Surco.
 * Se agregan antes que las de la ruta para quedar debajo. Para mostrarlo, usar mostrarGrafo().
 */
export function agregarCapasGrafo(mapa: MapaLibre) {
  mapa.addSource(FUENTE_GRAFO, { type: 'geojson', data: { type: 'FeatureCollection', features: [] } })
  mapa.addLayer({
    id: 'graph-edges',
    type: 'line',
    source: FUENTE_GRAFO,
    filter: ['==', ['geometry-type'], 'LineString'],
    paint: {
      'line-color': token('--text-info'),
      'line-opacity': 0.7,
      'line-width': ['interpolate', ['linear'], ['zoom'], 12, 0.5, 16, 2],
    },
  })
  mapa.addLayer({
    id: 'graph-nodes',
    type: 'circle',
    source: FUENTE_GRAFO,
    filter: ['==', ['geometry-type'], 'Point'],
    paint: {
      'circle-color': token('--text-info'),
      'circle-radius': ['interpolate', ['linear'], ['zoom'], 12, 1, 16, 4],
      'circle-stroke-color': token('--surface'),
      'circle-stroke-width': ['interpolate', ['linear'], ['zoom'], 13, 0, 16, 1],
    },
  })
}

/** Dibuja el grafo que devuelve GET /api/graph, o lo quita con null */
export function mostrarGrafo(mapa: MapaLibre, grafo: GraphResponse | null) {
  const nodos = grafo?.nodes ?? []
  // Una calle de doble sentido son dos aristas (u → v y v → u): se dibuja una sola línea
  const tramos = new Map<string, [LngLat, LngLat]>()
  for (const [u, v] of grafo?.edges ?? []) {
    tramos.set(u < v ? `${u}-${v}` : `${v}-${u}`, [nodos[u], nodos[v]])
  }
  mapa.getSource<GeoJSONSource>(FUENTE_GRAFO)?.setData({
    type: 'FeatureCollection',
    features: [
      ...[...tramos.values()].map((coordenadas) => ({
        type: 'Feature' as const,
        properties: {},
        geometry: { type: 'LineString' as const, coordinates: coordenadas },
      })),
      ...nodos.map((nodo) => ({
        type: 'Feature' as const,
        properties: {},
        geometry: { type: 'Point' as const, coordinates: nodo },
      })),
    ],
  })
}

/**
 * Fuente vacía + las dos capas de la ruta: "route-casing" abajo y "route" arriba.
 * Para dibujar una ruta, usar mostrarRuta().
 */
export function agregarCapasRuta(mapa: MapaLibre) {
  mapa.addSource(FUENTE_RUTA, { type: 'geojson', data: { type: 'FeatureCollection', features: [] } })
  mapa.addLayer({
    id: 'route-casing',
    type: 'line',
    source: FUENTE_RUTA,
    layout: { 'line-cap': 'round', 'line-join': 'round' },
    paint: { 'line-color': token('--route-casing'), 'line-width': 10 },
  })
  mapa.addLayer({
    id: 'route',
    type: 'line',
    source: FUENTE_RUTA,
    layout: { 'line-cap': 'round', 'line-join': 'round' },
    paint: { 'line-color': token('--brand'), 'line-width': 6 },
  })
}

/** Dibuja los tramos que devuelve POST /api/route (cada leg es una línea) */
export function mostrarRuta(mapa: MapaLibre, legs: RouteLeg[]) {
  mapa.getSource<GeoJSONSource>(FUENTE_RUTA)?.setData({
    type: 'FeatureCollection',
    features: legs.map((leg, i) => ({
      type: 'Feature',
      properties: { tramo: i + 1, distancia_m: leg.distance_m },
      geometry: { type: 'LineString', coordinates: leg.coords },
    })),
  })
}

export function limpiarRuta(mapa: MapaLibre) {
  mostrarRuta(mapa, [])
}
