// ============================================================
// `HAT-S2-05`: filtrado de máquinas de incubadora/nacedora por planta elegida.
// El catálogo de máquinas llega acotado por empresa, no por planta; estos dos
// ayudantes puros aplican el criterio de planta en el cliente sin tocar el payload.
// ============================================================

/**
 * `HAT-S2-05`: devuelve las máquinas que pertenecen a la planta elegida.
 * Sin planta elegida (`null`/`undefined`) no hay criterio de filtro: se devuelven
 * TODAS las máquinas recibidas (no se inventa un criterio alternativo).
 */
export function maquinasDeLaPlanta<T extends { hatchery_id?: number | null }>(
  maquinas: T[],
  plantaId: number | null | undefined,
): T[] {
  if (plantaId === null || plantaId === undefined) return maquinas
  const objetivo = Number(plantaId)
  // Las máquinas sin planta no pertenecen a ninguna planta concreta: quedan fuera al filtrar.
  return maquinas.filter(
    (m) => m.hatchery_id !== null && m.hatchery_id !== undefined && Number(m.hatchery_id) === objetivo,
  )
}

/**
 * `HAT-S2-05`: indica si la máquina elegida sigue siendo válida para la planta elegida.
 * Es `true` cuando no hay máquina elegida (nada que limpiar) o cuando no hay planta
 * elegida (sin criterio de filtro); es `false` cuando la máquina es de otra planta o
 * ya no aparece en la lista de máquinas recibida.
 */
export function maquinaCompatible(
  maquinaId: number | string | null | undefined,
  maquinas: { id: number; hatchery_id?: number | null }[],
  plantaId: number | null | undefined,
): boolean {
  if (maquinaId === null || maquinaId === undefined || maquinaId === '') return true
  if (plantaId === null || plantaId === undefined) return true
  const idMaquina = Number(maquinaId)
  if (Number.isNaN(idMaquina)) return false
  const maquina = maquinas.find((m) => Number(m.id) === idMaquina)
  if (!maquina) return false
  if (maquina.hatchery_id === null || maquina.hatchery_id === undefined) return false
  return Number(maquina.hatchery_id) === Number(plantaId)
}
