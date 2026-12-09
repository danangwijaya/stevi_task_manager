<template>
  <div class="geostevia-app">
    <!-- Top Navigation Bar -->
    <header class="site-header" :class="{ 'is-wide': true }">
      <div class="header-inner">
        <button type="button" class="site-logo" @click="activeSection = 'home'">
          <svg class="logo-mark" viewBox="0 0 64 64" aria-hidden="true">
            <defs>
              <linearGradient id="gTop" x1="0%" y1="0%" x2="100%" y2="100%">
                <stop offset="0%" stop-color="#1E5B70" />
                <stop offset="100%" stop-color="#0E4D3A" />
              </linearGradient>
              <linearGradient id="gLeaf" x1="0%" y1="100%" x2="100%" y2="0%">
                <stop offset="0%" stop-color="#1B8A6B" />
                <stop offset="100%" stop-color="#83C548" />
              </linearGradient>
            </defs>
            <!-- Outer G arc with grid lines -->
            <path
              d="M52 24A22 22 0 1 0 50 44H34v-7h21v3a27 27 0 1 1-3-16z"
              fill="url(#gTop)"
            />
            <!-- Grid lines inside upper left -->
            <path
              d="M16 20h18M14 27h14M22 14v16M29 13v13"
              stroke="#EAF5F0"
              stroke-width="1.6"
              stroke-linecap="round"
              opacity="0.85"
            />
            <!-- Sweeping leaf & terrain curve -->
            <path
              d="M14 43c8-8 20-10 35-9-6 12-18 19-30 16-3-1-5-4-5-7z"
              fill="url(#gLeaf)"
            />
            <path
              d="M17 45c9-5 19-7 29-7"
              stroke="#0E4D3A"
              stroke-width="1.8"
              stroke-linecap="round"
              fill="none"
            />
          </svg>
          <span class="logo-wordmark">
            <strong>GEOSTEVIA</strong>
            <small>Geospatial Ecosystem Services Analytics</small>
          </span>
        </button>

        <nav class="site-nav" aria-label="Primary">
          <ul class="site-menu">
            <li v-for="item in navItems" :key="item.id">
              <button
                type="button"
                class="nav-link"
                :aria-current="activeSection === item.id ? 'page' : undefined"
                @click="navigateSection(item.id)"
              >
                {{ item.label }}
              </button>
            </li>
          </ul>
        </nav>

        <div class="header-actions">
          <router-link to="/dashboard" class="groundtruth-pill" title="Kembali ke Studio Groundtruth">
            Groundtruth Studio
          </router-link>
          <button type="button" class="avatar-btn" aria-label="Profil Pengguna" @click="activeSection = 'about'">
            <User :size="18" />
          </button>
        </div>
      </div>
    </header>

    <!-- HERO SECTION (always visible on Home, compact banner on sub-views) -->
    <section v-if="activeSection === 'home'" class="hero-section">
      <div class="hero-backdrop">
        <div class="hero-satellite-glow"></div>
        <svg class="hero-watershed-svg" viewBox="0 0 900 520" aria-hidden="true">
          <defs>
            <linearGradient id="esHeat" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stop-color="#83C548" stop-opacity="0.92" />
              <stop offset="35%" stop-color="#EAB308" stop-opacity="0.88" />
              <stop offset="68%" stop-color="#0EA5E9" stop-opacity="0.9" />
              <stop offset="100%" stop-color="#1E5B70" stop-opacity="0.92" />
            </linearGradient>
          </defs>
          <!-- Stylized watershed polygon heatmap matching mockup -->
          <path
            d="M540 60 L605 78 L648 135 L695 190 L732 275 L702 355 L645 435 L580 465 L525 430 L495 360 L440 325 L430 270 L475 235 L468 175 L505 110 Z"
            fill="url(#esHeat)"
            stroke="#EAF5F0"
            stroke-width="1.5"
            stroke-opacity="0.55"
          />
          <!-- Sub-basin contours -->
          <path
            d="M510 155 Q575 195 620 265 T610 410 M490 250 Q560 270 660 255 M545 120 Q590 210 565 345"
            fill="none"
            stroke="#0E4D3A"
            stroke-width="1.4"
            stroke-dasharray="4 4"
            opacity="0.55"
          />
        </svg>
      </div>

      <div class="hero-grid">
        <div class="hero-copy">
          <h1>Understand Landscapes.<br />Quantify Ecosystem Services.</h1>
          <p class="hero-subtitle">Geospatial Ecosystem Services Analytics</p>
          <div class="hero-cta-row">
            <button type="button" class="btn-primary" @click="navigateSection('map')">
              <span>Explore Map</span>
              <ArrowRight :size="16" />
            </button>
            <button type="button" class="btn-secondary" @click="navigateSection('analysis')">
              Start Analysis
            </button>
          </div>
        </div>

        <!-- Floating Ecosystem Services Legend Card -->
        <aside class="legend-card" aria-label="Ecosystem Services Legend">
          <h3>Ecosystem Services</h3>
          <ul class="legend-list">
            <li v-for="svc in services" :key="svc.id">
              <button
                type="button"
                class="legend-item-btn"
                :class="{ active: selectedService === svc.id }"
                @click="selectServiceAndOpenMap(svc.id)"
              >
                <span class="swatch" :style="{ backgroundColor: svc.color }"></span>
                <span>{{ svc.label }}</span>
              </button>
            </li>
          </ul>
          <div class="ramp-bar" aria-hidden="true"></div>
          <div class="ramp-labels">
            <span>Rendah</span>
            <span>Sedang</span>
            <span>Tinggi</span>
          </div>
        </aside>
      </div>

      <!-- Right-side floating GIS tool rail -->
      <div class="hero-tool-rail" aria-label="Alat Spasial Cepat">
        <button type="button" title="Layer PL & Jasa Lingkungan" @click="navigateSection('map')"><Layers :size="16" /></button>
        <button type="button" title="Analisis Multi-Waktu" @click="navigateSection('analysis')"><TrendingUp :size="16" /></button>
        <button type="button" title="Proyeksi & Skenario" @click="navigateSection('scenario')"><SlidersHorizontal :size="16" /></button>
        <button type="button" title="LLM Deskriptif & Preskriptif" @click="navigateSection('analysis')"><Sparkles :size="16" /></button>
        <button type="button" title="Data & Indikator" @click="navigateSection('data')"><Database :size="16" /></button>
      </div>
    </section>

    <!-- 4-PILLAR STRIP -->
    <section v-if="activeSection === 'home'" class="pillars-strip">
      <div class="pillars-grid">
        <button type="button" class="pillar-card" @click="navigateSection('map')">
          <span class="pillar-icon"><Layers :size="26" /></span>
          <strong>Landscape</strong>
          <span>Land cover, terrain, ecoregion, hydrology</span>
        </button>
        <button type="button" class="pillar-card" @click="navigateSection('map')">
          <span class="pillar-icon"><Leaf :size="26" /></span>
          <strong>Ecosystem Services</strong>
          <span>Water, food, carbon, air, habitat, climate</span>
        </button>
        <button type="button" class="pillar-card" @click="navigateSection('analysis')">
          <span class="pillar-icon"><TrendingUp :size="26" /></span>
          <strong>Spatial Analytics</strong>
          <span>Hotspot, trade-off, synergy, change</span>
        </button>
        <button type="button" class="pillar-card" @click="navigateSection('scenario')">
          <span class="pillar-icon"><Target :size="26" /></span>
          <strong>Decision Support</strong>
          <span>Maps, indicators, LLM scenarios</span>
        </button>
      </div>
    </section>

    <!-- MAIN INTERACTIVE WORKSPACE -->
    <main class="workspace-shell">
      <!-- MAP VIEW: Land Cover + Ecosystem Services Visualization -->
      <section v-show="activeSection === 'map' || activeSection === 'home'" class="panel-block">
        <div class="panel-header">
          <div>
            <span class="eyebrow">Peta Interaktif • Sumatera Barat (Dummy Preview)</span>
            <h2>Visualisasi Penutupan Lahan &amp; Jasa Lingkungan Hidup</h2>
          </div>
          <div class="panel-controls">
            <label class="control-chip">
              <span>Tahun:</span>
              <select v-model="selectedYear">
                <option v-for="yr in years" :key="yr" :value="yr">{{ yr }}</option>
              </select>
            </label>
            <label class="control-chip">
              <span>Mode Layer:</span>
              <select v-model="mapMode">
                <option value="es">Jasa Lingkungan Hidup (IJLH)</option>
                <option value="pl">Penutupan Lahan (PL 12 Kelas)</option>
              </select>
            </label>
          </div>
        </div>

        <div class="map-workspace">
          <aside class="map-sidebar">
            <div class="sidebar-group">
              <h4>Pilih Jasa Lingkungan</h4>
              <button
                v-for="svc in services"
                :key="svc.id"
                type="button"
                class="service-pill"
                :class="{ active: selectedService === svc.id }"
                @click="selectedService = svc.id; mapMode = 'es'"
              >
                <span class="swatch" :style="{ backgroundColor: svc.color }"></span>
                <span class="svc-meta">
                  <strong>{{ svc.label }}</strong>
                  <small>Indeks {{ selectedYear }}: {{ svc.scores[selectedYear] }}/100</small>
                </span>
              </button>
            </div>

            <div class="sidebar-group">
              <h4>Statistik Cepat ({{ selectedYear }})</h4>
              <div class="mini-kpi-grid">
                <div class="mini-kpi">
                  <small>Tutupan Hutan</small>
                  <strong>{{ yearStats.forestPct }}%</strong>
                </div>
                <div class="mini-kpi">
                  <small>Stok Karbon</small>
                  <strong>{{ yearStats.carbonMt }} MtC</strong>
                </div>
                <div class="mini-kpi">
                  <small>Tata Air (IJLH)</small>
                  <strong>{{ yearStats.waterIdx }}</strong>
                </div>
                <div class="mini-kpi">
                  <small>DAS Kritis</small>
                  <strong>{{ yearStats.criticalDas }} DAS</strong>
                </div>
              </div>
            </div>
          </aside>

          <div class="map-canvas-wrap">
            <div ref="leafletEl" class="leaflet-stage"></div>
            <div class="map-overlay-badge">
              <strong>{{ mapMode === 'es' ? activeServiceObj.label : 'Penutupan Lahan (LULC)' }}</strong>
              <span>Tahun {{ selectedYear }} • Klik poligon DAS untuk detail</span>
            </div>
          </div>
        </div>
      </section>

      <!-- ANALYSIS & LLM VIEW: Multi-Time Trend + Descriptive & Prescriptive LLM -->
      <section v-show="activeSection === 'analysis' || activeSection === 'home'" class="panel-block">
        <div class="panel-header">
          <div>
            <span class="eyebrow">Analisis Multi-Waktu &amp; LLM Decision Support</span>
            <h2>Kecenderungan 2017–2026 &amp; Analisis Deskriptif–Preskriptif</h2>
          </div>
        </div>

        <div class="analysis-grid">
          <!-- Multi-time trend chart -->
          <div class="card-surface">
            <div class="card-title-row">
              <h3>Tren Jasa Lingkungan &amp; Tutupan Hutan (2017–2026)</h3>
              <span class="badge-soft">4 Periode Pengamatan</span>
            </div>
            <svg viewBox="0 0 520 220" class="trend-svg" role="img" aria-label="Grafik tren multi-waktu 2017 sampai 2026">
              <!-- Grid lines -->
              <line x1="45" y1="30" x2="500" y2="30" stroke="#E2E8F0" />
              <line x1="45" y1="80" x2="500" y2="80" stroke="#E2E8F0" />
              <line x1="45" y1="130" x2="500" y2="130" stroke="#E2E8F0" />
              <line x1="45" y1="180" x2="500" y2="180" stroke="#CBD5E1" />
              <!-- Y Labels -->
              <text x="12" y="34" font-size="10" fill="#64748B">100</text>
              <text x="18" y="84" font-size="10" fill="#64748B">75</text>
              <text x="18" y="134" font-size="10" fill="#64748B">50</text>
              <text x="18" y="184" font-size="10" fill="#64748B">25</text>
              <!-- Water Regulation line -->
              <polyline
                fill="none"
                stroke="#0EA5E9"
                stroke-width="3"
                points="80,62 205,74 335,88 465,98"
              />
              <!-- Carbon Sequestration line -->
              <polyline
                fill="none"
                stroke="#1B8A6B"
                stroke-width="3"
                points="80,54 205,66 335,76 465,86"
              />
              <!-- Food Provision line -->
              <polyline
                fill="none"
                stroke="#83C548"
                stroke-width="3"
                points="80,108 205,96 335,84 465,72"
              />
              <!-- Points + X labels -->
              <g v-for="(pt, idx) in trendPoints" :key="pt.year">
                <circle :cx="pt.x" :cy="pt.waterY" r="4.5" fill="#0EA5E9" />
                <circle :cx="pt.x" :cy="pt.carbonY" r="4.5" fill="#1B8A6B" />
                <circle :cx="pt.x" :cy="pt.foodY" r="4.5" fill="#83C548" />
                <text :x="pt.x - 14" y="204" font-size="11" font-weight="600" fill="#334155">{{ pt.year }}</text>
              </g>
            </svg>
            <div class="chart-legend">
              <span><i style="background:#0EA5E9"></i> Tata Air (Water Regulation)</span>
              <span><i style="background:#1B8A6B"></i> Serapan Karbon</span>
              <span><i style="background:#83C548"></i> Penyedia Pangan</span>
            </div>
          </div>

          <!-- LLM Descriptive & Prescriptive Assistant -->
          <div class="card-surface llm-card">
            <div class="card-title-row">
              <h3><Sparkles :size="17" class="inline-icon" /> GeoStevia LLM Assistant</h3>
              <span class="badge-emerald">Deskriptif &amp; Preskriptif</span>
            </div>

            <div class="prompt-chips">
              <button
                v-for="q in llmPrompts"
                :key="q.id"
                type="button"
                class="chip-btn"
                :class="{ active: activePromptId === q.id }"
                @click="runLlmPrompt(q)"
              >
                {{ q.label }}
              </button>
            </div>

            <div class="llm-output">
              <div class="llm-block">
                <span class="llm-tag desc">Analisis Deskriptif (Apa &amp; Di Mana)</span>
                <p>{{ activeLlmResponse.descriptive }}</p>
              </div>
              <div class="llm-block">
                <span class="llm-tag presc">Rekomendasi Preskriptif (Aksi Kebijakan)</span>
                <ul>
                  <li v-for="(rec, i) in activeLlmResponse.prescriptive" :key="i">{{ rec }}</li>
                </ul>
              </div>
            </div>

            <form class="llm-input-row" @submit.prevent="submitCustomPrompt">
              <input
                v-model="customQuestion"
                type="text"
                placeholder="Tanya LLM tentang tren DAS, hotspot karbon, atau skenario..."
              />
              <button type="submit" class="btn-primary compact">Analisis</button>
            </form>
          </div>
        </div>
      </section>

      <!-- SCENARIO & PROJECTION VIEW -->
      <section v-show="activeSection === 'scenario' || activeSection === 'home'" class="panel-block">
        <div class="panel-header">
          <div>
            <span class="eyebrow">Simulasi Proyeksi 2026 → 2035</span>
            <h2>Skenario Tata Ruang &amp; Proyeksi Jasa Lingkungan</h2>
          </div>
        </div>

        <div class="scenario-card">
          <div class="tabs-bar" role="tablist" aria-label="Pilih Skenario Proyeksi">
            <button
              v-for="sc in scenarios"
              :key="sc.id"
              type="button"
              role="tab"
              :aria-selected="selectedScenario === sc.id ? 'true' : 'false'"
              class="scenario-tab"
              @click="selectedScenario = sc.id"
            >
              {{ sc.name }}
            </button>
          </div>

          <div class="scenario-body">
            <div class="scenario-summary">
              <h3>{{ activeScenario.name }} (Proyeksi 2035)</h3>
              <p>{{ activeScenario.summary }}</p>
            </div>
            <div class="projection-metrics">
              <div class="proj-box">
                <small>Proyeksi Indeks Tata Air</small>
                <strong>{{ activeScenario.water2035 }}</strong>
                <span :class="activeScenario.waterDelta >= 0 ? 'pos' : 'neg'">
                  {{ activeScenario.waterDelta >= 0 ? '+' : '' }}{{ activeScenario.waterDelta }} poin vs 2026
                </span>
              </div>
              <div class="proj-box">
                <small>Proyeksi Stok Karbon</small>
                <strong>{{ activeScenario.carbon2035 }} MtC</strong>
                <span :class="activeScenario.carbonDelta >= 0 ? 'pos' : 'neg'">
                  {{ activeScenario.carbonDelta >= 0 ? '+' : '' }}{{ activeScenario.carbonDelta }} MtC vs 2026
                </span>
              </div>
              <div class="proj-box">
                <small>Kualitas Habitat</small>
                <strong>{{ activeScenario.habitat2035 }}</strong>
                <span :class="activeScenario.habitatDelta >= 0 ? 'pos' : 'neg'">
                  {{ activeScenario.habitatDelta >= 0 ? '+' : '' }}{{ activeScenario.habitatDelta }} poin vs 2026
                </span>
              </div>
            </div>
          </div>
        </div>
      </section>

      <!-- DATA & ABOUT SECTION -->
      <section v-show="activeSection === 'data' || activeSection === 'about'" class="panel-block">
        <div class="panel-header">
          <div>
            <span class="eyebrow">Inventori Data &amp; Metodologi</span>
            <h2>Dataset Penutupan Lahan &amp; Indikator Jasa Lingkungan</h2>
          </div>
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Wilayah / Sub-DAS</th>
                <th>Luas (Ha)</th>
                <th>Dominasi PL (2026)</th>
                <th>IJLH Tata Air</th>
                <th>Serapan Karbon</th>
                <th>Status Tren</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="row in dummyRegions" :key="row.name">
                <td><strong>{{ row.name }}</strong></td>
                <td>{{ row.areaHa.toLocaleString('id-ID') }}</td>
                <td>{{ row.dominantPl }}</td>
                <td>{{ row.water }}/100</td>
                <td>{{ row.carbon }}/100</td>
                <td><span class="status-pill" :class="row.trendClass">{{ row.trend }}</span></td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>
    </main>
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { ArrowRight, Database, Layers, Leaf, SlidersHorizontal, Sparkles, Target, TrendingUp, User } from 'lucide-vue-next'

