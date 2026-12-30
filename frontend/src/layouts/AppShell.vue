<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import { useCartStore } from '../stores/cart'
import { useFeedbackStore } from '../stores/feedback'
import { useTablet } from '../composables/useTablet'
import { api } from '../services/api'
import BrandLogo from '../components/BrandLogo.vue'
import CatalogNavigation from '../components/CatalogNavigation.vue'

const route = useRoute(); const router = useRouter(); const auth = useAuthStore(); const cart = useCartStore(); const feedback = useFeedbackStore()
const { mobile, touch, isTablet } = useTablet(); const drawer = ref(!mobile.value && !isTablet.value)
const compactNavigation = computed(() => mobile.value || isTablet.value)
const touchNavigation = computed(() => (touch.value || mobile.value) && (isTablet.value || mobile.value))
const safeAreaTop = ref(0)
const topBarHeight = computed(() => 64 + safeAreaTop.value)
const online = ref(typeof navigator === 'undefined' ? true : navigator.onLine)
const installPrompt = ref(null)
const openSection = ref('Catálogos')
const navigationCatalogs = ref([])
const activeCampaignCount = ref(0)
const appearanceAdminVisible = ref(false)
const darkModeAvailable = ref(false)
const userThemeMode = ref('light')
const savingThemeMode = ref(false)
const isPublicRoute = computed(() => Boolean(route.meta.public)); const pendingOrders = ref(0); const emailOnline = ref(null); let pendingTimer; let emailTimer; let updateTimer; let campaignTimer
const availableUpdate = ref(null)
const updateAnnouncement = ref(null)
const announcementOpen = ref(false)
const acknowledgingAnnouncement = ref(false)
const updateStatus = computed(() => availableUpdate.value ? 'Atualização disponível: ' + availableUpdate.value : 'Atualizações do site')
const emailLabel = computed(() => emailOnline.value === true ? 'Email operacional' : emailOnline.value === false ? 'Email indisponível' : 'A verificar email')
const userRoleLabel = computed(() => auth.user?.role === 'admin' ? 'Administrador' : auth.user?.role === 'developer' ? 'Developer' : auth.user?.companyName || 'Cliente')
const themeModes = [{ value: 'light', title: 'Claro', icon: 'mdi-white-balance-sunny' }, { value: 'dark', title: 'Escuro', icon: 'mdi-weather-night' }, { value: 'system', title: 'Auto', icon: 'mdi-theme-light-dark' }]
const userInitials = computed(() => String(auth.user?.fullName || auth.user?.username || 'U').split(/\s+/).filter(Boolean).slice(0, 2).map(part => part[0]).join('').toUpperCase())
const utilityCategoryKeys = { 'interpilhas-pilhas': 'pilhas', 'interpilhas-ambientadores': 'ambientadores', 'interpilhas-colas-adesivos': 'colas' }
const utilityCategoryIcons = { 'interpilhas-pilhas': 'mdi-battery-charging-medium', 'interpilhas-ambientadores': 'mdi-spray-bottle', 'interpilhas-colas-adesivos': 'mdi-bottle-tonic-outline' }
const catalogGroups = computed(() => {
  const catalogs = navigationCatalogs.value.length
    ? navigationCatalogs.value
    : auth.catalogs.map(slug => ({ slug, label: slug === 'interpilhas' ? 'Utilidades' : 'Villas', categories: [] }))
  const groups = []
  if (activeCampaignCount.value > 0) groups.push({
    key: 'campaigns', title: 'Campanhas', icon: 'mdi-sale-outline', to: '/', allTitle: 'Ver campanhas', children: [],
  })
  for (const catalog of catalogs) {
    if (catalog.slug === 'villas') {
      groups.push({
        key: 'villas', title: 'Villas', icon: 'mdi-hanger', to: '/catalogo/villas', allTitle: 'Ver todos',
        children: (catalog.categories || []).map(category => ({ key: category.slug, title: category.label, icon: category.icon || 'mdi-tag-outline', to: { path: '/catalogo/villas', query: { categoria: category.slug } } })),
      })
      continue
    }
    if (catalog.slug === 'interpilhas') for (const category of catalog.categories || []) {
      const publicKey = utilityCategoryKeys[category.slug] || category.slug
      groups.push({
        key: category.slug, title: category.label, icon: category.icon || utilityCategoryIcons[category.slug] || 'mdi-shape-outline',
        to: { path: '/catalogo/utilidades', query: { categoria: publicKey } }, allTitle: 'Ver todos',
        children: (category.children || []).map(child => ({ key: child.slug, title: child.label, icon: child.icon || 'mdi-chevron-right', to: { path: '/catalogo/utilidades', query: { categoria: publicKey, subcategoria: child.slug } } })),
      })
    }
    if (catalog.slug !== 'interpilhas') groups.push({
      key: catalog.slug, title: catalog.label, icon: catalog.icon || 'mdi-bookshelf', to: `/catalogo/${catalog.slug}`, allTitle: 'Ver todos',
      children: (catalog.categories || []).map(category => ({ key: category.slug, title: category.label, icon: category.icon || 'mdi-tag-outline', to: { path: `/catalogo/${catalog.slug}`, query: { categoria: category.slug } } })),
    })
  }
  return groups
})
const cartCatalog = computed(() => {
  const routeValue = String(route.params.catalog || '').toLowerCase()
  const routeCatalog = routeValue === 'utilidades' ? 'interpilhas' : routeValue
  if (auth.catalogs.includes(routeCatalog)) return routeCatalog
  if (auth.catalogs.includes(cart.activeCatalog)) return cart.activeCatalog
  return auth.catalogs[0] || 'villas'
})
const cartRoute = computed(() => `/carrinho/${cartCatalog.value === 'interpilhas' ? 'utilidades' : cartCatalog.value}`)
const catalogRoute = computed(() => `/catalogo/${cartCatalog.value === 'interpilhas' ? 'utilidades' : cartCatalog.value}`)
const navSections = computed(() => auth.isAdmin ? [
  {
    title: 'Principal',
    items: [{ title: 'Faturação', icon: 'mdi-finance', to: '/admin' }],
  },
  {
    title: 'Operações',
    items: [
      { title: 'Encomendas', icon: 'mdi-receipt-text-outline', to: '/admin/encomendas', notifications: pendingOrders.value },
      { title: 'Carrinho', icon: 'mdi-cart-outline', to: cartRoute.value, badge: cart.totalUnits },
    ],
  },
  { title: 'Catálogos', icon: 'mdi-bookshelf', items: [], catalog: true },
  {
    title: 'Gestão', icon: 'mdi-cog-outline',
    items: [
      { title: 'Produtos', icon: 'mdi-package-variant-closed', to: '/admin/produtos' },
      { title: 'Campanhas', icon: 'mdi-sale-outline', to: '/admin/campanhas' },
      { title: 'Promoções com oferta', icon: 'mdi-gift-outline', to: '/admin/promocoes-oferta' },
      { title: 'Catálogos', icon: 'mdi-bookshelf', to: '/admin/catalogos' },
      { title: 'Importar produtos', icon: 'mdi-database-import-outline', to: '/admin/importacao' },
      { title: 'Categorias', icon: 'mdi-shape-outline', to: '/admin/categorias' },
      { title: 'Utilizadores', icon: 'mdi-account-group-outline', to: '/admin/utilizadores' },
    ],
  },
  {
    title: 'Acompanhamento', icon: 'mdi-chart-box-outline',
    items: [
      { title: 'Carrinhos pendentes', icon: 'mdi-cart-outline', to: '/admin/acompanhamento/carrinhos' },
      { title: 'Estado do sistema', icon: 'mdi-heart-pulse', to: '/admin/acompanhamento/sistema' },
      { title: 'Histórico', icon: 'mdi-history', to: '/admin/historico' },
      ...(auth.isDeveloper || appearanceAdminVisible.value ? [{ title: 'Aparência do site', icon: 'mdi-palette-outline', to: '/admin/developer/aparencia' }] : []),
      ...(auth.isDeveloper ? [{ title: 'Domínio e Cloudflare', icon: 'mdi-cloud-lock-outline', to: '/admin/developer/cloudflare' }] : []),
      auth.isDeveloper
        ? { title: 'Avisos de atualizações', icon: 'mdi-bullhorn-outline', to: '/admin/gestao/atualizacoes?tab=announcements&create=1' }
        : { title: 'Avisos', icon: 'mdi-alert-circle-outline', to: '/admin/avisos' },
    ],
  },
] : [
  {
    title: 'A minha área',
    items: [
      { title: 'Encomendas', icon: 'mdi-receipt-text-outline', to: '/encomendas' },
      { title: 'Carrinho', icon: 'mdi-cart-outline', to: cartRoute.value, badge: cart.totalUnits },
    ],
  },
  { title: 'Catálogos', icon: 'mdi-bookshelf', items: [], catalog: true },
])
function isItemActive(item) { return item.to.includes('?categoria=') ? route.fullPath === item.to : undefined }
function sectionContainsCurrentRoute(section) {
  return section.items.some(item => { const path = item.to.split('?')[0]; return route.path === path || route.path.startsWith(`${path}/`) })
}
async function refreshPendingOrders() { try { pendingOrders.value = Number((await api.get('/admin/dashboard')).data.metrics.pending_orders || 0); return pendingOrders.value } catch { pendingOrders.value = 0; return 0 } }
async function refreshEmailStatus() { try { emailOnline.value = Boolean((await api.get('/email/status')).data.ok) } catch { emailOnline.value = false } }
async function refreshUpdateStatus() {
  try {
    const { data } = await api.get('/admin/system-update')
    availableUpdate.value = data.updateAvailable ? data.pending?.version || 'Nova versão' : null
    if (auth.user?.role === 'admin' && availableUpdate.value && data.pending?.notifyAdminsOnLogin !== false) {
      const key = `villas_update_notified_${availableUpdate.value}`
      if (!sessionStorage.getItem(key)) {
        sessionStorage.setItem(key, '1')
        feedback.show(`Atualização ${availableUpdate.value} disponível. Abra Atualizações no menu para consultar e instalar.`, 'info')
      }
    }
    if (auth.user?.role === 'admin') await refreshUpdateAnnouncement()
  } catch { /* Preserve the last known state during temporary network failures. */ }
}
async function refreshUpdateAnnouncement() {
  if (announcementOpen.value || updateAnnouncement.value) return
  const { data } = await api.get('/system-update/announcement')
  if (!data.announcement) return
  updateAnnouncement.value = data.announcement
  announcementOpen.value = true
  await api.post(`/system-update/announcements/${data.announcement.id}/viewed`)
}
async function respondUpdateAnnouncement(action) {
  if (!updateAnnouncement.value) return
  acknowledgingAnnouncement.value = true
  try {
    await api.post(`/system-update/announcements/${updateAnnouncement.value.id}/${action}`)
    announcementOpen.value = false
    updateAnnouncement.value = null
    setTimeout(refreshUpdateAnnouncement, 500)
  } catch { feedback.show('Não foi possível confirmar a leitura do aviso.', 'error') }
  finally { acknowledgingAnnouncement.value = false }
}
async function refreshCatalogNavigation() { try { navigationCatalogs.value = (await api.get('/catalog/navigation')).data.catalogs || [] } catch { navigationCatalogs.value = [] } }
async function refreshAppearanceAccess() {
  try {
    const themeSettings = (await api.get('/site/theme')).data.theme || {}
    appearanceAdminVisible.value = Boolean(themeSettings.adminCanView)
    darkModeAvailable.value = Boolean(themeSettings.modeEnabled)
  } catch {
    appearanceAdminVisible.value = false
    darkModeAvailable.value = false
  }
  window.dispatchEvent(new CustomEvent('villas:user-theme-mode', { detail: { mode: darkModeAvailable.value ? userThemeMode.value : 'light' } }))
}
async function setUserThemeMode(mode) {
  if (!darkModeAvailable.value || savingThemeMode.value) return
  savingThemeMode.value = true
  try {
    await api.put('/user/appearance', { mode })
    userThemeMode.value = mode
    auth.user = { ...auth.user, appearanceMode: mode }
    window.dispatchEvent(new CustomEvent('villas:user-theme-mode', { detail: { mode } }))
    feedback.show('Preferência visual guardada.')
  } catch (error) { feedback.show('Não foi possível guardar o modo visual.', 'error') }
  finally { savingThemeMode.value = false }
}
async function refreshActiveCampaigns() { try { activeCampaignCount.value = ((await api.get('/campaigns/active')).data.campaigns || []).length } catch { activeCampaignCount.value = 0 } }
async function remindPendingOrders(count) { if (!auth.isAdmin || !count || sessionStorage.getItem('villas_pending_orders_reminder')) return; sessionStorage.setItem('villas_pending_orders_reminder', '1'); if (await feedback.confirm(`Existem ${count} encomenda${count === 1 ? '' : 's'} pendente${count === 1 ? '' : 's'} para rever. Pretende abrir agora?`, 'Encomendas pendentes', { action: 'Abrir encomendas', cancel: 'Agora não' })) router.push('/admin/encomendas?status=pending') }
const quickItems = computed(() => navSections.value.filter(section => !section.catalog && !section.icon).flatMap(section => section.items))
const menuSections = computed(() => navSections.value.filter(section => section.icon && !section.catalog))
function toggleSection(title) { openSection.value = openSection.value === title ? null : title }
function openCurrentSection() { openSection.value = menuSections.value.find(sectionContainsCurrentRoute)?.title || 'Catálogos' }
function handleNavClick() { if (compactNavigation.value) drawer.value = false }
function handleCatalogNavigate() { handleNavClick() }
function openDrawerOnSwipe() { if (compactNavigation.value && !drawer.value) drawer.value = true }
function closeDrawerOnSwipe() { if (compactNavigation.value && drawer.value) drawer.value = false }
function updateConnectionStatus() { online.value = navigator.onLine }
function updateSafeArea() {
  const probe = document.createElement('div')
  probe.style.cssText = 'position:fixed;inset:0 auto auto 0;padding-top:env(safe-area-inset-top, 0px);visibility:hidden;pointer-events:none'
  document.body.appendChild(probe)
  safeAreaTop.value = Math.max(0, Math.round(Number.parseFloat(getComputedStyle(probe).paddingTop) || 0))
  probe.remove()
}
function captureInstallPrompt(event) { event.preventDefault(); installPrompt.value = event }
async function installPortal() {
  if (!installPrompt.value) return
  await installPrompt.value.prompt()
  await installPrompt.value.userChoice
  installPrompt.value = null
}
watch(() => route.path, openCurrentSection, { immediate: true })
watch(drawer, value => { if (value && compactNavigation.value) openCurrentSection() })
watch([mobile, isTablet], ([isMobile, tablet]) => {
  drawer.value = !(isMobile || tablet)
})
watch(() => auth.user, async value => { clearInterval(pendingTimer); clearInterval(emailTimer); clearInterval(updateTimer); clearInterval(campaignTimer); availableUpdate.value = null; updateAnnouncement.value = null; announcementOpen.value = false; pendingOrders.value = 0; emailOnline.value = null; activeCampaignCount.value = 0; appearanceAdminVisible.value = false; darkModeAvailable.value = false; userThemeMode.value = value?.appearanceMode || 'light'; navigationCatalogs.value = []; if (!value) { window.dispatchEvent(new CustomEvent('villas:user-theme-mode', { detail: { mode: 'light' } })); return } refreshCatalogNavigation(); refreshAppearanceAccess(); refreshActiveCampaigns(); campaignTimer = setInterval(refreshActiveCampaigns, 60000); cart.loadAll(auth.catalogs).then(() => cart.select(auth.catalogs[0] || 'villas')).catch(() => {}); if (auth.canManageUpdates) { refreshUpdateStatus(); updateTimer = setInterval(refreshUpdateStatus, 30000) } if (auth.isAdmin) { refreshEmailStatus(); emailTimer = setInterval(refreshEmailStatus, 300000); const count = await refreshPendingOrders(); remindPendingOrders(count); pendingTimer = setInterval(refreshPendingOrders, 30000) } }, { immediate: true })
function sessionExpired() {
  if (!auth.authenticated) return
  auth.clearSession()
  feedback.show('A sessão terminou. Volte a entrar para continuar.', 'warning')
  router.replace({ name: 'login' })
}
function themeAccessChanged(event) {
  appearanceAdminVisible.value = Boolean(event.detail?.adminCanView)
  darkModeAvailable.value = Boolean(event.detail?.modeEnabled)
  window.dispatchEvent(new CustomEvent('villas:user-theme-mode', { detail: { mode: darkModeAvailable.value ? userThemeMode.value : 'light' } }))
}
onMounted(() => { updateSafeArea(); window.addEventListener('villas:session-expired', sessionExpired); window.addEventListener('villas:theme-access', themeAccessChanged); window.addEventListener('online', updateConnectionStatus); window.addEventListener('offline', updateConnectionStatus); window.addEventListener('resize', updateSafeArea); window.addEventListener('orientationchange', updateSafeArea); window.addEventListener('beforeinstallprompt', captureInstallPrompt) })
onUnmounted(() => { clearInterval(pendingTimer); clearInterval(emailTimer); clearInterval(updateTimer); clearInterval(campaignTimer); window.removeEventListener('villas:session-expired', sessionExpired); window.removeEventListener('villas:theme-access', themeAccessChanged); window.removeEventListener('online', updateConnectionStatus); window.removeEventListener('offline', updateConnectionStatus); window.removeEventListener('resize', updateSafeArea); window.removeEventListener('orientationchange', updateSafeArea); window.removeEventListener('beforeinstallprompt', captureInstallPrompt) })
async function logout() {
  if (!await feedback.confirm('Pretende terminar esta sessão?', 'Terminar sessão')) return
  try { await auth.logout() }
  finally { router.replace('/login') }
}
</script>

