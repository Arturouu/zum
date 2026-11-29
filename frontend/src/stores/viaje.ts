import { reactive } from 'vue'
import type { LngLat, RouteResponse } from '../types/ruta'

// Estado compartido entre pantallas (objeto reactivo, sin Pinia)

export const MAX_ENTREGAS = 10

export interface Entrega {
  id: number
  coords: LngLat
}

export interface Aviso {
  tono: 'warning' | 'error' | 'success'
  texto: string
}

export const viaje = reactive({
  /** Punto de partida en [lon, lat]; null si todavía no se elige */
  origen: null as LngLat | null,
  /** Cómo se muestra el origen: "Tu ubicación" o "Punto en el mapa" */
  nombreOrigen: null as string | null,
  /** Entregas en el orden en que se agregaron */
  entregas: [] as Entrega[],
  /** Respuesta de POST /api/route, cuando ya se calculó */
  ruta: null as RouteResponse | null,
  /** Aviso para mostrar al entrar a la siguiente pantalla */
  aviso: null as Aviso | null,
})

export function fijarOrigen(coords: LngLat, nombre: string) {
  viaje.origen = coords
  viaje.nombreOrigen = nombre
  viaje.ruta = null
}

export function quitarOrigen() {
  viaje.origen = null
  viaje.nombreOrigen = null
  viaje.ruta = null
}

let siguienteId = 1

/** Agrega una entrega al final. Devuelve false si ya se llegó a MAX_ENTREGAS. */
export function agregarEntrega(coords: LngLat): boolean {
  if (viaje.entregas.length >= MAX_ENTREGAS) return false
  viaje.entregas.push({ id: siguienteId++, coords })
  viaje.ruta = null
  return true
}

export function quitarEntrega(id: number) {
  viaje.entregas = viaje.entregas.filter((e) => e.id !== id)
  viaje.ruta = null
}
