<template>
  <div class="app-shell">
    <!-- Mobile Sidebar Backdrop -->
    <div
      v-if="mobileMenuOpen"
      class="sidebar-backdrop"
      @click="mobileMenuOpen = false"
    ></div>

    <!-- Left Navigation Sidebar -->
    <aside :class="['sidebar', { open: mobileMenuOpen }]" aria-label="Main navigation">
      <div class="sidebar-header">
        <router-link to="/" class="brand" @click="mobileMenuOpen = false">
          <div class="brand-logo">
            <Sun :size="20" />
          </div>
          <div class="brand-text">
            <span class="brand-name">Solar<span class="brand-accent">Analyzer</span></span>
            <span class="brand-tag">GEOSPATIAL SUITE</span>
          </div>
        </router-link>
        <button
          class="sidebar-close-btn"
          @click="mobileMenuOpen = false"
          aria-label="Close navigation"
        >
          <X :size="18" />
        </button>
      </div>

      <nav class="sidebar-nav">
        <router-link
          v-for="item in navItems"
          :key="item.to"
          :to="item.to"
          class="nav-item"
          :class="{ active: isNavActive(item) }"
          @click="mobileMenuOpen = false"
        >
          <component :is="item.icon" :size="18" class="nav-icon" />
          <span>{{ item.label }}</span>
        </router-link>

        <!-- Sidebar Promo Card -->
        <div class="sidebar-promo">
          <img src="/solar-banner.jpg" alt="Solar array" class="promo-bg-img" />
          <div class="promo-overlay">
            <h3 class="promo-title">Power a Greener Tomorrow</h3>
            <p class="promo-desc">Find the best solar locations with AI-powered spatial analysis.</p>
            <router-link to="/analyze" class="promo-btn" @click="mobileMenuOpen = false">
              <span>Learn More</span>
              <ArrowRight :size="13" />
            </router-link>
          </div>
        </div>
      </nav>

      <div class="sidebar-footer">
        <div class="user-card">
          <div class="user-avatar">SK</div>
          <div class="user-info">
            <span class="user-name">Selash Kumar</span>
            <span class="user-role">Developer</span>
          </div>
        </div>
        <a
          href="http://localhost:8000/docs"
          target="_blank"
          rel="noopener noreferrer"
          class="api-docs-link"
        >
          <FileCode2 :size="15" />
          <span>FastAPI Swagger Docs</span>
          <ExternalLink :size="13" style="margin-left: auto;" />
        </a>
      </div>
    </aside>

    <!-- Main Viewport Column -->
    <div class="main-wrapper">
      <!-- Top Header -->
      <header class="top-header">
        <div class="header-left">
          <button
            class="mobile-menu-btn"
            @click="mobileMenuOpen = true"
            aria-label="Open navigation menu"
          >
            <Menu :size="20" />
          </button>

          <router-link to="/" class="mobile-brand">
            <div class="mobile-brand-dot"><Sun :size="15" /></div>
            <span class="mobile-brand-text">Solar<span>Analyzer</span></span>
          </router-link>

          <!-- Desktop Global Search -->
          <div class="global-search desktop-search" ref="searchContainer">
            <Search :size="16" class="search-icon" />
            <input
              v-model="searchQuery"
              type="text"
              class="search-input"
              placeholder="Search sites by name or land type..."
              aria-label="Search sites"
              @focus="searchFocused = true"
              @keydown.escape="searchFocused = false"
            />
            <button
              v-if="searchQuery"
              class="search-clear"
              @click="searchQuery = ''"
              aria-label="Clear search"
            >
              <X :size="14" />
            </button>

            <!-- Search Results Dropdown -->
            <div v-if="searchFocused && searchQuery.trim()" class="search-dropdown">
              <div v-if="searchResults.length === 0" class="search-empty">
                No matching sites found for "{{ searchQuery }}"
              </div>
              <button
                v-for="site in searchResults"
                :key="site.site_id"
                class="search-result-item"
                @click="goToSite(site.site_id)"
              >
                <div class="search-result-main">
                  <span class="search-result-name">{{ site.site_name }}</span>
                  <span class="search-result-meta">{{ site.land_type }} · {{ site.region }}</span>
                </div>
                <span :class="['score-badge', badgeClass(site.score_category)]">
                  {{ site.total_suitability_score?.toFixed(1) ?? '—' }}
                </span>
              </button>
            </div>
          </div>
        </div>

        <div class="header-right">
          <!-- Mobile Search Toggle -->
          <button
            class="icon-circle-btn mobile-search-toggle"
            @click="toggleMobileSearch"
            aria-label="Toggle site search"
          >
            <component :is="mobileSearchOpen ? X : Search" :size="16" />
          </button>

          <!-- Light / Dark Theme Switcher -->
          <div class="theme-switcher" role="group" aria-label="Color theme">
            <button
              :class="['theme-btn', { active: !isDark }]"
              @click="setTheme('light')"
              aria-label="Switch to Light Mode"
            >
              <Sun :size="14" />
              <span class="theme-label">Light</span>
            </button>
            <button
              :class="['theme-btn', { active: isDark }]"
              @click="setTheme('dark')"
              aria-label="Switch to Dark Mode"
            >
              <Moon :size="14" />
              <span class="theme-label">Dark</span>
            </button>
          </div>

          <button
            class="icon-circle-btn hide-xs"
            @click="notifyStatus"
            aria-label="System notifications"
            title="System status"
          >
            <Bell :size="16" />
          </button>

          <div class="header-avatar hide-xs" title="Selash Kumar">SK</div>
        </div>
      </header>

      <!-- Mobile Expandable Search Bar -->
      <div v-if="mobileSearchOpen" class="mobile-search-drawer">
        <div class="global-search" ref="mobileSearchContainer">
          <Search :size="16" class="search-icon" />
          <input
            ref="mobileSearchInput"
            v-model="searchQuery"
            type="text"
            class="search-input"
            placeholder="Search sites by name or land type..."
            aria-label="Search sites"
            @focus="searchFocused = true"
            @keydown.escape="mobileSearchOpen = false"
          />
          <button
            v-if="searchQuery"
            class="search-clear"
            @click="searchQuery = ''"
            aria-label="Clear search"
          >
            <X :size="14" />
          </button>

          <div v-if="searchQuery.trim()" class="search-dropdown">
            <div v-if="searchResults.length === 0" class="search-empty">
              No matching sites found for "{{ searchQuery }}"
            </div>
            <button
              v-for="site in searchResults"
              :key="site.site_id"
              class="search-result-item"
              @click="goToSite(site.site_id)"
            >
              <div class="search-result-main">
                <span class="search-result-name">{{ site.site_name }}</span>
                <span class="search-result-meta">{{ site.land_type }} · {{ site.region }}</span>
              </div>
              <span :class="['score-badge', badgeClass(site.score_category)]">
                {{ site.total_suitability_score?.toFixed(1) ?? '—' }}
              </span>
            </button>
          </div>
        </div>
      </div>

      <!-- Main Content -->
      <main :class="['main-content', { 'main-content-flush': isMapPage }]">
        <router-view v-slot="{ Component }">
          <transition name="page-fade" mode="out-in">
            <component :is="Component" />
          </transition>
        </router-view>
      </main>

      <!-- Clean Footer -->
      <footer v-if="!isMapPage" class="app-footer">
        <div class="footer-left">
          <Sun :size="15" class="footer-sun" />
          <span><strong>SolarAnalyzer</strong> — Datasee.AI Technical Assessment</span>
        </div>
        <div class="footer-right">
          <a href="http://localhost:8000/docs" target="_blank" rel="noopener noreferrer">API Docs</a>
          <span>|</span>
          <span>Tamil Nadu ({{ store.allSitesCache.length || 50 }} Sites)</span>
        </div>
      </footer>
    </div>

    <!-- Mobile Bottom Navigation -->
    <nav class="mobile-bottom-nav" aria-label="Mobile navigation">
      <router-link
        v-for="item in navItems"
        :key="item.to"
        :to="item.to"
        class="bottom-nav-item"
        :class="{ active: isNavActive(item) }"
      >
        <component :is="item.icon" :size="19" />
        <span>{{ item.label }}</span>
      </router-link>
    </nav>

    <!-- Global Toast Notifications -->
    <ToastContainer />
  </div>
