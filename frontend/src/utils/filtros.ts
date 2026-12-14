/**
 * `GA-UAT-HATCHERY-S1` · `SPEC 021` E2/E3 — filtros de listado.
 * Se conservan al volver del detalle (mismo `sessionStorage` de SPEC 004 FR-06) y se
 * borran al entrar desde el menú, al cerrar sesión y al cambiar de empresa.
 */
const PREFIJO = 'ga.filters.'

export const leerFiltro = (clave: string): string => {
  try { return sessionStorage.getItem(PREFIJO + clave) ?? '' } catch { return '' }
}

export const guardarFiltro = (clave: string, valor: string): void => {
  try {
    if (valor) sessionStorage.setItem(PREFIJO + clave, valor)
    else sessionStorage.removeItem(PREFIJO + clave)
  } catch { /* almacenamiento no disponible */ }
}

export const borrarFiltros = (): void => {
  try {
    for (let i = sessionStorage.length - 1; i >= 0; i--) {
      const clave = sessionStorage.key(i)
      if (clave?.startsWith(PREFIJO)) sessionStorage.removeItem(clave)
    }
  } catch { /* almacenamiento no disponible */ }
}