const activeSection = ref('home')
const selectedYear = ref(2026)
const mapMode = ref('es')
const selectedService = ref('water')
const selectedScenario = ref('conservation')
const activePromptId = ref('trend')
const customQuestion = ref('')
const customAnswer = ref(null)

const navItems = [
  { id: 'home', label: 'Home' },
  { id: 'map', label: 'Map' },
  { id: 'analysis', label: 'Analysis' },
  { id: 'scenario', label: 'Scenario' },
  { id: 'data', label: 'Data' },
  { id: 'about', label: 'About' }
]

const years = [2017, 2020, 2023, 2026]

const services = [
  { id: 'water', label: 'Water Regulation', color: '#0EA5E9', scores: { 2017: 81, 2020: 77, 2023: 72, 2026: 69 } },
  { id: 'carbon', label: 'Carbon Sequestration', color: '#1B8A6B', scores: { 2017: 86, 2020: 82, 2023: 78, 2026: 74 } },
  { id: 'habitat', label: 'Habitat Quality', color: '#EAB308', scores: { 2017: 79, 2020: 76, 2023: 73, 2026: 70 } },
  { id: 'food', label: 'Food Provision', color: '#83C548', scores: { 2017: 62, 2020: 66, 2023: 71, 2026: 75 } },
  { id: 'air', label: 'Air Quality', color: '#22C55E', scores: { 2017: 84, 2020: 82, 2023: 80, 2026: 78 } }
]

