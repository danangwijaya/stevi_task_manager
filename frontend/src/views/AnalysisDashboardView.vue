<template>
  <div class="min-h-screen lg:h-screen lg:overflow-hidden bg-slate-50 text-slate-900 flex flex-col">
    <!-- Top Bar -->
    <header class="bg-white border-b border-slate-200 px-5 py-2.5 flex flex-wrap items-center justify-between gap-3 shrink-0 z-40">
      <div class="flex items-center gap-3">
        <router-link
          to="/landscape"
          class="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl border border-slate-200 text-xs font-bold text-slate-700 hover:bg-slate-100 transition"
        >
          <ArrowLeft :size="14" />
          <span>Peta WebGIS</span>
        </router-link>
        <div>
          <h1 class="text-sm sm:text-base font-extrabold text-slate-900 leading-tight">
            {{ activeJob ? activeJob.title : 'Dashboard Analisis Ekoregion' }}
          </h1>
          <p class="text-[11px] text-slate-500">
            <span v-if="activeJob">
              Mode: <strong class="uppercase">{{ activeJob.aoi_mode }}</strong> · Agregasi:
              <strong class="capitalize">{{ activeJob.aggregation_level }}</strong> ·
              {{ formatNum(summary?.aoi_area_ha) }} ha
            </span>
            <span v-else>Pilih riwayat analisis atau konfigurasi sumber data</span>
          </p>
        </div>
      </div>

      <div class="flex flex-wrap items-center gap-2">
        <!-- Mode Switcher: Dashboard | Presentasi -->
        <div v-if="activeJob" class="bg-slate-100 p-0.5 rounded-xl flex items-center gap-0.5 border border-slate-200">
          <button
            type="button"
            @click="setViewMode('dashboard')"
            :class="viewMode === 'dashboard' ? 'bg-white text-slate-900 shadow-xs' : 'text-slate-600 hover:text-slate-900'"
            class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-bold transition cursor-pointer"
          >
            <LayoutDashboard :size="13" />
            <span>Dashboard</span>
          </button>
          <button
            type="button"
            @click="setViewMode('presentasi')"
            :class="viewMode === 'presentasi' ? 'bg-[#0B63CE] text-white shadow-xs' : 'text-slate-600 hover:text-slate-900'"
            class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-bold transition cursor-pointer"
          >
            <Presentation :size="13" />
            <span>Presentasi</span>
          </button>
        </div>

        <select
          v-if="jobsList.length"
          :value="activeJob?.id || ''"
          @change="selectJob($event.target.value)"
          class="text-xs border border-slate-200 rounded-xl px-2.5 py-1.5 bg-white font-semibold text-slate-700 max-w-[230px]"
        >
          <option value="" disabled>Pilih Riwayat Analisis...</option>
          <option v-for="j in jobsList" :key="j.id" :value="j.id">
            #{{ j.id }} — {{ j.title }}
          </option>
        </select>

        <button
          type="button"
          @click="openConfigModal"
          class="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-slate-900 text-white text-xs font-bold hover:bg-slate-800 transition cursor-pointer"
        >
          <Settings :size="14" />
          <span>Sumber Data</span>
        </button>

        <div v-if="activeJob" class="flex items-center gap-1">
          <a
            :href="`${apiBase}/analysis/jobs/${activeJob.id}/export?format=csv`"
            class="px-2.5 py-1.5 rounded-xl border border-slate-200 bg-white text-xs font-bold text-slate-700 hover:bg-slate-100"
          >
            CSV
          </a>
          <a
            :href="`${apiBase}/analysis/jobs/${activeJob.id}/export?format=geojson`"
            class="px-2.5 py-1.5 rounded-xl border border-slate-200 bg-white text-xs font-bold text-slate-700 hover:bg-slate-100"
          >
            GeoJSON
          </a>
          <a
            :href="`${apiBase}/analysis/jobs/${activeJob.id}/export?format=shp`"
            class="px-2.5 py-1.5 rounded-xl bg-[#0B63CE] text-white text-xs font-bold hover:bg-blue-700"
          >
            SHP
          </a>
        </div>
      </div>
    </header>

    <!-- Loading / Empty -->
    <div v-if="loading" class="p-12 text-center text-sm text-slate-500">
      Memuat dashboard analisis spasial...
    </div>

    <div v-else-if="!activeJob" class="max-w-xl mx-auto my-12 bg-white rounded-2xl border border-slate-200 p-8 text-center space-y-3">
      <p class="text-base font-extrabold text-slate-800">Belum ada hasil analisis</p>
      <p class="text-xs text-slate-500">
        Jalankan analisis dari peta <strong>/landscape</strong> atau atur sumber data terlebih dahulu.
      </p>
      <div class="pt-2 flex justify-center gap-2">
        <button type="button" @click="openConfigModal" class="px-4 py-2 rounded-xl bg-slate-900 text-white text-xs font-bold">
          Atur Sumber Data
        </button>
        <router-link to="/landscape" class="px-4 py-2 rounded-xl bg-[#0B63CE] text-white text-xs font-bold">
          Buka Peta WebGIS
        </router-link>
      </div>
    </div>

    <!-- GFW-Style Split Dashboard -->
    <div v-else-if="summary" class="flex-1 flex flex-col lg:flex-row min-h-0 lg:overflow-hidden">
      <!-- LEFT: Either Dashboard Mode OR Presentation Mode -->
      <div v-if="viewMode === 'presentasi'" class="w-full lg:w-[56%] flex flex-col min-h-0 border-r border-slate-200 bg-slate-50">
        <!-- Slide Stepper Header -->
        <div class="bg-[#1e293b] text-white px-5 py-2.5 flex items-center justify-between gap-2 shrink-0">
          <div class="flex items-center gap-2 min-w-0">
            <span class="px-2 py-0.5 rounded-md bg-[#0B63CE] text-[11px] font-extrabold">
              SLIDE {{ slideIdx + 1 }} / {{ presentationSlides.length }}
            </span>
            <span class="text-xs font-bold truncate text-slate-200">{{ presentationSlides[slideIdx]?.title }}</span>
          </div>
          <div class="flex items-center gap-1">
            <button
              v-for="(sl, idx) in presentationSlides"
              :key="sl.id"
              type="button"
              @click="goToSlide(idx)"
              :title="sl.title"
              :class="slideIdx === idx ? 'w-6 bg-[#0B63CE]' : 'w-2 bg-slate-600 hover:bg-slate-400'"
              class="h-2 rounded-full transition-all cursor-pointer"
            ></button>
          </div>
        </div>

        <!-- Slide Body -->
        <div class="dashboard-readable flex-1 lg:overflow-y-auto p-5 sm:p-7 space-y-5">
          <!-- Slide 1: Sampul & Cakupan Wilayah -->
          <template v-if="slideIdx === 0">
            <div class="rounded-2xl bg-gradient-to-br from-[#0E4D3A] via-[#0B63CE] to-sky-600 p-6 text-white space-y-3 shadow-md">
              <div class="text-xs font-bold uppercase tracking-widest text-emerald-200">Kajian Spasial Berbasis Ekoregion</div>
              <h2 class="text-2xl font-extrabold leading-tight">{{ activeJob.title }}</h2>
              <p class="text-sm text-blue-100 leading-relaxed">
                Ringkasan eksekutif karakteristik ekologis, tutupan lahan, kapasitas 6 jasa lingkungan hidup, dinamika 2020–2030, dan arahan pengelolaan ruang.
              </p>
            </div>
            <div class="grid grid-cols-2 sm:grid-cols-4 gap-3 text-center">
              <div class="bg-white rounded-2xl p-4 border border-slate-200 shadow-xs">
                <div class="text-xs text-slate-500 font-semibold">Luas Wilayah</div>
                <div class="text-lg font-extrabold text-[#0B63CE] mt-1">{{ formatNum(summary.aoi_area_ha) }} ha</div>
                <div class="text-[11px] text-slate-400">{{ formatNum((summary.aoi_area_ha || 0) / 100) }} km²</div>
              </div>
              <div class="bg-white rounded-2xl p-4 border border-slate-200 shadow-xs">
                <div class="text-xs text-slate-500 font-semibold">Ekoregion</div>
                <div class="text-lg font-extrabold text-emerald-700 mt-1">{{ ecoProfile?.we_count || 0 }} WE</div>
                <div class="text-[11px] text-slate-400">{{ ecoProfile?.ue_class_count || 0 }} kelas UE</div>
              </div>
              <div class="bg-white rounded-2xl p-4 border border-slate-200 shadow-xs">
                <div class="text-xs text-slate-500 font-semibold">Administrasi</div>
                <div class="text-lg font-extrabold text-slate-900 mt-1">{{ ecoProfile?.admin_coverage?.kab_count || 0 }} Kab/Kota</div>
                <div class="text-[11px] text-slate-400">{{ formatNum(ecoProfile?.admin_coverage?.desa_count || 0) }} Desa</div>
              </div>
              <div class="bg-white rounded-2xl p-4 border border-slate-200 shadow-xs">
                <div class="text-xs text-slate-500 font-semibold">Rata-rata IJR</div>
                <div class="text-lg font-extrabold text-amber-600 mt-1">{{ summary.mean_jlh?.ijr }} / 5</div>
                <div class="text-[11px] text-slate-400">{{ dominantZona?.code }} ({{ dominantZona?.pct }}%)</div>
              </div>
            </div>
          </template>

          <!-- Slide 2: Struktur Ekologis & Ekosistem Rentan -->
          <template v-else-if="slideIdx === 1">
            <div v-if="ecoProfile" class="space-y-4">
              <div class="bg-white rounded-2xl border border-slate-200 p-5 space-y-4 shadow-xs">
                <h2 class="text-base font-extrabold text-slate-900">Komposisi Wilayah Ekoregion (WE) &amp; Unit Ekoregion</h2>
                <div class="grid grid-cols-1 sm:grid-cols-12 gap-4 items-center">
                  <div class="sm:col-span-6 space-y-2.5">
                    <div v-for="(w, wIdx) in ecoProfile.we_breakdown.slice(0, 5)" :key="w.nama_we">
                      <div class="flex items-center gap-1.5 text-xs text-slate-600">
                        <span class="w-2.5 h-2.5 rounded-full shrink-0" :style="{ backgroundColor: wePalette[wIdx % wePalette.length] }"></span>
                        <span class="truncate font-semibold">{{ w.nama_we }}</span>
                      </div>
                      <div class="text-base font-extrabold pl-4" :style="{ color: wePalette[wIdx % wePalette.length] }">
                        {{ formatNum(w.area_ha) }} ha ({{ w.pct }}%)
                      </div>
                    </div>
                  </div>
                  <div class="sm:col-span-6 flex justify-center">
                    <svg viewBox="0 0 160 160" class="w-40 h-40">
                      <circle cx="80" cy="80" r="52" fill="none" stroke="#f1f5f9" stroke-width="24" />
                      <circle
                        v-for="sl in weDonutSlices"
                        :key="sl.label"
                        cx="80" cy="80" r="52" fill="none"
                        :stroke="sl.color" stroke-width="24"
                        :stroke-dasharray="`${sl.dash} ${sl.gap}`"
                        :stroke-dashoffset="sl.offset"
                        transform="rotate(-90 80 80)"
                      />
                      <text x="80" y="77" text-anchor="middle" class="fill-slate-900 font-extrabold text-[15px]">{{ ecoProfile.we_count }} WE</text>
                      <text x="80" y="94" text-anchor="middle" class="fill-slate-500 font-semibold text-[10px]">{{ ecoProfile.ue_class_count }} UE</text>
                    </svg>
                  </div>
                </div>
              </div>
              <div class="rounded-2xl bg-rose-50 border border-rose-200 p-4 flex items-center justify-between gap-3">
                <div class="text-sm text-rose-900">
                  <strong>Ekosistem Rentan:</strong> Seluas <strong>{{ formatNum(ecoProfile.rentan_area_ha) }} ha ({{ ecoProfile.rentan_pct }}%)</strong> memiliki sensitivitas ekologis <strong>Tinggi</strong>.
                </div>
                <button type="button" @click="setMapTheme('sensitivity')" class="px-3 py-1.5 rounded-xl bg-rose-600 text-white text-xs font-bold shrink-0 cursor-pointer">
                  Peta Rentan
                </button>
              </div>
            </div>
          </template>

          <!-- Slide 3: Penutupan Lahan dalam Wilayah Ekoregion -->
          <template v-else-if="slideIdx === 2">
            <div v-if="ecoProfile" class="space-y-4">
              <h2 class="text-base font-extrabold text-slate-900">Penutupan Lahan dalam Wilayah Ekoregion</h2>
              <div class="grid grid-cols-1 xl:grid-cols-2 gap-4">
                <div v-for="w in ecoProfile.we_breakdown" :key="w.nama_we" class="bg-white rounded-2xl border border-slate-200 p-4 space-y-3 shadow-xs">
                  <div class="text-xs font-extrabold uppercase tracking-wide text-slate-500">{{ w.nama_we }} ({{ w.pct }}%)</div>
                  <div v-if="w.pl_breakdown?.length" class="grid grid-cols-1 sm:grid-cols-12 gap-2 items-center">
                    <div class="sm:col-span-6 space-y-1.5">
                      <div v-for="(pl, pIdx) in w.pl_breakdown.slice(0, 4)" :key="pl.code">
                        <div class="text-xs text-slate-600 truncate">{{ formatPlLabel(pl) }}</div>
                        <div class="text-sm font-extrabold" :style="{ color: plPalette[pIdx % plPalette.length] }">{{ pl.pct }}% ({{ formatNum(pl.area_ha) }} ha)</div>
                      </div>
                    </div>
                    <div class="sm:col-span-6 flex justify-center">
                      <svg viewBox="0 0 140 140" class="w-28 h-28">
                        <circle cx="70" cy="70" r="44" fill="none" stroke="#f1f5f9" stroke-width="22" />
                        <circle
                          v-for="sl in buildDonutSlices(w.pl_breakdown, 44, plPalette)"
                          :key="sl.label"
                          cx="70" cy="70" r="44" fill="none"
                          :stroke="sl.color" stroke-width="22"
                          :stroke-dasharray="`${sl.dash} ${sl.gap}`"
                          :stroke-dashoffset="sl.offset"
                          transform="rotate(-90 70 70)"
                        />
                        <text x="70" y="74" text-anchor="middle" class="fill-slate-900 font-extrabold text-[12px]">{{ w.pl_breakdown[0].pct }}%</text>
                      </svg>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </template>

          <!-- Slide 4: 6 JLH & Zonasi Z1–Z5 -->
          <template v-else-if="slideIdx === 3">
            <div class="space-y-4">
              <div class="bg-white rounded-2xl border border-slate-200 p-5 space-y-3 shadow-xs">
                <h2 class="text-base font-extrabold text-slate-900">Profil 6 Jasa Lingkungan Hidup &amp; Zonasi Arahan</h2>
                <div class="grid grid-cols-6 gap-2 items-end h-32 border-b border-slate-200 pb-2">
                  <div v-for="item in jlhItems" :key="item.key" @click="setMapTheme(item.key)" class="flex flex-col items-center gap-1 h-full justify-end cursor-pointer">
                    <span class="text-xs font-extrabold">{{ summary.mean_jlh?.[item.key] }}</span>
                    <div class="w-full max-w-[34px] rounded-t-md" :style="{ height: `${Math.max(10, ((summary.mean_jlh?.[item.key] || 0) / 5) * 85)}px`, backgroundColor: item.color }"></div>
                  </div>
                </div>
                <div class="grid grid-cols-6 gap-2 text-center text-xs font-bold text-slate-600">
                  <span v-for="item in jlhItems" :key="item.key">{{ item.short }}</span>
                </div>
              </div>
              <div class="bg-white rounded-2xl border border-slate-200 p-5 grid grid-cols-1 sm:grid-cols-12 gap-4 items-center shadow-xs">
                <div class="sm:col-span-7 grid grid-cols-2 gap-3">
                  <div v-for="z in summary.zonasi_summary" :key="z.code">
                    <div class="text-xs font-semibold text-slate-600">{{ z.code }} · {{ z.name.replace('Zona ', '') }}</div>
                    <div class="text-base font-extrabold" :style="{ color: z.color }">{{ z.pct }}% ({{ formatNum(z.area_ha) }} ha)</div>
                  </div>
                </div>
                <div class="sm:col-span-5 flex justify-center">
                  <svg viewBox="0 0 150 150" class="w-32 h-32">
                    <circle cx="75" cy="75" r="48" fill="none" stroke="#f1f5f9" stroke-width="24" />
                    <circle v-for="sl in zonasiDonutSlices" :key="sl.label" cx="75" cy="75" r="48" fill="none" :stroke="sl.color" stroke-width="24" :stroke-dasharray="`${sl.dash} ${sl.gap}`" :stroke-dashoffset="sl.offset" transform="rotate(-90 75 75)" />
                    <text x="75" y="75" text-anchor="middle" class="fill-slate-900 font-extrabold text-[13px]">{{ dominantZona?.code }}</text>
                  </svg>
                </div>
              </div>
            </div>
          </template>

          <!-- Slide 5: Dinamika, Penduduk & WIUP/DPSI -->
          <template v-else-if="slideIdx === 4">
            <div class="space-y-4">
              <div v-if="summary.jlh_dynamics?.has_series" class="bg-white rounded-2xl border border-slate-200 p-5 space-y-3 shadow-xs">
                <h2 class="text-base font-extrabold text-slate-900">Dinamika IJR (2020 → 2026 → Proyeksi 2030)</h2>
                <svg viewBox="0 0 360 120" class="w-full h-32">
                  <polygon :points="ijrTrendArea" fill="rgba(249,115,22,0.18)" />
                  <polyline :points="ijrTrendLine" fill="none" stroke="#ea580c" stroke-width="3" stroke-linecap="round" />
                  <g v-for="pt in ijrTrendNodes" :key="pt.year">
                    <circle :cx="pt.x" :cy="pt.y" r="5" fill="#ea580c" stroke="#fff" stroke-width="2" />
                    <text :x="pt.x" :y="pt.y - 10" text-anchor="middle" class="fill-slate-900 font-extrabold text-[11px]">{{ pt.val }}</text>
                    <text :x="pt.x" y="110" text-anchor="middle" class="fill-slate-500 font-bold text-[11px]">{{ pt.year }}</text>
                  </g>
                </svg>
              </div>
              <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div class="bg-white rounded-2xl border border-slate-200 p-4 space-y-2 shadow-xs">
                  <div class="text-xs font-extrabold uppercase text-slate-500">Tekanan Penduduk (WorldPop)</div>
                  <div class="text-xl font-extrabold text-slate-900">{{ formatNum(summary.population_summary?.total_2026) }} jiwa</div>
                  <div class="text-xs text-slate-600">Kepadatan: <strong>{{ formatNum(summary.population_summary?.density_km2) }} /km²</strong> · Pertumbuhan: <strong>{{ summary.population_summary?.growth_pct ?? '-' }}%</strong></div>
                </div>
                <div class="bg-white rounded-2xl border border-slate-200 p-4 space-y-2 shadow-xs">
                  <div class="text-xs font-extrabold uppercase text-slate-500">Tumpang Susun WIUP</div>
                  <div class="text-xl font-extrabold text-amber-700">{{ formatNum(summary.wiup_summary?.total_wiup_ha) }} ha</div>
                  <div class="text-xs text-slate-600"><strong>{{ summary.wiup_summary?.permit_count }} IUP</strong> ({{ summary.wiup_summary?.overlap_pct }}% AOI)</div>
                </div>
              </div>
            </div>
          </template>

          <!-- Slide 6: Analisis Lanjutan & Rekomendasi -->
          <template v-else-if="slideIdx === 5">
            <div class="space-y-4">
              <div class="flex items-center justify-between gap-2">
                <h2 class="text-base font-extrabold text-slate-900">Analisis Lanjutan &amp; Arahan Pengelolaan</h2>
                <button
                  type="button"
                  @click="generateEcoNarrative(true)"
                  :disabled="ecoNarrativeLoading"
                  class="px-3.5 py-2 rounded-xl bg-[#0B63CE] text-white text-xs font-bold inline-flex items-center gap-1.5 cursor-pointer disabled:opacity-50"
                >
                  <Sparkles :size="13" />
                  <span>{{ ecoNarrativeLoading ? 'Menyusun...' : (ecoNarrative ? 'Perbarui Analisis' : 'Buat Analisis Lanjutan') }}</span>
                </button>
              </div>
              <div v-if="!ecoNarrative" class="bg-white rounded-2xl border border-slate-200 p-6 text-center text-sm text-slate-500">
                Klik <strong>Buat Analisis Lanjutan</strong> untuk menampilkan sintesis potensi-limitasi, kesesuaian tutupan lahan, sosial-budaya, dan keanekaragaman hayati.
              </div>
              <div v-else class="space-y-3">
                <div v-for="(item, idx) in ecoNarrative.ue_dominant_analysis" :key="idx" class="bg-white rounded-2xl border border-slate-200 p-4 space-y-1.5 shadow-xs">
                  <div class="font-extrabold text-slate-900">{{ item.ue_name }} <span class="text-[#0B63CE]">({{ item.we_name }})</span></div>
                  <div class="text-xs text-slate-700"><strong>Potensi:</strong> {{ item.potensi }}</div>
                  <div class="text-xs text-slate-700"><strong>Limitasi:</strong> {{ item.limitasi }}</div>
                  <div class="text-xs text-emerald-800"><strong>Pengelolaan Baik:</strong> {{ item.pengelolaan_baik }}</div>
                </div>
                <div v-if="ecoNarrative.sosbud_kehati_keterkaitan" class="bg-blue-50 rounded-2xl border border-blue-200 p-4 space-y-1.5 text-xs text-slate-800">
                  <div><strong>Sosial Budaya:</strong> {{ ecoNarrative.sosbud_kehati_keterkaitan.sosial_budaya }}</div>
                  <div><strong>Kehati Endemik:</strong> {{ ecoNarrative.sosbud_kehati_keterkaitan.keanekaragaman_hayati }}</div>
                  <div><strong>Keterkaitan Batas:</strong> {{ ecoNarrative.sosbud_kehati_keterkaitan.keterkaitan_ekologis_administratif }}</div>
                </div>
              </div>
            </div>
          </template>
        </div>

        <!-- Bottom Slide Controls -->
        <div class="bg-white border-t border-slate-200 px-5 py-3 flex items-center justify-between shrink-0">
          <button
            type="button"
            @click="goToSlide(slideIdx - 1)"
            :disabled="slideIdx === 0"
            class="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl border border-slate-200 text-xs font-bold text-slate-700 hover:bg-slate-100 disabled:opacity-40 cursor-pointer"
          >
            <ChevronLeft :size="14" />
            <span>Sebelumnya</span>
          </button>
          <span class="text-xs font-bold text-slate-500">Gunakan tombol panah ← / →</span>
          <button
            type="button"
            @click="goToSlide(slideIdx + 1)"
            :disabled="slideIdx === presentationSlides.length - 1"
            class="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-[#0B63CE] text-white text-xs font-bold hover:bg-blue-700 disabled:opacity-40 cursor-pointer"
          >
            <span>Berikutnya</span>
            <ChevronRight :size="14" />
          </button>
        </div>
      </div>

      <!-- LEFT: Fixed Topic Sub-Nav + Scrollable Widget Cards (Dashboard Mode) -->
      <div v-else class="w-full lg:w-[56%] flex flex-col min-h-0 border-r border-slate-200 bg-slate-50">
        <!-- Topic Tabs Bar (Modern Web Guidance: accessible horizontal scrollable tablist) -->
        <div
          ref="tablistEl"
          role="tablist"
          aria-label="Bagian Analisis Ekoregion"
          class="mwg-tablist bg-[#1e293b] text-slate-300 px-4 sm:px-6 flex items-center gap-1 overflow-x-auto shrink-0 z-30"
        >
          <button
            v-for="tab in dashboardTabs"
            :key="tab.id"
            type="button"
            role="tab"
            :aria-selected="activeTab === tab.id ? 'true' : 'false'"
            @click="switchTab(tab.id, $event)"
            :class="activeTab === tab.id
              ? 'bg-white text-slate-900'
              : 'hover:text-white'"
            class="mwg-tab flex-none px-3.5 py-2.5 text-[11px] font-bold uppercase tracking-wider whitespace-nowrap transition cursor-pointer relative"
          >
            {{ tab.label }}
          </button>
        </div>

        <!-- Intro / Narrative Header + Vibrant KPI Hero Strip -->
        <div class="dashboard-readable flex-1 lg:overflow-y-auto p-4 sm:p-6 space-y-5">
          <div class="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <div class="rounded-2xl p-3.5 bg-gradient-to-br from-[#0B63CE] to-indigo-600 text-white shadow-sm">
              <div class="text-[10px] font-bold uppercase tracking-wider text-blue-100">Luas Wilayah</div>
              <div class="text-lg font-extrabold mt-0.5">{{ formatNum(summary.aoi_area_ha) }} ha</div>
              <div class="text-[11px] text-blue-100">{{ summary.unit_count }} unit analisis</div>
            </div>
            <div class="rounded-2xl p-3.5 bg-gradient-to-br from-emerald-600 to-teal-600 text-white shadow-sm">
              <div class="text-[10px] font-bold uppercase tracking-wider text-emerald-100">Rata-rata IJR</div>
              <div class="text-lg font-extrabold mt-0.5">{{ summary.mean_jlh?.ijr }} / 5.0</div>
              <div class="text-[11px] text-emerald-100">PGN: {{ summary.mean_jlh?.pgn }} · GAPR: {{ summary.mean_jlh?.gapr }}</div>
            </div>
            <div class="rounded-2xl p-3.5 bg-gradient-to-br from-amber-500 to-orange-600 text-white shadow-sm">
              <div class="text-[10px] font-bold uppercase tracking-wider text-amber-100">Zona Dominan</div>
              <div class="text-lg font-extrabold mt-0.5">{{ dominantZona?.code }} ({{ dominantZona?.pct }}%)</div>
              <div class="text-[11px] text-amber-100 truncate">{{ dominantZona?.name }}</div>
            </div>
            <div class="rounded-2xl p-3.5 bg-gradient-to-br from-rose-500 to-pink-600 text-white shadow-sm">
              <div class="text-[10px] font-bold uppercase tracking-wider text-rose-100">Ekosistem Rentan</div>
              <div class="text-lg font-extrabold mt-0.5">{{ ecoProfile ? `${ecoProfile.rentan_pct}%` : `${formatNum(summary.wiup_summary?.total_wiup_ha)} ha` }}</div>
              <div class="text-[11px] text-rose-100">{{ ecoProfile ? `${formatNum(ecoProfile.rentan_area_ha)} ha sensitif` : 'Tumpang susun WIUP' }}</div>
            </div>
          </div>

          <div class="bg-white rounded-xl border border-slate-200 p-4 text-xs sm:text-sm text-slate-700 leading-relaxed">
            Jelajahi grafik dan peta interaktif untuk <strong>{{ activeJob.aoi_label || activeJob.title }}</strong>
            seluas <strong>{{ formatNum(summary.aoi_area_ha) }} ha</strong> ({{ summary.unit_count }} unit analisis).
            Rata-rata Indeks Jasa Pengaturan (<strong>IJR</strong>) adalah <strong>{{ summary.mean_jlh?.ijr }}</strong>
            dengan zona dominan <strong>{{ dominantZona?.code }} ({{ dominantZona?.name }}, {{ dominantZona?.pct }}%)</strong>.
          </div>

          <!-- TAB 1: KARAKTERISTIK EKOLOGIS WILAYAH -->
          <template v-if="activeTab === 'ekologis'">
            <div v-if="!ecoProfile" class="bg-white rounded-xl border border-amber-200 bg-amber-50 p-4 text-xs text-amber-800">
              Profil Karakteristik Ekologis belum tersedia pada hasil analisis lama ini. Jalankan ulang analisis dari <strong>/landscape</strong> untuk memuat profil ekologis lengkap.
            </div>

            <template v-else>
              <!-- 1. Luasan & Cakupan Administrasi -->
              <div class="bg-white rounded-xl border-2 border-[#0B63CE]/30 p-5 space-y-4 shadow-xs">
                <div class="flex items-center justify-between gap-2">
                  <span class="text-[11px] font-extrabold uppercase tracking-wider text-slate-500">
                    1. LUASAN WILAYAH KAJIAN &amp; CAKUPAN ADMINISTRASI
                  </span>
                  <button
                    type="button"
                    @click="setMapTheme('we')"
                    class="px-2.5 py-1 rounded-lg bg-blue-50 text-[#0B63CE] text-[10px] font-bold hover:bg-blue-100 cursor-pointer"
                  >
                    Tampilkan Peta WE
                  </button>
                </div>

                <p class="text-sm text-slate-700 leading-relaxed">
                  Wilayah kajian mencakup luas total <strong>{{ formatNum(ecoProfile.area_ha) }} ha</strong>
                  (<strong>{{ formatNum(ecoProfile.area_km2) }} km²</strong>), terdiri atas
                  <strong>{{ ecoProfile.we_count }} Wilayah Ekoregion (WE) Darat</strong> dan
                  <strong>{{ ecoProfile.ue_class_count }} kelas Unit Ekoregion (UE)</strong>. Secara administratif,
                  wilayah ini beririsan dengan <strong>{{ ecoProfile.admin_coverage?.prov_count || 0 }} Provinsi</strong>,
                  <strong>{{ ecoProfile.admin_coverage?.kab_count || 0 }} Kabupaten/Kota</strong>,
                  <strong>{{ ecoProfile.admin_coverage?.kec_count || 0 }} Kecamatan</strong>, dan
                  <strong>{{ ecoProfile.admin_coverage?.desa_count || 0 }} Desa/Kelurahan</strong>.
                </p>

                <!-- Vibrant Area/Line Trend Chart (2020 -> 2026 -> 2030) -->
              <div v-if="summary.jlh_dynamics?.has_series" class="bg-slate-50/70 rounded-xl p-3 border border-slate-100">
                <svg viewBox="0 0 360 120" class="w-full h-28">
                  <defs>
                    <linearGradient id="ijrTrendGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stop-color="#f97316" stop-opacity="0.32" />
                      <stop offset="100%" stop-color="#f97316" stop-opacity="0.02" />
                    </linearGradient>
                  </defs>
                  <line x1="36" y1="22" x2="330" y2="22" stroke="#e2e8f0" stroke-dasharray="3 3" />
                  <line x1="36" y1="54" x2="330" y2="54" stroke="#e2e8f0" stroke-dasharray="3 3" />
                  <line x1="36" y1="86" x2="330" y2="86" stroke="#e2e8f0" stroke-dasharray="3 3" />
                  <text x="28" y="25" text-anchor="end" class="fill-slate-400 text-[9px]">5.0</text>
                  <text x="28" y="57" text-anchor="end" class="fill-slate-400 text-[9px]">3.0</text>
                  <text x="28" y="89" text-anchor="end" class="fill-slate-400 text-[9px]">1.0</text>
                  <polygon :points="ijrTrendArea" fill="url(#ijrTrendGrad)" />
                  <polyline :points="ijrTrendLine" fill="none" stroke="#ea580c" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" />
                  <g v-for="pt in ijrTrendNodes" :key="pt.year">
                    <circle :cx="pt.x" :cy="pt.y" r="4.5" fill="#ea580c" stroke="#fff" stroke-width="2" />
                    <text :x="pt.x" :y="pt.y - 9" text-anchor="middle" class="fill-slate-800 font-extrabold text-[10px]">{{ pt.val }}</text>
                    <text :x="pt.x" y="108" text-anchor="middle" class="fill-slate-500 font-bold text-[10px]">{{ pt.year }}</text>
                  </g>
                </svg>
              </div>

              <div class="grid grid-cols-2 sm:grid-cols-4 gap-2.5 text-center">
                  <div class="bg-slate-50 rounded-xl p-2.5 border border-slate-100">
                    <div class="text-[10px] text-slate-500 font-semibold">Provinsi</div>
                    <div class="text-base font-extrabold text-slate-900">{{ ecoProfile.admin_coverage?.prov_count || 0 }}</div>
                  </div>
                  <div class="bg-slate-50 rounded-xl p-2.5 border border-slate-100">
                    <div class="text-[10px] text-slate-500 font-semibold">Kabupaten/Kota</div>
                    <div class="text-base font-extrabold text-slate-900">{{ ecoProfile.admin_coverage?.kab_count || 0 }}</div>
                  </div>
                  <div class="bg-slate-50 rounded-xl p-2.5 border border-slate-100">
                    <div class="text-[10px] text-slate-500 font-semibold">Kecamatan</div>
                    <div class="text-base font-extrabold text-slate-900">{{ ecoProfile.admin_coverage?.kec_count || 0 }}</div>
                  </div>
                  <div class="bg-slate-50 rounded-xl p-2.5 border border-slate-100">
                    <div class="text-[10px] text-slate-500 font-semibold">Desa/Kelurahan</div>
                    <div class="text-base font-extrabold text-slate-900">{{ formatNum(ecoProfile.admin_coverage?.desa_count || 0) }}</div>
                  </div>
                </div>
              </div>

              <!-- 2. GFW 2-Col Widget Pair: Ranked Top UE (Numbered Badges) + Big-Number WE Donut -->
              <div class="grid grid-cols-1 xl:grid-cols-2 gap-4">
                <!-- Left Card: Ranked Top UE with Numbered Badges -->
                <div class="bg-white rounded-xl border border-slate-200 p-5 space-y-3.5 shadow-xs flex flex-col justify-between">
                  <div class="space-y-3">
                    <div class="flex items-center justify-between gap-2">
                      <span class="text-[11px] font-extrabold uppercase tracking-wider text-slate-500">
                        UNIT EKOREGION TERLUAS
                      </span>
                      <button type="button" @click="setMapTheme('ue')" class="p-1.5 rounded-full bg-indigo-50 text-indigo-600 hover:bg-indigo-100 cursor-pointer" title="Peta UE">
                        <Layers :size="13" />
                      </button>
                    </div>
                    <p class="text-xs sm:text-sm text-slate-700 leading-relaxed">
                      Terdapat <strong>{{ ecoProfile.ue_class_count }} kelas UE</strong>, dengan 5 unit terluas mendominasi struktur lanskap wilayah kajian.
                    </p>
                    <div class="space-y-2.5 pt-1">
                      <div v-for="(u, uIdx) in ecoProfile.ue_breakdown.slice(0, 5)" :key="u.unit_label" class="flex items-center gap-2.5 text-xs">
                        <span
                          class="w-5 h-5 rounded-full text-white text-[10px] font-extrabold flex items-center justify-center shrink-0"
                          :style="{ backgroundColor: wePalette[uIdx % wePalette.length] }"
                        >
                          {{ uIdx + 1 }}
                        </span>
                        <span class="flex-1 text-slate-700 font-medium truncate" :title="u.unit_label">{{ u.unit_label }}</span>
                        <span class="font-bold text-slate-900 shrink-0">{{ formatNum(u.area_ha) }} ha</span>
                      </div>
                    </div>
                  </div>
                  <div class="bg-rose-50/80 border border-rose-200 rounded-lg px-3 py-2 text-[11px] text-rose-900 flex items-center justify-between gap-2">
                    <span><strong>Ekosistem Rentan:</strong> {{ formatNum(ecoProfile.rentan_area_ha) }} ha ({{ ecoProfile.rentan_pct }}%)</span>
                    <button type="button" @click="setMapTheme('sensitivity')" class="underline font-bold shrink-0 cursor-pointer">Lihat Peta</button>
                  </div>
                </div>

                <!-- Right Card: Big Colored Numbers + Thick Donut (WE) -->
                <div class="bg-white rounded-xl border border-slate-200 p-5 space-y-3.5 shadow-xs">
                  <div class="flex items-center justify-between gap-2">
                    <span class="text-[11px] font-extrabold uppercase tracking-wider text-slate-500">
                      KOMPOSISI WILAYAH EKOREGION (WE)
                    </span>
                    <button type="button" @click="setMapTheme('we')" class="p-1.5 rounded-full bg-blue-50 text-[#0B63CE] hover:bg-blue-100 cursor-pointer" title="Peta WE">
                      <Layers :size="13" />
                    </button>
                  </div>
                  <div class="grid grid-cols-1 sm:grid-cols-12 gap-3 items-center">
                    <div class="sm:col-span-6 space-y-2.5">
                      <div v-for="(w, wIdx) in ecoProfile.we_breakdown.slice(0, 4)" :key="w.nama_we">
                        <div class="flex items-center gap-1.5 text-[11px] text-slate-600">
                          <span class="w-2.5 h-2.5 rounded-full shrink-0" :style="{ backgroundColor: wePalette[wIdx % wePalette.length] }"></span>
                          <span class="truncate">{{ w.nama_we }}</span>
                        </div>
                        <div class="text-base font-extrabold pl-4" :style="{ color: wePalette[wIdx % wePalette.length] }">
                          {{ formatNum(w.area_ha) }} ha <span class="text-[11px] font-bold opacity-75">({{ w.pct }}%)</span>
                        </div>
                      </div>
                    </div>
                    <div class="sm:col-span-6 flex justify-center">
                      <svg viewBox="0 0 160 160" class="w-36 h-36">
                        <circle cx="80" cy="80" r="52" fill="none" stroke="#f1f5f9" stroke-width="24" />
                        <circle
                          v-for="sl in weDonutSlices"
                          :key="sl.label"
                          cx="80"
                          cy="80"
                          r="52"
                          fill="none"
                          :stroke="sl.color"
                          stroke-width="24"
                          :stroke-dasharray="`${sl.dash} ${sl.gap}`"
                          :stroke-dashoffset="sl.offset"
                          transform="rotate(-90 80 80)"
                        />
                        <text x="80" y="77" text-anchor="middle" class="fill-slate-900 font-extrabold text-[14px]">
                          {{ ecoProfile.we_count }} WE
                        </text>
                        <text x="80" y="93" text-anchor="middle" class="fill-slate-500 font-semibold text-[10px]">
                          {{ ecoProfile.ue_class_count }} UE
                        </text>
                      </svg>
                    </div>
                  </div>
                </div>
              </div>

              <!-- Full UE Sensitivity Table -->
              <div class="bg-white rounded-xl border border-slate-200 p-5 space-y-3 shadow-xs">
                <!-- UE Top Table (Responsive Table) -->
                <div class="space-y-2">
                  <div id="ue-table-caption" class="text-[11px] font-bold text-slate-700">Unit Ekoregion (UE) &amp; Sensitivitas Ekologis</div>
                  <div tabindex="0" role="region" aria-labelledby="ue-table-caption" class="mwg-table-wrap">
                    <table class="mwg-table mwg-table-ue w-full text-[11px] text-left">
                      <thead class="bg-slate-50 text-[10px] text-slate-600 uppercase">
                        <tr>
                          <th class="p-2">Unit Ekoregion</th>
                          <th class="p-2 text-right">Luas (ha)</th>
                          <th class="p-2 text-right">%</th>
                          <th class="p-2">Sensitivitas</th>
                        </tr>
                      </thead>
                      <tbody>
                        <tr v-for="u in ecoProfile.ue_breakdown" :key="u.unit_label" class="border-b border-slate-100">
                          <th scope="row" class="p-2 font-medium text-slate-800 bg-white">{{ u.unit_label }}</th>
                          <td class="p-2 text-right font-semibold">{{ formatNum(u.area_ha) }}</td>
                          <td class="p-2 text-right text-slate-500">{{ u.pct }}%</td>
                          <td class="p-2">
                            <span
                              :class="u.sensitivity_level?.includes('Tinggi') ? 'bg-rose-100 text-rose-800' : u.sensitivity_level === 'Sedang' ? 'bg-amber-100 text-amber-800' : 'bg-emerald-100 text-emerald-800'"
                              class="px-2 py-0.5 rounded-full text-[10px] font-bold"
                            >
                              {{ u.sensitivity_level }}
                            </span>
                          </td>
                        </tr>
                      </tbody>
                    </table>
                  </div>
                </div>
              </div>

              <!-- 3. Cross-Analisis Ekoregion x Penutupan Lahan (GFW 2-Col Donut + Big Numbers Cards) -->
              <div class="space-y-3">
                <div class="flex items-center justify-between">
                  <span class="text-[11px] font-extrabold uppercase tracking-wider text-slate-500">
                    3. PENUTUPAN LAHAN DALAM WILAYAH EKOREGION
                  </span>
                </div>
                <div class="grid grid-cols-1 xl:grid-cols-2 gap-4">
                  <div
                    v-for="w in ecoProfile.we_breakdown"
                    :key="w.nama_we"
                    class="bg-white rounded-xl border border-slate-200 p-5 space-y-3.5 shadow-xs flex flex-col justify-between"
                  >
                    <div class="space-y-2.5">
                      <div class="flex items-center justify-between gap-2">
                        <span class="text-[11px] font-extrabold uppercase tracking-wider text-slate-500 truncate">
                          {{ w.kode_we ? `WE ${w.kode_we} · ` : '' }}{{ w.nama_we }}
                        </span>
                        <button
                          type="button"
                          @click="setMapTheme('we')"
                          class="p-1.5 rounded-full bg-emerald-50 text-emerald-700 hover:bg-emerald-100 cursor-pointer shrink-0"
                          title="Tampilkan di peta"
                        >
                          <Layers :size="13" />
                        </button>
                      </div>

                      <p v-if="w.pl_breakdown?.length" class="text-xs sm:text-sm text-slate-700 leading-relaxed">
                        Pada wilayah ini (<strong>{{ w.pct }}%</strong> AOI), tutupan lahan didominasi oleh
                        <strong>{{ formatPlLabel(w.pl_breakdown[0]) }} ({{ w.pl_breakdown[0].pct }}%)</strong>
                        <template v-if="w.pl_breakdown[1]">
                          diikuti <strong>{{ formatPlLabel(w.pl_breakdown[1]) }} ({{ w.pl_breakdown[1].pct }}%)</strong>
                        </template>.
                      </p>
                      <p v-else class="text-xs text-slate-400">
                        Data raster tutupan lahan belum tersedia untuk WE ini.
                      </p>
                    </div>

                    <div v-if="w.pl_breakdown?.length" class="grid grid-cols-1 sm:grid-cols-12 gap-3 items-center pt-1">
                      <div class="sm:col-span-6 space-y-2">
                        <div v-for="(pl, pIdx) in w.pl_breakdown.slice(0, 4)" :key="pl.code">
                          <div class="flex items-center gap-1.5 text-[11px] text-slate-600">
                            <span class="w-2.5 h-2.5 rounded-full shrink-0" :style="{ backgroundColor: plPalette[pIdx % plPalette.length] }"></span>
                            <span class="truncate">{{ formatPlLabel(pl) }}</span>
                          </div>
                          <div class="text-sm font-extrabold pl-4" :style="{ color: plPalette[pIdx % plPalette.length] }">
                            {{ formatNum(pl.area_ha) }} ha <span class="text-[10px] font-bold opacity-75">({{ pl.pct }}%)</span>
                          </div>
                        </div>
                      </div>
                      <div class="sm:col-span-6 flex justify-center">
                        <svg viewBox="0 0 140 140" class="w-32 h-32">
                          <circle cx="70" cy="70" r="44" fill="none" stroke="#f1f5f9" stroke-width="22" />
                          <circle
                            v-for="sl in buildDonutSlices(w.pl_breakdown, 44, plPalette)"
                            :key="sl.label"
                            cx="70"
                            cy="70"
                            r="44"
                            fill="none"
                            :stroke="sl.color"
                            stroke-width="22"
                            :stroke-dasharray="`${sl.dash} ${sl.gap}`"
                            :stroke-dashoffset="sl.offset"
                            transform="rotate(-90 70 70)"
                          />
                          <text x="70" y="68" text-anchor="middle" class="fill-slate-900 font-extrabold text-[13px]">
                            {{ w.pl_breakdown[0].pct }}%
                          </text>
                          <text x="70" y="82" text-anchor="middle" class="fill-slate-500 font-semibold text-[9px]">
                            Dominan
                          </text>
                        </svg>
                      </div>
                    </div>
                  </div>
                </div>
              </div>

              <!-- 4. ANALISIS LANJUTAN (Visual Illustrations + Infographics) -->
              <div class="bg-white rounded-xl border border-slate-200 p-5 space-y-5 shadow-xs">
                <div class="flex flex-wrap items-center justify-between gap-3">
                  <div class="flex items-center gap-3">
                    <div class="w-10 h-10 rounded-xl bg-gradient-to-br from-[#0B63CE] to-emerald-600 text-white flex items-center justify-center shadow-sm shrink-0">
                      <Sparkles :size="18" />
                    </div>
                    <div>
                      <span class="text-xs font-extrabold uppercase tracking-wider text-slate-800">
                        4. ANALISIS LANJUTAN
                      </span>
                      <div class="text-[11px] text-slate-500">Potensi &amp; Limitasi Ekoregion, Evaluasi Tutupan Lahan, Sosial Budaya, Kehati &amp; Keterkaitan Wilayah</div>
                    </div>
                  </div>
                  <button
                    type="button"
                    @click="generateEcoNarrative(true)"
                    :disabled="ecoNarrativeLoading"
                    class="px-3.5 py-2 rounded-xl bg-gradient-to-r from-[#0B63CE] to-indigo-600 hover:opacity-95 text-white text-xs font-bold inline-flex items-center gap-1.5 disabled:opacity-50 cursor-pointer shadow-sm"
                  >
                    <Sparkles :size="13" />
                    <span>{{ ecoNarrativeLoading ? 'Menyusun Analisis...' : (ecoNarrative ? 'Perbarui Analisis Lanjutan' : 'Buat Analisis Lanjutan') }}</span>
                  </button>
                </div>

                <!-- Empty State with Custom SVG Landscape Illustration -->
                <div v-if="!ecoNarrative && !ecoNarrativeLoading" class="rounded-2xl bg-gradient-to-br from-slate-50 via-blue-50/40 to-emerald-50/40 border border-slate-200 p-5 flex flex-col sm:flex-row items-center gap-4">
                  <svg viewBox="0 0 180 110" class="w-40 h-24 shrink-0">
                    <rect width="180" height="110" rx="14" fill="#eff6ff" />
                    <circle cx="145" cy="26" r="12" fill="#fde047" />
                    <path d="M0 85 L45 42 L85 75 L125 32 L180 85 L180 110 L0 110 Z" fill="#0ea5e9" opacity="0.22" />
                    <path d="M0 92 L55 52 L105 88 L150 48 L180 80 L180 110 L0 110 Z" fill="#10b981" opacity="0.35" />
                    <path d="M0 98 Q45 84 90 96 T180 92 L180 110 L0 110 Z" fill="#0E4D3A" opacity="0.85" />
                    <circle cx="38" cy="76" r="7" fill="#15803d" />
                    <circle cx="52" cy="72" r="9" fill="#16a34a" />
                    <rect x="49" y="80" width="5" height="12" fill="#78350f" />
                  </svg>
                  <div class="space-y-1.5 text-xs text-slate-600">
                    <div class="font-extrabold text-slate-800 text-sm">Siapkan Sintesis Ekologis &amp; Sosial-Budaya Wilayah</div>
                    <p class="leading-relaxed">
                      Klik <strong>Buat Analisis Lanjutan</strong> untuk menghasilkan analisis mendalam mengenai fungsi, potensi &amp; limitasi unit ekoregion dominan (beserta referensi ilmiah), evaluasi tutupan lahan, profil suku/penghidupan, flora-fauna endemik, dan keterkaitan lintas batas.
                    </p>
                  </div>
                </div>

                <div v-else-if="ecoNarrative" class="space-y-6 text-xs">
                  <!-- A. UE Dominant Potensi & Limitasi with Landscape Banner + 4-Quadrant Infographic -->
                  <div class="space-y-3">
                    <div class="flex items-center gap-2 font-extrabold text-slate-800 text-xs uppercase tracking-wide">
                      <Trees :size="15" class="text-emerald-600" />
                      <span>A. Potensi, Limitasi &amp; Pengelolaan Unit Ekoregion Dominan</span>
                    </div>

                    <div v-for="(item, idx) in ecoNarrative.ue_dominant_analysis" :key="idx" class="rounded-2xl border border-slate-200 overflow-hidden bg-white shadow-xs">
                      <!-- Visual SVG Header Banner -->
                      <div class="bg-gradient-to-r from-[#0E4D3A] via-[#0B63CE] to-sky-600 px-4 py-3 text-white flex items-center justify-between gap-3">
                        <div class="min-w-0">
                          <div class="text-[10px] font-bold uppercase tracking-wider text-emerald-200">{{ item.we_name }}</div>
                          <div class="text-xs sm:text-sm font-extrabold leading-snug">{{ item.ue_name }}</div>
                        </div>
                        <svg viewBox="0 0 80 44" class="w-16 h-9 shrink-0 opacity-90">
                          <path d="M0 40 L22 14 L42 32 L60 8 L80 34 L80 44 L0 44 Z" fill="rgba(255,255,255,0.22)" />
                          <path d="M0 44 L18 24 L36 38 L58 18 L80 40 L80 44 Z" fill="rgba(255,255,255,0.38)" />
                          <circle cx="66" cy="10" r="4" fill="#fde047" />
                        </svg>
                      </div>

                      <!-- 4-Quadrant Grid -->
                      <div class="p-4 grid grid-cols-1 sm:grid-cols-2 gap-3">
                        <div class="rounded-xl bg-emerald-50/70 border border-emerald-200 p-3 space-y-1">
                          <div class="flex items-center gap-1.5 font-extrabold text-emerald-900">
                            <Leaf :size="13" class="text-emerald-600" />
                            <span>Fungsi Ekologis</span>
                          </div>
                          <p class="text-slate-700 leading-relaxed">{{ item.deskripsi_fungsi }}</p>
                        </div>

                        <div class="rounded-xl bg-blue-50/70 border border-blue-200 p-3 space-y-1">
                          <div class="flex items-center gap-1.5 font-extrabold text-blue-900">
                            <TrendingUp :size="13" class="text-[#0B63CE]" />
                            <span>Potensi Wilayah</span>
                          </div>
                          <p class="text-slate-700 leading-relaxed">{{ item.potensi }}</p>
                        </div>

                        <div class="rounded-xl bg-rose-50/70 border border-rose-200 p-3 space-y-1">
                          <div class="flex items-center gap-1.5 font-extrabold text-rose-900">
                            <AlertTriangle :size="13" class="text-rose-600" />
                            <span>Limitasi &amp; Kerawanan</span>
                          </div>
                          <p class="text-slate-700 leading-relaxed">{{ item.limitasi }}</p>
                        </div>

                        <div class="rounded-xl bg-teal-50/70 border border-teal-200 p-3 space-y-1">
                          <div class="flex items-center gap-1.5 font-extrabold text-teal-900">
                            <ShieldCheck :size="13" class="text-teal-600" />
                            <span>Arahan Pengelolaan Baik</span>
                          </div>
                          <p class="text-slate-700 leading-relaxed">{{ item.pengelolaan_baik }}</p>
                        </div>
                      </div>

                      <div class="px-4 py-2 bg-slate-50 border-t border-slate-100 flex items-center gap-2 text-[10px] text-slate-500">
                        <BookOpen :size="12" class="shrink-0 text-slate-400" />
                        <span class="italic">{{ item.referensi_ilmiah }}</span>
                      </div>
                    </div>
                  </div>

                  <!-- B. Evaluasi Tutupan Lahan Eksisting vs Potensi -->
                  <div class="space-y-3">
                    <div class="flex items-center gap-2 font-extrabold text-slate-800 text-xs uppercase tracking-wide">
                      <Compass :size="15" class="text-[#0B63CE]" />
                      <span>B. Kesesuaian Potensi Ekologis vs Tutupan Lahan Eksisting</span>
                    </div>
                    <div class="grid grid-cols-1 xl:grid-cols-2 gap-3">
                      <div v-for="(c, idx) in ecoNarrative.cross_pl_ekoregion_analysis" :key="idx" class="rounded-2xl border border-emerald-200 bg-gradient-to-br from-white to-emerald-50/50 p-4 space-y-2.5 shadow-xs">
                        <div class="flex items-center justify-between gap-2">
                          <span class="font-extrabold text-emerald-950 text-xs">{{ c.we_name }}</span>
                          <span class="px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800 text-[10px] font-bold">Evaluasi Ruang</span>
                        </div>
                        <div class="text-[11px] bg-white rounded-lg px-2.5 py-1.5 border border-emerald-100 text-slate-600">
                          <strong>Tutupan Dominan:</strong> {{ c.dominant_pl_summary }}
                        </div>
                        <p class="text-slate-700 leading-relaxed"><strong>Analisis:</strong> {{ c.kesesuaian_potensi_eksisting }}</p>
                        <div class="rounded-lg bg-emerald-700 text-white px-3 py-2 text-[11px] font-medium">
                          <strong>Fokus Arahan:</strong> {{ c.arahan_fokus_pengelolaan }}
                        </div>
                      </div>
                    </div>
                  </div>

                  <!-- C. 3-Column Visual Cards: Sosial Budaya, Kehati & Keterkaitan Batas -->
                  <div v-if="ecoNarrative.sosbud_kehati_keterkaitan" class="space-y-3">
                    <div class="flex items-center gap-2 font-extrabold text-slate-800 text-xs uppercase tracking-wide">
                      <Users :size="15" class="text-indigo-600" />
                      <span>C. Sosial Budaya, Keanekaragaman Hayati &amp; Keterkaitan Antarwilayah</span>
                    </div>
                    <div class="grid grid-cols-1 md:grid-cols-3 gap-3">
                      <!-- Card 1: Sosial Budaya -->
                      <div class="rounded-2xl border border-amber-200 bg-gradient-to-b from-amber-50/70 to-white p-4 space-y-2.5">
                        <div class="flex items-center justify-between">
                          <span class="font-extrabold text-amber-950">Sosial Budaya &amp; Suku</span>
                          <svg viewBox="0 0 40 40" class="w-9 h-9">
                            <circle cx="20" cy="20" r="18" fill="#fef3c7" />
                            <circle cx="15" cy="16" r="4" fill="#d97706" />
                            <circle cx="25" cy="16" r="4" fill="#b45309" />
                            <path d="M8 30 C8 24 22 24 22 30" fill="#d97706" />
                            <path d="M18 30 C18 24 32 24 32 30" fill="#b45309" />
                          </svg>
                        </div>
                        <p class="text-slate-700 leading-relaxed">{{ ecoNarrative.sosbud_kehati_keterkaitan.sosial_budaya }}</p>
                      </div>

                      <!-- Card 2: Keanekaragaman Hayati -->
                      <div class="rounded-2xl border border-emerald-200 bg-gradient-to-b from-emerald-50/70 to-white p-4 space-y-2.5">
                        <div class="flex items-center justify-between">
                          <span class="font-extrabold text-emerald-950">Flora &amp; Fauna Endemik</span>
                          <svg viewBox="0 0 40 40" class="w-9 h-9">
                            <circle cx="20" cy="20" r="18" fill="#d1fae5" />
                            <path d="M12 28 C12 16 26 10 30 12 C28 24 20 28 12 28 Z" fill="#059669" />
                            <path d="M12 28 L24 16" stroke="#ecfdf5" stroke-width="1.5" stroke-linecap="round" />
                          </svg>
                        </div>
                        <p class="text-slate-700 leading-relaxed">{{ ecoNarrative.sosbud_kehati_keterkaitan.keanekaragaman_hayati }}</p>
                      </div>

                      <!-- Card 3: Keterkaitan Ekologis vs Administratif (Venn Illustration) -->
                      <div class="rounded-2xl border border-blue-200 bg-gradient-to-b from-blue-50/70 to-white p-4 space-y-2.5">
                        <div class="flex items-center justify-between">
                          <span class="font-extrabold text-blue-950">Keterkaitan Batas Wilayah</span>
                          <svg viewBox="0 0 44 40" class="w-10 h-9">
                            <circle cx="17" cy="20" r="12" fill="#3b82f6" opacity="0.35" stroke="#1d4ed8" stroke-width="1.5" />
                            <circle cx="27" cy="20" r="12" fill="#10b981" opacity="0.35" stroke="#047857" stroke-width="1.5" stroke-dasharray="2 2" />
                          </svg>
                        </div>
                        <p class="text-slate-700 leading-relaxed">{{ ecoNarrative.sosbud_kehati_keterkaitan.keterkaitan_ekologis_administratif }}</p>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </template>
          </template>

          <!-- TAB: SUMMARY / ALL -->
          <template v-if="activeTab === 'summary' || activeTab === 'jlh'">
            <!-- Widget 1: 6 Jasa Lingkungan Hidup -->
            <div class="bg-white rounded-xl border-2 border-emerald-500/40 p-5 space-y-4 shadow-xs">
              <div class="flex items-center justify-between gap-2">
                <span class="text-[11px] font-extrabold uppercase tracking-wider text-slate-500">
                  6 JASA LINGKUNGAN HIDUP DI {{ (activeJob.aoi_label || '').toUpperCase() }}
                </span>
                <div class="flex items-center gap-1.5">
                  <button
                    type="button"
                    @click="setMapTheme('ijr')"
                    class="p-1.5 rounded-full bg-emerald-50 text-emerald-700 hover:bg-emerald-100 cursor-pointer"
                    title="Tampilkan layer IJR di peta"
                  >
                    <Layers :size="14" />
                  </button>
                  <a
                    :href="`${apiBase}/analysis/jobs/${activeJob.id}/export?format=csv`"
                    class="p-1.5 rounded-full bg-slate-100 text-slate-600 hover:bg-slate-200"
                    title="Unduh CSV"
                  >
                    <Download :size="14" />
                  </a>
                </div>
              </div>

              <p class="text-sm text-slate-700 leading-relaxed">
                Pada wilayah kajian ini, rata-rata <strong>Indeks Jasa Pengaturan (IJR)</strong> mencapai
                <strong>{{ summary.mean_jlh?.ijr }}</strong> (skala 1–5), sedangkan <strong>Penyedia Pangan (PGN)</strong>
                berada pada skor <strong>{{ summary.mean_jlh?.pgn }}</strong> ({{ summary.jlh_classes?.pgn }}).
                Jasa tertinggi adalah <strong>{{ topJlh?.label }} ({{ topJlh?.score }})</strong>.
              </p>

              <!-- Colorful Vertical Bar Chart + 6-Axis Radar Chart -->
              <div class="grid grid-cols-1 sm:grid-cols-12 gap-4 items-center pt-2">
                <div class="sm:col-span-7">
                  <div class="grid grid-cols-6 gap-2 items-end h-40 border-b border-slate-200 pb-2 px-1">
                    <div
                      v-for="item in jlhItems"
                      :key="item.key"
                      @click="setMapTheme(item.key)"
                      class="flex flex-col items-center gap-1 h-full justify-end cursor-pointer group"
                      :title="`Klik untuk tampilkan ${item.short} di peta`"
                    >
                      <span class="text-[11px] font-extrabold text-slate-800">{{ summary.mean_jlh?.[item.key] }}</span>
                      <div
                        class="w-full max-w-[36px] rounded-t-lg transition-all group-hover:scale-105 shadow-xs"
                        :style="{
                          height: `${Math.max(12, ((summary.mean_jlh?.[item.key] || 0) / 5) * 105)}px`,
                          background: `linear-gradient(180deg, ${item.color}, ${item.color}bb)`
                        }"
                      ></div>
                    </div>
                  </div>
                  <div class="grid grid-cols-6 gap-2 text-center pt-1.5">
                    <div v-for="item in jlhItems" :key="item.key" class="text-[10px] font-extrabold" :style="{ color: item.color }">
                      {{ item.short }}
                    </div>
                  </div>
                </div>

                <!-- 6-Axis Radar SVG -->
                <div class="sm:col-span-5 flex flex-col items-center justify-center">
                  <svg viewBox="0 0 200 185" class="w-48 h-44">
                    <polygon
                      v-for="ring in [1, 2, 3, 4, 5]"
                      :key="ring"
                      :points="radarRingPoints(ring)"
                      fill="none"
                      stroke="#e2e8f0"
                      stroke-width="1"
                    />
                    <line
                      v-for="(ax, idx) in jlhItems"
                      :key="ax.key"
                      x1="100"
                      y1="92"
                      :x2="radarVertex(idx, 5).x"
                      :y2="radarVertex(idx, 5).y"
                      stroke="#cbd5e1"
                      stroke-width="1"
                    />
                    <polygon
                      :points="jlhRadarPolygon"
                      fill="rgba(16, 185, 129, 0.25)"
                      stroke="#059669"
                      stroke-width="2.2"
                    />
                    <circle
                      v-for="(ax, idx) in jlhItems"
                      :key="`pt-${ax.key}`"
                      :cx="radarVertex(idx, summary.mean_jlh?.[ax.key] || 0).x"
                      :cy="radarVertex(idx, summary.mean_jlh?.[ax.key] || 0).y"
                      r="4"
                      :fill="ax.color"
                      stroke="#fff"
                      stroke-width="1.5"
                    />
                    <text
                      v-for="(ax, idx) in jlhItems"
                      :key="`lbl-${ax.key}`"
                      :x="radarLabelPos(idx).x"
                      :y="radarLabelPos(idx).y"
                      text-anchor="middle"
                      class="fill-slate-700 font-extrabold text-[10px]"
                    >
                      {{ ax.short }}
                    </text>
                  </svg>
                </div>
              </div>

              <div class="bg-slate-50 rounded-lg px-3 py-2 text-[11px] text-slate-500 flex items-center gap-2">
                <Info :size="13" class="shrink-0 text-slate-400" />
                <span>Klik batang grafik untuk mengganti layer peta tematik secara langsung.</span>
              </div>
            </div>
          </template>

          <template v-if="activeTab === 'summary' || activeTab === 'zonasi'">
            <!-- Widget 2: Zonasi Arahan Z1–Z5 & GAPR -->
            <div class="bg-white rounded-xl border border-slate-200 p-5 space-y-4 shadow-xs">
              <div class="flex items-center justify-between gap-2">
                <span class="text-[11px] font-extrabold uppercase tracking-wider text-slate-500">
                  ZONASI ARAHAN PENGELOLAAN (Z1–Z5) &amp; GAPR
                </span>
                <button
                  type="button"
                  @click="setMapTheme('zonasi')"
                  class="p-1.5 rounded-full bg-emerald-50 text-emerald-700 hover:bg-emerald-100 cursor-pointer"
                  title="Tampilkan Zonasi Z1–Z5 di peta"
                >
                  <Layers :size="14" />
                </button>
              </div>

              <p class="text-sm text-slate-700 leading-relaxed">
                Dari total <strong>{{ formatNum(summary.aoi_area_ha) }} ha</strong>, zona terluas adalah
                <strong>{{ dominantZona?.code }} — {{ dominantZona?.name }}</strong> seluas
                <strong>{{ formatNum(dominantZona?.area_ha) }} ha ({{ dominantZona?.pct }}%)</strong>.
                Kesenjangan rata-rata antara potensi biofisik (<strong>BIO_R {{ summary.mean_jlh?.bio_r }}</strong>)
                dan tutupan aktual (<strong>PL_R {{ summary.mean_jlh?.pl_r }}</strong>) adalah
                <strong>GAPR {{ summary.mean_jlh?.gapr }}</strong>.
              </p>

              <!-- Big Colored Numbers + Thick Donut (Zonasi Z1–Z5) -->
              <div class="grid grid-cols-1 sm:grid-cols-12 gap-4 items-center">
                <div class="sm:col-span-7 grid grid-cols-2 gap-x-4 gap-y-3">
                  <div v-for="z in summary.zonasi_summary" :key="z.code">
                    <div class="flex items-center gap-1.5 text-[11px] text-slate-600">
                      <span class="w-2.5 h-2.5 rounded-full shrink-0" :style="{ backgroundColor: z.color }"></span>
                      <span class="truncate font-semibold">{{ z.code }} · {{ z.name.replace('Zona ', '') }}</span>
                    </div>
                    <div class="text-base font-extrabold pl-4" :style="{ color: z.color }">
                      {{ formatNum(z.area_ha) }} ha <span class="text-[11px] font-bold opacity-75">({{ z.pct }}%)</span>
                    </div>
                  </div>
                </div>
                <div class="sm:col-span-5 flex justify-center">
                  <svg viewBox="0 0 150 150" class="w-36 h-36">
                    <circle cx="75" cy="75" r="48" fill="none" stroke="#f1f5f9" stroke-width="24" />
                    <circle
                      v-for="sl in zonasiDonutSlices"
                      :key="sl.label"
                      cx="75"
                      cy="75"
                      r="48"
                      fill="none"
                      :stroke="sl.color"
                      stroke-width="24"
                      :stroke-dasharray="`${sl.dash} ${sl.gap}`"
                      :stroke-dashoffset="sl.offset"
                      transform="rotate(-90 75 75)"
                    />
                    <text x="75" y="72" text-anchor="middle" class="fill-slate-900 font-extrabold text-[14px]">
                      {{ dominantZona?.code }}
                    </text>
                    <text x="75" y="88" text-anchor="middle" class="fill-slate-500 font-bold text-[10px]">
                      {{ dominantZona?.pct }}%
                    </text>
                  </svg>
                </div>
              </div>
            </div>

            <!-- Widget 3: Korelasi Spearman -->
            <div class="bg-white rounded-xl border border-slate-200 p-5 space-y-3 shadow-xs overflow-x-auto">
              <div class="text-[11px] font-extrabold uppercase tracking-wider text-slate-500">
                SINERGI &amp; TRADE-OFF ANTAR-JLH (KORELASI SPEARMAN ρ)
              </div>
              <table v-if="summary.spearman?.keys?.length" class="w-full text-[11px] border-collapse text-center">
                <thead>
                  <tr>
                    <th class="p-1.5"></th>
                    <th v-for="k in summary.spearman.keys" :key="k" class="p-1.5 font-bold text-slate-700">{{ k }}</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="(row, rIdx) in summary.spearman.matrix" :key="rIdx">
                    <td class="p-1.5 font-bold text-slate-700 text-left">{{ summary.spearman.keys[rIdx] }}</td>
                    <td
                      v-for="(val, cIdx) in row"
                      :key="cIdx"
                      class="p-1.5 font-semibold border border-white rounded"
                      :style="spearmanCellStyle(val)"
                    >
                      {{ val.toFixed(2) }}
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </template>

          <template v-if="activeTab === 'summary' || activeTab === 'dynamics'">
            <!-- Widget 4: Dinamika 2020–2026–2030 & Penduduk WorldPop -->
            <div class="bg-white rounded-xl border border-slate-200 p-5 space-y-4 shadow-xs">
              <div class="flex items-center justify-between gap-2">
                <span class="text-[11px] font-extrabold uppercase tracking-wider text-slate-500">
                  DINAMIKA IJR (2020–2030) &amp; TEKANAN PENDUDUK (WORLDPOP)
                </span>
                <div class="flex gap-1">
                  <button
                    type="button"
                    @click="setMapTheme('delta_ijr')"
                    class="px-2 py-1 rounded-lg bg-slate-100 text-[10px] font-bold text-slate-700 hover:bg-slate-200 cursor-pointer"
                  >
                    Peta Tren
                  </button>
                  <button
                    type="button"
                    @click="setMapTheme('pop_density')"
                    class="px-2 py-1 rounded-lg bg-slate-100 text-[10px] font-bold text-slate-700 hover:bg-slate-200 cursor-pointer"
                  >
                    Peta Penduduk
                  </button>
                </div>
              </div>

              <p class="text-sm text-slate-700 leading-relaxed">
                <template v-if="summary.jlh_dynamics?.has_series">
                  Rata-rata IJR bergerak dari <strong>{{ summary.jlh_dynamics.ijr_2020 ?? '-' }}</strong> (2020) menjadi
                  <strong>{{ summary.jlh_dynamics.ijr_2026 }}</strong> (2026), dan diproyeksikan sebesar
                  <strong>{{ summary.jlh_dynamics.ijr_2030 ?? '-' }}</strong> pada tahun 2030.
                </template>
                Total penduduk tahun 2026 tercatat sebanyak <strong>{{ formatNum(summary.population_summary?.total_2026) }} jiwa</strong>
                dengan kepadatan rata-rata <strong>{{ formatNum(summary.population_summary?.density_km2) }} jiwa/km²</strong>
                (pertumbuhan 2020–2026: <strong>{{ summary.population_summary?.growth_pct ?? '-' }}%</strong>).
              </p>

              <!-- Vibrant Area/Line Trend Chart (2020 -> 2026 -> 2030) -->
              <div v-if="summary.jlh_dynamics?.has_series" class="bg-slate-50/70 rounded-xl p-3 border border-slate-100">
                <svg viewBox="0 0 360 120" class="w-full h-28">
                  <defs>
                    <linearGradient id="ijrTrendGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stop-color="#f97316" stop-opacity="0.32" />
                      <stop offset="100%" stop-color="#f97316" stop-opacity="0.02" />
                    </linearGradient>
                  </defs>
                  <line x1="36" y1="22" x2="330" y2="22" stroke="#e2e8f0" stroke-dasharray="3 3" />
                  <line x1="36" y1="54" x2="330" y2="54" stroke="#e2e8f0" stroke-dasharray="3 3" />
                  <line x1="36" y1="86" x2="330" y2="86" stroke="#e2e8f0" stroke-dasharray="3 3" />
                  <text x="28" y="25" text-anchor="end" class="fill-slate-400 text-[9px]">5.0</text>
                  <text x="28" y="57" text-anchor="end" class="fill-slate-400 text-[9px]">3.0</text>
                  <text x="28" y="89" text-anchor="end" class="fill-slate-400 text-[9px]">1.0</text>
                  <polygon :points="ijrTrendArea" fill="url(#ijrTrendGrad)" />
                  <polyline :points="ijrTrendLine" fill="none" stroke="#ea580c" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" />
                  <g v-for="pt in ijrTrendNodes" :key="pt.year">
                    <circle :cx="pt.x" :cy="pt.y" r="4.5" fill="#ea580c" stroke="#fff" stroke-width="2" />
                    <text :x="pt.x" :y="pt.y - 9" text-anchor="middle" class="fill-slate-800 font-extrabold text-[10px]">{{ pt.val }}</text>
                    <text :x="pt.x" y="108" text-anchor="middle" class="fill-slate-500 font-bold text-[10px]">{{ pt.year }}</text>
                  </g>
                </svg>
              </div>

              <div class="grid grid-cols-2 sm:grid-cols-4 gap-2.5 text-center">
                <div class="bg-slate-50 rounded-xl p-2.5 border border-slate-100">
                  <div class="text-[10px] text-slate-500 font-semibold">IJR 2020</div>
                  <div class="text-sm font-extrabold text-slate-900">{{ summary.jlh_dynamics?.ijr_2020 ?? '-' }}</div>
                </div>
                <div class="bg-emerald-50 rounded-xl p-2.5 border border-emerald-100">
                  <div class="text-[10px] text-emerald-700 font-semibold">IJR 2026</div>
                  <div class="text-sm font-extrabold text-emerald-900">{{ summary.jlh_dynamics?.ijr_2026 }}</div>
                </div>
                <div class="bg-sky-50 rounded-xl p-2.5 border border-sky-100">
                  <div class="text-[10px] text-sky-700 font-semibold">IJR 2030</div>
                  <div class="text-sm font-extrabold text-sky-900">{{ summary.jlh_dynamics?.ijr_2030 ?? '-' }}</div>
                </div>
                <div class="bg-amber-50 rounded-xl p-2.5 border border-amber-100">
                  <div class="text-[10px] text-amber-700 font-semibold">Konsentrasi IK≥1.5</div>
                  <div class="text-sm font-extrabold text-amber-900">{{ summary.population_summary?.high_ik_area_pct }}%</div>
                </div>
              </div>
            </div>
          </template>

          <template v-if="activeTab === 'summary' || activeTab === 'wiup'">
            <!-- Widget 5: DPSI & WIUP -->
            <div class="bg-white rounded-xl border border-slate-200 p-5 space-y-4 shadow-xs">
              <div class="flex items-center justify-between gap-2">
                <span class="text-[11px] font-extrabold uppercase tracking-wider text-slate-500">
                  DIAGNOSIS DPSI (0–4) &amp; TUMPANG SUSUN WIUP (K1–K5)
                </span>
                <button
                  type="button"
                  @click="setMapTheme('dpsi_score')"
                  class="p-1.5 rounded-full bg-amber-50 text-amber-700 hover:bg-amber-100 cursor-pointer"
                  title="Tampilkan layer DPSI di peta"
                >
                  <Layers :size="14" />
                </button>
              </div>

              <p class="text-sm text-slate-700 leading-relaxed">
                Terdapat <strong>{{ summary.wiup_summary?.permit_count }} IUP/WIUP</strong> yang bertumpuk seluas
                <strong>{{ formatNum(summary.wiup_summary?.total_wiup_ha) }} ha ({{ summary.wiup_summary?.overlap_pct }}% AOI)</strong>.
              </p>

              <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div class="space-y-1.5">
                  <div class="text-[11px] font-bold text-slate-600">Sebaran Skor DPSI</div>
                  <div v-for="d in summary.dpsi_summary" :key="d.score" class="flex items-center gap-2 text-xs">
                    <span class="w-2.5 h-2.5 rounded-xs shrink-0" :style="{ backgroundColor: d.color }"></span>
                    <span class="flex-1 text-slate-700">{{ d.label }}</span>
                    <span class="font-bold">{{ d.pct }}%</span>
                  </div>
                </div>
                <div class="space-y-1.5">
                  <div class="text-[11px] font-bold text-slate-600">WIUP per Zona (K1–K5)</div>
                  <div v-for="kz in summary.wiup_summary?.by_zonasi" :key="kz.zona" class="flex items-center justify-between text-xs bg-slate-50 px-2 py-1 rounded">
                    <span class="font-semibold text-slate-700">{{ kz.k_code }} ({{ kz.zona }})</span>
                    <span class="font-bold text-slate-900">{{ formatNum(kz.wiup_ha) }} ha</span>
                  </div>
                </div>
              </div>
            </div>

            <!-- Widget 6: Aggregation Table -->
            <div class="bg-white rounded-xl border border-slate-200 p-5 space-y-3 shadow-xs">
              <div class="flex items-center justify-between gap-2">
                <span class="text-[11px] font-extrabold uppercase tracking-wider text-slate-500">
                  TABULASI AGREGASI ({{ aggTitle.toUpperCase() }})
                </span>
                <input
                  v-model="aggSearch"
                  type="text"
                  placeholder="Cari wilayah..."
                  class="text-xs border border-slate-200 rounded-lg px-2.5 py-1 w-44"
                />
              </div>
              <div tabindex="0" role="region" aria-label="Tabulasi Agregasi Wilayah" class="mwg-table-wrap">
                <table class="mwg-table mwg-table-agg w-full text-xs text-left">
                  <thead class="bg-slate-50 text-[10px] text-slate-600 uppercase">
                    <tr>
                      <th class="p-2">Wilayah</th>
                      <th class="p-2 text-right">Luas (ha)</th>
                      <th class="p-2 text-right">%</th>
                      <th class="p-2 text-right">IJR</th>
                      <th class="p-2 text-right">PGN</th>
                      <th class="p-2 text-right">GAPR</th>
                      <th class="p-2 text-center">Zona</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr
                      v-for="row in filteredAggregations"
                      :key="row.name"
                      @click="focusRegion(row.name)"
                      class="hover:bg-blue-50/60 cursor-pointer border-b border-slate-100"
                    >
                      <th scope="row" class="p-2 font-semibold text-slate-800 bg-white">{{ row.name }}</th>
                      <td class="p-2 text-right">{{ formatNum(row.area_ha) }}</td>
                      <td class="p-2 text-right text-slate-500">{{ row.pct }}%</td>
                      <td class="p-2 text-right font-semibold text-emerald-700">{{ row.ijr }}</td>
                      <td class="p-2 text-right">{{ row.pgn }}</td>
                      <td class="p-2 text-right">{{ row.gapr }}</td>
                      <td class="p-2 text-center">
                        <span class="px-2 py-0.5 rounded-full text-[10px] font-bold bg-slate-100 text-slate-800">
                          {{ row.dominant_zonasi }}
                        </span>
                      </td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </div>
          </template>

          <!-- TAB: ASISTEN AI (Gemini Grounded + Map Sync) -->
          <template v-if="activeTab === 'ai'">
            <div class="bg-white rounded-xl border border-slate-200 flex flex-col h-[540px] overflow-hidden shadow-xs">
              <div class="px-4 py-3 border-b border-slate-100 flex items-center justify-between bg-slate-50/70">
                <div class="flex items-center gap-2">
                  <div class="w-6 h-6 rounded-lg bg-[#0B63CE] text-white flex items-center justify-center">
                    <Sparkles :size="13" />
                  </div>
                  <div>
                    <div class="text-xs font-extrabold text-slate-900">Asisten Analisis Spasial</div>
                    <div class="text-[10px] text-slate-500">Tersinkron langsung dengan peta kanan</div>
                  </div>
                </div>
                <button
                  v-if="threadMessages.length"
                  type="button"
                  @click="clearThread"
                  class="text-[11px] font-semibold text-slate-500 hover:text-rose-600 cursor-pointer"
                >
                  Bersihkan
                </button>
              </div>

              <div ref="threadScrollEl" class="flex-1 overflow-y-auto p-4 space-y-3 text-xs">
                <div v-if="!threadMessages.length" class="space-y-2.5 pt-2">
                  <p class="text-[11px] text-slate-500">
                    Tanyakan apa saja tentang hasil analisis ini. Peta di sebelah kanan akan otomatis menyesuaikan layer &amp; fokus wilayah.
                  </p>
                  <div class="flex flex-wrap gap-1.5">
                    <button
                      v-for="q in suggestedQuestions"
                      :key="q"
                      type="button"
                      @click="sendThreadQuestion(q)"
                      class="text-left text-[11px] px-2.5 py-1.5 rounded-xl bg-slate-50 hover:bg-blue-50 border border-slate-200 hover:border-blue-200 text-slate-700 transition cursor-pointer"
                    >
                      {{ q }}
                    </button>
                  </div>
                </div>

                <div
                  v-for="msg in threadMessages"
                  :key="msg.id"
                  :class="msg.role === 'user' ? 'ml-8 bg-[#0B63CE] text-white' : 'mr-4 bg-slate-50 border border-slate-200 text-slate-800'"
                  class="rounded-2xl px-3.5 py-2.5 space-y-2"
                >
                  <div class="whitespace-pre-line leading-relaxed">{{ msg.content }}</div>
                  <button
                    v-if="msg.role === 'assistant' && msg.map_action && (msg.map_action.theme || msg.map_action.highlight_group)"
                    type="button"
                    @click="applyMapAction(msg.map_action)"
                    class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-white border border-slate-200 text-[10px] font-bold text-[#0B63CE] hover:bg-blue-50 cursor-pointer"
                  >
                    <MapPin :size="11" />
                    <span>{{ msg.map_action.label || 'Sinkronkan ke Peta' }}</span>
                  </button>
                </div>

                <div v-if="chatLoading" class="mr-8 bg-slate-50 border border-slate-200 rounded-2xl px-3.5 py-2.5 text-[11px] text-slate-500">
                  Menganalisis data wilayah &amp; menyiapkan sinkronisasi peta...
                </div>
              </div>

              <form @submit.prevent="sendThreadQuestion()" class="p-3 border-t border-slate-100 flex gap-2 bg-white">
                <input
                  v-model="chatInput"
                  type="text"
                  placeholder="Tanya tren JLH, DPSI, WIUP, atau fokus wilayah..."
                  :disabled="chatLoading"
                  class="flex-1 text-xs border border-slate-200 rounded-xl px-3 py-2 bg-slate-50 focus:bg-white focus:outline-none focus:border-[#0B63CE]"
                />
                <button
                  type="submit"
                  :disabled="chatLoading || !chatInput.trim()"
                  class="px-3.5 py-2 rounded-xl bg-[#0B63CE] hover:bg-blue-700 text-white text-xs font-bold disabled:opacity-50 cursor-pointer inline-flex items-center gap-1"
                >
                  <Send :size="13" />
                </button>
              </form>
            </div>
          </template>
        </div>
      </div>

      <!-- RIGHT: Fixed Interactive Map -->
      <div class="w-full lg:w-[44%] h-[460px] lg:h-full relative bg-slate-200 shrink-0">
        <div ref="mapContainer" class="w-full h-full min-h-[460px]"></div>

        <!-- Top-Left Layer Switcher & Highlight Pill -->
        <div class="absolute top-3 left-3 z-10 flex flex-wrap items-center gap-2">
          <select
            v-model="mapTheme"
            @change="updateMapTheme"
            class="text-xs border border-slate-200 rounded-xl px-3 py-1.5 bg-white/95 backdrop-blur-xs shadow-md font-bold text-slate-800"
          >
            <option value="we">Wilayah Ekoregion (WE)</option>
            <option value="ue">Unit Ekoregion (UE)</option>
            <option value="sensitivity">Sensitivitas Ekosistem Rentan</option>
            <option value="zonasi">Zonasi Arahan (Z1–Z5)</option>
            <option value="dpsi_score">Diagnosis DPSI (Skor 0–4)</option>
            <option value="ijr">Indeks Jasa Pengaturan (IJR 2026)</option>
            <option value="ijr_2030">Proyeksi IJR 2030</option>
            <option value="delta_ijr">Tren IJR (2020–2026)</option>
            <option value="pop_density">Kepadatan Penduduk (jiwa/km²)</option>
            <option value="gapr">Kesenjangan Biofisik–Aktual (GAPR)</option>
            <option value="pga">PGA — Tata Aliran Air &amp; Banjir</option>
            <option value="pya">PYA — Penyedia Air Bersih</option>
            <option value="pku">PKU — Kualitas Udara</option>
            <option value="ppk">PPK — Penyimpan Karbon</option>
            <option value="phk">PHK — Habitat &amp; Kehati</option>
            <option value="pgn">PGN — Penyedia Pangan</option>
          </select>

          <span v-if="activeHighlight" class="px-2.5 py-1.5 rounded-xl bg-amber-100 border border-amber-300 text-amber-900 text-[11px] font-bold shadow-md">
            Fokus: {{ activeHighlight }}
            <button type="button" @click="clearHighlight" class="ml-1.5 underline cursor-pointer">Reset</button>
          </span>
        </div>

        <!-- Bottom-Left Floating Legend Card (GFW Style) -->
        <div class="absolute bottom-4 left-3 z-10 bg-white/95 backdrop-blur-xs rounded-xl shadow-lg border border-slate-200 p-3 max-w-[260px] text-[11px]">
          <div class="font-extrabold text-slate-800 mb-1.5">{{ activeMapLegendTitle }}</div>
          <div v-if="mapTheme === 'zonasi'" class="space-y-1">
            <div v-for="z in summary.zonasi_summary" :key="z.code" class="flex items-center gap-1.5">
              <span class="w-2.5 h-2.5 rounded-xs shrink-0" :style="{ backgroundColor: z.color }"></span>
              <span class="text-slate-700 truncate">{{ z.code }} — {{ z.name }}</span>
            </div>
          </div>
          <div v-else-if="mapTheme === 'dpsi_score'" class="space-y-1">
            <div v-for="d in summary.dpsi_summary" :key="d.score" class="flex items-center gap-1.5">
              <span class="w-2.5 h-2.5 rounded-xs shrink-0" :style="{ backgroundColor: d.color }"></span>
              <span class="text-slate-700">{{ d.label }}</span>
            </div>
          </div>
          <div v-else class="flex items-center gap-2">
            <span class="text-slate-500">Rendah</span>
            <div class="flex-1 h-2 rounded-full bg-gradient-to-r from-red-600 via-yellow-400 to-emerald-700"></div>
            <span class="text-slate-500">Tinggi</span>
          </div>
        </div>
      </div>
    </div>

    <!-- Native Modal Dialog (Modern Web Guidance: <dialog> + closedby="any") -->
    <dialog
      ref="configDialogRef"
      closedby="any"
      aria-labelledby="config-dialog-title"
      @pointerdown="onDialogPointerDown"
      @pointerup="onDialogPointerUp"
      class="mwg-dialog bg-white rounded-2xl shadow-2xl max-w-4xl w-[calc(100%-2rem)] max-h-[90vh] p-0 m-auto overflow-hidden border border-slate-200"
    >
      <div class="flex flex-col max-h-[90vh]">
        <div class="px-5 py-3.5 border-b border-slate-200 flex items-center justify-between">
          <div>
            <h1 id="config-dialog-title" class="text-sm font-extrabold text-slate-900">Konfigurasi Sumber Data Analisis &amp; Field Mapping</h1>
            <p class="text-[11px] text-slate-500">
              Folder data lokal: <code class="bg-slate-100 px-1.5 py-0.5 rounded">{{ scanData?.sources_dir }}</code>
            </p>
          </div>
          <button type="button" @click="closeConfigModal" autofocus aria-label="Tutup dialog" class="p-1.5 rounded-lg hover:bg-slate-100 text-slate-500 cursor-pointer">
            <X :size="18" />
          </button>
        </div>

        <div class="p-5 overflow-y-auto space-y-5 text-xs">
          <div v-for="slot in sourceSlots" :key="slot.key" class="border border-slate-200 rounded-xl p-3.5 space-y-2.5 bg-slate-50/50">
            <div class="flex flex-wrap items-center justify-between gap-2">
              <div>
                <div class="font-bold text-slate-800">{{ slot.title }}</div>
                <div class="text-[11px] text-slate-500">{{ slot.desc }}</div>
              </div>
              <button
                type="button"
                @click="inspectSlot(slot.key)"
                class="px-2.5 py-1 rounded-lg bg-white border border-slate-300 text-[11px] font-semibold hover:bg-slate-100"
              >
                Inspeksi Layer &amp; Kolom
              </button>
            </div>

            <div class="grid grid-cols-1 sm:grid-cols-2 gap-2">
              <select
                :value="sourceSelectionValue(slot.key)"
                @change="onSelectSource(slot.key, $event.target.value)"
                class="border border-slate-200 rounded-lg px-2.5 py-1.5 bg-white text-xs"
              >
                <option value="">-- Belum dipilih --</option>
                <optgroup label="File Lokal (analysis_sources)">
                  <option v-for="f in scanData?.local_files || []" :key="f.path" :value="`local::${f.path}`">
                    [{{ f.category }}] {{ f.name }} ({{ f.size_mb }} MB)
                  </option>
                </optgroup>
                <optgroup label="Dataset SDI Tersimpan">
                  <option v-for="s in scanData?.sdi_datasets || []" :key="s.id" :value="`sdi::${s.id}`">
                    [SDI] {{ s.name }} ({{ s.data_type }})
                  </option>
                </optgroup>
              </select>

              <select
                v-if="inspected[slot.key]?.layers?.length"
                v-model="draftConfig.sources[slot.key].layer"
                @change="inspectSlot(slot.key)"
                class="border border-slate-200 rounded-lg px-2.5 py-1.5 bg-white text-xs"
              >
                <option v-for="lyr in inspected[slot.key].layers" :key="lyr" :value="lyr">
                  Layer: {{ lyr }}
                </option>
              </select>
            </div>

            <div v-if="slot.fields && inspected[slot.key]?.fields?.length" class="grid grid-cols-2 sm:grid-cols-3 gap-2 pt-1">
              <div v-for="fm in slot.fields" :key="fm.key">
                <label class="block text-[10px] font-semibold text-slate-600 mb-0.5">{{ fm.label }}</label>
                <select
                  v-model="draftConfig.field_mappings[slot.key][fm.key]"
                  class="w-full border border-slate-200 rounded-lg px-2 py-1 bg-white text-[11px]"
                >
                  <option value="">-- Pilih kolom --</option>
                  <option v-for="col in inspected[slot.key].fields" :key="col" :value="col">{{ col }}</option>
                </select>
              </div>
            </div>
          </div>
        </div>

        <div class="px-5 py-3 border-t border-slate-200 flex items-center justify-between bg-slate-50">
          <span class="text-[11px] text-slate-500">{{ configStatusMsg }}</span>
          <div class="flex gap-2">
            <button type="button" @click="closeConfigModal" class="px-4 py-1.5 rounded-lg border border-slate-300 bg-white text-xs font-semibold text-slate-700 cursor-pointer">
              Tutup
            </button>
            <button type="button" @click="saveConfig" :disabled="savingConfig" class="px-4 py-1.5 rounded-lg bg-[#0B63CE] text-white text-xs font-semibold hover:bg-blue-700 disabled:opacity-50 cursor-pointer">
              {{ savingConfig ? 'Menyimpan...' : 'Simpan Konfigurasi' }}
            </button>
          </div>
        </div>
      </div>
    </dialog>
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import * as maplibregl from 'maplibre-gl'
import 'maplibre-gl/dist/maplibre-gl.css'
import maplibreWorkerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?url'
import {
  AlertTriangle,
  ArrowLeft,
  BookOpen,
  ChevronLeft,
  ChevronRight,
  Compass,
  Download,
  Info,
  Layers,
  LayoutDashboard,
  Leaf,
  MapPin,
  Presentation,
  Send,
  Settings,
  ShieldCheck,
  Sparkles,
  Trees,
  TrendingUp,
  Users,
  X,
} from 'lucide-vue-next'
import api from '../services/api'

if (typeof maplibregl.setWorkerUrl === 'function') {
  maplibregl.setWorkerUrl(maplibreWorkerUrl)
}

const route = useRoute()
const router = useRouter()
const apiBase = api.getBaseUrl()

const loading = ref(true)
const jobsList = ref([])
const activeJob = ref(null)
const jobGeojson = ref(null)
const mapTheme = ref('we')
const aggSearch = ref('')
const activeTab = ref('ekologis')
const viewMode = ref('dashboard')
const slideIdx = ref(0)
const ecoNarrativeLoading = ref(false)

const presentationSlides = [
  { id: 'cover', title: 'Sampul & Cakupan Wilayah', mapTheme: 'we' },
  { id: 'structure', title: 'Struktur Ekologis & Ekosistem Rentan', mapTheme: 'ue' },
  { id: 'pl', title: 'Penutupan Lahan dalam WE', mapTheme: 'we' },
  { id: 'jlh', title: '6 Jasa Lingkungan & Zonasi Z1–Z5', mapTheme: 'zonasi' },
  { id: 'dynamics', title: 'Dinamika 2020–2030, Penduduk & WIUP', mapTheme: 'dpsi_score' },
  { id: 'advanced', title: 'Analisis Lanjutan & Rekomendasi', mapTheme: 'zonasi' },
]

function setViewMode(mode) {
  viewMode.value = mode
  if (mode === 'presentasi') {
    goToSlide(slideIdx.value)
  }
}

function goToSlide(idx) {
  const clamped = Math.max(0, Math.min(presentationSlides.length - 1, idx))
  slideIdx.value = clamped
  const th = presentationSlides[clamped]?.mapTheme
  if (th) setMapTheme(th)
}

function onPresentationKeydown(e) {
  if (viewMode.value !== 'presentasi') return
  const tag = (e.target?.tagName || '').toLowerCase()
  if (tag === 'input' || tag === 'textarea' || tag === 'select') return
  if (e.key === 'ArrowRight') goToSlide(slideIdx.value + 1)
  else if (e.key === 'ArrowLeft') goToSlide(slideIdx.value - 1)
}

const dashboardTabs = [
  { id: 'ekologis', label: '1. Karakteristik Ekologis' },
  { id: 'summary', label: 'Ringkasan JLH' },
  { id: 'jlh', label: '2. Jasa Lingkungan' },
  { id: 'zonasi', label: 'Zonasi & GAPR' },
  { id: 'dynamics', label: 'Dinamika & Penduduk' },
  { id: 'wiup', label: 'DPSI & WIUP' },
  { id: 'ai', label: 'Asisten AI' },
]

const mapContainer = ref(null)
let mapInstance = null

const threadMessages = ref([])
const chatInput = ref('')
const chatLoading = ref(false)
const threadScrollEl = ref(null)
const activeHighlight = ref('')

const suggestedQuestions = [
  'Wilayah mana yang paling perlu prioritas pengendalian DPSI?',
  'Bagaimana tren IJR 2020–2026 dan proyeksi 2030?',
  'Berapa luas WIUP yang tumpang susun dengan Zona Z1/Z2?',
  'Apa rekomendasi utama pengelolaan ruang berdasarkan hasil ini?',
]

const configDialogRef = ref(null)
let dialogPressedOutside = false
const scanData = ref(null)
const draftConfig = ref(null)
const inspected = ref({})
const savingConfig = ref(false)
const configStatusMsg = ref('')

const jlhItems = [
  { key: 'pga', short: 'PGA', label: 'Tata Aliran Air & Banjir', color: '#0284c7' },
  { key: 'pya', short: 'PYA', label: 'Penyedia Air Bersih', color: '#0ea5e9' },
  { key: 'pku', short: 'PKU', label: 'Kualitas Udara', color: '#10b981' },
  { key: 'ppk', short: 'PPK', label: 'Penyimpan Karbon', color: '#15803d' },
  { key: 'phk', short: 'PHK', label: 'Habitat & Kehati', color: '#84cc16' },
  { key: 'pgn', short: 'PGN', label: 'Penyedia Pangan', color: '#eab308' },
]

const sourceSlots = [
  {
    key: 'ue',
    title: 'Unit Ekoregion (UE)',
    desc: 'File .gdb / .shp / .gpkg seluruh Indonesia.',
    fields: [
      { key: 'we_field', label: 'Kolom WE' },
      { key: 'ue_field', label: 'Kolom UE' },
      { key: 'kba_field', label: 'Kolom KBA' },
      { key: 'kva_field', label: 'Kolom KVA' },
      { key: 'ekosis_field', label: 'Sistem Ekologis' },
    ],
  },
  {
    key: 'batas_admin',
    title: 'Batas Administrasi',
    desc: 'Provinsi / Kabupaten / Desa.',
    fields: [
      { key: 'prov_field', label: 'Kolom Provinsi' },
      { key: 'kab_field', label: 'Kolom Kab/Kota' },
      { key: 'desa_field', label: 'Kolom Desa' },
    ],
  },
  {
    key: 'batas_we',
    title: 'Batas Wilayah Ekoregion (WE)',
    desc: 'Shapefile/GDB Batas WE.',
    fields: [
      { key: 'we_field', label: 'Kolom Kode WE' },
      { key: 'we_name_field', label: 'Kolom Nama WE' },
    ],
  },
  {
    key: 'batas_das',
    title: 'Batas Daerah Aliran Sungai (DAS)',
    desc: 'Shapefile Batas DAS.',
    fields: [
      { key: 'das_field', label: 'Kolom Kode DAS' },
      { key: 'das_name_field', label: 'Kolom Nama DAS' },
    ],
  },
  { key: 'pl_cog', title: 'Penutupan Lahan (COG GeoTIFF)', desc: 'Raster COG Penutupan Lahan.', fields: null },
  { key: 'penduduk', title: 'Penduduk WorldPop', desc: 'Raster WorldPop 100 m.', fields: null },
  { key: 'wiup', title: 'WIUP Pertambangan', desc: 'Shapefile WIUP ESDM.', fields: null },
]

const summary = computed(() => activeJob.value?.summary || null)
const ecoProfile = computed(() => summary.value?.ecological_profile || null)
const ecoNarrative = computed(() => summary.value?.ecological_narrative || null)

const wePalette = ['#0B63CE', '#10B981', '#F59E0B', '#8B5CF6', '#EC4899', '#06B6D4', '#EF4444', '#14B8A6']
const plPalette = ['#15803d', '#84cc16', '#eab308', '#0ea5e9', '#a855f7', '#f97316', '#94a3b8', '#ef4444']

function buildDonutSlices(items, radius, paletteOrGetter) {
  const circ = 2 * Math.PI * radius
  let acc = 0
  return (items || []).map((item, idx) => {
    const pct = Math.max(0, Number(item.pct || 0))
    const dash = (pct / 100) * circ
    const slice = {
      label: item.label || item.nama_we || item.code,
      color: typeof paletteOrGetter === 'function' ? paletteOrGetter(item, idx) : paletteOrGetter[idx % paletteOrGetter.length],
      dash,
      gap: Math.max(0, circ - dash),
      offset: -acc,
    }
    acc += dash
    return slice
  })
}

const weDonutSlices = computed(() => buildDonutSlices(ecoProfile.value?.we_breakdown || [], 52, wePalette))
const zonasiDonutSlices = computed(() => buildDonutSlices(summary.value?.zonasi_summary || [], 48, (z) => z.color))

const ijrTrendNodes = computed(() => {
  const dyn = summary.value?.jlh_dynamics || {}
  const pts = [
    { year: '2020', val: dyn.ijr_2020 ?? dyn.ijr_2026 ?? 3.0, x: 70 },
    { year: '2026', val: dyn.ijr_2026 ?? 3.0, x: 185 },
    { year: '2030', val: dyn.ijr_2030 ?? dyn.ijr_2026 ?? 3.0, x: 300 },
  ]
  return pts.map((p) => {
    const v = Math.min(5, Math.max(1, Number(p.val || 3)))
    const y = Number((86 - ((v - 1) / 4) * 64).toFixed(1))
    return { ...p, val: Number(v.toFixed(2)), y }
  })
})

const ijrTrendLine = computed(() => ijrTrendNodes.value.map((p) => `${p.x},${p.y}`).join(' '))
const ijrTrendArea = computed(() => {
  const n = ijrTrendNodes.value
  if (!n.length) return ''
  return `${n[0].x},86 ${n.map((p) => `${p.x},${p.y}`).join(' ')} ${n[n.length - 1].x},86`
})

function radarVertex(idx, val, maxR = 64) {
  const angle = (Math.PI * 2 * idx) / 6 - Math.PI / 2
  const r = (Math.min(5, Math.max(0, Number(val || 0))) / 5) * maxR
  return {
    x: Number((100 + Math.cos(angle) * r).toFixed(1)),
    y: Number((92 + Math.sin(angle) * r).toFixed(1)),
  }
}

function radarLabelPos(idx) {
  const angle = (Math.PI * 2 * idx) / 6 - Math.PI / 2
  return {
    x: Number((100 + Math.cos(angle) * 78).toFixed(1)),
    y: Number((95 + Math.sin(angle) * 78).toFixed(1)),
  }
}

function radarRingPoints(ringVal) {
  return jlhItems.map((_, idx) => {
    const p = radarVertex(idx, ringVal)
    return `${p.x},${p.y}`
  }).join(' ')
}

const jlhRadarPolygon = computed(() => {
  const m = summary.value?.mean_jlh || {}
  return jlhItems.map((ax, idx) => {
    const p = radarVertex(idx, m[ax.key] || 0)
    return `${p.x},${p.y}`
  }).join(' ')
})

const dominantZona = computed(() => {
  const zs = summary.value?.zonasi_summary || []
  if (!zs.length) return null
  return [...zs].sort((a, b) => b.area_ha - a.area_ha)[0]
})

const topJlh = computed(() => {
  const m = summary.value?.mean_jlh
  if (!m) return null
  return jlhItems
    .map((x) => ({ ...x, score: m[x.key] || 0 }))
    .sort((a, b) => b.score - a.score)[0]
})

const aggTitle = computed(() => {
  const lvl = activeJob.value?.aggregation_level
  if (lvl === 'kabupaten') return 'Per Kabupaten/Kota'
  if (lvl === 'desa') return 'Per Desa/Kelurahan'
  return 'Per Unit Ekoregion'
})

const activeMapLegendTitle = computed(() => {
  const labels = {
    zonasi: 'Zonasi Arahan (Z1–Z5)',
    dpsi_score: 'Diagnosis DPSI (0–4)',
    ijr: 'Indeks Jasa Pengaturan (IJR)',
    ijr_2030: 'Proyeksi IJR 2030',
    delta_ijr: 'Tren IJR (2020–2026)',
    pop_density: 'Kepadatan Penduduk (jiwa/km²)',
    gapr: 'Kesenjangan Biofisik–Aktual',
  }
  return labels[mapTheme.value] || mapTheme.value.toUpperCase()
})

const filteredAggregations = computed(() => {
  const rows = summary.value?.aggregations || []
  const q = aggSearch.value.trim().toLowerCase()
  if (!q) return rows
  return rows.filter((r) => String(r.name).toLowerCase().includes(q))
})

function formatNum(v) {
  if (v === null || v === undefined) return '0'
  return Number(v).toLocaleString('id-ID', { maximumFractionDigits: 2 })
}

const PL_ID_LABELS = {
  '1': 'Tubuh Air',
  '2': 'Hutan Alami',
  '4': 'Vegetasi Tergenang / Rawa',
  '5': 'Pertanian / Tanaman Pangan',
  '7': 'Area Terbangun / Pengembangan',
  '8': 'Lahan Terbuka',
  '11': 'Padang Rumput / Semak',
  '12': 'Perkebunan',
  '13': 'Pepohonan Lainnya',
  '14': 'Jalan',
  '15': 'Bangunan',
}

function formatPlLabel(pl) {
  if (!pl) return '-'
  const code = String(pl.code || '').trim()
  if (PL_ID_LABELS[code]) return PL_ID_LABELS[code]
  return pl.label || `Kelas ${code}`
}

function spearmanCellStyle(val) {
  if (val >= 0.6) return { backgroundColor: '#dcfce7', color: '#166534' }
  if (val >= 0.2) return { backgroundColor: '#f0fdf4', color: '#15803d' }
  if (val <= -0.4) return { backgroundColor: '#fee2e2', color: '#991b1b' }
  if (val <= -0.15) return { backgroundColor: '#fef2f2', color: '#b91c1c' }
  return { backgroundColor: '#f8fafc', color: '#475569' }
}

function switchTab(id, event) {
  activeTab.value = id
  event?.currentTarget?.scrollIntoView?.({ block: 'nearest', inline: 'nearest', container: 'nearest' })
  if (id === 'ekologis') setMapTheme('we')
  else if (id === 'jlh') setMapTheme('ijr')
  else if (id === 'zonasi') setMapTheme('zonasi')
  else if (id === 'dynamics') setMapTheme('delta_ijr')
  else if (id === 'wiup') setMapTheme('dpsi_score')
}

async function generateEcoNarrative(force = false) {
  if (!activeJob.value || ecoNarrativeLoading.value) return
  ecoNarrativeLoading.value = true
  try {
    const res = await api.post(`/analysis/jobs/${activeJob.value.id}/ecological-narrative`, null, {
      params: { force },
    })
    if (activeJob.value?.summary) {
      activeJob.value.summary.ecological_narrative = res.data
    }
  } finally {
    ecoNarrativeLoading.value = false
  }
}

function setMapTheme(theme) {
  mapTheme.value = theme
  updateMapTheme()
}

function focusRegion(name) {
  if (!name || !jobGeojson.value || !mapInstance) return
  activeHighlight.value = name
  if (mapInstance.getLayer('analysis-highlight')) {
    mapInstance.setFilter('analysis-highlight', ['==', ['get', 'agg_group'], name])
  }
  const feats = (jobGeojson.value.features || []).filter((f) => f.properties?.agg_group === name)
  if (!feats.length) return
  let minx = 180, miny = 90, maxx = -180, maxy = -90
  const walk = (coords) => {
    if (typeof coords[0] === 'number') {
      minx = Math.min(minx, coords[0]); maxx = Math.max(maxx, coords[0])
      miny = Math.min(miny, coords[1]); maxy = Math.max(maxy, coords[1])
    } else {
      coords.forEach(walk)
    }
  }
  feats.forEach((f) => f.geometry?.coordinates && walk(f.geometry.coordinates))
  if (minx < maxx && miny < maxy) {
    mapInstance.fitBounds([[minx, miny], [maxx, maxy]], { padding: 36, duration: 600 })
  }
}

async function fetchJobsAndLoad() {
  loading.value = true
  try {
    const res = await api.get('/analysis/jobs')
    jobsList.value = (res.data || []).filter((j) => j.status === 'completed')
    const paramId = route.params.jobId ? Number(route.params.jobId) : jobsList.value[0]?.id
    if (paramId) {
      await loadJob(paramId)
    } else {
      activeJob.value = null
    }
  } finally {
    loading.value = false
    await nextTick()
    if (activeJob.value && jobGeojson.value) {
      renderMap()
    }
  }
}

async function loadJob(jobId) {
  const [jRes, gRes, tRes] = await Promise.all([
    api.get(`/analysis/jobs/${jobId}`),
    api.get(`/analysis/jobs/${jobId}/geojson`),
    api.get(`/analysis/jobs/${jobId}/thread`).catch(() => ({ data: [] })),
  ])
  activeJob.value = jRes.data
  jobGeojson.value = gRes.data
  threadMessages.value = tRes.data || []
  activeHighlight.value = ''
  await nextTick()
  if (!loading.value) {
    renderMap()
  }
}

async function sendThreadQuestion(preset) {
  const q = (preset || chatInput.value || '').trim()
  if (!q || !activeJob.value || chatLoading.value) return
  if (!preset) chatInput.value = ''
  chatLoading.value = true
  try {
    const res = await api.post(`/analysis/jobs/${activeJob.value.id}/chat`, { question: q })
    threadMessages.value.push(res.data.user_message, res.data.assistant_message)
    if (res.data.assistant_message?.map_action) {
      applyMapAction(res.data.assistant_message.map_action)
    }
    await nextTick()
    if (threadScrollEl.value) {
      threadScrollEl.value.scrollTop = threadScrollEl.value.scrollHeight
    }
  } finally {
    chatLoading.value = false
  }
}

async function clearThread() {
  if (!activeJob.value) return
  await api.delete(`/analysis/jobs/${activeJob.value.id}/thread`)
  threadMessages.value = []
  clearHighlight()
}

function applyMapAction(action) {
  if (!action) return
  if (action.theme) {
    mapTheme.value = action.theme
    updateMapTheme()
  }
  if (action.highlight_group && mapInstance && mapInstance.getLayer('analysis-highlight')) {
    activeHighlight.value = action.highlight_group
    mapInstance.setFilter('analysis-highlight', ['==', ['get', 'agg_group'], action.highlight_group])
  }
  if (action.zoom_bounds && action.zoom_bounds.length === 4 && mapInstance) {
    const b = action.zoom_bounds
    mapInstance.fitBounds([[b[0], b[1]], [b[2], b[3]]], { padding: 36, duration: 700 })
  }
}

function clearHighlight() {
  activeHighlight.value = ''
  if (mapInstance && mapInstance.getLayer('analysis-highlight')) {
    mapInstance.setFilter('analysis-highlight', ['==', ['get', 'agg_group'], '__none__'])
  }
  const b = summary.value?.bounds
  if (b && b.length === 4 && mapInstance) {
    mapInstance.fitBounds([[b[0], b[1]], [b[2], b[3]]], { padding: 28, duration: 500 })
  }
}

function selectJob(id) {
  if (!id) return
  router.push(`/analisis/${id}`)
  loadJob(Number(id))
}

function getFillPaint(theme) {
  if (theme === 'we') {
    const palette = ['#0B63CE', '#0E4D3A', '#0284c7', '#16a34a', '#d97706', '#7c3aed', '#db2777', '#0f766e']
    const wes = (ecoProfile.value?.we_breakdown || []).map((w) => w.nama_we)
    if (!wes.length) return '#0B63CE'
    const expr = ['match', ['get', 'we']]
    wes.forEach((w, i) => {
      expr.push(w, palette[i % palette.length])
    })
    expr.push('#64748b')
    return expr
  }
  if (theme === 'ue') {
    const palette = ['#1d4ed8', '#15803d', '#0369a1', '#b45309', '#6d28d9', '#be185d', '#0f766e', '#4d7c0f', '#0284c7', '#ca8a04']
    const ues = (ecoProfile.value?.ue_breakdown || []).slice(0, 12).map((u) => u.unit_label)
    if (!ues.length) return '#0E4D3A'
    const expr = ['match', ['get', 'unit_label']]
    ues.forEach((u, i) => {
      expr.push(u, palette[i % palette.length])
    })
    expr.push('#94a3b8')
    return expr
  }
  if (theme === 'sensitivity') {
    return ['match', ['get', 'sensitivity_level'], 'Tinggi (Rentan)', '#dc2626', 'Sedang', '#f59e0b', '#22c55e']
  }
  if (theme === 'zonasi') return ['coalesce', ['get', 'zonasi_color'], '#94a3b8']
  if (theme === 'dpsi_score') return ['coalesce', ['get', 'dpsi_color'], '#94a3b8']
  if (theme === 'delta_ijr') {
    return ['interpolate', ['linear'], ['coalesce', ['get', 'delta_ijr'], 0], -0.4, '#dc2626', 0, '#fef08a', 0.4, '#15803d']
  }
  if (theme === 'pop_density') {
    return ['interpolate', ['linear'], ['coalesce', ['get', 'pop_density'], 0], 0, '#f8fafc', 25, '#fde68a', 100, '#f97316', 300, '#dc2626']
  }
  if (theme === 'gapr') {
    return ['interpolate', ['linear'], ['coalesce', ['get', 'gapr'], 0], -1.5, '#15803d', 0, '#fef08a', 1.5, '#dc2626']
  }
  return ['interpolate', ['linear'], ['coalesce', ['get', theme], 3], 1.5, '#dc2626', 2.6, '#facc15', 3.4, '#4ade80', 4.5, '#15803d']
}

function renderMap() {
  if (!mapContainer.value || !jobGeojson.value) return
  if (mapInstance) {
    mapInstance.remove()
    mapInstance = null
  }
  mapInstance = new maplibregl.Map({
    container: mapContainer.value,
    style: {
      version: 8,
      sources: {
        'esri-light-base': {
          type: 'raster',
          tiles: ['https://services.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}'],
          tileSize: 256,
        },
        'esri-light-ref': {
          type: 'raster',
          tiles: ['https://services.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Reference/MapServer/tile/{z}/{y}/{x}'],
          tileSize: 256,
        },
      },
      layers: [
        { id: 'esri-light-base', type: 'raster', source: 'esri-light-base' },
        { id: 'esri-light-ref', type: 'raster', source: 'esri-light-ref' },
      ],
    },
    center: [113.9, -0.5],
    zoom: 5,
  })
  mapInstance.addControl(new maplibregl.NavigationControl(), 'top-right')
  mapInstance.on('load', () => {
    mapInstance.addSource('analysis-result', { type: 'geojson', data: jobGeojson.value })
    mapInstance.addLayer({
      id: 'analysis-fill',
      type: 'fill',
      source: 'analysis-result',
      paint: { 'fill-color': getFillPaint(mapTheme.value), 'fill-opacity': 0.78 },
    })
    mapInstance.addLayer({
      id: 'analysis-line',
      type: 'line',
      source: 'analysis-result',
      paint: { 'line-color': '#0f172a', 'line-width': 0.5, 'line-opacity': 0.4 },
    })
    mapInstance.addLayer({
      id: 'analysis-highlight',
      type: 'line',
      source: 'analysis-result',
      filter: ['==', ['get', 'agg_group'], '__none__'],
      paint: { 'line-color': '#f59e0b', 'line-width': 3 },
    })
    const b = summary.value?.bounds
    if (b && b.length === 4) {
      mapInstance.fitBounds([[b[0], b[1]], [b[2], b[3]]], { padding: 28, duration: 400 })
    }
    mapInstance.on('click', 'analysis-fill', (e) => {
      const p = e.features?.[0]?.properties
      if (!p) return
      new maplibregl.Popup()
        .setLngLat(e.lngLat)
        .setHTML(`
          <div style="font-size:12px;line-height:1.4">
            <strong>${p.agg_group || p.unit_label}</strong><br/>
            Luas: ${Number(p.area_ha).toLocaleString('id-ID')} ha<br/>
            Zonasi: <strong>${p.zonasi}</strong> (${p.zonasi_label})<br/>
            IJR: <strong>${p.ijr}</strong> | PGN: ${p.pgn} | DPSI: ${p.dpsi_score}/4
          </div>
        `)
        .addTo(mapInstance)
    })
  })
}

function updateMapTheme() {
  if (!mapInstance || !mapInstance.getLayer('analysis-fill')) return
  mapInstance.setPaintProperty('analysis-fill', 'fill-color', getFillPaint(mapTheme.value))
}

async function openConfigModal() {
  configStatusMsg.value = ''
  configDialogRef.value?.showModal()
  const res = await api.get('/analysis/sources/scan')
  scanData.value = res.data
  draftConfig.value = JSON.parse(JSON.stringify(res.data.config))
}

function closeConfigModal() {
  configDialogRef.value?.close()
}

function isPointerOutsideDialog(e, dialog) {
  const r = dialog.getBoundingClientRect()
  return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom
}

function onDialogPointerDown(e) {
  if ('closedBy' in HTMLDialogElement.prototype) return
  dialogPressedOutside = isPointerOutsideDialog(e, configDialogRef.value)
}

function onDialogPointerUp(e) {
  if ('closedBy' in HTMLDialogElement.prototype) return
  if (dialogPressedOutside && isPointerOutsideDialog(e, configDialogRef.value)) {
    closeConfigModal()
  }
}

function sourceSelectionValue(key) {
  const s = draftConfig.value?.sources?.[key]
  if (!s) return ''
  if (s.type === 'sdi' && s.sdi_id) return `sdi::${s.sdi_id}`
  if (s.type === 'local' && s.path) return `local::${s.path}`
  return ''
}

function onSelectSource(key, val) {
  if (!val) {
    draftConfig.value.sources[key] = null
    return
  }
  const [type, refVal] = val.split('::')
  draftConfig.value.sources[key] = type === 'sdi'
    ? { type: 'sdi', sdi_id: Number(refVal), layer: null }
    : { type: 'local', path: refVal, layer: null }
  inspectSlot(key)
}

async function inspectSlot(key) {
  const spec = draftConfig.value?.sources?.[key]
  if (!spec) return
  try {
    const res = await api.post('/analysis/sources/inspect', spec)
    inspected.value[key] = res.data
    if (res.data.selected_layer && !spec.layer) spec.layer = res.data.selected_layer
  } catch (e) {
    configStatusMsg.value = `Gagal inspeksi ${key}: ${e?.response?.data?.detail || e.message}`
  }
}

async function saveConfig() {
  savingConfig.value = true
  configStatusMsg.value = ''
  try {
    await api.put('/analysis/sources/config', draftConfig.value)
    configStatusMsg.value = 'Konfigurasi tersimpan.'
    setTimeout(() => { closeConfigModal() }, 500)
  } catch (e) {
    configStatusMsg.value = `Gagal menyimpan: ${e?.response?.data?.detail || e.message}`
  } finally {
    savingConfig.value = false
  }
}

onMounted(() => {
  fetchJobsAndLoad()
  window.addEventListener('keydown', onPresentationKeydown)
})

onBeforeUnmount(() => {
  window.removeEventListener('keydown', onPresentationKeydown)
  if (mapInstance) mapInstance.remove()
})
</script>

<style scoped>
/* Larger, comfortable typography across dashboard cards & tabs */
.mwg-tab {
  font-size: 0.78rem;
  scroll-snap-align: start;
}
.dashboard-readable .text-\[10px\] {
  font-size: 0.78rem;
  line-height: 1.15rem;
}
.dashboard-readable .text-\[11px\] {
  font-size: 0.84rem;
  line-height: 1.25rem;
}
.dashboard-readable .text-xs {
  font-size: 0.9rem;
  line-height: 1.35rem;
}
.dashboard-readable .text-sm {
  font-size: 0.98rem;
  line-height: 1.5rem;
}
.dashboard-readable .text-base {
  font-size: 1.12rem;
  line-height: 1.6rem;
}
.dashboard-readable .text-lg {
  font-size: 1.32rem;
  line-height: 1.75rem;
}

/* Tabs: non-color indicator via border on pseudo-element + proximity scroll snap */
.mwg-tablist {
  scroll-snap-type: inline proximity;
  scrollbar-width: none;
}
.mwg-tablist::-webkit-scrollbar {
  display: none;
}
.mwg-tab[aria-selected="true"]::after {
  content: "";
  position: absolute;
  inset: auto 0 0;
  border-block-end: 3px solid #0B63CE;
}

/* Responsive Tables: container query + sticky column/row headers */
.mwg-table-wrap {
  overflow: auto;
  max-inline-size: 100%;
  max-block-size: min(300px, 55vh);
  container-type: inline-size;
}
.mwg-table {
  border-collapse: separate;
  border-spacing: 0;
}
.mwg-table thead {
  position: sticky;
  inset-block-start: 0;
  z-index: 2;
}
.mwg-table tbody th {
  position: sticky;
  inset-inline-start: 0;
  z-index: 1;
}

@container (width < 480px) {
  .mwg-table, .mwg-table thead, .mwg-table tbody, .mwg-table tr, .mwg-table th, .mwg-table td {
    display: block;
    text-align: left;
  }
  .mwg-table thead {
    display: none;
  }
  .mwg-table tbody tr {
    margin-block-end: 0.75rem;
    border: 1px solid #e2e8f0;
    border-radius: 0.75rem;
    overflow: hidden;
  }
  .mwg-table tbody th {
    position: static;
    background: #f8fafc;
    font-weight: 700;
  }
  .mwg-table-ue td:nth-child(2)::before { content: "Luas (ha): "; font-weight: 600; color: #64748b; }
  .mwg-table-ue td:nth-child(3)::before { content: "Porsi: "; font-weight: 600; color: #64748b; }
  .mwg-table-ue td:nth-child(4)::before { content: "Sensitivitas: "; font-weight: 600; color: #64748b; }
  .mwg-table-agg td:nth-child(2)::before { content: "Luas (ha): "; font-weight: 600; color: #64748b; }
  .mwg-table-agg td:nth-child(3)::before { content: "Porsi: "; font-weight: 600; color: #64748b; }
  .mwg-table-agg td:nth-child(4)::before { content: "IJR: "; font-weight: 600; color: #64748b; }
  .mwg-table-agg td:nth-child(5)::before { content: "PGN: "; font-weight: 600; color: #64748b; }
  .mwg-table-agg td:nth-child(6)::before { content: "GAPR: "; font-weight: 600; color: #64748b; }
  .mwg-table-agg td:nth-child(7)::before { content: "Zona: "; font-weight: 600; color: #64748b; }
}

/* Native <dialog>: contain scroll within modal & backdrop */
dialog.mwg-dialog:modal {
  overscroll-behavior: contain;
}
dialog.mwg-dialog::backdrop {
  overflow: hidden;
  overscroll-behavior: contain;
  background: rgb(15 23 42 / 0.5);
  backdrop-filter: blur(4px);
}
</style>