</template>

<script setup>
import { ref, computed, nextTick, onMounted, onUnmounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  Sun,
  Moon,
  LayoutDashboard,
  Map,
  Table2,
  SlidersHorizontal,
  Search,
  Menu,
  X,
  Bell,
  ArrowRight,
  FileCode2,
  ExternalLink,
} from 'lucide-vue-next'
import { useSitesStore } from '@/stores/sites'
import { useTheme } from '@/composables/useTheme'
import { badgeClass } from '@/utils/scoring'
import ToastContainer from '@/components/ToastContainer.vue'

const route = useRoute()
const router = useRouter()
const store = useSitesStore()
const { isDark, setTheme } = useTheme()

const mobileMenuOpen = ref(false)
const mobileSearchOpen = ref(false)
const mobileSearchInput = ref(null)
const searchQuery = ref('')
const searchFocused = ref(false)
const searchContainer = ref(null)
const mobileSearchContainer = ref(null)

const navItems = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard, match: ['Dashboard'] },
  { to: '/map', label: 'Map', icon: Map, match: ['Map'] },
  { to: '/sites', label: 'Sites', icon: Table2, match: ['Sites', 'SiteDetail'] },
  { to: '/analyze', label: 'Analyze', icon: SlidersHorizontal, match: ['Analyze'] },
]