const statsByYear = {
  2017: { forestPct: '56.4', carbonMt: '418.2', waterIdx: '81/100', criticalDas: 2 },
  2020: { forestPct: '53.8', carbonMt: '399.6', waterIdx: '77/100', criticalDas: 3 },
  2023: { forestPct: '51.2', carbonMt: '382.1', waterIdx: '72/100', criticalDas: 4 },
  2026: { forestPct: '49.1', carbonMt: '366.8', waterIdx: '69/100', criticalDas: 5 }
}

const trendPoints = [
  { year: 2017, x: 80, waterY: 62, carbonY: 54, foodY: 108 },
  { year: 2020, x: 205, waterY: 74, carbonY: 66, foodY: 96 },
  { year: 2023, x: 335, waterY: 88, carbonY: 76, foodY: 84 },
  { year: 2026, x: 465, waterY: 98, carbonY: 86, foodY: 72 }
]

const llmPrompts = [
  {
    id: 'trend',
    label: 'Tren 2017–2026',
    descriptive: 'Sepanjang 2017–2026, indeks Tata Air turun dari 81 menjadi 69 (-12 poin) dan Stok Karbon berkurang 51,4 MtC, terutama akibat konversi Hutan Lahan Kering menjadi Perkebunan dan Lahan Terbuka di hulu Sub-DAS Indragiri & Kampar.',
    prescriptive: [
      'Prioritaskan rehabilitasi 14.200 ha sempadan sungai & zona hulu berlereng >25% dengan agroforestri rapat.',
      'Tetapkan moratorium pembukaan lahan pada grid dengan indeks kerentanan tata air tinggi.',
      'Terapkan insentif jasa lingkungan (PES) dari wilayah hilir ke nagari penjaga tutupan hutan hulu.'
    ]
  },
  {
    id: 'tradeoff',
    label: 'Trade-off Pangan vs Karbon',
    descriptive: 'Kenaikan indeks Penyedia Pangan (+13 poin sejak 2017) berkorelasi negatif (r = -0,78) dengan Kualitas Habitat dan Serapan Karbon di koridor dataran rendah.',
    prescriptive: [
      'Arahkan intensifikasi sawah & pertanian lahan kering pada area kelas 4 dan 10 eksisting tanpa ekspansi ke hutan sekunder.',
      'Pertahankan koridor hijau minimal lebar 300 m untuk menyambungkan fragmen habitat yang tersisa.'
    ]
  },
  {
    id: 'critical',
    label: 'Prioritas DAS Kritis',
    descriptive: 'Lima sub-DAS menunjukkan penurunan Jasa Lingkungan paling tajam pada periode 2023–2026, dengan lonjakan limpasan permukaan saat musim hujan.',
    prescriptive: [
      'Bangun embung mikro dan sumur resapan di zona transisi permukiman (kelas 6) dan pertanian.',
      'Sinkronkan target RHL 2027 dengan peta hotspot erosi hasil overlay PL 2026.'
    ]
  }
]

