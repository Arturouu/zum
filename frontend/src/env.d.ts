/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** "true" para usar el mock de services/route.ts en vez del backend */
  readonly VITE_USAR_MOCK?: string
}

interface ImportMeta {
  readonly env: ImportMetaEnv
}
