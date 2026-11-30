import { Marker } from 'maplibre-gl'
import { createApp } from 'vue'
import StopMarker from '../components/StopMarker.vue'
import type { LngLat } from '../types/ruta'
import './marcadores.css'

/** Marcador del origen, se puede arrastrar */
export function crearMarcadorOrigen(coords: LngLat): Marker {
  const el = document.createElement('div')
  el.className = 'marcador-origen'
  el.setAttribute('role', 'img')
  el.setAttribute('aria-label', 'Punto de partida')
  return new Marker({ element: el, draggable: true }).setLngLat(coords)
}

/** Marcador de parada; con `seleccionada` lleva el halo de resaltado */
export function crearMarcadorParada(etiqueta: string, coords: LngLat, seleccionada = false): Marker {
  const el = document.createElement('div')
  el.setAttribute('role', 'img')
  el.setAttribute('aria-label', `Parada ${etiqueta}`)
  const app = createApp(StopMarker, { etiqueta, enMapa: true, seleccionada })
  app.mount(el)

  const marcador = new Marker({ element: el }).setLngLat(coords)
  // addTo() también llama a remove(), por eso solo se desmonta si ya estaba en el mapa
  const quitar = marcador.remove.bind(marcador)
  marcador.remove = () => {
    if (el.isConnected) app.unmount()
    return quitar()
  }
  return marcador
}