const isMapPage = computed(() => route.name === 'Map')

function isNavActive(item) {
  return item.match.includes(route.name)
}

const searchResults = computed(() => {
  const q = searchQuery.value.toLowerCase().trim()
  if (!q) return []
  const source = store.allSitesCache.length ? store.allSitesCache : store.sites
  return source
    .filter(s =>
      s.site_name?.toLowerCase().includes(q) ||
      s.land_type?.toLowerCase().includes(q)
    )
    .slice(0, 6)
})

function goToSite(id) {
  searchFocused.value = false
  mobileSearchOpen.value = false
  searchQuery.value = ''
  router.push(`/sites/${id}`)
}

async function toggleMobileSearch() {
  mobileSearchOpen.value = !mobileSearchOpen.value
  if (mobileSearchOpen.value) {
    await nextTick()
    mobileSearchInput.value?.focus()
  }
}

function notifyStatus() {
  store.addToast({
    title: 'Tamil Nadu Grid Active',
    message: `${store.allSitesCache.length || 50} candidate sites synced with FastAPI backend.`,
    type: 'info',
  })
}

function handleClickOutside(e) {
  if (searchContainer.value && !searchContainer.value.contains(e.target)) {
    searchFocused.value = false
  }
}

onMounted(() => {
  document.addEventListener('click', handleClickOutside)
  if (!store.allSitesCache.length) {
    store.fetchSites()
  }
})

onUnmounted(() => {
  document.removeEventListener('click', handleClickOutside)
})
</script>

<style scoped>
.app-shell {
  display: flex;
  min-height: 100vh;
  background: var(--bg-main);
}

/* ── Left Sidebar ─────────────────────────────────────────── */
.sidebar {
  position: fixed;
  top: 0;
  left: 0;
  bottom: 0;
  width: var(--sidebar-width);
  background: var(--bg-sidebar);
  border-right: 1px solid var(--border-subtle);
  display: flex;
  flex-direction: column;
  z-index: 1200;
  transition: transform var(--transition-base);
}

.sidebar-header {
  height: var(--header-height);
  padding: 0 20px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  border-bottom: 1px solid var(--border-subtle);
}

.brand {
  display: flex;
  align-items: center;
  gap: 12px;
  text-decoration: none;
}

.brand-logo {
  width: 36px;
  height: 36px;
  border-radius: 10px;
  background: rgba(245, 158, 11, 0.14);
  border: 1px solid rgba(245, 158, 11, 0.3);
  color: var(--accent-solar);
  display: flex;
  align-items: center;
  justify-content: center;
}