<template>
  <router-view v-if="isPublicRoute" />
  <template v-else-if="auth.authenticated">
    <v-navigation-drawer v-model="drawer" :temporary="compactNavigation" width="308" color="surface" class="portal-drawer">
      <router-link to="/" class="sidebar-brand" aria-label="Ir para a página inicial" @click="handleNavClick">
        <BrandLogo />
      </router-link>
      <v-list nav class="nav-list" aria-label="Navegação principal">
        <v-list-item v-for="item in quickItems" :key="item.to" :to="item.to" :active="isItemActive(item)" :prepend-icon="item.icon" :title="item.title" class="nav-item is-main" @click="handleNavClick">
          <template v-if="item.badge || item.notifications" #append><span class="nav-count" :class="{ 'is-alert': item.notifications }">{{ item.notifications || item.badge }}</span></template>
        </v-list-item>
      </v-list>
      <nav v-if="auth.isAdmin" class="nav-groups" aria-label="Administração">
        <section v-for="section in menuSections" :key="section.title" class="nav-group" :class="{ 'is-open': openSection === section.title }">
          <button type="button" class="nav-group-head" :aria-expanded="openSection === section.title" @click="toggleSection(section.title)">
            <v-icon size="22">{{ section.icon }}</v-icon><span>{{ section.title }}</span><v-icon size="22" class="nav-chevron">mdi-chevron-down</v-icon>
          </button>
          <v-expand-transition>
            <v-list v-show="openSection === section.title" nav class="nav-list nav-sublist" :aria-label="section.title">
              <v-list-item v-for="item in section.items" :key="item.to" :to="item.to" :active="isItemActive(item)" :prepend-icon="item.icon" :title="item.title" class="nav-item" @click="handleNavClick">
                <template v-if="item.badge || item.notifications" #append><span class="nav-count" :class="{ 'is-alert': item.notifications }">{{ item.notifications || item.badge }}</span></template>
              </v-list-item>
            </v-list>
          </v-expand-transition>
        </section>
      </nav>
      <div class="nav-groups">
        <section class="nav-group" :class="{ 'is-open': !auth.isAdmin || openSection === 'Catálogos' }">
          <button v-if="auth.isAdmin" type="button" class="nav-group-head" :aria-expanded="openSection === 'Catálogos'" @click="toggleSection('Catálogos')">
            <v-icon size="22">mdi-bookshelf</v-icon><span>Catálogos</span><v-icon size="22" class="nav-chevron">mdi-chevron-down</v-icon>
          </button>
          <div v-else class="nav-group-title">Catálogos</div>
          <v-expand-transition>
            <div v-show="!auth.isAdmin || openSection === 'Catálogos'" class="nav-catalogs">
              <CatalogNavigation :groups="catalogGroups" :comfortable="compactNavigation" embedded @navigate="handleCatalogNavigate" />
            </div>
          </v-expand-transition>
        </section>
      </div>
      <template #append>
        <div class="sidebar-footer">
          <v-btn variant="text" prepend-icon="mdi-logout" class="sidebar-logout" @click="logout">Terminar sessão</v-btn>
          <v-spacer />
          <v-tooltip v-if="auth.canManageUpdates" location="top" :text="updateStatus">
            <template #activator="{ props }">
              <v-badge :model-value="Boolean(availableUpdate)" dot color="error" floating>
                <v-btn v-bind="props" variant="text" color="primary" icon="mdi-update" :aria-label="updateStatus" to="/admin/gestao/atualizacoes" @click="handleNavClick" />
              </v-badge>
            </template>
          </v-tooltip>
          <v-tooltip v-if="auth.isAdmin" location="top" :text="emailLabel">
            <template #activator="{ props }"><v-btn v-bind="props" variant="text" :color="emailOnline === true ? 'success' : emailOnline === false ? 'error' : 'primary'" :icon="emailOnline === true ? 'mdi-email-check-outline' : emailOnline === false ? 'mdi-email-alert-outline' : 'mdi-email-outline'" :aria-label="emailLabel" /></template>
          </v-tooltip>
        </div>
      </template>
    </v-navigation-drawer>
    <v-app-bar flat color="surface" class="app-topbar border-b" :height="topBarHeight" :style="{ '--app-safe-top': `${safeAreaTop}px` }">
      <v-app-bar-nav-icon class="app-drawer-toggle" color="primary" aria-label="Abrir navegação" @click="drawer = !drawer" />
      <router-link v-if="compactNavigation" to="/" class="topbar-brand" aria-label="Ir para a página inicial"><BrandLogo :mark="false" /></router-link>
      <v-spacer />
      <v-menu location="bottom end" :offset="8">
        <template #activator="{ props }">
          <button v-bind="props" type="button" class="top-user" aria-label="Abrir menu do utilizador">
            <span class="user-monogram" aria-hidden="true">{{ userInitials }}</span>
            <span class="top-user-copy"><strong>{{ auth.user.fullName }}</strong><small>{{ userRoleLabel }}</small></span>
            <v-icon size="18" class="top-user-chevron">mdi-chevron-down</v-icon>
          </button>
        </template>
        <v-card class="user-menu" width="348">
          <div class="user-menu-head">
            <span class="user-monogram is-large" aria-hidden="true">{{ userInitials }}</span>
            <div><strong>{{ auth.user.fullName }}</strong><span>{{ userRoleLabel }}</span><small>@{{ auth.user.username }}</small></div>
          </div>
          <div class="user-links">
            <router-link to="/"><v-icon size="24">mdi-home-outline</v-icon>Início</router-link>
            <router-link :to="auth.isAdmin ? '/admin/encomendas' : '/encomendas'"><v-badge :model-value="auth.isAdmin && pendingOrders > 0" :content="pendingOrders" color="secondary"><v-icon size="24">mdi-receipt-text-outline</v-icon></v-badge>Encomendas</router-link>
            <router-link to="/conta"><v-icon size="24">mdi-account-cog-outline</v-icon>Conta</router-link>
          </div>
          <div v-if="darkModeAvailable" class="seg user-theme" role="group" aria-label="Modo visual" @click.stop>
            <button v-for="mode in themeModes" :key="mode.value" type="button" :aria-pressed="userThemeMode === mode.value" :disabled="savingThemeMode" @click="setUserThemeMode(mode.value)"><v-icon size="20">{{ mode.icon }}</v-icon>{{ mode.title }}</button>
          </div>
          <div class="user-actions">
            <button v-if="installPrompt" type="button" @click="installPortal"><v-icon size="22">mdi-download-outline</v-icon>Instalar no tablet</button>
            <button type="button" class="is-exit" @click="logout"><v-icon size="22">mdi-logout</v-icon>Terminar sessão</button>
          </div>
        </v-card>
      </v-menu>
    </v-app-bar>
    <v-main
      v-touch="{ left: closeDrawerOnSwipe, right: openDrawerOnSwipe }"
      class="portal-main"
      :class="{ 'portal-main--bottom-nav': touchNavigation }"
    >
      <v-alert v-if="!online" type="warning" variant="tonal" icon="mdi-wifi-off" class="offline-alert" role="status">
        Sem ligação. Pode consultar páginas já abertas, mas compras e alterações ficam bloqueadas até a ligação regressar.
      </v-alert>
      <router-view />
    </v-main>
    <v-bottom-navigation v-if="touchNavigation" grow color="primary" class="client-bottom-nav" aria-label="Navegação principal">
      <template v-if="auth.isAdmin">
        <v-btn to="/admin" value="dashboard"><v-icon>mdi-finance</v-icon><span>Faturação</span></v-btn>
        <v-btn to="/admin/encomendas" value="orders"><v-badge :model-value="pendingOrders > 0" :content="pendingOrders" color="secondary"><v-icon>mdi-receipt-text-outline</v-icon></v-badge><span>Encomendas</span></v-btn>
        <v-btn to="/admin/produtos" value="products"><v-icon>mdi-package-variant-closed</v-icon><span>Produtos</span></v-btn>
        <v-btn :to="cartRoute" value="cart"><v-badge :model-value="cart.totalUnits > 0" :content="cart.totalUnits" color="secondary"><v-icon>mdi-cart-outline</v-icon></v-badge><span>Carrinho</span></v-btn>
        <v-btn value="menu" aria-label="Abrir todas as opções" @click="drawer = true"><v-icon>mdi-menu</v-icon><span>Menu</span></v-btn>
      </template>
      <template v-else>
        <v-btn to="/" value="home"><v-icon>mdi-home-outline</v-icon><span>Início</span></v-btn>
        <v-btn :to="catalogRoute" value="catalog"><v-icon>mdi-bookshelf</v-icon><span>Catálogo</span></v-btn>
        <v-btn :to="cartRoute" value="cart"><v-badge :model-value="cart.totalUnits > 0" :content="cart.totalUnits" color="secondary"><v-icon>mdi-cart-outline</v-icon></v-badge><span>Carrinho</span></v-btn>
        <v-btn to="/encomendas" value="orders"><v-icon>mdi-receipt-text-outline</v-icon><span>Encomendas</span></v-btn>
        <v-btn to="/conta" value="account"><v-icon>mdi-account-outline</v-icon><span>Conta</span></v-btn>
      </template>
    </v-bottom-navigation>
    <v-dialog v-model="announcementOpen" max-width="680" persistent>
      <v-card v-if="updateAnnouncement" class="update-announcement-card">
        <div class="update-announcement-hero"><div class="announcement-spark"><v-icon size="34">mdi-star-four-points</v-icon></div><div><div class="text-overline">Nova atualização para conhecer</div><div class="text-h4 font-weight-bold">Versão {{ updateAnnouncement.version }}</div><div class="announcement-hero-hint">O Developer selecionou estas novidades para si.</div></div></div>
        <v-card-text class="px-6 pt-5"><h2 class="text-h6 mb-2">{{ updateAnnouncement.title }}</h2><p v-if="updateAnnouncement.summary" class="text-body-2 text-medium-emphasis mb-5">{{ updateAnnouncement.summary }}</p><div class="announcement-dialog-notes"><div v-for="(note, index) in updateAnnouncement.notes" :key="index"><v-icon color="success" size="20">mdi-check-circle-outline</v-icon><div><span>{{ note.section }}</span><p>{{ note.text }}</p></div></div></div></v-card-text>
        <v-card-actions class="announcement-response-actions px-6 pb-6 pt-2"><v-btn size="large" variant="outlined" color="grey-darken-1" prepend-icon="mdi-close-circle-outline" :disabled="acknowledgingAnnouncement" @click="respondUpdateAnnouncement('ignored')">Ignorar</v-btn><v-spacer /><v-btn variant="flat" size="large" color="success" prepend-icon="mdi-check-decagram-outline" :loading="acknowledgingAnnouncement" @click="respondUpdateAnnouncement('acknowledged')">Lido</v-btn></v-card-actions>
      </v-card>
    </v-dialog>
  </template>