const scenarios = [
  {
    id: 'bau',
    name: 'Business as Usual (BAU)',
    summary: 'Laju konversi hutan 2017–2026 berlanjut tanpa intervensi tata ruang tambahan hingga 2035.',
    water2035: '58/100',
    waterDelta: -11,
    carbon2035: '324.5',
    carbonDelta: -42.3,
    habitat2035: '59/100',
    habitatDelta: -11
  },
  {
    id: 'conservation',
    name: 'Konservasi & Rehabilitasi DAS',
    summary: 'Proteksi hutan tersisa, rehabilitasi hulu 25.000 ha, dan penerapan agroforestri pada lahan kritis.',
    water2035: '79/100',
    waterDelta: 10,
    carbon2035: '405.4',
    carbonDelta: 38.6,
    habitat2035: '80/100',
    habitatDelta: 10
  },
  {
    id: 'balanced',
    name: 'Pembangunan Berkelanjutan (Balanced)',
    summary: 'Intensifikasi pangan pada lahan terbangun/pertanian eksisting disertai perlindungan sempadan & koridor.',
    water2035: '74/100',
    waterDelta: 5,
    carbon2035: '381.0',
    carbonDelta: 14.2,
    habitat2035: '75/100',
    habitatDelta: 5
  }
]

const dummyRegions = [
  { name: 'Sub-DAS Batanghari Hulu', areaHa: 142800, dominantPl: 'Hutan Lahan Kering (62%)', water: 84, carbon: 88, trend: 'Stabil', trendClass: 'ok' },
  { name: 'Sub-DAS Singkarak – Ombilin', areaHa: 98450, dominantPl: 'Pertanian & Semak (48%)', water: 64, carbon: 67, trend: 'Menurun', trendClass: 'warn' },
  { name: 'Sub-DAS Kampar Kiri', areaHa: 121300, dominantPl: 'Perkebunan & Hutan (71%)', water: 61, carbon: 70, trend: 'Perlu Intervensi', trendClass: 'alert' },
  { name: 'Pesisir Padang – Pariaman', areaHa: 64200, dominantPl: 'Permukiman & Sawah (59%)', water: 58, carbon: 54, trend: 'Menurun', trendClass: 'warn' },
  { name: 'Kawasan Konservasi Kerinci Seblat', areaHa: 186500, dominantPl: 'Hutan Lahan Kering (89%)', water: 92, carbon: 95, trend: 'Sangat Baik', trendClass: 'ok' }
]

