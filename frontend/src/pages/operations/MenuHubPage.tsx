import { useEffect, useMemo, useState } from 'react'
import { borrarFiltros } from '../../utils/filtros'
import { useNavigate, useParams, Navigate } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { LayoutGrid } from 'lucide-react'
import { NAV_ITEMS, type NavItem } from '../../data/navigationConfig'
import { filterNavItemsBySession } from '../../auth/navigation'
import SubNavHeader from '../../components/layout/SubNavHeader'
import MenuCard from '../../components/ui/MenuCard'
import type { BreadcrumbItem } from '../../components/ui/Breadcrumbs'
import { useAuthStore } from '../../stores/auth.store'

const MENU_STACK_KEY_PREFIX = 'menuHubStack:'

/** Busca recursivamente un NavItem por su clave dentro del árbol de `items`. */
function findNavItem(key: string, items: NavItem[]): NavItem | null {
 for (const it of items) {
 if (it.key === key) return it
 if (it.children) {
 const found = findNavItem(key, it.children)
 if (found) return found
 }
 }
 return null
}

/**
 * MenuHubPage — Hub de opciones en grilla.
 *
 * Patrón atenea: el menú lateral abre un hub que despliega las opciones del
 * área como una grilla de tarjetas. Al elegir una opción con sub-opciones se
 * profundiza (drill-in) mostrando un nuevo grid con botón "Atrás" y migas de
 * pan; al elegir una operación final se navega a su formulario/pantalla.
 *
 * Es una capa de presentación: no cambia rutas ni lógica existentes.
 */
export default function MenuHubPage() {
 const { t } = useTranslation()
 const navigate = useNavigate()
 const { menuKey } = useParams<{ menuKey: string }>()
 const { user } = useAuthStore()
 const isMobileUser = user?.view_type === 'mobile'

 // GA-FE-03 (§34): el hub evalúa el MISMO árbol filtrado que el Sidebar — sin hijos no
 // autorizados (cierra `D-2`) y sin raíces no visibles (fail-closed hacia home).
 const filteredItems = useMemo(() => filterNavItemsBySession(NAV_ITEMS, user), [user])
 const root = useMemo(() => (menuKey ? findNavItem(menuKey, filteredItems) : null), [menuKey, filteredItems])
 // Pila de navegación interna (drill-in dentro del hub)
 const [stack, setStack] = useState<NavItem[]>([])

 const restoreStack = (key: string) => {
 try {
 const raw = sessionStorage.getItem(`${MENU_STACK_KEY_PREFIX}${key}`)
 if (!raw) return []
 const keys = JSON.parse(raw) as string[]
 if (!Array.isArray(keys)) return []
 const resolved = keys
 .map((k) => findNavItem(k, filteredItems))
 .filter(Boolean) as NavItem[]
 return resolved
 } catch {
 return []
 }
 }

 const persistStack = (key: string, items: NavItem[]) => {
 const keys = items.map((it) => it.key)
 sessionStorage.setItem(`${MENU_STACK_KEY_PREFIX}${key}`, JSON.stringify(keys))
 }

 // `SPEC 021` E3: entrar por el menú empieza sin filtros.
 useEffect(() => { borrarFiltros() }, [menuKey])

 useEffect(() => {
 // Evita arrastrar historial al cambiar de un hub a otro.
 if (!menuKey) return
 setStack(restoreStack(menuKey))
 // eslint-disable-next-line react-hooks/exhaustive-deps
 }, [menuKey, filteredItems])

 useEffect(() => {
 if (!menuKey) return
 persistStack(menuKey, stack)
 }, [menuKey, stack])

 if (!root) return <Navigate to="/" replace />
 if (isMobileUser && root.key !== 'poultry') return <Navigate to="/menu/poultry" replace />

 const current = stack.length ? stack[stack.length - 1] : root
 const items = current.children ?? []

 const handleSelect = (item: NavItem) => {
 if (item.children && item.children.length > 0) {
 setStack((prev) => [...prev, item])
 } else if (item.to) {
 navigate(item.to)
 }
 }

 const handleBack = () => {
 if (stack.length > 0) {
 setStack((prev) => prev.slice(0, -1))
 } else {
 navigate('/')
 }
 }

 // Migas: raíz → ...drill → actual
 const path = [root, ...stack]
 const breadcrumbs: BreadcrumbItem[] = [
 { label: 'nav.dashboard', fallback: 'Dashboard', to: '/' },
 ...path.map((node, index) => ({
 label: node.labelKey,
 fallback: node.fallback,
 to: index === 0 ? `/menu/${root.key}` : undefined,
 })),
 ]

 return (
 <div>
 <SubNavHeader
 title={t(current.labelKey, current.fallback)}
 breadcrumbs={breadcrumbs}
 onBack={handleBack}
 hideBack={stack.length === 0}
 />

 <p className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-900 uppercase tracking-wider mb-4 -mt-2">
 <LayoutGrid size={13} />
 {t('process.hub.chooseOption', 'Elige una opción')}
 </p>

 <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
 {items.map((item, index) => {
 const childCount = item.children?.length ?? 0
 const description =
 childCount > 0
 ? t('nav.optionsCount', `${childCount} opciones`, { count: childCount })
 : t('process.hub.open', 'Abrir')
 return (
 <MenuCard
 key={item.key}
 icon={item.icon}
 title={t(item.labelKey, item.fallback)}
 description={description}
 step={index + 1}
 badge={item.badge}
 onClick={() => handleSelect(item)}
 />
 )
 })}
 </div>
 </div>
 )
}
