<template>
  <div class="min-h-full w-full bg-white text-[#0F172A] font-sans selection:bg-[#1B8A6B] selection:text-white">

    <!-- HERO SECTION (GEOSTEVIA Ecosystem Services Design) -->
    <section class="relative bg-[#092623] text-white min-h-[460px] lg:min-h-[510px] flex items-center overflow-hidden">
      <!-- High-res Satellite Imagery Background -->
      <div
        class="absolute inset-0 bg-cover bg-center opacity-30 scale-105"
        style="background-image: url('https://images.unsplash.com/photo-1524661135-423995f22d0b?auto=format&fit=crop&w=2000&q=80');"
      ></div>
      <div class="absolute inset-0 bg-gradient-to-r from-[#061A1E]/95 via-[#0E4D3A]/85 to-[#1E5B70]/55"></div>

      <!-- Watershed Ecosystem Services Heatmap Overlay (matching mockup) -->
      <svg class="absolute right-8 lg:right-20 top-4 w-[520px] lg:w-[620px] h-auto opacity-80 pointer-events-none hidden md:block" viewBox="0 0 900 520" aria-hidden="true">
        <defs>
          <linearGradient id="landingEsHeat" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stop-color="#83C548" stop-opacity="0.92" />
            <stop offset="38%" stop-color="#EAB308" stop-opacity="0.88" />
            <stop offset="70%" stop-color="#0EA5E9" stop-opacity="0.9" />
            <stop offset="100%" stop-color="#1E5B70" stop-opacity="0.92" />
          </linearGradient>
        </defs>
        <path
          d="M540 55 L610 75 L655 135 L702 195 L736 280 L704 362 L646 442 L580 470 L522 432 L492 360 L435 325 L425 268 L472 232 L465 172 L502 108 Z"
          fill="url(#landingEsHeat)"
          stroke="#EAF5F0"
          stroke-width="1.5"
          stroke-opacity="0.55"
        />
        <path
          d="M510 155 Q575 195 620 265 T610 410 M490 250 Q560 270 660 255 M545 120 Q590 210 565 345"
          fill="none"
          stroke="#0E4D3A"
          stroke-width="1.5"
          stroke-dasharray="4 4"
          opacity="0.55"
        />
      </svg>

      <div class="max-w-7xl mx-auto px-6 lg:px-12 py-14 relative z-10 w-full grid grid-cols-1 lg:grid-cols-[1.25fr_auto] items-center gap-10">
        <div class="max-w-2xl space-y-5">
          <div class="inline-flex items-center gap-3 bg-white/10 backdrop-blur-xs border border-white/15 rounded-full px-3.5 py-1.5">
            <svg class="w-6 h-6 block shrink-0" viewBox="0 0 64 64" aria-hidden="true">
              <defs>
                <linearGradient id="heroGTop" x1="0%" y1="0%" x2="100%" y2="100%">
                  <stop offset="0%" stop-color="#1E5B70" />
                  <stop offset="100%" stop-color="#1B8A6B" />
                </linearGradient>
                <linearGradient id="heroGLeaf" x1="0%" y1="100%" x2="100%" y2="0%">
                  <stop offset="0%" stop-color="#1B8A6B" />
                  <stop offset="100%" stop-color="#83C548" />
                </linearGradient>
              </defs>
              <path d="M52 24A22 22 0 1 0 50 44H34v-7h21v3a27 27 0 1 1-3-16z" fill="url(#heroGTop)" />
              <path d="M16 20h18M14 27h14M22 14v16M29 13v13" stroke="#EAF5F0" stroke-width="1.6" stroke-linecap="round" opacity="0.85" />
              <path d="M14 43c8-8 20-10 35-9-6 12-18 19-30 16-3-1-5-4-5-7z" fill="url(#heroGLeaf)" />
            </svg>
            <span class="text-xs font-bold tracking-wider uppercase text-[#CFE3DC]">GEOSTEVIA • Geospatial Ecosystem Services Analytics</span>
          </div>

          <h1 class="text-4xl sm:text-5xl lg:text-[52px] font-black tracking-tight leading-[1.1] font-heading">
            Understand Landscapes.<br />
            Quantify Ecosystem Services.
          </h1>
          <p class="text-base sm:text-lg text-[#CFE3DC] font-normal leading-relaxed max-w-xl">
            A geospatial analytical platform for land cover mapping, ecosystem services assessment, multi-temporal trend visualization, and LLM-assisted spatial decision support.
          </p>

          <div class="pt-2 flex flex-wrap items-center gap-4">
            <router-link
              to="/landscape"
              class="inline-flex items-center gap-2.5 bg-[#83C548] hover:bg-[#74b53b] text-[#092623] font-extrabold text-sm sm:text-base px-7 py-3.5 rounded-xl transition-all shadow-lg hover:scale-[1.02] active:scale-[0.98] group cursor-pointer"
            >
              <span>Explore Map</span>
              <ArrowRight :size="18" class="group-hover:translate-x-1 transition-transform" />
            </router-link>

            <router-link
              to="/geostevia"
              class="inline-flex items-center gap-2 bg-white/10 hover:bg-white/20 text-white border border-white/30 font-bold text-sm sm:text-base px-6 py-3.5 rounded-xl transition-all cursor-pointer"
            >
              <Sparkles :size="17" class="text-[#83C548]" />
              <span>Start Analysis (Demo)</span>
            </router-link>
          </div>
        </div>

        <!-- Floating Ecosystem Services Legend Card -->
        <aside class="bg-white/95 text-[#0F172A] rounded-2xl p-5 w-full max-w-[260px] shadow-2xl border border-white/40 justify-self-start lg:justify-self-end">
          <h2 class="text-sm font-extrabold text-[#0E4D3A] mb-3">Ecosystem Services</h2>
          <ul class="space-y-2 text-xs font-semibold text-slate-700">
            <li class="flex items-center gap-2.5"><span class="w-3 h-3 rounded-xs bg-[#0EA5E9] shrink-0"></span>Water Regulation</li>
            <li class="flex items-center gap-2.5"><span class="w-3 h-3 rounded-xs bg-[#1B8A6B] shrink-0"></span>Carbon Sequestration</li>
            <li class="flex items-center gap-2.5"><span class="w-3 h-3 rounded-xs bg-[#EAB308] shrink-0"></span>Habitat Quality</li>
            <li class="flex items-center gap-2.5"><span class="w-3 h-3 rounded-xs bg-[#83C548] shrink-0"></span>Food Provision</li>
            <li class="flex items-center gap-2.5"><span class="w-3 h-3 rounded-xs bg-[#22C55E] shrink-0"></span>Air Quality</li>
          </ul>
          <div class="mt-4 h-2 rounded-full bg-gradient-to-r from-[#0EA5E9] via-[#83C548] to-[#EF4444]"></div>
          <div class="flex justify-between text-[10px] font-semibold text-slate-500 mt-1">
            <span>Rendah</span>
            <span>Sedang</span>
            <span>Tinggi</span>
          </div>
        </aside>
      </div>
    </section>

    <!-- 4-PILLAR CAPABILITY STRIP -->
    <section class="border-b border-[#e4e7eb] bg-white py-8 px-6 lg:px-12">
      <div class="max-w-7xl mx-auto grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
        <router-link to="/projects" class="p-5 rounded-2xl border border-slate-200 hover:border-[#1B8A6B] transition-colors flex flex-col items-center text-center gap-2">
          <Layers :size="26" class="text-[#0E4D3A]" />
          <div class="font-extrabold text-sm text-slate-900">Landscape</div>
          <div class="text-xs text-slate-500">Land cover, terrain, ecoregion, hydrology</div>
        </router-link>
        <router-link to="/geostevia" class="p-5 rounded-2xl border border-slate-200 hover:border-[#1B8A6B] transition-colors flex flex-col items-center text-center gap-2">
          <Leaf :size="26" class="text-[#1B8A6B]" />
          <div class="font-extrabold text-sm text-slate-900">Ecosystem Services</div>
          <div class="text-xs text-slate-500">Water, food, carbon, air, habitat, climate</div>
        </router-link>
        <router-link to="/geostevia" class="p-5 rounded-2xl border border-slate-200 hover:border-[#1B8A6B] transition-colors flex flex-col items-center text-center gap-2">
          <TrendingUp :size="26" class="text-[#1E5B70]" />
          <div class="font-extrabold text-sm text-slate-900">Spatial Analytics</div>
          <div class="text-xs text-slate-500">Hotspot, trade-off, synergy, multi-time change</div>
        </router-link>
        <router-link to="/geostevia" class="p-5 rounded-2xl border border-slate-200 hover:border-[#1B8A6B] transition-colors flex flex-col items-center text-center gap-2">
          <Target :size="26" class="text-[#0E4D3A]" />
          <div class="font-extrabold text-sm text-slate-900">Decision Support</div>
          <div class="text-xs text-slate-500">Maps, projections, LLM prescriptive insights</div>
        </router-link>
      </div>
    </section>

    <!-- LIVE STATISTICS BAR -->
    <section class="border-b border-[#e4e7eb] bg-[#F4F7F5] py-8 px-6 lg:px-12">
      <div class="max-w-7xl mx-auto space-y-5">
        <div class="flex justify-start">
          <div class="inline-flex items-center gap-2 bg-white text-[#555d6b] text-xs px-3.5 py-1.5 rounded-lg border border-slate-200 shadow-2xs">
            <Info :size="13" class="text-[#1B8A6B]" />
            <span>Statistik dataset training sample diperbarui secara real-time dari database spasial</span>
          </div>
        </div>

        <div class="grid grid-cols-2 md:grid-cols-5 gap-6 pt-2 text-center justify-center">
          <div class="flex flex-col items-center justify-center text-center">
            <div class="text-4xl lg:text-5xl font-black text-[#0E4D3A] tracking-tight font-heading">
              {{ tasksStore.stats?.total_tasks ? tasksStore.stats.total_tasks.toLocaleString() : '180' }}
            </div>
            <div class="text-xs font-bold text-[#2c3038] uppercase tracking-wider mt-1">Grid Patches (1024px)</div>
          </div>

          <div class="flex flex-col items-center justify-center text-center">
            <div class="text-4xl lg:text-5xl font-black text-[#1B8A6B] tracking-tight font-heading">10.24 km</div>
            <div class="text-xs font-bold text-[#2c3038] uppercase tracking-wider mt-1">Ukuran Per Tile</div>
          </div>

          <div class="flex flex-col items-center justify-center text-center">
            <div class="text-4xl lg:text-5xl font-black text-[#1E5B70] tracking-tight font-heading">12</div>
            <div class="text-xs font-bold text-[#2c3038] uppercase tracking-wider mt-1">Kelas Tutupan Lahan</div>
          </div>

          <div class="flex flex-col items-center justify-center text-center">
            <div class="text-4xl lg:text-5xl font-black text-[#0E4D3A] tracking-tight font-heading">
              {{ tasksStore.stats?.student_contributions?.length || 0 }}
            </div>
            <div class="text-xs font-bold text-[#2c3038] uppercase tracking-wider mt-1">Kontributor Terdaftar</div>
          </div>

          <div class="col-span-2 md:col-span-1 flex flex-col items-center justify-center text-center">
            <div class="text-4xl lg:text-5xl font-black text-[#1B8A6B] tracking-tight font-heading">
              {{ tasksStore.stats?.approved || 0 }}
            </div>
            <div class="text-xs font-bold text-[#2c3038] uppercase tracking-wider mt-1">Grid Selesai &amp; Lulus QC</div>
          </div>
        </div>
      </div>
    </section>

    <!-- EXPLORE PROJECTS SECTION -->
    <section class="py-12 px-6 lg:px-12 max-w-7xl mx-auto w-full space-y-8">
      <div class="flex items-center justify-between border-b border-[#e4e7eb] pb-4">
        <div>
          <h2 class="text-xl lg:text-2xl font-black text-[#0E4D3A] uppercase tracking-tight font-heading">Kawasan Prioritas Pemetaan</h2>
          <p class="text-xs text-[#707a8a] mt-0.5">Pilih wilayah kajian untuk membaca petunjuk digitasi dan mulai mengerjakan grid 1024x1024px.</p>
        </div>
        <router-link to="/tasking" class="text-xs font-bold text-[#1B8A6B] hover:underline uppercase tracking-wider">
          Buka Peta Tasking Grid →
        </router-link>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-2 gap-8">
        <div
          v-for="(proj, idx) in dynamicProjects"
          :key="proj.id"
          class="border border-[#e4e7eb] rounded-2xl overflow-hidden bg-white hover:border-[#1B8A6B]/50 transition-all flex flex-col justify-between shadow-xs"
        >
          <div class="p-6 space-y-4">
            <div class="flex items-center justify-between">
              <span class="text-xs font-bold text-[#707a8a]">#{{ 62541 + idx }} | {{ proj.name }}</span>
              <span class="text-[10px] font-bold px-2 py-0.5 rounded border border-[#1B8A6B] text-[#0E4D3A] bg-[#ECFDF5] uppercase tracking-wider">
                Priority: {{ idx === 0 ? 'High' : 'Medium' }}
              </span>
            </div>

            <div>
              <h3 class="text-lg font-black text-[#1f242e] uppercase leading-tight hover:text-[#1B8A6B] transition-colors font-heading">
                <router-link :to="`/project/${proj.id}`">{{ proj.name.toUpperCase() }}</router-link>
              </h3>
              <div class="text-xs text-[#707a8a] mt-1">Sentinel-2 Multi-Spectral · {{ proj.total_tasks?.toLocaleString() || 0 }} Grid Patches (1024px)</div>
            </div>

            <p class="text-xs text-[#555d6b] leading-relaxed line-clamp-3">
              {{ proj.description || 'Platform kolaboratif anotasi citra satelit tutupan lahan untuk pembuatan ground truth AI.' }}
            </p>

            <div class="pt-2">
              <div class="text-[10px] font-bold text-[#707a8a] uppercase tracking-wider mb-1.5">Kategori Objek</div>
              <div class="flex items-center gap-3 text-base text-[#555d6b]">
                <Trees :size="18" class="text-emerald-600" title="Vegetasi & Hutan" />
                <Droplets :size="18" class="text-cyan-600" title="Tubuh Air" />
                <Building2 :size="18" class="text-rose-600" title="Bangunan" />
                <Wheat :size="18" class="text-amber-600" title="Pertanian & Sawah" />
              </div>
            </div>

            <div class="space-y-1 pt-2">
              <div class="flex justify-between text-xs font-bold text-[#2c3038]">
                <span>Progress Pemetaan</span>
                <span class="text-[#1B8A6B] font-mono">
                  {{ proj.total_tasks > 0 ? Math.round((proj.approved_tasks / proj.total_tasks) * 100) : 0 }}% Selesai
                </span>
              </div>
              <div class="w-full h-2 bg-[#e4e7eb] rounded-full overflow-hidden flex">
                <div
                  class="bg-[#1B8A6B] h-full"
                  :style="{ width: `${proj.total_tasks > 0 ? (proj.approved_tasks / proj.total_tasks) * 100 : 0}%` }"
                ></div>
                <div
                  class="bg-[#83C548] h-full"
                  :style="{ width: `${proj.total_tasks > 0 ? (proj.in_progress_tasks / proj.total_tasks) * 100 : 0}%` }"
                ></div>
              </div>
            </div>
          </div>

          <div class="bg-[#F4F7F5] border-t border-[#e4e7eb] px-6 py-3.5 flex items-center justify-between">
            <span class="text-xs text-[#707a8a]"><b>{{ proj.total_tasks?.toLocaleString() || 0 }}</b> Grid Tiles (1024px)</span>
            <router-link
              :to="`/project/${proj.id}`"
              class="bg-[#0E4D3A] hover:bg-[#1B8A6B] text-white text-xs font-bold px-4 py-2 rounded-xl transition-colors uppercase tracking-wider"
            >
              Lihat Petunjuk &amp; Mulai
            </router-link>
          </div>
        </div>
      </div>
    </section>

    <!-- LEADERBOARD PREVIEW SECTION -->
    <section class="py-10 px-6 lg:px-12 bg-[#F4F7F5] border-t border-[#e4e7eb]">
      <div class="max-w-7xl mx-auto space-y-6">
        <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
          <div>
            <h2 class="text-xl lg:text-2xl font-black text-[#0E4D3A] uppercase tracking-tight font-heading flex items-center gap-2">
              <Trophy :size="22" class="text-amber-500" />
              <span>Klasemen Kontributor Teratas</span>
            </h2>
            <p class="text-xs text-[#707a8a]">Aktivitas digitasi kontributor / mappers terdepan dalam pembuatan data latih.</p>
          </div>
          <router-link
            to="/dashboard"
            class="text-xs font-bold text-[#1B8A6B] hover:underline uppercase tracking-wider flex items-center gap-1 self-start sm:self-auto"
          >
            <span>Buka Leaderboard Lengkap</span>
            <ArrowRight :size="12" />
          </router-link>
        </div>

        <div v-if="topThree.length > 0" class="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div
            v-for="(s, idx) in topThree"
            :key="s.user_id || idx"
            class="p-4 bg-white border border-[#e4e7eb] rounded-2xl flex items-center justify-between shadow-2xs hover:border-[#1B8A6B]/50 transition-all"
          >
            <div class="flex items-center gap-3">
              <span class="text-2xl">{{ ['🥇','🥈','🥉'][idx] }}</span>
              <div>
                <div class="font-bold text-sm text-slate-900">{{ s.name }}</div>
                <div class="text-xs text-[#1B8A6B] font-medium">{{ s.approved_tasks || 0 }} Grid Disetujui</div>
              </div>
            </div>
            <div class="text-right">
              <div class="font-black text-sm text-[#0E4D3A] font-mono">{{ s.total_polygons || 0 }}</div>
              <div class="text-[10px] text-slate-400 uppercase font-bold">Poligon</div>
            </div>
          </div>
        </div>

        <div v-else class="p-8 bg-white border border-dashed border-slate-300 rounded-2xl text-center space-y-2">
          <div class="text-slate-400 text-sm font-medium">Belum ada kontribusi digitasi yang disetujui.</div>
          <p class="text-xs text-slate-500">Mulai ambil grid di halaman Tasking Grid untuk menjadi kontributor pertama!</p>
        </div>
      </div>
    </section>

    <!-- FOOTER -->
    <footer class="bg-[#092623] text-[#CFE3DC] py-8 px-6 lg:px-12 border-t border-[#143F35] text-xs mt-auto">
      <div class="max-w-7xl mx-auto flex flex-col md:flex-row items-center justify-between gap-6">
        <div class="flex items-center gap-3">
          <svg class="h-9 w-9 block shrink-0" viewBox="0 0 64 64" aria-hidden="true">
            <path d="M52 24A22 22 0 1 0 50 44H34v-7h21v3a27 27 0 1 1-3-16z" fill="#1E5B70" />
            <path d="M16 20h18M14 27h14M22 14v16M29 13v13" stroke="#EAF5F0" stroke-width="1.6" stroke-linecap="round" opacity="0.85" />
            <path d="M14 43c8-8 20-10 35-9-6 12-18 19-30 16-3-1-5-4-5-7z" fill="#83C548" />
          </svg>
          <div>
            <div class="text-white font-bold text-sm font-heading">GEOSTEVIA</div>
            <div class="text-[11px] text-[#9CC2B5]">Geospatial Ecosystem Services Analytics</div>
            <div class="text-[10px] text-[#7DA698] mt-0.5 max-w-sm">A geospatial analytical platform for ecosystem services assessment, visualization, and spatial decision support.</div>
          </div>
        </div>

        <div class="flex flex-wrap items-center gap-6 text-xs text-[#9CC2B5]">
          <router-link to="/geostevia" class="hover:text-white transition-colors">Analytics Demo</router-link>
          <router-link to="/project/1" class="hover:text-white transition-colors">Petunjuk</router-link>
          <router-link to="/tasking" class="hover:text-white transition-colors">Tasking Grid</router-link>
          <router-link to="/map" class="hover:text-white transition-colors">Studio GIS</router-link>
          <router-link to="/dashboard" class="hover:text-white transition-colors">Leaderboard</router-link>
          <router-link to="/export" class="hover:text-white transition-colors">Ekspor Dataset</router-link>
        </div>

        <div class="text-[#9CC2B5] text-center md:text-right">
          <div>© 2026 GEOSTEVIA (Geospatial Ecosystem Services Analytics)</div>
          <div class="text-xs text-[#7DA698] mt-0.5">A geospatial analytical platform for ecosystem services assessment, visualization, and spatial decision support.</div>
        </div>
      </div>
    </footer>

  </div>
</template>

<script setup>
import { computed, onMounted } from 'vue'
import {
  Info,
  Trees,
  Droplets,
  Building2,
  Wheat,
  Trophy,
  ArrowRight,
  Layers,
  Leaf,
  TrendingUp,
  Target,
  Sparkles
} from 'lucide-vue-next'
import { useTasksStore } from '../stores/tasks'

const tasksStore = useTasksStore()

const dynamicProjects = computed(() => {
  return tasksStore.projects || []
})

const topThree = computed(() => {
  const list = tasksStore.stats?.student_contributions || []
  return list.filter(item => item.total_polygons > 0 || item.approved_tasks > 0).slice(0, 3)
})

onMounted(async () => {
  try {
    await Promise.allSettled([
      tasksStore.fetchProjects(),
      tasksStore.fetchStatsSummary()
    ])
  } catch (e) {
    // handled gracefully
  }
})
</script>