const dummyPolygons = [
  {
    name: 'Sub-DAS Kerinci – Batanghari Hulu',
    pl: 'Hutan Lahan Kering',
    plColor: '#006400',
    scores: { water: 91, carbon: 94, habitat: 90, food: 48, air: 93 },
    coords: [[-1.35, 100.85], [-1.35, 101.35], [-1.78, 101.42], [-1.82, 100.92]]
  },
  {
    name: 'Sub-DAS Singkarak – Ombilin',
    pl: 'Pertanian & Sawah Lahan Basah',
    plColor: '#00FFFF',
    scores: { water: 64, carbon: 62, habitat: 61, food: 84, air: 74 },
    coords: [[-0.45, 100.38], [-0.42, 100.82], [-0.82, 100.86], [-0.85, 100.42]]
  },
  {
    name: 'Sub-DAS Kampar – Pasaman',
    pl: 'Tanaman Perkebunan',
    plColor: '#808000',
    scores: { water: 58, carbon: 68, habitat: 63, food: 79, air: 72 },
    coords: [[0.25, 99.85], [0.28, 100.42], [-0.22, 100.46], [-0.25, 99.88]]
  },
  {
    name: 'Koridor Pesisir Padang – Pariaman',
    pl: 'Bangunan & Permukiman',
    plColor: '#FF0000',
    scores: { water: 52, carbon: 49, habitat: 51, food: 68, air: 64 },
    coords: [[-0.65, 100.05], [-0.62, 100.36], [-1.05, 100.42], [-1.08, 100.12]]
  }
]

const activeServiceObj = computed(() => services.find((s) => s.id === selectedService.value) || services[0])
const yearStats = computed(() => statsByYear[selectedYear.value] || statsByYear[2026])
const activeScenario = computed(() => scenarios.find((s) => s.id === selectedScenario.value) || scenarios[0])
const activeLlmResponse = computed(() => {
  if (customAnswer.value) return customAnswer.value
  return llmPrompts.find((p) => p.id === activePromptId.value) || llmPrompts[0]
})

const navigateSection = async (id) => {
  activeSection.value = id
  await nextTick()
  if (mapInstance && (id === 'map' || id === 'home')) {
    mapInstance.invalidateSize()
  }
}

const selectServiceAndOpenMap = (id) => {
  selectedService.value = id
  mapMode.value = 'es'
  navigateSection('map')
}

const runLlmPrompt = (q) => {
  customAnswer.value = null
  activePromptId.value = q.id
}

const submitCustomPrompt = () => {
  const q = customQuestion.value.trim()
  if (!q) return
  customAnswer.value = {
    descriptive: `Ringkasan untuk "${q}": Pada tahun ${selectedYear.value}, layanan ${activeServiceObj.value.label} berada pada indeks ${activeServiceObj.value.scores[selectedYear.value]}/100 dengan tutupan hutan ${yearStats.value.forestPct}% dan ${yearStats.value.criticalDas} sub-DAS berstatus kritis.`,
    prescriptive: [
      `Fokuskan intervensi pada sub-DAS dengan skor ${activeServiceObj.value.label} di bawah 65.`,
      `Simulasikan skenario "${activeScenario.value.name}" untuk melihat potensi pemulihan hingga 2035.`
    ]
  }
  customQuestion.value = ''
}

const leafletEl = ref(null)
let mapInstance = null
let layerGroup = null

const scoreColor = (score) => {
  if (score >= 85) return '#0EA5E9'
  if (score >= 70) return '#1B8A6B'
  if (score >= 60) return '#EAB308'
  return '#EF4444'
}

const renderDummyPolygons = () => {
  if (!mapInstance || !layerGroup) return
  layerGroup.clearLayers()
  const yearOffset = (selectedYear.value - 2026) * 1.5
  dummyPolygons.forEach((poly) => {
    const rawScore = poly.scores[selectedService.value] || 70
    const score = Math.max(30, Math.min(98, Math.round(rawScore - yearOffset)))
    const fill = mapMode.value === 'es' ? scoreColor(score) : poly.plColor
    const layer = L.polygon(poly.coords, {
      color: '#FFFFFF',
      weight: 2,
      fillColor: fill,
      fillOpacity: 0.62
    })
    layer.bindPopup(
      `<strong>${poly.name}</strong><br/>` +
      `Dominasi PL: ${poly.pl}<br/>` +
      `${activeServiceObj.value.label} (${selectedYear.value}): <b>${score}/100</b>`
    )
    layer.addTo(layerGroup)
  })
}