.brand-text {
  display: flex;
  flex-direction: column;
}

.brand-name {
  font-size: 1.0625rem;
  font-weight: 700;
  color: var(--text-primary);
  line-height: 1.15;
}

.brand-accent {
  color: var(--accent-solar);
}

.brand-tag {
  font-size: 0.625rem;
  font-weight: 600;
  letter-spacing: 0.08em;
  color: var(--text-muted);
  margin-top: 2px;
}

.sidebar-close-btn {
  display: none;
  background: none;
  border: none;
  color: var(--text-secondary);
  cursor: pointer;
  padding: 4px;
}

.sidebar-nav {
  flex: 1;
  padding: 20px 12px;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.nav-section-label {
  font-size: 0.6875rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--text-muted);
  padding: 0 12px 8px;
}

.nav-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 14px;
  border-radius: var(--radius-md);
  color: var(--text-secondary);
  font-size: 0.875rem;
  font-weight: 500;
  transition: all var(--transition-fast);
}

.nav-item:hover {
  background: var(--surface-secondary);
  color: var(--text-primary);
}

.nav-item.active {
  background: var(--primary-accent-soft);
  color: var(--primary-accent);
  font-weight: 600;
}

.nav-item.active .nav-icon {
  color: var(--primary-accent);
}

.sidebar-promo {
  position: relative;
  margin-top: auto;
  border-radius: var(--radius-xl);
  overflow: hidden;
  min-height: 210px;
  border: 1px solid var(--border-color);
  display: flex;
  flex-direction: column;
  justify-content: flex-end;
}

