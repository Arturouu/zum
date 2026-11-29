import type { LngLatBoundsLike } from 'maplibre-gl'
import type { LngLat } from '../types/ruta'

// Estilos de OpenFreeMap, claro y oscuro
export const ESTILO_CLARO = 'https://tiles.openfreemap.org/styles/liberty'
export const ESTILO_OSCURO = 'https://tiles.openfreemap.org/styles/dark'

export const CENTRO_SURCO: LngLat = [-76.99, -12.14]
export const ZOOM_INICIAL = 13
export const ZOOM_PUNTO = 15
export const ZOOM_MINIMO = 12

// Límites de Surco con un poco de margen
export const LIMITES_MAPA: LngLatBoundsLike = [
  [-77.09, -12.23],
  [-76.88, -12.02],
]