onMounted(() => {
  if (!leafletEl.value) return
  mapInstance = L.map(leafletEl.value, {
    center: [-0.85, 100.55],
    zoom: 8,
    preferCanvas: true
  })
  L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', {
    attribution: 'Esri World Imagery'
  }).addTo(mapInstance)
  layerGroup = L.layerGroup().addTo(mapInstance)
  renderDummyPolygons()
})

watch([selectedYear, mapMode, selectedService], () => {
  renderDummyPolygons()
})

onBeforeUnmount(() => {
  if (mapInstance) {
    mapInstance.remove()
    mapInstance = null
  }
})
</script>

<style scoped>
.geostevia-app {
  --forest: #0E4D3A;
  --emerald: #1B8A6B;
  --ocean: #1E5B70;
  --sand: #C5AE8A;
  --accent: #83C548;
  --ink: #0F172A;
  --muted: #475569;
  --surface: #FFFFFF;
  --bg: #F4F7F5;
  min-block-size: 100dvb;
  background: var(--bg);
  color: var(--ink);
  font-family: 'Plus Jakarta Sans', 'Inter', system-ui, sans-serif;
}

.site-header {
  position: sticky;
  inset-block-start: 0;
  z-index: 50;
  background: rgba(255, 255, 255, 0.96);
  backdrop-filter: blur(8px);
  border-block-end: 1px solid #E2E8F0;
}

.header-inner {
  max-inline-size: 1280px;
  margin-inline: auto;
  padding: 0.75rem 1.5rem;
  display: flex;
  align-items: center;
  gap: 1.5rem;
}

.site-logo {
  display: flex;
  align-items: center;
  gap: 0.65rem;
  background: none;
  border: 0;
  padding: 0;
  cursor: pointer;
  text-align: start;
}

.logo-mark {
  display: block;
  inline-size: 40px;
  block-size: 40px;
  flex-shrink: 0;
}

.logo-wordmark {
  display: flex;
  flex-direction: column;
  line-height: 1.1;
}

.logo-wordmark strong {
  font-size: 1.15rem;
  letter-spacing: 0.04em;
  color: var(--forest);
}

.logo-wordmark small {
  font-size: 0.68rem;
  color: var(--muted);
}

.site-nav {
  margin-inline: auto;
}

.site-menu {
  display: flex;
  align-items: center;
  gap: 0.35rem;
  list-style: none;
  margin: 0;
  padding: 0;
}

.nav-link {
  position: relative;
  background: none;
  border: 0;
  padding: 0.45rem 0.85rem;
  font-size: 0.9rem;
  font-weight: 600;
  color: var(--muted);
  cursor: pointer;
}

.nav-link[aria-current="page"] {
  color: var(--forest);
}

.nav-link[aria-current="page"]::after {
  content: "";
  position: absolute;
  inset: auto 0.5rem 0;
  border-block-end: 3px solid var(--emerald);
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 0.65rem;
}

.groundtruth-pill {
  font-size: 0.75rem;
  font-weight: 600;
  color: var(--ocean);
  background: #E6F0F3;
  padding: 0.4rem 0.75rem;
  border-radius: 999px;
  text-decoration: none;
}

.avatar-btn {
  display: grid;
  place-items: center;
  inline-size: 36px;
  block-size: 36px;
  border-radius: 999px;
  border: 1px solid #CBD5E1;
  background: #FFFFFF;
  color: var(--forest);
  cursor: pointer;
}

/* HERO */
.hero-section {
  position: relative;
  overflow: clip;
  background: radial-gradient(circle at 20% 20%, #143F35 0%, #092623 55%, #061A1E 100%);
  color: #FFFFFF;
  padding-block: 4rem 4.5rem;
  padding-inline: 1.5rem;
}

.hero-backdrop {
  position: absolute;
  inset: 0;
  pointer-events: none;
}

.hero-satellite-glow {
  position: absolute;
  inset: 0;
  background:
    radial-gradient(ellipse at 68% 45%, rgba(27, 138, 107, 0.25), transparent 55%),
    radial-gradient(ellipse at 35% 70%, rgba(30, 91, 112, 0.35), transparent 60%);
}

.hero-watershed-svg {
  position: absolute;
  inset-inline-end: 6%;
  inset-block-start: -10px;
  inline-size: min(620px, 60dvw);
  block-size: auto;
  opacity: 0.85;
}

.hero-grid {
  position: relative;
  z-index: 2;
  max-inline-size: 1200px;
  margin-inline: auto;
  display: grid;
  grid-template-columns: 1.25fr auto;
  align-items: center;
  gap: 2.5rem;
}

.hero-copy h1 {
  font-size: clamp(2rem, 3.8vw, 3.1rem);
  font-weight: 800;
  line-height: 1.12;
  margin: 0 0 0.9rem;
}

.hero-subtitle {
  font-size: 1.05rem;
  color: #CFE3DC;
  margin: 0 0 1.75rem;
}

.hero-cta-row {
  display: flex;
  flex-wrap: wrap;
  gap: 0.85rem;
}

.btn-primary {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  background: var(--accent);
  color: #092623;
  font-weight: 700;
  font-size: 0.92rem;
  border: 0;
  border-radius: 8px;
  padding: 0.72rem 1.25rem;
  cursor: pointer;
}

.btn-primary.compact {
  padding: 0.55rem 1rem;
}

.btn-secondary {
  background: rgba(255, 255, 255, 0.08);
  color: #FFFFFF;
  font-weight: 600;
  font-size: 0.92rem;
  border: 1px solid rgba(255, 255, 255, 0.32);
  border-radius: 8px;
  padding: 0.72rem 1.25rem;
  cursor: pointer;
}

.legend-card {
  background: rgba(255, 255, 255, 0.96);
  color: var(--ink);
  border-radius: 14px;
  padding: 1.15rem 1.25rem;
  inline-size: 245px;
  box-shadow: 0 20px 45px rgba(0, 0, 0, 0.28);
}

.legend-card h3 {
  margin: 0 0 0.75rem;
  font-size: 0.95rem;
  font-weight: 700;
}

.legend-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: grid;
  gap: 0.35rem;
}