</template>

<style scoped>
.portal-drawer { border-color: rgba(var(--v-theme-on-surface), .1) !important; }
.sidebar-brand { --brand-mark: 44px; --brand-word: 188px; align-items: center; color: rgb(var(--v-theme-on-surface)); display: flex; min-height: calc(84px + env(safe-area-inset-top)); padding: calc(18px + env(safe-area-inset-top)) 22px 14px; text-decoration: none; }
.sidebar-brand:focus-visible, .topbar-brand:focus-visible { border-radius: 12px; outline: 3px solid rgba(var(--v-theme-primary), .4); outline-offset: -4px; }
.nav-list { background: transparent; padding: 4px 14px 10px; }
.nav-item { border-radius: 12px !important; color: rgba(var(--v-theme-on-surface), .84); margin-block: 2px !important; min-height: 48px; padding-inline: 14px !important; }
.nav-item :deep(.v-list-item-title) { font-size: .95rem; font-weight: 550; }
.nav-item :deep(.v-list-item__prepend > .v-icon) { font-size: 22px; opacity: .72; }
.nav-item :deep(.v-list-item__spacer) { width: 14px !important; }
.nav-item.is-main { min-height: 52px; }
.nav-item.is-main :deep(.v-list-item-title) { font-size: 1rem; font-weight: 600; }
.nav-item.v-list-item--active { background: rgba(var(--v-theme-primary), .1); color: rgb(var(--v-theme-primary)); }
.nav-item.is-main.v-list-item--active { background: rgb(var(--v-theme-primary)); color: rgb(var(--v-theme-on-primary)); }
.nav-item.v-list-item--active :deep(.v-list-item__overlay) { opacity: 0; }
.nav-item.v-list-item--active :deep(.v-list-item__prepend > .v-icon) { opacity: 1; }
.nav-count { background: rgba(var(--v-theme-on-surface), .1); border-radius: 999px; font-size: .8rem; font-variant-numeric: tabular-nums; font-weight: 700; line-height: 24px; min-width: 24px; padding: 0 8px; text-align: center; }
.nav-count.is-alert { background: rgb(var(--v-theme-secondary)); color: rgb(var(--v-theme-on-secondary)); }
.v-list-item--active.is-main .nav-count:not(.is-alert) { background: rgba(255, 255, 255, .2); }
.nav-groups { padding: 0 14px; }
.nav-group { border-top: 1px solid rgba(var(--v-theme-on-surface), .1); padding-block: 6px; }
.nav-group-head { align-items: center; background: transparent; border: 0; border-radius: 12px; color: rgb(var(--v-theme-on-surface)); cursor: pointer; display: flex; font: inherit; font-size: 1rem; font-weight: 650; gap: 14px; min-height: 52px; padding: 0 14px; text-align: left; transition: background-color .18s ease; width: 100%; }
.nav-group-head > span { flex: 1; }
.nav-group-head > .v-icon:first-child { color: rgb(var(--v-theme-primary)); }
.nav-group-head:hover { background: rgba(var(--v-theme-primary), .06); }
.nav-group-head:focus-visible { outline: 3px solid rgba(var(--v-theme-primary), .4); outline-offset: -3px; }
.nav-chevron { opacity: .6; transition: transform .22s ease; }
.is-open .nav-chevron { transform: rotate(180deg); }
.nav-group-title { color: rgba(var(--v-theme-on-surface), .66); font-size: .9rem; font-weight: 600; padding: 12px 14px 6px; }
.nav-sublist { padding: 0 0 6px 10px; }
.nav-catalogs { padding: 0 0 8px 10px; }
.sidebar-footer { align-items: center; border-top: 1px solid rgba(var(--v-theme-on-surface), .1); display: flex; padding: 8px 14px max(10px, env(safe-area-inset-bottom)); }
.sidebar-logout { font-weight: 600; letter-spacing: 0; padding-inline: 14px; text-transform: none; }
.topbar-brand { --brand-word: 168px; color: rgb(var(--v-theme-primary)); display: flex; margin-left: 12px; padding: 10px 4px; }
.app-topbar { padding-left: max(0px, env(safe-area-inset-left)); padding-right: max(12px, env(safe-area-inset-right)); }
.app-topbar :deep(.v-toolbar__content) { box-sizing: border-box; padding-top: var(--app-safe-top); }
.app-drawer-toggle { background: rgba(var(--v-theme-primary), .07); margin-left: 8px; }
.top-user { align-items: center; background: rgba(var(--v-theme-primary), .06); border: 1px solid transparent; border-radius: 999px; color: rgb(var(--v-theme-on-surface)); cursor: pointer; display: flex; gap: 10px; max-width: min(290px, calc(100vw - 82px)); min-height: 50px; padding: 4px 12px 4px 4px; text-align: left; transition: background-color .18s ease, border-color .18s ease; }
.top-user:hover, .top-user[aria-expanded="true"] { background: rgba(var(--v-theme-primary), .11); border-color: rgba(var(--v-theme-primary), .2); }
.top-user:focus-visible { outline: 3px solid rgba(var(--v-theme-primary), .4); outline-offset: 2px; }
.user-monogram { align-items: center; background: rgb(var(--v-theme-primary)); border-radius: 50%; box-shadow: inset 0 0 0 2px rgb(var(--v-theme-primary)), inset 0 0 0 3px rgba(217, 162, 126, .85); color: rgb(var(--v-theme-on-primary)); display: inline-flex; flex: 0 0 auto; font-size: .9rem; font-weight: 700; height: 40px; justify-content: center; width: 40px; }
.user-monogram.is-large { background: rgba(255, 255, 255, .1); box-shadow: inset 0 0 0 1.5px #d9a27e; color: #fff; font-size: 1.2rem; height: 58px; width: 58px; }
.top-user-copy { display: flex; flex: 1 1 auto; flex-direction: column; line-height: 1.25; max-width: 210px; min-width: 0; }
.top-user-copy > * { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.top-user-copy strong { font-size: .95rem; font-weight: 650; }
.top-user-copy small { color: rgba(var(--v-theme-on-surface), .7); font-size: .82rem; }
.top-user-chevron { opacity: .6; transition: transform .22s ease; }
.top-user[aria-expanded="true"] .top-user-chevron { transform: rotate(180deg); }
.user-menu { border: 1px solid rgba(var(--v-theme-on-surface), .1); border-radius: 20px !important; box-shadow: 0 2px 6px rgba(15, 40, 47, .08), 0 18px 44px rgba(15, 40, 47, .18) !important; max-width: calc(100vw - 24px); overflow: hidden; }
.user-menu-head { align-items: center; background: #1d4651; color: #fff; display: flex; gap: 16px; padding: 22px 20px; }
.user-menu-head div { display: grid; min-width: 0; }
.user-menu-head div > * { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.user-menu-head strong { font-size: 1.15rem; font-weight: 650; }
.user-menu-head div > span { color: #ecc4a8; font-size: .95rem; }
.user-menu-head small { font-size: .88rem; opacity: .78; }
.user-links { display: grid; gap: 8px; grid-template-columns: repeat(3, minmax(0, 1fr)); padding: 16px 16px 0; }
.user-links a { align-items: center; background: rgba(var(--v-theme-primary), .06); border-radius: 14px; color: rgb(var(--v-theme-on-surface)); display: flex; flex-direction: column; font-size: .9rem; font-weight: 600; gap: 8px; justify-content: center; min-height: 82px; text-decoration: none; transition: background-color .18s ease; }
.user-links a > .v-icon, .user-links a .v-badge { color: rgb(var(--v-theme-primary)); }
.user-links a:hover { background: rgba(var(--v-theme-primary), .12); }
.user-theme { display: flex; margin: 14px 16px 0; }
.user-theme button { align-items: center; display: inline-flex; flex: 1; font-size: .9rem; gap: 7px; justify-content: center; padding: 0 6px; }
.user-actions { padding: 10px 16px 14px; }
.user-actions button { align-items: center; background: transparent; border: 0; border-radius: 12px; color: rgb(var(--v-theme-on-surface)); cursor: pointer; display: flex; font: inherit; font-weight: 600; gap: 12px; min-height: 50px; padding: 0 12px; width: 100%; }
.user-actions button:hover { background: rgba(var(--v-theme-on-surface), .05); }
.user-actions .is-exit { color: rgb(var(--v-theme-error)); }
:is(.user-links a, .user-actions button):focus-visible { outline: 3px solid rgba(var(--v-theme-primary), .4); outline-offset: -1px; }
.min-width-0 { display: flex; flex-direction: column; }
.user-menu-head strong { font-size: 1.05rem; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.user-menu-head .min-width-0 > span { color: rgba(var(--v-theme-on-surface), .66); font-size: .88rem; margin-top: 3px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.user-theme-picker { align-items: center; display: flex; gap: 12px; justify-content: space-between; padding: 8px 10px; }
.user-theme-picker > div { align-items: center; display: flex; font-size: .78rem; font-weight: 700; gap: 8px; }
.user-theme-picker :deep(.v-btn) { min-width: 34px; width: 34px; }
.min-width-0 { min-width: 0; }
.update-announcement-card { border: 1px solid rgba(var(--v-theme-secondary), .3); border-radius: 24px !important; overflow: hidden; }.update-announcement-hero { align-items: center; background: rgb(var(--v-theme-primary)); color: rgb(var(--v-theme-on-primary)); display: flex; gap: 18px; padding: 28px 26px; position: relative; }.announcement-spark { align-items: center; background: rgba(255,255,255,.16); border: 1px solid rgba(255,255,255,.28); border-radius: 16px; display: flex; flex: 0 0 62px; height: 62px; justify-content: center; }.announcement-hero-hint { font-size: .78rem; margin-top: 4px; opacity: .78; }.announcement-dialog-notes { display: grid; gap: 10px; max-height: 44vh; overflow: auto; }.announcement-dialog-notes > div { align-items: flex-start; background: rgba(var(--v-theme-primary), .045); border: 1px solid rgba(var(--v-theme-primary), .08); border-radius: 14px; display: flex; gap: 10px; padding: 13px; }.announcement-dialog-notes span { color: rgb(var(--v-theme-primary)); display: block; font-size: .67rem; font-weight: 850; letter-spacing: .04em; text-transform: uppercase; }.announcement-dialog-notes p { font-size: .84rem; line-height: 1.55; margin: 2px 0 0; overflow-wrap: anywhere; }.announcement-response-actions .v-btn { min-width: 132px; }
.portal-main { touch-action: pan-y; }
.offline-alert { border-radius: 0 !important; margin: 0; position: sticky; top: 0; z-index: 20; }
.client-bottom-nav { border-top: 1px solid rgba(var(--v-theme-on-surface), .1); box-shadow: 0 -6px 20px rgba(15, 40, 47, .06) !important; height: calc(72px + env(safe-area-inset-bottom)) !important; padding-bottom: env(safe-area-inset-bottom); }
.client-bottom-nav :deep(.v-btn) { border-radius: 0 !important; color: rgba(var(--v-theme-on-surface), .7); font-size: .8rem; font-weight: 600; letter-spacing: 0; min-width: 0; }
.client-bottom-nav :deep(.v-btn__overlay) { opacity: 0 !important; }
.client-bottom-nav :deep(.v-btn__content) { gap: 5px; }
.client-bottom-nav :deep(.v-btn__content > :first-child) { align-items: center; border-radius: 999px; display: inline-flex; height: 32px; justify-content: center; transition: background-color .2s ease; width: 60px; }
.client-bottom-nav :deep(.v-btn--active) { color: rgb(var(--v-theme-primary)); }
.client-bottom-nav :deep(.v-btn--active .v-btn__content > :first-child) { background: rgba(var(--v-theme-primary), .13); }
.portal-main--bottom-nav { padding-bottom: calc(72px + env(safe-area-inset-bottom)); }
:deep(.v-navigation-drawer__content) { scrollbar-width: none; }
:deep(.v-navigation-drawer__content::-webkit-scrollbar) { display: none; }
@media (max-width: 600px) {
  .topbar-brand { --brand-word: 118px; margin-left: 6px; }
  .top-user { gap: 8px; margin-right: 2px; max-width: min(238px, calc(100vw - 76px)); padding-right: 9px; }
  .top-user-copy { max-width: 145px; }
}
@media (max-width: 360px) {
  .top-user { max-width: 205px; }
  .top-user-copy { max-width: 118px; }
  .top-user-chevron { display: none; }
}
</style>