.promo-bg-img {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.promo-overlay {
  position: relative;
  z-index: 1;
  padding: 16px;
  background: linear-gradient(180deg, rgba(14, 23, 40, 0.25) 0%, rgba(14, 23, 40, 0.92) 65%);
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.promo-title {
  font-size: 0.9375rem;
  font-weight: 700;
  color: #FFFFFF;
  line-height: 1.25;
}

.promo-desc {
  font-size: 0.75rem;
  color: rgba(241, 245, 249, 0.85);
  line-height: 1.4;
}

.promo-btn {
  margin-top: 6px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 7px 12px;
  background: #FFFFFF;
  color: #14233B;
  border-radius: var(--radius-sm);
  font-size: 0.75rem;
  font-weight: 600;
  transition: transform var(--transition-fast);
}
.promo-btn:hover {
  transform: translateY(-1px);
  color: #2563EB;
}

.sidebar-footer {
  padding: 14px 16px;
  border-top: 1px solid var(--border-subtle);
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.user-card {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 10px;
  background: var(--surface-secondary);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-md);
}

.user-avatar, .header-avatar {
  width: 34px;
  height: 34px;
  border-radius: 50%;
  background: var(--primary-accent);
  color: var(--primary-accent-text);
  font-size: 0.75rem;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.user-info {
  display: flex;
  flex-direction: column;
}

.user-name {
  font-size: 0.8125rem;
  font-weight: 600;
  color: var(--text-primary);
}

.user-role {
  font-size: 0.7rem;
  color: var(--text-secondary);
}

.icon-circle-btn {
  width: 34px;
  height: 34px;
  border-radius: 50%;
  background: var(--card-background);
  border: 1px solid var(--border-color);
  color: var(--text-secondary);
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: all var(--transition-fast);
}
.icon-circle-btn:hover {
  color: var(--text-primary);
  border-color: var(--border-strong);
}

.app-footer {
  padding: 14px 24px;
  border-top: 1px solid var(--border-color);
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 0.75rem;
  color: var(--text-secondary);
  flex-wrap: wrap;
  gap: 8px;
}
.footer-left, .footer-right {
  display: flex;
  align-items: center;
  gap: 8px;
}
.footer-sun { color: var(--solar-accent); }

.api-docs-link {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 10px;
  border-radius: var(--radius-sm);
  font-size: 0.75rem;
  color: var(--text-secondary);
  transition: all var(--transition-fast);
}
.api-docs-link:hover {
  background: var(--bg-elevated);
  color: var(--text-primary);
}

/* ── Main Wrapper & Header ────────────────────────────────── */
.main-wrapper {
  flex: 1;
  margin-left: var(--sidebar-width);
  display: flex;
  flex-direction: column;
  min-width: 0;
  min-height: 100vh;
}

.top-header {
  position: sticky;
  top: 0;
  z-index: 1000;
  height: var(--header-height);
  background: var(--header-bg);
  backdrop-filter: blur(10px);
  border-bottom: 1px solid var(--border-color);
  padding: 0 24px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 12px;
  flex: 1;
  max-width: 480px;
}

.mobile-brand,
.mobile-search-toggle,
.mobile-search-drawer {
  display: none;
}

.mobile-menu-btn {
  display: none;
  background: var(--bg-card);
  border: 1px solid var(--border-subtle);
  color: var(--text-primary);
  width: 40px;
  height: 40px;
  border-radius: var(--radius-sm);
  align-items: center;
  justify-content: center;
  cursor: pointer;
  flex-shrink: 0;
}

.global-search {
  position: relative;
  flex: 1;
  display: flex;
  align-items: center;
}

.search-icon {
  position: absolute;
  left: 12px;
  color: var(--text-muted);
  pointer-events: none;
}

.search-input {
  width: 100%;
  height: 38px;
  padding: 0 34px 0 36px;
  background: var(--surface-secondary);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-md);
  color: var(--text-primary);
  font-size: 0.875rem;
  outline: none;
  transition: border-color var(--transition-fast);
}
.search-input::placeholder { color: var(--text-muted); }
.search-input:focus { border-color: var(--primary-accent); }

.search-clear {
  position: absolute;
  right: 10px;
  background: none;
  border: none;
  color: var(--text-muted);
  cursor: pointer;
  display: flex;
  align-items: center;
}

.search-dropdown {
  position: absolute;
  top: calc(100% + 6px);
  left: 0;
  right: 0;
  background: var(--bg-card);
  border: 1px solid var(--border-strong);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-lg);
  z-index: 1500;
  overflow: hidden;
}

.search-empty {
  padding: 14px 16px;
  font-size: 0.8125rem;
  color: var(--text-secondary);
}

.search-result-item {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 14px;
  background: none;
  border: none;
  border-bottom: 1px solid var(--border-subtle);
  color: var(--text-primary);
  cursor: pointer;
  text-align: left;
  transition: background var(--transition-fast);
}
.search-result-item:last-child { border-bottom: none; }
.search-result-item:hover { background: var(--bg-elevated); }

.search-result-main { display: flex; flex-direction: column; }
.search-result-name { font-size: 0.875rem; font-weight: 500; }
.search-result-meta { font-size: 0.75rem; color: var(--text-secondary); }

.header-right {
  display: flex;
  align-items: center;
  gap: 10px;
}

.theme-switcher {
  display: inline-flex;
  align-items: center;
  padding: 3px;
  background: var(--surface-secondary);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-full);
  gap: 2px;
}

.theme-btn {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 5px 11px;
  border: none;
  border-radius: var(--radius-full);
  background: transparent;
  color: var(--text-secondary);
  font-family: var(--font-sans);
  font-size: 0.75rem;
  font-weight: 500;
  cursor: pointer;
  transition: all var(--transition-fast);
}

.theme-btn:hover {
  color: var(--text-primary);
}

.theme-btn.active {
  background: var(--card-background);
  color: var(--primary-accent);
  font-weight: 600;
  box-shadow: var(--shadow-sm);
}

.status-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  background: var(--bg-card);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-full);
  font-size: 0.8125rem;
  font-weight: 500;
  color: var(--text-secondary);
}

.header-action-link {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 7px 12px;
  background: var(--bg-card);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  color: var(--text-primary);
  font-size: 0.8125rem;
  font-weight: 500;
}
.header-action-link:hover {
  background: var(--bg-elevated);
  color: var(--text-primary);
}