.legend-item-btn {
  width: 100%;
  display: flex;
  align-items: center;
  gap: 0.55rem;
  background: transparent;
  border: 0;
  padding: 0.3rem 0.4rem;
  border-radius: 6px;
  font-size: 0.84rem;
  color: #1E293B;
  cursor: pointer;
  text-align: start;
}

.legend-item-btn:hover,
.legend-item-btn.active {
  background: #ECFDF5;
}

.swatch {
  inline-size: 11px;
  block-size: 11px;
  border-radius: 3px;
  flex-shrink: 0;
}

.ramp-bar {
  margin-block-start: 0.85rem;
  block-size: 8px;
  border-radius: 999px;
  background: linear-gradient(90deg, #0EA5E9, #1B8A6B, #83C548, #EAB308, #EF4444);
}

.ramp-labels {
  display: flex;
  justify-content: space-between;
  font-size: 0.7rem;
  color: #64748B;
  margin-block-start: 0.25rem;
}

.hero-tool-rail {
  position: absolute;
  inset-inline-end: 1rem;
  inset-block-start: 50%;
  transform: translateY(-50%);
  z-index: 3;
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
  background: rgba(9, 38, 35, 0.82);
  border: 1px solid rgba(255, 255, 255, 0.16);
  border-radius: 10px;
  padding: 0.4rem;
}

.hero-tool-rail button {
  display: grid;
  place-items: center;
  inline-size: 32px;
  block-size: 32px;
  border: 0;
  border-radius: 6px;
  background: transparent;
  color: #DCECE6;
  cursor: pointer;
}

.hero-tool-rail button:hover {
  background: rgba(131, 197, 72, 0.2);
  color: #FFFFFF;
}

/* 4 PILLARS */
.pillars-strip {
  background: #FFFFFF;
  border-block-end: 1px solid #E2E8F0;
  padding: 2rem 1.5rem;
}

.pillars-grid {
  max-inline-size: 1200px;
  margin-inline: auto;
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
  gap: 1.25rem;
}

.pillar-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  gap: 0.45rem;
  background: #FFFFFF;
  border: 1px solid #E2E8F0;
  border-radius: 12px;
  padding: 1.25rem 1rem;
  cursor: pointer;
}

.pillar-card:hover {
  border-color: var(--emerald);
}

.pillar-icon {
  color: var(--forest);
}

.pillar-card strong {
  font-size: 1rem;
  color: var(--ink);
}

.pillar-card span:last-child {
  font-size: 0.82rem;
  color: var(--muted);
}

/* WORKSPACE */
.workspace-shell {
  max-inline-size: 1240px;
  margin-inline: auto;
  padding: 2rem 1.5rem 4rem;
  display: grid;
  gap: 2rem;
}

.panel-block {
  background: #FFFFFF;
  border: 1px solid #E2E8F0;
  border-radius: 16px;
  padding: 1.5rem;
}

.panel-header {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: flex-end;
  gap: 1rem;
  margin-block-end: 1.25rem;
}

.eyebrow {
  font-size: 0.74rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--emerald);
}

.panel-header h2 {
  margin: 0.2rem 0 0;
  font-size: 1.3rem;
  font-weight: 800;
}

.panel-controls {
  display: flex;
  flex-wrap: wrap;
  gap: 0.65rem;
}

.control-chip {
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
  background: #F8FAFC;
  border: 1px solid #CBD5E1;
  border-radius: 8px;
  padding: 0.4rem 0.75rem;
  font-size: 0.84rem;
}

.control-chip select {
  border: 0;
  background: transparent;
  font-weight: 600;
  color: var(--ink);
}

.map-workspace {
  display: grid;
  grid-template-columns: 290px 1fr;
  gap: 1.25rem;
}

.map-sidebar {
  display: flex;
  flex-direction: column;
  gap: 1.15rem;
}

.sidebar-group h4 {
  margin: 0 0 0.6rem;
  font-size: 0.84rem;
  color: var(--muted);
}

.service-pill {
  width: 100%;
  display: flex;
  align-items: center;
  gap: 0.65rem;
  padding: 0.55rem 0.7rem;
  margin-block-end: 0.4rem;
  border-radius: 10px;
  border: 1px solid #E2E8F0;
  background: #FFFFFF;
  cursor: pointer;
  text-align: start;
}

.service-pill.active {
  border-color: var(--emerald);
  background: #ECFDF5;
}

.svc-meta {
  display: flex;
  flex-direction: column;
}

.svc-meta strong {
  font-size: 0.84rem;
}

.svc-meta small {
  font-size: 0.74rem;
  color: var(--muted);
}

.mini-kpi-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.55rem;
}

.mini-kpi {
  background: #F8FAFC;
  border: 1px solid #E2E8F0;
  border-radius: 10px;
  padding: 0.65rem;
  display: flex;
  flex-direction: column;
}

.mini-kpi small {
  font-size: 0.72rem;
  color: var(--muted);
}

.mini-kpi strong {
  font-size: 1.02rem;
  color: var(--forest);
}

.map-canvas-wrap {
  position: relative;
  border-radius: 12px;
  overflow: clip;
  border: 1px solid #CBD5E1;
  min-block-size: 400px;
}

.leaflet-stage {
  inline-size: 100%;
  block-size: 400px;
}

