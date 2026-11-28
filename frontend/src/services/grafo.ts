import type { GraphResponse } from '../types/ruta'

let pedido: Promise<GraphResponse> | null = null

/** Nodos y aristas del grafo de Surco (GET /api/graph). Se pide una sola vez y se reutiliza. */
export function obtenerGrafo(): Promise<GraphResponse> {
  pedido ??= fetch('/api/graph')
    .then((res) => {
      if (!res.ok) throw new Error(`Error ${res.status}`)
      return res.json() as Promise<GraphResponse>
    })
    .catch(() => {
      pedido = null // permite reintentar
      throw new Error('No se pudo cargar el grafo. Revisa que el backend esté corriendo.')
    })
  return pedido
}