/* ── Main Content Area ────────────────────────────────────── */
.main-content {
  flex: 1;
  padding: 24px;
  max-width: 1600px;
  width: 100%;
  margin: 0 auto;
}

.main-content-flush {
  padding: 0;
  max-width: none;
  flex: 0 0 calc(100dvh - var(--header-height));
  height: calc(100dvh - var(--header-height));
  min-height: 0;
  overflow: hidden;
}

/* Transitions */
.page-fade-enter-active, .page-fade-leave-active {
  transition: opacity 0.16s ease;
}
.page-fade-enter-from, .page-fade-leave-to {
  opacity: 0;
}

/* ── Mobile Navigation ────────────────────────────────────── */
.sidebar-backdrop {
  display: none;
}

.mobile-bottom-nav {
  display: none;
}

@media (max-width: 1024px) {
  .sidebar {
    transform: translateX(-100%);
  }
  .sidebar.open {
    transform: translateX(0);
  }
  .sidebar-close-btn {
    display: flex;
  }
  .sidebar-backdrop {
    display: block;
    position: fixed;
    inset: 0;
    background: var(--backdrop-bg);
    z-index: 1150;
  }
  .main-wrapper {
    margin-left: 0;
  }
  .mobile-menu-btn {
    display: flex;
  }
}

@media (max-width: 767px) {
  .top-header {
    height: 56px;
    padding: 0 12px;
    gap: 8px;
  }
  .header-left {
    max-width: none;
    gap: 8px;
    min-width: 0;
  }
  .desktop-search {
    display: none;
  }
  .mobile-brand {
    display: flex;
    align-items: center;
    gap: 7px;
    font-size: 0.9375rem;
    font-weight: 700;
    color: var(--text-primary);
    min-width: 0;
  }
  .mobile-brand-dot {
    width: 28px;
    height: 28px;
    border-radius: 8px;
    background: rgba(245, 158, 11, 0.14);
    color: var(--solar-accent);
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
  }
  .mobile-brand-text span { color: var(--solar-accent); }
  .mobile-search-toggle {
    display: flex;
    width: 36px;
    height: 36px;
  }
  .mobile-search-drawer {
    display: block;
    padding: 8px 12px 10px;
    background: var(--header-bg);
    border-bottom: 1px solid var(--border-color);
  }
  .main-wrapper {
    padding-bottom: calc(64px + env(safe-area-inset-bottom));
  }
  .main-content {
    padding: 14px 12px 20px;
  }
  .main-content-flush {
    padding: 0;
    flex: 0 0 calc(100dvh - 56px - 64px - env(safe-area-inset-bottom));
    height: calc(100dvh - 56px - 64px - env(safe-area-inset-bottom));
    min-height: 0;
    overflow: hidden;
  }
  .app-footer {
    padding: 12px;
  }
  .mobile-bottom-nav {
    position: fixed;
    bottom: 0;
    left: 0;
    right: 0;
    height: calc(64px + env(safe-area-inset-bottom));
    padding-bottom: env(safe-area-inset-bottom);
    background: var(--bg-sidebar);
    border-top: 1px solid var(--border-subtle);
    box-shadow: 0 -2px 10px rgba(0, 0, 0, 0.06);
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    z-index: 1100;
  }
  .bottom-nav-item {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 3px;
    min-height: 44px;
    font-size: 0.6875rem;
    font-weight: 500;
    color: var(--text-secondary);
    position: relative;
  }
  .bottom-nav-item.active {
    color: var(--primary-accent);
    font-weight: 600;
  }
  .bottom-nav-item.active::before {
    content: '';
    position: absolute;
    top: 0;
    left: 22%;
    right: 22%;
    height: 2.5px;
    border-radius: 0 0 3px 3px;
    background: var(--primary-accent);
  }
}

@media (max-width: 420px) {
  .hide-xs {
    display: none;
  }
  .theme-label {
    display: none;
  }
  .theme-btn {
    padding: 5px 8px;
  }
}

@media (max-width: 359px) {
  .mobile-brand-text {
    display: none;
  }
}
</style>