.map-overlay-badge {
  position: absolute;
  inset-inline-start: 12px;
  inset-block-end: 12px;
  z-index: 400;
  background: rgba(15, 23, 42, 0.85);
  color: #FFFFFF;
  padding: 0.55rem 0.85rem;
  border-radius: 8px;
  display: flex;
  flex-direction: column;
  font-size: 0.78rem;
}

/* ANALYSIS & LLM */
.analysis-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 1.25rem;
}

.card-surface {
  border: 1px solid #E2E8F0;
  border-radius: 12px;
  padding: 1.15rem;
  background: #FAFCFB;
}

.card-title-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 0.5rem;
  margin-block-end: 0.85rem;
}

.card-title-row h3 {
  margin: 0;
  font-size: 1rem;
  display: flex;
  align-items: center;
  gap: 0.4rem;
}

.badge-soft,
.badge-emerald {
  font-size: 0.72rem;
  font-weight: 700;
  padding: 0.25rem 0.6rem;
  border-radius: 999px;
}

.badge-soft {
  background: #E2E8F0;
  color: #334155;
}

.badge-emerald {
  background: #D1FAE5;
  color: #065F46;
}

.trend-svg {
  display: block;
  inline-size: 100%;
  block-size: auto;
}

.chart-legend {
  display: flex;
  flex-wrap: wrap;
  gap: 1rem;
  font-size: 0.78rem;
  color: var(--muted);
  margin-block-start: 0.6rem;
}

.chart-legend i {
  display: inline-block;
  inline-size: 10px;
  block-size: 10px;
  border-radius: 2px;
  margin-inline-end: 0.3rem;
}

.prompt-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 0.45rem;
  margin-block-end: 0.85rem;
}

.chip-btn {
  font-size: 0.76rem;
  font-weight: 600;
  border: 1px solid #CBD5E1;
  background: #FFFFFF;
  border-radius: 999px;
  padding: 0.35rem 0.7rem;
  cursor: pointer;
}

.chip-btn.active {
  background: var(--forest);
  color: #FFFFFF;
  border-color: var(--forest);
}

.llm-output {
  display: grid;
  gap: 0.75rem;
  font-size: 0.85rem;
}

.llm-block {
  background: #FFFFFF;
  border: 1px solid #E2E8F0;
  border-radius: 10px;
  padding: 0.75rem 0.9rem;
}

.llm-tag {
  display: inline-block;
  font-size: 0.7rem;
  font-weight: 700;
  padding: 0.15rem 0.5rem;
  border-radius: 4px;
  margin-block-end: 0.35rem;
}

.llm-tag.desc {
  background: #E0F2FE;
  color: #0369A1;
}

.llm-tag.presc {
  background: #DCFCE7;
  color: #166534;
}

.llm-block p {
  margin: 0;
  line-height: 1.5;
}

.llm-block ul {
  margin: 0.2rem 0 0;
  padding-inline-start: 1.15rem;
  display: grid;
  gap: 0.3rem;
}

.llm-input-row {
  display: flex;
  gap: 0.5rem;
  margin-block-start: 0.85rem;
}

.llm-input-row input {
  flex: 1;
  min-inline-size: 0;
  border: 1px solid #CBD5E1;
  border-radius: 8px;
  padding: 0.5rem 0.75rem;
  font-size: 0.84rem;
}

/* SCENARIO TABS */
.tabs-bar {
  display: flex;
  overflow-x: auto;
  border-block-end: 1px solid #E2E8F0;
  gap: 0.5rem;
  margin-block-end: 1rem;
}

.scenario-tab {
  position: relative;
  flex: none;
  background: none;
  border: 0;
  padding: 0.65rem 1rem;
  font-size: 0.88rem;
  font-weight: 600;
  color: var(--muted);
  cursor: pointer;
}

.scenario-tab[aria-selected="true"] {
  color: var(--forest);
}

.scenario-tab[aria-selected="true"]::after {
  content: "";
  position: absolute;
  inset: auto 0 0;
  border-block-end: 3px solid var(--emerald);
}

.scenario-body {
  display: grid;
  gap: 1rem;
}

.scenario-summary h3 {
  margin: 0 0 0.3rem;
  font-size: 1.05rem;
}

.scenario-summary p {
  margin: 0;
  font-size: 0.88rem;
  color: var(--muted);
}

.projection-metrics {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 0.9rem;
}

.proj-box {
  background: #F8FAFC;
  border: 1px solid #E2E8F0;
  border-radius: 10px;
  padding: 0.9rem;
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.proj-box small {
  font-size: 0.76rem;
  color: var(--muted);
}

.proj-box strong {
  font-size: 1.45rem;
  color: var(--forest);
}

.proj-box .pos {
  font-size: 0.78rem;
  font-weight: 700;
  color: #15803D;
}

.proj-box .neg {
  font-size: 0.78rem;
  font-weight: 700;
  color: #B91C1C;
}

/* DATA TABLE */
.table-wrap {
  overflow-x: auto;
}

.data-table {
  inline-size: 100%;
  border-collapse: collapse;
  font-size: 0.85rem;
}

.data-table th,
.data-table td {
  text-align: start;
  padding: 0.75rem 0.85rem;
  border-block-end: 1px solid #E2E8F0;
}

.data-table th {
  color: var(--muted);
  font-weight: 700;
  background: #F8FAFC;
}

.status-pill {
  font-size: 0.74rem;
  font-weight: 700;
  padding: 0.2rem 0.55rem;
  border-radius: 999px;
}

.status-pill.ok {
  background: #DCFCE7;
  color: #166534;
}

.status-pill.warn {
  background: #FEF3C7;
  color: #92400E;
}

.status-pill.alert {
  background: #FEE2E2;
  color: #991B1B;
}

@media (max-width: 900px) {
  .hero-grid,
  .map-workspace,
  .analysis-grid {
    grid-template-columns: 1fr;
  }

  .hero-tool-rail {
    display: none;
  }
}
</style>
