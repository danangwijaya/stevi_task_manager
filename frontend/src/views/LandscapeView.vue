<template>
  <div ref="rootEl" class="landscape-page flex flex-col h-[calc(100vh-61px)] bg-slate-100 select-none">
    <!-- ENTERPRISE TOP SUB-TOOLBAR -->
    <div class="bg-white border-b border-slate-200 px-3 lg:px-5 py-1.5 flex flex-wrap items-center gap-2 z-30 shrink-0 shadow-2xs">
      <!-- Mode Tabs -->
      <div class="flex items-center bg-slate-100 p-0.5 rounded-full border border-slate-200 text-xs font-bold">
        <button
          v-for="t in tabs"
          :key="t.id"
          @click="activeTab = t.id"
          class="px-3 py-1.5 rounded-full transition-all flex items-center gap-1.5 cursor-pointer"
          :class="activeTab === t.id ? 'bg-[#0B63CE] text-white shadow-xs' : 'text-slate-600 hover:text-slate-900'"
        >
          <component :is="t.icon" :size="13" />
          <span>{{ t.label }}</span>
        </button>
      </div>

      <!-- WebGIS Enterprise Tools -->
      <div v-if="activeTab === 'webgis'" class="flex items-center gap-1 flex-wrap text-xs font-semibold text-slate-600">
        <button
          v-if="!isSplitActive"
          @click="showCatalog = !showCatalog"
          class="px-2.5 py-1.5 rounded-lg hover:bg-slate-100 flex items-center gap-1.5 cursor-pointer transition-colors"
          :class="showCatalog ? 'bg-blue-50 text-[#0B63CE]' : ''"
        >
          <Layers :size="14" />
          <span class="hidden sm:inline">Katalog Data</span>
        </button>

        <button
          v-if="!isSplitActive"
          @click="openSplitModal"
          class="px-2.5 py-1.5 rounded-lg hover:bg-slate-100 flex items-center gap-1.5 cursor-pointer transition-colors"
        >
          <LayoutGrid :size="14" />
          <span class="hidden sm:inline">Split Screen</span>
        </button>
        <button
          v-else
          @click="exitSplitScreen"
          class="px-2.5 py-1.5 rounded-lg bg-rose-50 text-rose-700 hover:bg-rose-100 font-bold flex items-center gap-1.5 cursor-pointer transition-colors"
        >
          <X :size="14" />
          <span>Keluar Split Screen</span>
        </button>

        <button
          @click="identifyMode = !identifyMode"
          class="px-2.5 py-1.5 rounded-lg hover:bg-slate-100 flex items-center gap-1.5 cursor-pointer transition-colors border-l border-slate-200 pl-2 ml-1"
          :class="identifyMode ? 'bg-emerald-50 text-emerald-700 font-bold' : ''"
          title="Klik peta untuk query WFS atribut fitur"
        >
          <MousePointerClick :size="14" />
          <span class="hidden lg:inline">Identify WFS: {{ identifyMode ? 'Aktif' : 'Off' }}</span>
        </button>

        <!-- <button
          @click="showTokenModal = !showTokenModal"
          class="px-2 py-1.5 rounded-lg hover:bg-slate-100 flex items-center gap-1 cursor-pointer transition-colors"
          :class="showTokenModal ? 'bg-amber-50 text-amber-700' : ''"
          title="Pengaturan ASA Token WFS"
        >
          <KeyRound :size="14" />
        </button> -->
      </div>

      <!-- Right Controls: 2D/3D Switch & Fullscreen -->
      <div v-if="activeTab === 'webgis'" class="ml-auto flex items-center gap-2">
        <!-- 2D / 3D Switch -->
        <div
          v-if="!isSplitActive"
          class="flex items-center bg-slate-100 p-0.5 rounded-xl border border-slate-200 text-xs font-extrabold"
          title="Switch Mode 2D / 3D Terrain"
        >
          <button
            @click="setViewMode('2d')"
            class="px-2.5 py-1 rounded-lg transition-all cursor-pointer"
            :class="viewMode === '2d' ? 'bg-white text-[#0B63CE] shadow-2xs' : 'text-slate-500 hover:text-slate-800'"
          >
            2D
          </button>
          <button
            @click="setViewMode('3d')"
            class="px-2.5 py-1 rounded-lg transition-all cursor-pointer flex items-center gap-1"
            :class="viewMode === '3d' ? 'bg-[#0E4D3A] text-white shadow-2xs' : 'text-slate-500 hover:text-slate-800'"
          >
            <Box :size="12" />
            <span>3D</span>
          </button>
        </div>

        <button
          @click="toggleFullscreen"
          class="p-1.5 rounded-lg border border-slate-200 text-slate-600 hover:bg-slate-100 cursor-pointer hidden sm:flex"
          title="Layar Penuh"
        >
          <Maximize2 :size="14" />
        </button>
      </div>
    </div>

    <!-- TAB 1: WEBGIS -->
    <div v-show="activeTab === 'webgis'" class="flex-1 relative min-h-0 overflow-hidden">
      <!-- A. SINGLE MAP MODE (2D Leaflet OR 3D MapLibre) -->
      <div v-show="!isSplitActive" class="absolute inset-0">
        <div v-show="viewMode === '2d'" ref="mapEl" class="absolute inset-0 z-0 w-full h-full" style="position: absolute; inset: 0; width: 100%; height: 100%;" :class="identifyMode || measureMode ? 'cursor-crosshair' : ''"></div>
        <div v-show="viewMode === '3d'" ref="map3dEl" class="absolute inset-0 z-0 w-full h-full" style="position: absolute; inset: 0; width: 100%; height: 100%;"></div>

        <!-- TOP-LEFT: Search + Quick Actions + Katalog Data (untuk memilih data saja) -->
        <div class="absolute top-3 left-3 z-[500] w-80 max-w-[calc(100vw-24px)] flex flex-col gap-2 pointer-events-none">
          <!-- Search -->
          <div class="bg-white rounded-2xl shadow-lg border border-slate-200/90 p-1.5 flex items-center gap-1.5 pointer-events-auto">
            <Search :size="15" class="text-slate-400 ml-2 shrink-0" />
            <input
              v-model="searchQuery"
              @keyup.enter="searchLocation"
              type="text"
              placeholder="Cari lokasi, provinsi, atau wilayah..."
              class="flex-1 text-xs text-slate-800 placeholder:text-slate-400 bg-transparent outline-none py-1.5"
            />
            <button
              @click="searchLocation"
              :disabled="searching"
              class="bg-[#0B63CE] hover:bg-blue-700 text-white rounded-xl p-2 transition-colors cursor-pointer disabled:opacity-50"
              title="Cari lokasi"
            >
              <Navigation :size="13" />
            </button>
          </div>

          <!-- Action Buttons -->
          <div class="grid grid-cols-2 gap-2 pointer-events-auto">
            <button
              @click="showCatalog = !showCatalog"
              class="bg-[#0B63CE] hover:bg-blue-700 text-white text-xs font-bold py-2.5 px-3 rounded-xl shadow-md flex items-center justify-center gap-1.5 cursor-pointer transition-colors"
            >
              <PlusCircle :size="14" />
              <span>{{ showCatalog ? 'Tutup Katalog' : 'Pilih Data IGT' }}</span>
            </button>
            <button
              @click="toggleAnalysisPanel"
              :class="showAnalysisPanel ? 'bg-emerald-700 text-white border-emerald-700' : 'bg-white hover:bg-emerald-50 text-[#0E4D3A] border-emerald-200'"
              class="border text-xs font-bold py-2.5 px-3 rounded-xl shadow-md flex items-center justify-center gap-1.5 cursor-pointer transition-colors"
            >
              <BarChart3 :size="14" />
              <span>{{ showAnalysisPanel ? 'Tutup Analisis' : 'Analisis' }}</span>
            </button>
          </div>

          <LandscapeAnalysisPanel
            v-if="showAnalysisPanel"
            :drawn-aoi="analysisDrawnAoi"
            :is-drawing-aoi="isDrawingAnalysisAoi"
            @start-draw-aoi="startAnalysisDraw"
            @clear-draw-aoi="clearAnalysisDraw"
            @result-ready="onAnalysisResultReady"
            @close="showAnalysisPanel = false"
          />

          <!-- KATALOG PILIH DATA (Murni memilih/centang dataset) -->
          <div
            v-if="showCatalog"
            class="bg-white/95 backdrop-blur-xs rounded-2xl shadow-xl border border-slate-200 overflow-hidden pointer-events-auto"
          >
            <div class="px-3.5 py-2.5 border-b border-slate-100 flex items-center justify-between bg-slate-50/80">
              <div>
                <div class="text-xs font-extrabold text-slate-800">Katalog Data IGT ({{ layers.length }})</div>
                <div class="text-[10px] text-slate-500">Centang untuk menambahkan ke Layer Aktif</div>
              </div>
              <button @click="showCatalog = false" class="text-slate-400 hover:text-slate-700 cursor-pointer">
                <X :size="15" />
              </button>
            </div>
            <div class="px-2.5 pt-2">
              <input
                v-model="catalogFilter"
                type="text"
                placeholder="Filter nama dataset..."
                class="w-full text-xs border border-slate-200 rounded-lg px-2.5 py-1.5 outline-none focus:border-[#0B63CE]"
              />
            </div>
            <div class="max-h-60 overflow-y-auto p-2 space-y-1">
              <label
                v-for="l in filteredCatalogLayers"
                :key="l.id"
                class="flex items-center gap-2.5 p-2 rounded-xl border cursor-pointer transition-colors"
                :class="l.active ? 'border-blue-300 bg-blue-50/50' : 'border-slate-100 hover:bg-slate-50'"
              >
                <input
                  type="checkbox"
                  :checked="l.active"
                  @change="toggleLayerActive(l)"
                  class="accent-[#0B63CE] shrink-0"
                />
                <span class="w-2.5 h-2.5 rounded-full shrink-0" :style="{ backgroundColor: l.color }"></span>
                <div class="flex-1 min-w-0">
                  <div class="text-xs font-bold text-slate-800 truncate">{{ l.name }}</div>
                  <div class="text-[10px] text-slate-400">{{ l.scale }} · Update {{ l.year }}</div>
                </div>
              </label>
            </div>
          </div>
        </div>

        <!-- MEASUREMENT RESULT BANNER -->
        <div
          v-if="measureMode"
          class="absolute top-3 left-1/2 -translate-x-1/2 z-[510] bg-slate-900/90 text-white px-4 py-2 rounded-2xl shadow-xl flex items-center gap-3 text-xs"
        >
          <span class="font-bold text-indigo-300 uppercase">{{ measureMode === 'distance' ? 'Ukur Jarak' : 'Ukur Luas' }}</span>
          <span class="font-mono font-extrabold">{{ measureResult || 'Klik titik pada peta...' }}</span>
          <button @click="clearMeasure" class="text-slate-300 hover:text-white underline cursor-pointer">Reset</button>
          <button @click="toggleMeasure(null)" class="text-slate-400 hover:text-white cursor-pointer"><X :size="14" /></button>
        </div>

        <!-- BOTTOM-LEFT FLOATING PANEL: N LAYER AKTIF (Hide/Unhide, Transparansi, Info, Remove, Reorder) -->
        <div class="absolute bottom-9 left-3 z-[500] w-80 max-w-[calc(100vw-24px)] bg-white/95 backdrop-blur-xs rounded-2xl shadow-xl border border-slate-200/90 overflow-hidden pointer-events-auto">
          <div class="px-3.5 py-2.5 border-b border-slate-100 flex items-center justify-between">
            <div class="flex items-center gap-2">
              <Layers :size="15" class="text-[#0E4D3A]" />
              <span class="text-xs font-extrabold text-slate-800">{{ activeLayers.length }} Layer Aktif</span>
            </div>
            <div class="flex items-center gap-1.5">
              <button
                v-if="activeLayers.length"
                @click="clearAllLayers"
                class="text-[11px] font-bold text-slate-600 hover:text-rose-600 border border-slate-200 rounded-lg px-2.5 py-1 cursor-pointer transition-colors"
              >
                Reset
              </button>
              <button
                @click="activePanelOpen = !activePanelOpen"
                class="p-1 rounded-lg border border-slate-200 text-slate-600 hover:bg-slate-100 cursor-pointer"
                :title="activePanelOpen ? 'Lipat panel' : 'Buka panel'"
              >
                <ChevronUp v-if="activePanelOpen" :size="14" />
                <ChevronDown v-else :size="14" />
              </button>
            </div>
          </div>

          <div v-show="activePanelOpen" class="max-h-60 overflow-y-auto divide-y divide-slate-100">
            <div v-if="!activeLayers.length" class="p-4 text-xs text-slate-400 text-center">
              Belum ada layer aktif. Pilih dataset melalui <strong>Pilih Data IGT</strong>.
            </div>

            <div
              v-for="(l, idx) in activeLayers"
              :key="l.id"
              class="px-3 py-2.5 hover:bg-slate-50/80 transition-colors"
            >
              <div class="flex items-center gap-2">
                <!-- Reorder Grip / Up-Down -->
                <div class="flex flex-col items-center text-slate-300 shrink-0" title="Urutan tumpukan layer">
                  <button
                    @click="moveLayer(idx, -1)"
                    :disabled="idx === 0"
                    class="hover:text-slate-600 disabled:opacity-25 cursor-pointer leading-none"
                    title="Naikkan layer"
                  >
                    <ChevronUp :size="11" />
                  </button>
                  <GripVertical :size="12" class="text-slate-400 -my-0.5" />
                  <button
                    @click="moveLayer(idx, 1)"
                    :disabled="idx === activeLayers.length - 1"
                    class="hover:text-slate-600 disabled:opacity-25 cursor-pointer leading-none"
                    title="Turunkan layer"
                  >
                    <ChevronDown :size="11" />
                  </button>
                </div>

                <!-- Layer Title & Scale -->
                <div class="flex-1 min-w-0">
                  <div class="text-xs font-bold text-slate-800 leading-snug" :class="l.visible ? '' : 'opacity-45 line-through'">
                    {{ l.name }}
                  </div>
                  <div class="text-[11px] text-slate-500">({{ l.scale }})</div>
                </div>

                <!-- 4 Controls: Transparansi, Hide/Unhide, Informasi, Remove -->
                <div class="flex items-center gap-1 shrink-0">
                  <button
                    @click="openOpacityId = openOpacityId === l.id ? null : l.id"
                    class="p-1.5 rounded-lg hover:bg-slate-200/70 cursor-pointer transition-colors"
                    :class="openOpacityId === l.id ? 'bg-blue-100 text-[#0B63CE]' : 'text-slate-600'"
                    title="Atur Transparansi"
                  >
                    <Blend :size="14" />
                  </button>
                  <button
                    @click="toggleLayerVisible(l)"
                    class="p-1.5 rounded-lg hover:bg-slate-200/70 cursor-pointer transition-colors"
                    :class="l.visible ? 'text-slate-700' : 'text-slate-400 bg-slate-100'"
                    :title="l.visible ? 'Sembunyikan (Hide)' : 'Tampilkan (Unhide)'"
                  >
                    <Eye v-if="l.visible" :size="14" />
                    <EyeOff v-else :size="14" />
                  </button>
                  <button
                    @click="infoLayer = l"
                    class="p-1.5 rounded-lg hover:bg-slate-200/70 text-slate-700 cursor-pointer transition-colors"
                    title="Informasi Dataset"
                  >
                    <Info :size="14" />
                  </button>
                  <button
                    @click="removeLayer(l)"
                    class="p-1.5 rounded-lg hover:bg-rose-100 text-slate-500 hover:text-rose-600 cursor-pointer transition-colors"
                    title="Hapus dari Layer Aktif"
                  >
                    <X :size="14" />
                  </button>
                </div>
              </div>

              <!-- Inline Transparency Slider -->
              <div v-if="openOpacityId === l.id" class="mt-2 pl-5 pr-1 flex items-center gap-2">
                <span class="text-[10px] font-bold text-slate-500">Opacity</span>
                <input
                  type="range"
                  min="0"
                  max="1"
                  step="0.05"
                  v-model.number="l.opacity"
                  @input="updateLayerOpacity(l)"
                  class="flex-1 accent-[#0B63CE] h-1.5 cursor-pointer"
                />
                <span class="text-[10px] font-mono font-bold text-slate-700 w-8 text-right">
                  {{ Math.round(l.opacity * 100) }}%
                </span>
              </div>
            </div>
          </div>
        </div>

        <!-- TOP-RIGHT FLOATING: LEGENDA PETA + ZOOM & TOOLS DOCK -->
        <div class="absolute top-3 right-3 z-[500] flex items-start gap-2.5 pointer-events-none">
          <div
            v-show="!activeToolPanel"
            class="bg-white/95 backdrop-blur-xs rounded-2xl shadow-lg border border-slate-200/90 w-56 overflow-hidden pointer-events-auto hidden sm:block"
          >
            <button
              @click="legendOpen = !legendOpen"
              class="w-full px-3.5 py-2.5 flex items-center justify-between text-left cursor-pointer hover:bg-slate-50"
            >
              <div>
                <div class="text-[10px] font-extrabold uppercase tracking-wider text-slate-400">Legenda Peta</div>
                <div class="text-xs font-extrabold text-slate-800">Simbologi Layer</div>
                <div class="text-[10px] text-slate-500">{{ visibleLayers.length }} Layer Tampil</div>
              </div>
              <ChevronUp v-if="legendOpen" :size="15" class="text-slate-400" />
              <ChevronDown v-else :size="15" class="text-slate-400" />
            </button>

            <div v-if="legendOpen" class="px-3.5 pb-3 pt-1 border-t border-slate-100 space-y-2 max-h-52 overflow-y-auto">
              <div v-if="!visibleLayers.length" class="text-[11px] text-slate-400 py-2">
                Tidak ada layer yang sedang tampil.
              </div>
              <div v-for="l in visibleLayers" :key="l.id" class="space-y-1">
                <div class="flex items-center justify-between gap-2 text-xs">
                  <div class="flex items-center gap-2 min-w-0">
                    <span class="w-3.5 h-2.5 rounded-xs shrink-0" :style="{ backgroundColor: l.color }"></span>
                    <span class="font-semibold text-slate-700 truncate">{{ l.name }}</span>
                  </div>
                  <span class="text-[10px] text-slate-400 shrink-0">{{ l.year }}</span>
                </div>
                <div v-if="l.symbology?.rules?.length" class="pl-5 space-y-0.5">
                  <div v-for="(r, idx) in l.symbology.rules.slice(0, 8)" :key="idx" class="flex items-center gap-1.5 text-[10px] text-slate-500">
                    <span class="w-2.5 h-2 rounded-xs shrink-0" :style="{ backgroundColor: r.fillColor }"></span>
                    <span class="truncate">{{ r.label || r.value }}</span>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <div class="flex flex-col items-end gap-2 pointer-events-auto">
            <div class="bg-white/95 backdrop-blur-xs rounded-2xl shadow-lg border border-slate-200/90 p-1 flex flex-col items-center gap-0.5">
              <button @click="zoomIn" class="group relative w-8 h-8 rounded-xl hover:bg-slate-100 flex items-center justify-center text-slate-700 cursor-pointer">
                <Plus :size="16" />
                <span class="pointer-events-none opacity-0 group-hover:opacity-100 transition-opacity absolute right-full mr-2 top-1/2 -translate-y-1/2 whitespace-nowrap bg-slate-900 text-white text-[11px] font-bold px-2.5 py-1 rounded-lg shadow-lg">Perbesar</span>
              </button>
              <button @click="resetView" class="group relative w-8 h-8 rounded-xl hover:bg-slate-100 flex items-center justify-center text-slate-700 cursor-pointer">
                <Home :size="15" />
                <span class="pointer-events-none opacity-0 group-hover:opacity-100 transition-opacity absolute right-full mr-2 top-1/2 -translate-y-1/2 whitespace-nowrap bg-slate-900 text-white text-[11px] font-bold px-2.5 py-1 rounded-lg shadow-lg">Reset ke Indonesia</span>
              </button>
              <button @click="zoomOut" class="group relative w-8 h-8 rounded-xl hover:bg-slate-100 flex items-center justify-center text-slate-700 cursor-pointer">
                <Minus :size="16" />
                <span class="pointer-events-none opacity-0 group-hover:opacity-100 transition-opacity absolute right-full mr-2 top-1/2 -translate-y-1/2 whitespace-nowrap bg-slate-900 text-white text-[11px] font-bold px-2.5 py-1 rounded-lg shadow-lg">Perkecil</span>
              </button>
              <button
                @click="locateMe"
                class="group relative w-8 h-8 rounded-xl hover:bg-blue-50 flex items-center justify-center text-[#0B63CE] cursor-pointer border-t border-slate-100 mt-0.5 pt-0.5"
              >
                <LocateFixed :size="15" />
                <span class="pointer-events-none opacity-0 group-hover:opacity-100 transition-opacity absolute right-full mr-2 top-1/2 -translate-y-1/2 whitespace-nowrap bg-slate-900 text-white text-[11px] font-bold px-2.5 py-1 rounded-lg shadow-lg">Lokasi Saya (GPS)</span>
              </button>
              <button
                v-if="viewMode === '3d'"
                @click="reset3DTilt"
                class="group relative w-8 h-8 rounded-xl hover:bg-slate-100 flex items-center justify-center text-[#0E4D3A] cursor-pointer border-t border-slate-100 mt-0.5 pt-0.5"
              >
                <Compass :size="15" />
                <span class="pointer-events-none opacity-0 group-hover:opacity-100 transition-opacity absolute right-full mr-2 top-1/2 -translate-y-1/2 whitespace-nowrap bg-slate-900 text-white text-[11px] font-bold px-2.5 py-1 rounded-lg shadow-lg">Reset Sudut &amp; Utara 3D</span>
              </button>
              <button
                v-if="viewMode === '3d'"
                @click="scenePanelOpen = !scenePanelOpen"
                class="group relative w-8 h-8 rounded-xl flex items-center justify-center cursor-pointer transition-colors"
                :class="scenePanelOpen ? 'bg-[#0E4D3A] text-white' : 'hover:bg-slate-100 text-[#0E4D3A]'"
              >
                <Box :size="14" />
                <span class="pointer-events-none opacity-0 group-hover:opacity-100 transition-opacity absolute right-full mr-2 top-1/2 -translate-y-1/2 whitespace-nowrap bg-slate-900 text-white text-[11px] font-bold px-2.5 py-1 rounded-lg shadow-lg">Pengaturan 3D Scene &amp; VE</span>
              </button>
            </div>

            <!-- VERTICAL ICON TOOLS DOCK BELOW ZOOM (Hover for label) -->
            <div
              v-if="viewMode === '2d' && !isSplitActive"
              class="bg-white/95 backdrop-blur-xs rounded-2xl shadow-lg border border-slate-200/90 p-1 flex flex-col items-center gap-0.5"
            >
              <button
                @click="toggleToolPanel('measure')"
                class="group relative w-8 h-8 rounded-xl flex items-center justify-center cursor-pointer transition-colors"
                :class="activeToolPanel === 'measure' || measureMode ? 'bg-indigo-600 text-white' : 'hover:bg-slate-100 text-slate-700'"
              >
                <Ruler :size="15" />
                <span class="pointer-events-none opacity-0 group-hover:opacity-100 transition-opacity absolute right-full mr-2 top-1/2 -translate-y-1/2 whitespace-nowrap bg-slate-900 text-white text-[11px] font-bold px-2.5 py-1 rounded-lg shadow-lg">Pengukuran (Jarak &amp; Luas)</span>
              </button>
              <button
                @click="toggleToolPanel('draw')"
                class="group relative w-8 h-8 rounded-xl flex items-center justify-center cursor-pointer transition-colors"
                :class="activeToolPanel === 'draw' ? 'bg-amber-600 text-white' : 'hover:bg-amber-50 text-amber-700'"
              >
                <PenTool :size="15" />
                <span class="pointer-events-none opacity-0 group-hover:opacity-100 transition-opacity absolute right-full mr-2 top-1/2 -translate-y-1/2 whitespace-nowrap bg-slate-900 text-white text-[11px] font-bold px-2.5 py-1 rounded-lg shadow-lg">Digitasi &amp; Export SHP/GeoJSON/KML</span>
              </button>
              <button
                @click="toggleToolPanel('upload')"
                class="group relative w-8 h-8 rounded-xl flex items-center justify-center cursor-pointer transition-colors"
                :class="activeToolPanel === 'upload' ? 'bg-purple-600 text-white' : 'hover:bg-purple-50 text-purple-700'"
              >
                <Upload :size="15" />
                <span class="pointer-events-none opacity-0 group-hover:opacity-100 transition-opacity absolute right-full mr-2 top-1/2 -translate-y-1/2 whitespace-nowrap bg-slate-900 text-white text-[11px] font-bold px-2.5 py-1 rounded-lg shadow-lg">Tambah Data (Upload / Service OGC)</span>
              </button>
              <button
                @click="toggleToolPanel('route')"
                class="group relative w-8 h-8 rounded-xl flex items-center justify-center cursor-pointer transition-colors"
                :class="activeToolPanel === 'route' ? 'bg-sky-600 text-white' : 'hover:bg-sky-50 text-sky-700'"
              >
                <Route :size="15" />
                <span class="pointer-events-none opacity-0 group-hover:opacity-100 transition-opacity absolute right-full mr-2 top-1/2 -translate-y-1/2 whitespace-nowrap bg-slate-900 text-white text-[11px] font-bold px-2.5 py-1 rounded-lg shadow-lg">Rute Perjalanan</span>
              </button>
              <button
                @click="openPrintLayout"
                class="group relative w-8 h-8 rounded-xl flex items-center justify-center cursor-pointer transition-colors border-t border-slate-100 mt-0.5 pt-0.5"
                :class="printLayoutMode ? 'bg-emerald-600 text-white' : 'hover:bg-emerald-50 text-emerald-700'"
              >
                <Printer :size="15" />
                <span class="pointer-events-none opacity-0 group-hover:opacity-100 transition-opacity absolute right-full mr-2 top-1/2 -translate-y-1/2 whitespace-nowrap bg-slate-900 text-white text-[11px] font-bold px-2.5 py-1 rounded-lg shadow-lg">Cetak Peta (Layout)</span>
              </button>
            </div>
          </div>
        </div>

        <!-- 3D SCENE & VERTICAL EXAGGERATION PANEL (ArcGIS Pro Global/Local Scene style) -->
        <div
          v-if="viewMode === '3d' && scenePanelOpen"
          class="absolute top-3 right-14 z-[500] w-64 bg-white/95 backdrop-blur-xs rounded-2xl shadow-xl border border-slate-200/90 p-3 space-y-2.5 pointer-events-auto"
        >
          <div class="flex items-center justify-between border-b border-slate-100 pb-1.5">
            <div class="flex items-center gap-1.5">
              <Globe :size="14" class="text-[#0E4D3A]" />
              <span class="text-[11px] font-extrabold uppercase tracking-wider text-slate-800">3D Scene & Relief</span>
            </div>
            <button @click="scenePanelOpen = false" class="text-slate-400 hover:text-slate-700 cursor-pointer" title="Tutup">
              <X :size="14" />
            </button>
          </div>

          <!-- Proyeksi Global vs Lokal -->
          <div class="space-y-1">
            <div class="text-[10px] font-bold text-slate-500 uppercase">Mode Proyeksi</div>
            <div class="grid grid-cols-2 gap-1 bg-slate-100 p-0.5 rounded-xl">
              <button
                @click="setSceneProjection('globe')"
                class="py-1 rounded-lg text-[11px] font-bold cursor-pointer transition-all"
                :class="sceneProjection === 'globe' ? 'bg-[#0E4D3A] text-white shadow-2xs' : 'text-slate-600 hover:text-slate-900'"
              >
                Global Scene
              </button>
              <button
                @click="setSceneProjection('mercator')"
                class="py-1 rounded-lg text-[11px] font-bold cursor-pointer transition-all"
                :class="sceneProjection === 'mercator' ? 'bg-[#0E4D3A] text-white shadow-2xs' : 'text-slate-600 hover:text-slate-900'"
              >
                Lokal 3D
              </button>
            </div>
          </div>

          <!-- Vertical Exaggeration (VE) -->
          <div class="space-y-1">
            <div class="flex items-center justify-between text-[10px]">
              <span class="font-bold text-slate-600 uppercase">Vertical Exaggeration (VE)</span>
              <span class="font-extrabold text-[#0E4D3A] font-mono">{{ Number(terrainExaggeration).toFixed(1) }}×</span>
            </div>
            <input
              type="range"
              min="0.5"
              max="5"
              step="0.1"
              :value="terrainExaggeration"
              @input="updateTerrainExaggeration($event.target.value)"
              class="w-full accent-[#0E4D3A] cursor-pointer"
            />
            <div class="grid grid-cols-4 gap-1">
              <button
                v-for="preset in [1, 2, 3.5, 5]"
                :key="preset"
                @click="updateTerrainExaggeration(preset)"
                class="py-0.5 rounded-md text-[10px] font-bold border cursor-pointer transition-colors"
                :class="Math.abs(terrainExaggeration - preset) < 0.05 ? 'bg-emerald-50 border-emerald-400 text-[#0E4D3A]' : 'border-slate-200 text-slate-600 hover:bg-slate-50'"
              >
                {{ preset }}×
              </button>
            </div>
          </div>

          <!-- Relief Shading (Hillshade draped over layers) -->
          <div class="space-y-1 border-t border-slate-100 pt-2">
            <label class="flex items-center justify-between cursor-pointer">
              <span class="text-[10px] font-bold text-slate-600 uppercase">Bayangan Relief (Hillshade)</span>
              <input
                type="checkbox"
                :checked="hillshadeEnabled"
                @change="toggleHillshade"
                class="accent-[#0E4D3A] rounded cursor-pointer"
              />
            </label>
            <input
              v-if="hillshadeEnabled"
              type="range"
              min="0.1"
              max="1"
              step="0.05"
              :value="hillshadeIntensity"
              @input="updateHillshadeIntensity($event.target.value)"
              class="w-full accent-[#0E4D3A] cursor-pointer"
              title="Intensitas bayangan relief pada layer"
            />
          </div>

          <!-- Kamera Bebas (Pitch & Bearing) -->
          <div class="space-y-1.5 border-t border-slate-100 pt-2">
            <div class="flex items-center justify-between text-[10px] text-slate-500">
              <span class="font-bold uppercase">Kamera 3D</span>
              <span class="font-mono">Tilt {{ scenePitch }}° · {{ sceneBearing }}°</span>
            </div>
            <div class="grid grid-cols-4 gap-1 text-[10px] font-bold">
              <button @click="adjust3DCamera(12, 0)" class="py-1 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 cursor-pointer" title="Miringkan ke horizon">Tilt +</button>
              <button @click="adjust3DCamera(-12, 0)" class="py-1 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 cursor-pointer" title="Tegakkan kamera">Tilt −</button>
              <button @click="adjust3DCamera(0, -35)" class="py-1 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 cursor-pointer" title="Putar kiri">↺ Kiri</button>
              <button @click="adjust3DCamera(0, 35)" class="py-1 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 cursor-pointer" title="Putar kanan">Kanan ↻</button>
            </div>
            <div class="text-[9.5px] text-slate-400 leading-tight">
              Tahan klik tengah (scroll) atau klik kanan + geser untuk tilt & rotate 360° bebas.
            </div>
          </div>

          <!-- Quick Fly-to Relief -->
          <div class="space-y-1 border-t border-slate-100 pt-2">
            <div class="text-[10px] font-bold text-slate-500 uppercase">Uji Relief Pegunungan</div>
            <div class="grid grid-cols-2 gap-1 text-[10px] font-bold">
              <button @click="flyToRelief(110.446, -7.541, 11.2)" class="py-1 px-2 rounded-lg border border-slate-200 hover:bg-emerald-50 hover:border-emerald-300 text-slate-700 cursor-pointer truncate">Merapi–Merbabu</button>
              <button @click="flyToRelief(112.953, -7.942, 11.2)" class="py-1 px-2 rounded-lg border border-slate-200 hover:bg-emerald-50 hover:border-emerald-300 text-slate-700 cursor-pointer truncate">Bromo–Semeru</button>
              <button @click="flyToRelief(98.85, 2.6, 10.2)" class="py-1 px-2 rounded-lg border border-slate-200 hover:bg-emerald-50 hover:border-emerald-300 text-slate-700 cursor-pointer truncate">Kaldera Toba</button>
              <button @click="flyToRelief(137.18, -4.08, 10.8)" class="py-1 px-2 rounded-lg border border-slate-200 hover:bg-emerald-50 hover:border-emerald-300 text-slate-700 cursor-pointer truncate">Jayawijaya</button>
            </div>
          </div>
        </div>

        <!-- BOTTOM-RIGHT FLOATING: PILIHAN PETA DASAR -->
        <div class="absolute bottom-9 right-3 z-[500] pointer-events-auto">
          <div v-if="basemapPanelOpen" class="bg-white/95 backdrop-blur-xs rounded-2xl shadow-xl border border-slate-200/90 p-3.5 w-[360px] max-w-[calc(100vw-24px)] space-y-3">
            <div class="flex items-center justify-between">
              <span class="text-[11px] font-extrabold uppercase tracking-wider text-slate-700">Pilihan Peta Dasar</span>
              <button @click="basemapPanelOpen = false" class="text-slate-400 hover:text-slate-700 cursor-pointer" title="Tutup">
                <X :size="15" />
              </button>
            </div>

            <div class="grid grid-cols-6 gap-2">
              <button
                v-for="b in basemaps"
                :key="b.id"
                @click="basemap = b.id"
                class="flex flex-col items-center gap-1 cursor-pointer group"
                :title="b.fullLabel"
              >
                <div
                  class="w-12 h-12 rounded-xl overflow-hidden border-2 transition-all bg-slate-100 shadow-2xs"
                  :class="basemap === b.id ? 'border-[#0B63CE] ring-2 ring-blue-500/20 scale-105' : 'border-slate-200 group-hover:border-slate-400'"
                >
                  <img :src="b.thumb" :alt="b.label" class="w-full h-full object-cover" loading="lazy" />
                </div>
                <span
                  class="text-[10px] leading-tight text-center truncate w-full"
                  :class="basemap === b.id ? 'font-extrabold text-[#0B63CE]' : 'font-semibold text-slate-600'"
                >
                  {{ b.label }}
                </span>
              </button>
            </div>

            <div class="space-y-1 pt-0.5">
              <div class="text-[11px] font-bold text-slate-700">Opacity</div>
              <input
                type="range"
                min="0"
                max="1"
                step="0.05"
                v-model.number="basemapOpacity"
                class="w-full accent-[#0B63CE] h-1.5 cursor-pointer"
              />
            </div>
          </div>

          <button
            v-else
            @click="basemapPanelOpen = true"
            class="w-12 h-12 rounded-2xl overflow-hidden shadow-lg border-2 border-white ring-1 ring-slate-200 hover:ring-[#0B63CE] transition-all cursor-pointer bg-slate-100"
            :title="`Pilih Peta Dasar (${currentBasemapLabel})`"
          >
            <img :src="currentBasemapThumb" :alt="currentBasemapLabel" class="w-full h-full object-cover" />
          </button>
        </div>
      </div>

      <!-- B. ENTERPRISE SPLIT SCREEN MODE -->
      <div v-if="isSplitActive" class="absolute inset-0 bottom-7 grid gap-1 bg-slate-800" :class="splitGridClass">
        <div
          v-for="(pane, idx) in splitPanes"
          :key="pane.key"
          class="relative flex flex-col bg-slate-100 min-h-0 min-w-0 overflow-hidden"
          :class="splitPaneSpanClass(idx)"
        >
          <!-- Pane Header -->
          <div class="bg-[#1E293B] text-white px-2.5 py-1.5 flex items-center justify-between text-[11px] shrink-0">
            <div class="flex items-center gap-2 min-w-0">
              <span class="w-4 h-4 rounded bg-[#0E4D3A] text-white font-extrabold text-[10px] flex items-center justify-center shrink-0">
                {{ idx + 1 }}
              </span>
              <span class="font-bold truncate">{{ pane.title }}</span>
            </div>
            <span class="text-[10px] text-slate-400 shrink-0 hidden sm:inline">Klik peta untuk Identify</span>
          </div>
          <!-- Pane Map Canvas -->
          <div :ref="(el) => setSplitMapEl(idx, el)" class="flex-1 w-full min-h-0 relative"></div>
        </div>
      </div>

      <!-- ASA TOKEN CONFIG POPOVER -->
      <div
        v-if="showTokenModal"
        class="absolute top-3 right-16 z-[550] w-80 bg-white rounded-2xl shadow-xl border border-slate-200 p-4 space-y-2.5"
      >
        <div class="flex items-center justify-between">
          <span class="text-xs font-extrabold text-slate-800">Konfigurasi ASA Token (WFS)</span>
          <button @click="showTokenModal = false" class="text-slate-400 hover:text-slate-700 cursor-pointer">
            <X :size="14" />
          </button>
        </div>
        <p class="text-[11px] text-slate-500 leading-snug">
          Header <code class="bg-slate-100 px-1 rounded">Authorization: Asa-Token &lt;token&gt;</code> dikirim saat query WFS.
        </p>
        <input
          v-model="asaToken"
          type="text"
          class="w-full text-xs font-mono border border-slate-300 rounded-lg px-2.5 py-1.5 outline-none focus:border-[#0B63CE]"
          placeholder="Masukkan ASA Token..."
        />
        <div v-if="wfsLastStatus" class="text-[11px] rounded-lg px-2.5 py-1.5 bg-slate-100 text-slate-700">
          Status terakhir: {{ wfsLastStatus }}
        </div>
      </div>

      <!-- FLOATING RIGHT-BESIDE-DOCK: PENGUKURAN TERPADU (JARAK & LUAS + EXPORT) -->
      <div
        v-if="activeToolPanel === 'measure' && !isSplitActive && viewMode === '2d'"
        class="absolute top-3 right-14 z-[520] bg-white/95 backdrop-blur-xs rounded-2xl shadow-xl border border-indigo-200 p-3.5 w-[360px] max-w-[calc(100vw-72px)] space-y-2.5 text-xs"
      >
        <div class="flex items-center justify-between border-b border-slate-100 pb-1.5">
          <div class="flex items-center gap-1.5 font-extrabold text-indigo-900">
            <Ruler :size="14" />
            <span>Pengukuran (Jarak &amp; Luas)</span>
          </div>
          <button @click="closeToolPanel" class="text-slate-400 hover:text-slate-700 cursor-pointer"><X :size="14" /></button>
        </div>

        <div class="grid grid-cols-2 gap-1 bg-slate-100 p-0.5 rounded-xl font-bold text-[11px]">
          <button
            @click="toggleMeasure('distance')"
            class="py-1.5 rounded-lg cursor-pointer transition-all"
            :class="measureMode === 'distance' ? 'bg-indigo-600 text-white shadow-2xs' : 'text-slate-600 hover:text-slate-900'"
          >
            Ukur Jarak
          </button>
          <button
            @click="toggleMeasure('area')"
            class="py-1.5 rounded-lg cursor-pointer transition-all"
            :class="measureMode === 'area' ? 'bg-indigo-600 text-white shadow-2xs' : 'text-slate-600 hover:text-slate-900'"
          >
            Ukur Luas
          </button>
        </div>

        <div class="rounded-xl bg-indigo-50/80 border border-indigo-200 px-3 py-2 flex items-center justify-between">
          <div>
            <div class="text-[10px] font-bold text-indigo-600 uppercase">{{ measureMode === 'area' ? 'Luas Saat Ini' : 'Jarak Saat Ini' }}</div>
            <div class="text-sm font-black text-indigo-950 font-mono">{{ measureResult || 'Klik titik di peta...' }}</div>
          </div>
          <div class="flex items-center gap-1">
            <button
              v-if="measureResult"
              @click="saveCurrentMeasurement"
              class="px-2.5 py-1 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-[10.5px] font-bold cursor-pointer"
            >
              Catat
            </button>
            <button
              @click="clearMeasure"
              class="px-2 py-1 rounded-lg border border-indigo-200 bg-white text-indigo-700 text-[10.5px] font-bold cursor-pointer"
            >
              Reset
            </button>
          </div>
        </div>

        <div v-if="savedMeasurements.length" class="space-y-1.5">
          <div class="text-[10px] font-extrabold uppercase text-slate-500">Daftar Hasil ({{ savedMeasurements.length }})</div>
          <div class="max-h-32 overflow-y-auto border border-slate-200 rounded-xl divide-y divide-slate-100 text-[11px]">
            <div v-for="(m, idx) in savedMeasurements" :key="m.id" class="px-2.5 py-1.5 flex items-center justify-between">
              <span class="font-bold text-slate-700">#{{ idx + 1 }} {{ m.type }}</span>
              <span class="font-mono font-bold text-indigo-700">{{ m.valueText }}</span>
            </div>
          </div>
          <div class="flex items-center justify-between gap-1 pt-1">
            <span class="text-[10px] font-bold text-slate-500 uppercase">Export:</span>
            <div class="flex items-center gap-1">
              <button @click="exportMeasurements('csv')" class="px-2 py-1 rounded-lg bg-emerald-600 text-white text-[10px] font-bold cursor-pointer">Tabel (CSV)</button>
              <button @click="exportMeasurements('geojson')" class="px-2 py-1 rounded-lg bg-blue-600 text-white text-[10px] font-bold cursor-pointer">GeoJSON</button>
              <button @click="exportMeasurements('shp')" class="px-2 py-1 rounded-lg bg-amber-600 text-white text-[10px] font-bold cursor-pointer">SHP (.zip)</button>
            </div>
          </div>
        </div>
      </div>

      <!-- FLOATING RIGHT-BESIDE-DOCK: PANEL GAMBAR (IKONIK + LIST LAYER + CUSTOM SIMBOLOGI) -->
      <div
        v-if="activeToolPanel === 'draw' && !isSplitActive && viewMode === '2d'"
        class="absolute top-3 right-14 z-[520] bg-white rounded-2xl shadow-2xl border border-slate-200 p-4 w-[350px] max-w-[calc(100vw-72px)] space-y-3 text-xs"
      >
        <div class="flex items-center justify-between border-b border-slate-100 pb-2">
          <span class="text-sm font-black text-slate-900">Gambar</span>
          <button @click="closeToolPanel" class="text-slate-400 hover:text-slate-700 cursor-pointer"><X :size="16" /></button>
        </div>

        <div class="space-y-1.5">
          <div class="text-[11px] font-bold text-slate-700">Alat Gambar</div>
          <div class="flex items-center gap-1.5">
            <div class="flex-1 grid grid-cols-6 border border-slate-200 rounded-xl overflow-hidden divide-x divide-slate-200 bg-white">
              <button
                @click="startDraw('Marker')"
                class="h-9 flex items-center justify-center cursor-pointer transition-colors"
                :class="activeDrawTool === 'Marker' ? 'bg-[#0B63CE] text-white' : 'text-slate-600 hover:bg-slate-50'"
                title="Gambar Titik"
              >
                <MapPin :size="15" />
              </button>
              <button
                @click="startDraw('Line')"
                class="h-9 flex items-center justify-center cursor-pointer transition-colors"
                :class="activeDrawTool === 'Line' ? 'bg-[#0B63CE] text-white' : 'text-slate-600 hover:bg-slate-50'"
                title="Gambar Garis"
              >
                <Activity :size="15" />
              </button>
              <button
                @click="startDraw('Polygon')"
                class="h-9 flex items-center justify-center cursor-pointer transition-colors"
                :class="activeDrawTool === 'Polygon' ? 'bg-[#0B63CE] text-white' : 'text-slate-600 hover:bg-slate-50'"
                title="Gambar Area / Poligon"
              >
                <Hexagon :size="15" />
              </button>
              <button
                @click="startDraw('Circle')"
                class="h-9 flex items-center justify-center cursor-pointer transition-colors"
                :class="activeDrawTool === 'Circle' ? 'bg-[#0B63CE] text-white' : 'text-slate-600 hover:bg-slate-50'"
                title="Gambar Lingkaran"
              >
                <Circle :size="15" />
              </button>
              <button
                @click="startDraw('Arrow')"
                class="h-9 flex items-center justify-center cursor-pointer transition-colors"
                :class="activeDrawTool === 'Arrow' ? 'bg-[#0B63CE] text-white' : 'text-slate-600 hover:bg-slate-50'"
                title="Gambar Garis Arah"
              >
                <ArrowUp :size="15" />
              </button>
              <button
                @click="startDraw('Text')"
                class="h-9 flex items-center justify-center cursor-pointer transition-colors"
                :class="activeDrawTool === 'Text' ? 'bg-[#0B63CE] text-white' : 'text-slate-600 hover:bg-slate-50'"
                title="Tambah Teks di Peta"
              >
                <Type :size="15" />
              </button>
            </div>
            <button
              @click="stopDrawingMode"
              class="w-9 h-9 rounded-xl border border-slate-200 flex items-center justify-center cursor-pointer transition-colors shrink-0"
              :class="!activeDrawTool ? 'bg-slate-800 text-white border-slate-800' : 'text-slate-600 hover:bg-slate-50'"
              title="Mode Pilih / Geser Peta"
            >
              <MousePointer :size="15" />
            </button>
          </div>
        </div>

        <!-- Empty State -->
        <div v-if="!drawnItems.length" class="py-8 text-center space-y-2">
          <Pencil :size="28" class="mx-auto text-slate-300" />
          <div class="text-xs text-slate-500 leading-snug max-w-[200px] mx-auto">
            Pilih alat untuk mulai menggambar pada peta.
          </div>
        </div>

        <!-- Drawn Items List + Custom Symbology -->
        <div v-else class="space-y-2">
          <div class="flex items-center justify-between text-[10.5px] font-bold text-slate-500 uppercase">
            <span>Layer Gambar ({{ drawnItems.length }})</span>
            <button @click="clearDrawings" class="text-rose-600 hover:underline cursor-pointer normal-case">Hapus Semua</button>
          </div>
          <div class="max-h-48 overflow-y-auto space-y-1.5 pr-0.5">
            <div
              v-for="item in drawnItems"
              :key="item.id"
              class="p-2 rounded-xl border border-slate-200 bg-slate-50/70 space-y-1.5"
            >
              <div class="flex items-center gap-1.5">
                <input
                  type="color"
                  v-model="item.color"
                  @input="updateDrawnItemStyle(item)"
                  class="w-6 h-6 rounded cursor-pointer border border-slate-200 shrink-0"
                  title="Ubah Warna Simbol"
                />
                <input
                  v-model="item.name"
                  type="text"
                  class="flex-1 min-w-0 px-1.5 py-0.5 text-[11px] font-bold text-slate-800 bg-white rounded border border-slate-200 outline-none"
                />
                <span class="text-[9.5px] font-bold uppercase px-1.5 py-0.5 rounded bg-slate-200/70 text-slate-600 shrink-0">{{ item.kindLabel }}</span>
                <button @click="toggleDrawnItemVisible(item)" class="p-1 text-slate-500 hover:text-slate-900 cursor-pointer" title="Tampilkan / Sembunyikan">
                  <Eye v-if="item.visible" :size="13" />
                  <EyeOff v-else :size="13" />
                </button>
                <button @click="removeDrawnItem(item.id)" class="p-1 text-rose-500 hover:text-rose-700 cursor-pointer" title="Hapus">
                  <Trash2 :size="13" />
                </button>
              </div>
              <div class="flex items-center gap-2 text-[10px] text-slate-500 pl-1">
                <span>Opasitas:</span>
                <input
                  type="range"
                  min="0.1"
                  max="1"
                  step="0.1"
                  v-model.number="item.opacity"
                  @input="updateDrawnItemStyle(item)"
                  class="flex-1 accent-[#0B63CE] cursor-pointer"
                />
                <span class="font-mono w-7 text-right">{{ Math.round(item.opacity * 100) }}%</span>
              </div>
            </div>
          </div>

          <div class="flex items-center justify-between gap-1.5 pt-2 border-t border-slate-100">
            <span class="text-[10px] font-bold text-slate-500 uppercase">Export:</span>
            <div class="flex items-center gap-1">
              <button @click="downloadDrawn('geojson')" class="px-2.5 py-1 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-[10.5px] font-bold cursor-pointer">GeoJSON</button>
              <button @click="downloadDrawn('kml')" class="px-2.5 py-1 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-[10.5px] font-bold cursor-pointer">KML</button>
              <button @click="downloadDrawn('shp')" class="px-2.5 py-1 rounded-lg bg-amber-600 hover:bg-amber-700 text-white text-[10.5px] font-bold cursor-pointer">SHP (.zip)</button>
            </div>
          </div>
        </div>
      </div>

      <!-- FLOATING RIGHT-BESIDE-DOCK: PANEL TAMBAH DATA (UPLOAD FILE & SERVICE OGC/ARCGIS) -->
      <div
        v-if="activeToolPanel === 'upload' && !isSplitActive && viewMode === '2d'"
        class="absolute top-3 right-14 z-[520] bg-white/95 backdrop-blur-xs rounded-2xl shadow-xl border border-purple-200 p-3.5 w-[370px] max-w-[calc(100vw-72px)] space-y-2.5 text-xs"
      >
        <div class="flex items-center justify-between border-b border-slate-100 pb-1.5">
          <div class="flex items-center gap-1.5 font-extrabold text-purple-900">
            <Upload :size="14" />
            <span>Tambah Layer (File / Service)</span>
          </div>
          <button @click="closeToolPanel" class="text-slate-400 hover:text-slate-700 cursor-pointer"><X :size="14" /></button>
        </div>

        <div class="grid grid-cols-2 gap-1 bg-slate-100 p-0.5 rounded-xl font-bold text-[11px]">
          <button
            @click="addDataTab = 'file'"
            class="py-1.5 rounded-lg cursor-pointer transition-all"
            :class="addDataTab === 'file' ? 'bg-purple-600 text-white shadow-2xs' : 'text-slate-600'"
          >
            Upload File
          </button>
          <button
            @click="addDataTab = 'service'"
            class="py-1.5 rounded-lg cursor-pointer transition-all"
            :class="addDataTab === 'service' ? 'bg-purple-600 text-white shadow-2xs' : 'text-slate-600'"
          >
            Pakai Service URL
          </button>
        </div>

        <div v-if="addDataTab === 'file'" class="space-y-2">
          <label class="block border-2 border-dashed border-purple-200 rounded-xl p-4 text-center hover:bg-purple-50/50 cursor-pointer transition-colors">
            <Upload :size="20" class="mx-auto text-purple-600 mb-1" />
            <div class="font-bold text-slate-700">Pilih File Spasial</div>
            <div class="text-[10.5px] text-slate-400 mt-0.5">.geojson, .zip (SHP), .gpkg, atau .kml</div>
            <input type="file" accept=".geojson,.json,.zip,.gpkg,.kml" class="hidden" @change="handleWebgisUpload" />
          </label>
        </div>

        <div v-else class="space-y-2">
          <div class="grid grid-cols-2 gap-2">
            <div>
              <label class="block text-[10px] font-bold text-slate-500 uppercase mb-0.5">Tipe Service</label>
              <select v-model="serviceForm.type" class="w-full px-2 py-1.5 rounded-lg border border-slate-200 bg-white text-[11px] font-bold">
                <option value="tms">TMS / XYZ Tile</option>
                <option value="wms">OGC WMS</option>
                <option value="wmts">OGC WMTS (XYZ)</option>
                <option value="wfs">OGC WFS (GeoJSON)</option>
                <option value="arcgis_map">ArcGIS MapServer</option>
                <option value="arcgis_feature">ArcGIS FeatureServer</option>
              </select>
            </div>
            <div>
              <label class="block text-[10px] font-bold text-slate-500 uppercase mb-0.5">Nama Layer</label>
              <input v-model="serviceForm.name" type="text" placeholder="Layer Eksternal" class="w-full px-2 py-1.5 rounded-lg border border-slate-200 bg-white text-[11px]" />
            </div>
          </div>
          <div>
            <label class="block text-[10px] font-bold text-slate-500 uppercase mb-0.5">URL Service</label>
            <input
              v-model="serviceForm.url"
              type="text"
              placeholder="https://.../wms atau .../MapServer atau .../{z}/{x}/{y}.png"
              class="w-full px-2.5 py-1.5 rounded-lg border border-slate-200 bg-white font-mono text-[10.5px]"
            />
          </div>
          <div v-if="serviceForm.type === 'wms'">
            <label class="block text-[10px] font-bold text-slate-500 uppercase mb-0.5">Nama Layer WMS (LAYERS)</label>
            <input v-model="serviceForm.layers" type="text" placeholder="contoh: topograf:batas_provinsi" class="w-full px-2.5 py-1.5 rounded-lg border border-slate-200 bg-white text-[11px]" />
          </div>
          <button
            @click="addExternalServiceLayer"
            :disabled="!serviceForm.url.trim() || addingService"
            class="w-full py-2 rounded-xl bg-purple-600 hover:bg-purple-700 text-white font-extrabold cursor-pointer disabled:opacity-40"
          >
            {{ addingService ? 'Memuat Service...' : 'Tambahkan ke Peta' }}
          </button>
        </div>
      </div>

      <!-- FLOATING RIGHT-BESIDE-DOCK: PANEL RUTE PERJALANAN (IKONIK) -->
      <div
        v-if="activeToolPanel === 'route' && !isSplitActive && viewMode === '2d'"
        class="absolute top-3 right-14 z-[520] bg-white rounded-2xl shadow-2xl border border-slate-200 p-3.5 w-[370px] max-w-[calc(100vw-72px)] space-y-3 text-xs"
      >
        <!-- Top 4 Iconic Mode Tiles + Close -->
        <div class="flex items-start gap-2">
          <div class="flex-1 grid grid-cols-4 gap-1 bg-slate-50 p-1 rounded-xl border border-slate-100">
            <button
              v-for="rm in routeModes"
              :key="rm.id"
              @click="routeModeId = rm.id; routeProfile = rm.profile"
              class="py-2 px-1 rounded-xl flex flex-col items-center justify-center gap-1 cursor-pointer transition-all text-[10px] font-bold"
              :class="routeModeId === rm.id ? 'bg-[#0B63CE] text-white shadow-sm' : 'text-slate-600 hover:bg-white'"
            >
              <component :is="rm.icon" :size="16" />
              <span class="leading-tight text-center">{{ rm.label }}</span>
            </button>
          </div>
          <button @click="closeToolPanel" class="p-1 text-slate-400 hover:text-slate-700 cursor-pointer mt-1"><X :size="16" /></button>
        </div>

        <!-- Origin A & Destination B with Swap -->
        <div class="flex items-center gap-2">
          <div class="flex flex-col items-center gap-1 text-slate-400 shrink-0">
            <span class="w-3 h-3 rounded-full border-2 border-slate-700"></span>
            <span class="w-0.5 h-5 border-l border-dotted border-slate-400"></span>
            <MapPin :size="14" class="text-rose-500" />
          </div>

          <div class="flex-1 space-y-1.5">
            <div class="flex items-center gap-1.5 px-2.5 py-1.5 rounded-xl border border-slate-200 bg-white focus-within:border-[#0B63CE]">
              <span class="w-5 h-5 rounded-full bg-emerald-600 text-white text-[10px] font-black flex items-center justify-center shrink-0">A</span>
              <input
                v-model="routeOriginText"
                @input="routeOrigin = null"
                @keyup.enter="calculateRoute"
                type="text"
                placeholder="Ketik kota / klik peta..."
                class="flex-1 min-w-0 text-xs outline-none bg-transparent text-slate-800"
              />
              <button @click="useMyLocationAsOrigin" class="text-[10px] font-bold text-[#0B63CE] hover:underline cursor-pointer shrink-0" title="Gunakan GPS">GPS</button>
              <button @click="routePickTarget = 'origin'" class="text-[10px] font-bold px-1.5 py-0.5 rounded cursor-pointer shrink-0" :class="routePickTarget === 'origin' ? 'bg-emerald-600 text-white' : 'text-slate-500 hover:bg-slate-100'" title="Klik di Peta">Peta</button>
              <button v-if="routeOriginText" @click="routeOriginText = ''; routeOrigin = null" class="text-slate-400 hover:text-slate-700 cursor-pointer"><X :size="13" /></button>
            </div>

            <div class="flex items-center gap-1.5 px-2.5 py-1.5 rounded-xl border border-slate-200 bg-white focus-within:border-[#0B63CE]">
              <span class="w-5 h-5 rounded-full bg-rose-600 text-white text-[10px] font-black flex items-center justify-center shrink-0">B</span>
              <input
                v-model="routeDestText"
                @input="routeDest = null"
                @keyup.enter="calculateRoute"
                type="text"
                placeholder="Ketik tujuan / klik peta..."
                class="flex-1 min-w-0 text-xs outline-none bg-transparent text-slate-800"
              />
              <button @click="routePickTarget = 'dest'" class="text-[10px] font-bold px-1.5 py-0.5 rounded cursor-pointer shrink-0" :class="routePickTarget === 'dest' ? 'bg-rose-600 text-white' : 'text-slate-500 hover:bg-slate-100'" title="Klik di Peta">Peta</button>
              <button v-if="routeDestText" @click="routeDestText = ''; routeDest = null" class="text-slate-400 hover:text-slate-700 cursor-pointer"><X :size="13" /></button>
            </div>
          </div>

          <button
            @click="swapRoutePoints"
            class="w-8 h-8 rounded-xl hover:bg-slate-100 text-slate-600 flex items-center justify-center cursor-pointer shrink-0"
            title="Tukar Asal & Tujuan"
          >
            <ArrowUpDown :size="15" />
          </button>
        </div>

        <!-- Rute Jalan Tol -->
        <label class="flex items-center justify-between px-3 py-2 rounded-xl border border-slate-200 bg-slate-50/70 cursor-pointer">
          <span class="text-xs font-semibold text-slate-700">Rute Jalan Tol:</span>
          <div class="flex items-center gap-2">
            <span class="text-xs font-bold text-[#0B63CE]">Melalui Tol</span>
            <input type="checkbox" v-model="routeUseToll" class="accent-[#0B63CE] w-4 h-4 rounded cursor-pointer" />
          </div>
        </label>

        <!-- Action Row -->
        <div class="flex items-center gap-2">
          <button
            @click="calculateRoute"
            :disabled="(!routeOrigin && !routeOriginText.trim()) || (!routeDest && !routeDestText.trim()) || routingLoading"
            class="flex-1 py-2.5 rounded-xl bg-[#0B63CE] hover:bg-blue-700 text-white font-extrabold flex items-center justify-center gap-2 cursor-pointer disabled:opacity-40 transition-colors shadow-sm"
          >
            <Send :size="14" />
            <span>{{ routingLoading ? 'Mencari Rute...' : 'Cari Rute' }}</span>
          </button>
          <button
            @click="clearRoute"
            class="w-10 h-10 rounded-xl border border-slate-200 hover:bg-slate-100 text-slate-600 flex items-center justify-center cursor-pointer shrink-0"
            title="Reset Rute"
          >
            <RotateCcw :size="15" />
          </button>
        </div>

        <div v-if="routeSummary" class="p-2.5 rounded-xl bg-sky-50 border border-sky-200 text-[11px] text-sky-950 font-bold flex items-center justify-between">
          <span>Jarak: {{ routeSummary.distanceKm }} km</span>
          <span>Estimasi: {{ routeSummary.durationText }}</span>
        </div>
      </div>

      <!-- CENTER-BOTTOM: SKALA BATANG & SKALA ANGKA -->
      <div
        v-if="!isSplitActive"
        class="print-scale-box absolute bottom-9 left-1/2 -translate-x-1/2 z-[500] bg-white/95 backdrop-blur-xs rounded-xl shadow-md border border-slate-200/90 px-3 py-1.5 flex items-center gap-3 pointer-events-none"
      >
        <div class="flex flex-col items-center">
          <div class="h-1.5 border-x-2 border-b-2 border-slate-800 transition-all" :style="{ width: scaleBarPx + 'px' }"></div>
          <span class="text-[9.5px] font-extrabold text-slate-800 font-mono leading-tight mt-0.5">{{ scaleBarLabel }}</span>
        </div>
        <div class="h-5 w-px bg-slate-200"></div>
        <div class="text-[10.5px] font-extrabold text-[#0E4D3A] font-mono whitespace-nowrap">
          Skala {{ numericScaleText }}
        </div>
      </div>

      <!-- PRINT LAYOUT BAR (Cetak Peta sesuai tampilan) -->
      <div
        v-if="printLayoutMode"
        class="no-print absolute top-3 left-1/2 -translate-x-1/2 z-[600] bg-white rounded-2xl shadow-2xl border-2 border-emerald-600 px-4 py-2.5 flex flex-wrap items-center gap-2.5 text-xs"
      >
        <Printer :size="16" class="text-emerald-700" />
        <input v-model="printTitle" type="text" class="px-2.5 py-1 rounded-lg border border-slate-300 font-bold text-slate-800 w-60" placeholder="Judul Peta Cetak..." />
        <button @click="triggerPrint" class="px-3.5 py-1.5 rounded-xl bg-emerald-700 hover:bg-emerald-800 text-white font-extrabold cursor-pointer">
          Cetak / Simpan PDF
        </button>
        <button @click="printLayoutMode = false" class="px-2.5 py-1.5 rounded-xl border border-slate-200 text-slate-600 font-bold cursor-pointer">
          Tutup
        </button>
      </div>
      <!-- Print-only Title & North Arrow -->
      <div v-if="printLayoutMode" class="print-only-header hidden fixed top-3 left-4 z-[999] bg-white/95 border border-slate-400 rounded-xl px-4 py-2 shadow">
        <div class="text-base font-black text-slate-900">{{ printTitle || 'Peta Ekoregion GEOSTEVIA' }}</div>
        <div class="text-[10px] text-slate-600">Skala {{ numericScaleText }} · Koordinat {{ coords }}</div>
      </div>

      <!-- BOTTOM STATUS BAR -->
      <div class="absolute bottom-0 inset-x-0 z-[500] bg-white/95 backdrop-blur-xs border-t border-slate-200 px-3 py-1 flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-600">
        <div class="flex items-center gap-3">
          <span class="flex items-center gap-1.5 font-mono">
            <span class="w-2 h-2 rounded-full bg-emerald-500"></span>
            <strong>Koordinat:</strong> {{ coords }}
          </span>
          <span class="hidden sm:inline font-mono"><strong>Zoom:</strong> {{ zoomLevel }}</span>
          <span class="hidden lg:inline font-mono"><strong>Batas:</strong> {{ bboxText }}</span>
          <span class="hidden md:inline font-bold text-[#0E4D3A]">
            {{ isSplitActive ? `Split (${splitPanes.length} Layar)` : (viewMode === '3d' ? 'Mode 3D Terrain' : 'Mode 2D') }}
          </span>
        </div>
        <div class="text-slate-500 font-medium">
          © EGIS KLH/BPLH · ESRI / BIG / OSM
        </div>
      </div>
    </div>

    <!-- MODAL: INFORMASI DATASET -->
    <div v-if="infoLayer" class="fixed inset-0 z-[1000] bg-slate-900/50 backdrop-blur-xs flex items-center justify-center p-4" @click.self="infoLayer = null">
      <div class="bg-white rounded-2xl shadow-2xl border border-slate-200 w-full max-w-lg overflow-hidden">
        <div class="bg-[#0E4D3A] text-white px-5 py-3.5 flex items-center justify-between">
          <div class="flex items-center gap-2">
            <Info :size="18" />
            <h3 class="font-extrabold text-sm">Informasi Data Geospasial</h3>
          </div>
          <button @click="infoLayer = null" class="text-white/80 hover:text-white cursor-pointer">
            <X :size="18" />
          </button>
        </div>
        <div class="p-5 space-y-4 text-xs">
          <div class="flex items-center gap-2.5">
            <span class="w-3.5 h-3.5 rounded-full shrink-0" :style="{ backgroundColor: infoLayer.color }"></span>
            <div>
              <div class="text-base font-black text-slate-900">{{ infoLayer.name }}</div>
              <div class="text-slate-500">IGT Lingkungan Hidup · EGIS KLH/BPLH</div>
            </div>
          </div>

          <p class="text-slate-600 leading-relaxed bg-slate-50 border border-slate-200 rounded-xl p-3">
            {{ infoLayer.description }}
          </p>

          <div class="grid grid-cols-2 gap-3">
            <div class="border border-slate-200 rounded-xl p-2.5">
              <div class="text-[10px] font-bold uppercase text-slate-400">Tahun Update</div>
              <div class="font-extrabold text-slate-800 mt-0.5">{{ infoLayer.year }}</div>
            </div>
            <div class="border border-slate-200 rounded-xl p-2.5">
              <div class="text-[10px] font-bold uppercase text-slate-400">Skala Peta</div>
              <div class="font-extrabold text-slate-800 mt-0.5">{{ infoLayer.scale }}</div>
            </div>
          </div>

          <div class="space-y-1.5">
            <div class="text-[10px] font-bold uppercase text-slate-400">Service Endpoints</div>
            <div class="bg-slate-100 rounded-lg p-2 font-mono text-[10px] break-all text-slate-700">
              <strong>TMS:</strong> {{ infoLayer.tms }}
            </div>
            <div class="bg-slate-100 rounded-lg p-2 font-mono text-[10px] break-all text-slate-700">
              <strong>WFS:</strong> {{ infoLayer.wfs }}
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- MODAL: SPLIT SCREEN CONFIG (Enterprise, matching screenshot 2) -->
    <div v-if="showSplitModal" class="fixed inset-0 z-[1000] bg-slate-900/50 backdrop-blur-xs flex items-center justify-center p-4" @click.self="showSplitModal = false">
      <div class="bg-white rounded-2xl shadow-2xl border border-slate-200 w-full max-w-md overflow-hidden">
        <div class="bg-[#0E4D3A] text-white px-5 py-3.5 flex items-center justify-between">
          <div class="flex items-center gap-2">
            <LayoutGrid :size="17" />
            <h3 class="font-extrabold text-sm">Split Screen</h3>
          </div>
          <button @click="showSplitModal = false" class="text-white/80 hover:text-white cursor-pointer">
            <X :size="18" />
          </button>
        </div>

        <div class="p-5 space-y-4 text-xs">
          <p class="text-slate-500 leading-snug">
            Pilih layer/basemap (maks. 4). Jumlah item = jumlah layar. Zoom &amp; extent tersinkron.
          </p>

          <!-- Layer aktif -->
          <div>
            <div class="font-extrabold text-slate-800 mb-2">
              Layer IGT ({{ splitSelectedLayers.length }}/4)
            </div>
            <div class="border border-slate-200 rounded-xl max-h-40 overflow-y-auto divide-y divide-slate-100">
              <label
                v-for="l in layers"
                :key="l.id"
                class="flex items-center gap-2.5 px-3 py-2 cursor-pointer hover:bg-slate-50"
              >
                <input
                  type="checkbox"
                  :checked="splitSelectedLayers.includes(l.id)"
                  @change="toggleSplitLayer(l.id)"
                  :disabled="!splitSelectedLayers.includes(l.id) && splitTotalSelected >= 4"
                  class="accent-[#0E4D3A]"
                />
                <span class="text-slate-700 font-semibold">{{ l.name }} ({{ l.scale }})</span>
              </label>
            </div>
          </div>

          <!-- Layout grid -->
          <div v-if="availableSplitLayouts.length">
            <div class="font-extrabold text-slate-800 mb-2">Layout grid</div>
            <div class="grid grid-cols-4 gap-2">
              <button
                v-for="lay in availableSplitLayouts"
                :key="lay.id"
                @click="splitLayout = lay.id"
                class="border rounded-xl p-2 flex flex-col items-center gap-1.5 cursor-pointer transition-all"
                :class="splitLayout === lay.id ? 'border-[#0E4D3A] bg-emerald-50/60 ring-1 ring-[#0E4D3A]' : 'border-slate-200 hover:bg-slate-50'"
              >
                <div class="w-10 h-7 grid gap-0.5" :class="lay.iconGrid">
                  <span
                    v-for="(span, i) in lay.iconCells"
                    :key="i"
                    class="rounded-[2px]"
                    :class="[span, splitLayout === lay.id ? 'bg-[#0E4D3A]' : 'bg-slate-400']"
                  ></span>
                </div>
                <span class="text-[10px] font-bold" :class="splitLayout === lay.id ? 'text-[#0E4D3A]' : 'text-slate-600'">
                  {{ lay.label }}
                </span>
              </button>
            </div>
          </div>

          <!-- Basemap -->
          <div>
            <div class="font-extrabold text-slate-800 mb-1">Basemap ({{ splitSelectedBasemaps.length }}/4)</div>
            <p class="text-[11px] text-slate-400 mb-2">Pilih basemap untuk displit bersama layer.</p>
            <div class="border border-slate-200 rounded-xl max-h-36 overflow-y-auto divide-y divide-slate-100">
              <label
                v-for="b in basemaps"
                :key="b.id"
                class="flex items-center gap-2.5 px-3 py-2 cursor-pointer hover:bg-slate-50"
              >
                <input
                  type="checkbox"
                  :checked="splitSelectedBasemaps.includes(b.id)"
                  @change="toggleSplitBasemap(b.id)"
                  :disabled="!splitSelectedBasemaps.includes(b.id) && splitTotalSelected >= 4"
                  class="accent-[#0E4D3A]"
                />
                <Globe :size="14" class="text-slate-400" />
                <span class="text-slate-700 font-semibold">{{ b.fullLabel }}</span>
              </label>
            </div>
          </div>

          <div class="flex items-center justify-end gap-2 pt-2 border-t border-slate-100">
            <button
              @click="showSplitModal = false"
              class="px-4 py-2 rounded-xl font-bold text-slate-600 hover:bg-slate-100 cursor-pointer"
            >
              BATAL
            </button>
            <button
              @click="startSplitScreen"
              :disabled="splitTotalSelected < 2"
              class="px-5 py-2 rounded-xl font-extrabold bg-[#0E4D3A] hover:bg-[#09382a] text-white cursor-pointer disabled:opacity-40"
            >
              MULAI SPLIT
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- TAB 2: PENJELASAN EKOREGION (Allen Coral Atlas Methods Style) -->
    <EkoregionMethodsView
      v-show="activeTab === 'penjelasan'"
      @open-webgis="activeTab = 'webgis'"
      @open-darat="openLayerInMap(layers[0])"
    />

    <!-- TAB 3: DATA IGT -->
    <div v-show="activeTab === 'data'" class="flex-1 overflow-y-auto bg-slate-50">
      <div class="max-w-6xl mx-auto px-6 py-8 space-y-6">
        <header>
          <h1 class="text-2xl font-black text-slate-900">Katalog IGT Lingkungan Hidup (EGIS KLH/BPLH)</h1>
          <p class="mt-2 text-slate-600 text-sm">
            Daftar layanan Tile Map Service (TMS) untuk visualisasi peta dan Web Feature Service (WFS) untuk query atribut.
          </p>
        </header>

        <div class="bg-white rounded-2xl border border-slate-200 overflow-x-auto shadow-2xs">
          <table class="w-full text-sm">
            <thead class="bg-slate-100 text-slate-600 text-left text-xs uppercase tracking-wider">
              <tr>
                <th class="px-4 py-3">No</th>
                <th class="px-4 py-3">IGT Lingkungan Hidup</th>
                <th class="px-4 py-3">Tahun</th>
                <th class="px-4 py-3">Skala</th>
                <th class="px-4 py-3">TMS</th>
                <th class="px-4 py-3">WFS</th>
                <th class="px-4 py-3">Aksi</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="(l, idx) in layers" :key="l.id" class="border-t border-slate-100 hover:bg-slate-50/70">
                <td class="px-4 py-3 text-slate-500 font-mono text-xs">{{ idx + 1 }}</td>
                <td class="px-4 py-3 font-bold text-slate-800 flex items-center gap-2">
                  <span class="w-2.5 h-2.5 rounded-full shrink-0" :style="{ backgroundColor: l.color }"></span>
                  {{ l.name }}
                </td>
                <td class="px-4 py-3 text-slate-600">{{ l.year }}</td>
                <td class="px-4 py-3 text-slate-600 font-mono text-xs">{{ l.scale }}</td>
                <td class="px-4 py-3">
                  <span class="text-[11px] font-bold rounded-full px-2 py-0.5 bg-emerald-100 text-emerald-700">Aktif</span>
                </td>
                <td class="px-4 py-3">
                  <span class="text-[11px] font-bold rounded-full px-2 py-0.5 bg-emerald-100 text-emerald-700">Aktif (WFS)</span>
                </td>
                <td class="px-4 py-3">
                  <button @click="openLayerInMap(l)" class="text-xs font-bold text-[#0B63CE] hover:underline cursor-pointer">
                    {{ l.active ? 'Lihat di Peta' : 'Tampilkan' }}
                  </button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, watch, onMounted, onBeforeUnmount, nextTick } from 'vue'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import * as maplibregl from 'maplibre-gl'
import 'maplibre-gl/dist/maplibre-gl.css'
import maplibreWorkerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?url'
import * as turf from '@turf/turf'
import api from '../services/api'
import EkoregionMethodsView from '../components/EkoregionMethodsView.vue'
import {
  Map as MapIcon,
  BookOpen,
  Database,
  Layers,
  Search,
  Navigation,
  PlusCircle,
  Eye,
  EyeOff,
  X,
  Plus,
  Minus,
  Home,
  ChevronUp,
  ChevronDown,
  MousePointerClick,
  KeyRound,
  Info,
  Blend,
  GripVertical,
  LayoutGrid,
  Globe,
  Box,
  Compass,
  Maximize2,
  Ruler,
  Square,
  PenTool,
  Upload,
  LocateFixed,
  Route,
  Printer,
  MapPin,
  Activity,
  Hexagon,
  Circle,
  ArrowUp,
  Type,
  MousePointer,
  Pencil,
  Trash2,
  Car,
  Bike,
  Footprints,
  ArrowUpDown,
  RotateCcw,
  Send,
  BarChart3
} from 'lucide-vue-next'
import LandscapeAnalysisPanel from '../components/LandscapeAnalysisPanel.vue'
import '@geoman-io/leaflet-geoman-free'
import '@geoman-io/leaflet-geoman-free/dist/leaflet-geoman.css'

const rootEl = ref(null)
const tabs = [
  { id: 'webgis', label: 'WebGIS', icon: MapIcon },
  { id: 'penjelasan', label: 'Metode', icon: BookOpen },
  { id: 'data', label: 'Data IGT', icon: Database }
]
const activeTab = ref('webgis')
const viewMode = ref('2d') // '2d' | '3d'

const basemaps = [
  {
    id: 'esri-light',
    label: 'Light Gray',
    fullLabel: 'ESRI Light Gray',
    url: 'https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}',
    thumb: 'https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/4/8/13',
    attr: '© Esri'
  },
  {
    id: 'esri-dark',
    label: 'Dark Gray',
    fullLabel: 'ESRI Dark Gray',
    url: 'https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}',
    thumb: 'https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/4/8/13',
    attr: '© Esri'
  },
  {
    id: 'rbi',
    label: 'RBI',
    fullLabel: 'Rupa Bumi Indonesia (BIG)',
    url: 'https://geoservices.big.go.id/rbi/rest/services/BASEMAP/Rupabumi_Indonesia/MapServer/tile/{z}/{y}/{x}',
    thumb: 'https://geoservices.big.go.id/rbi/rest/services/BASEMAP/Rupabumi_Indonesia/MapServer/tile/5/16/26',
    attr: '© BIG'
  },
  {
    id: 'sat',
    label: 'Satelit',
    fullLabel: 'ESRI World Imagery',
    url: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
    thumb: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/4/8/13',
    attr: '© Esri'
  },
  {
    id: 'topo',
    label: 'Topografi',
    fullLabel: 'ESRI World Topo',
    url: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}',
    thumb: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/4/8/13',
    attr: '© Esri'
  },
  {
    id: 'osm',
    label: 'OSM',
    fullLabel: 'OpenStreetMap',
    url: 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',
    thumb: 'https://tile.openstreetmap.org/4/13/8.png',
    attr: '© OpenStreetMap'
  }
]
const basemap = ref('esri-light')
const basemapOpacity = ref(1)
const basemapPanelOpen = ref(false)
const legendOpen = ref(true)
const showCatalog = ref(false)
const showAnalysisPanel = ref(false)
const isDrawingAnalysisAoi = ref(false)
const analysisDrawnAoi = ref(null)
const analysisDrawPoints = ref([])
let analysisDrawLayer = null
let analysisResultLayer = null

function toggleAnalysisPanel() {
  showAnalysisPanel.value = !showAnalysisPanel.value
  if (showAnalysisPanel.value) {
    showCatalog.value = false
  }
}

function startAnalysisDraw() {
  clearAnalysisDraw()
  isDrawingAnalysisAoi.value = true
  if (map) {
    map.doubleClickZoom.disable()
    map.getContainer().style.cursor = 'crosshair'
  }
}

function clearAnalysisDraw() {
  isDrawingAnalysisAoi.value = false
  analysisDrawPoints.value = []
  analysisDrawnAoi.value = null
  if (analysisDrawLayer && map) {
    map.removeLayer(analysisDrawLayer)
    analysisDrawLayer = null
  }
  if (map) {
    map.doubleClickZoom.enable()
    map.getContainer().style.cursor = ''
  }
}

function addAnalysisDrawPoint(latlng) {
  analysisDrawPoints.value.push([latlng.lat, latlng.lng])
  if (!map) return
  if (analysisDrawLayer) map.removeLayer(analysisDrawLayer)
  if (analysisDrawPoints.value.length >= 2) {
    analysisDrawLayer = L.polygon(analysisDrawPoints.value, {
      color: '#047857',
      weight: 2,
      fillColor: '#10b981',
      fillOpacity: 0.25,
    }).addTo(map)
  } else {
    analysisDrawLayer = L.circleMarker(latlng, {
      radius: 5,
      color: '#047857',
      fillColor: '#10b981',
      fillOpacity: 0.9,
    }).addTo(map)
  }
}

function finishAnalysisDraw() {
  if (!isDrawingAnalysisAoi.value || analysisDrawPoints.value.length < 3) return
  isDrawingAnalysisAoi.value = false
  if (map) {
    map.doubleClickZoom.enable()
    map.getContainer().style.cursor = ''
  }
  const ring = analysisDrawPoints.value.map(([lat, lng]) => [lng, lat])
  ring.push(ring[0])
  analysisDrawnAoi.value = {
    type: 'Feature',
    properties: { label: 'AOI Gambar Peta' },
    geometry: { type: 'Polygon', coordinates: [ring] },
  }
}

function onAnalysisResultReady({ geojson }) {
  if (!map || !geojson) return
  if (analysisResultLayer) {
    map.removeLayer(analysisResultLayer)
    analysisResultLayer = null
  }
  analysisResultLayer = L.geoJSON(geojson, {
    style: (feat) => ({
      color: '#0f172a',
      weight: 0.8,
      fillColor: feat?.properties?.zonasi_color || '#10b981',
      fillOpacity: 0.65,
    }),
    onEachFeature: (feat, layer) => {
      const p = feat.properties || {}
      layer.bindPopup(`
        <div style="font-size:12px;line-height:1.4">
          <strong>${p.agg_group || p.unit_label}</strong><br/>
          Luas: ${Number(p.area_ha || 0).toLocaleString('id-ID')} ha<br/>
          Zonasi: <strong>${p.zonasi}</strong> (${p.zonasi_label})<br/>
          IJR: <strong>${p.ijr}</strong> | PGN: ${p.pgn} | GAPR: ${p.gapr}
        </div>
      `)
    },
  }).addTo(map)
  const bounds = analysisResultLayer.getBounds()
  if (bounds.isValid()) {
    map.fitBounds(bounds, { padding: [36, 36] })
  }
}
const catalogFilter = ref('')
const activePanelOpen = ref(true)
const openOpacityId = ref(null)
const infoLayer = ref(null)
const showTokenModal = ref(false)
const identifyMode = ref(true)
const asaToken = ref('102612481aZjxHpeL!')
const wfsLastStatus = ref('')

const currentBasemapLabel = computed(() => basemaps.find(b => b.id === basemap.value)?.fullLabel || 'ESRI Light Gray')
const currentBasemapThumb = computed(() => basemaps.find(b => b.id === basemap.value)?.thumb || basemaps[0].thumb)

const layers = reactive([
  {
    id: '148',
    name: 'Wilayah Ekoregion Darat',
    year: 2025,
    scale: '1:250.000',
    color: '#16A34A',
    description: 'Deliniasi wilayah ekoregion darat Indonesia berdasarkan kesamaan ciri iklim, geologi, geomorfologi, tanah, hidrologi, flora, dan fauna asli.',
    tms: 'https://egis.kemenlh.go.id/layers/tms/public/148_wilayah_ekoregion_darat__1_250_000_/{z}/{x}/{y}/?tileSize=1024',
    wfs: 'https://egis.kemenlh.go.id/data/wfs/148/wlyhekrndr/',
    active: true,
    visible: true,
    opacity: 0.75
  },
  {
    id: '154',
    name: 'Wilayah Ekoregion Laut',
    year: 2025,
    scale: '1:500.000',
    color: '#0284C7',
    description: 'Deliniasi wilayah ekoregion laut Indonesia yang menggambarkan unit ekosistem perairan laut berdasarkan batimetri, oseanografi, dan keanekaragaman hayati.',
    tms: 'https://egis.kemenlh.go.id/layers/tms/public/154_wilayah_ekoregion_laut__1_500_000_/{z}/{x}/{y}/?tileSize=1024',
    wfs: 'https://egis.kemenlh.go.id/data/wfs/154/wlyhekrnlt/',
    active: false,
    visible: true,
    opacity: 0.75
  },
  {
    id: '137',
    name: 'Unit Ekoregion',
    year: 2025,
    scale: '1:250.000',
    color: '#059669',
    description: 'Satuan terkecil dalam Wilayah Ekoregion hasil tumpang susun Karakteristik Bentang Alam (KBA) dan Karakteristik Vegetasi Alami (KVA) beserta informasi Fungsi Lingkungan Hidup.',
    tms: 'https://egis.kemenlh.go.id/layers/tms/public/137_unit_ekoregion_2026/{z}/{x}/{y}/?tileSize=1024',
    wfs: 'https://egis.kemenlh.go.id/data/wfs/137/ekrninds/',
    active: false,
    visible: true,
    opacity: 0.75
  },
  {
    id: '248',
    name: 'Karakteristik Bentang Alam',
    year: 2025,
    scale: '1:250.000',
    color: '#CA8A04',
    description: 'Klasifikasi satuan bentang alam (landform) dan morfogenesis wilayah sebagai komponen penyusun ekoregion darat.',
    tms: 'https://egis.kemenlh.go.id/layers/tms/public/248_karakteristik_bentang_alam__1_250_000_/{z}/{x}/{y}/?tileSize=1024',
    wfs: 'https://egis.kemenlh.go.id/data/wfs/248/krkkbntgal/',
    active: false,
    visible: true,
    opacity: 0.75
  },
  {
    id: '268',
    name: 'Karakteristik Vegetasi Alami',
    year: 2025,
    scale: '1:250.000',
    color: '#15803D',
    description: 'Peta tipe vegetasi alami potensial berdasarkan kondisi iklim, elevasi, dan jenis tanah di seluruh Indonesia.',
    tms: 'https://egis.kemenlh.go.id/layers/tms/public/268_karakteristik_vegetasi_alami__1_250_000_/{z}/{x}/{y}/?tileSize=1024',
    wfs: 'https://egis.kemenlh.go.id/data/wfs/268/krkkvgtsal/',
    active: false,
    visible: true,
    opacity: 0.75
  },
  {
    id: '261',
    name: 'Fungsi Ekosistem Gambut',
    year: 2017,
    scale: '1:250.000',
    color: '#7C3AED',
    description: 'Penetapan fungsi lindung dan fungsi budidaya ekosistem gambut nasional untuk pengendalian kerusakan dan tata air gambut.',
    tms: 'https://egis.kemenlh.go.id/layers/tms/public/261_fungsi_ekosistem_gambut__1_250_000_/{z}/{x}/{y}/?tileSize=1024',
    wfs: 'https://egis.kemenlh.go.id/data/wfs/261/fngseksmgm/',
    active: false,
    visible: true,
    opacity: 0.75
  },
  {
    id: '548',
    name: 'Kesatuan Hidrologis Gambut',
    year: 2022,
    scale: '1:250.000',
    color: '#9333EA',
    description: 'Batas Kesatuan Hidrologis Gambut (KHG) sebagai ekosistem gambut yang terletak di antara dua sungai atau antara sungai dan laut.',
    tms: 'https://egis.kemenlh.go.id/layers/tms/public/548_kesatuan_hidrologis_gambut__1_250_000_/{z}/{x}/{y}/?tileSize=1024',
    wfs: 'https://egis.kemenlh.go.id/data/wfs/548/kstnhdrsgm/',
    active: false,
    visible: true,
    opacity: 0.75
  },
  {
    id: '552',
    name: 'Mangrove Nasional',
    year: 2025,
    scale: '1:25.000',
    color: '#0D9488',
    description: 'Peta Mangrove Nasional skala detail 1:25.000 yang memuat sebaran tutupan dan kerapatan ekosistem mangrove Indonesia.',
    tms: 'https://egis.kemenlh.go.id/layers/tms/public/552_peta_mangrove_nasional__1_25_000_/{z}/{x}/{y}/?tileSize=1024',
    wfs: 'https://egis.kemenlh.go.id/data/wfs/552/ptmngvnsnl/',
    active: false,
    visible: true,
    opacity: 0.85
  },
  {
    id: '550',
    name: 'Pemantauan Sampah Laut',
    year: 2022,
    scale: '1:250.000',
    color: '#E11D48',
    description: 'Sebaran lokasi pemantauan dan penanganan sampah laut pada wilayah pesisir dan perairan Indonesia.',
    tms: 'https://egis.kemenlh.go.id/layers/tms/public/550_pemantauan_sampah_laut__1_250_000_/{z}/{x}/{y}/?tileSize=1024',
    wfs: 'https://egis.kemenlh.go.id/data/wfs/550/sbrnpngnsm/',
    active: false,
    visible: true,
    opacity: 0.85
  }
])

const activeLayers = computed(() => layers.filter(l => l.active))
const visibleLayers = computed(() => layers.filter(l => l.active && l.visible))
const filteredCatalogLayers = computed(() => {
  const q = catalogFilter.value.trim().toLowerCase()
  return q ? layers.filter(l => l.name.toLowerCase().includes(q)) : layers
})

const ecoregionSections = [
  { id: 'eko-01', label: '01 Apa Itu Ekoregion?' },
  { id: 'eko-02', label: '02 Mengapa Ekoregion?' },
  { id: 'eko-03', label: '03 Metodologi Penyusunan' },
  { id: 'eko-04', label: '04 Perubahan SK 8/2018' },
  { id: 'eko-05', label: '05 Pemanfaatan' }
]

const nineConsiderations = [
  'Karakteristik Bentang Alam',
  'Daerah Aliran Sungai (DAS)',
  'Iklim',
  'Flora',
  'Fauna',
  'Sosial Budaya',
  'Ekonomi',
  'Kelembagaan Masyarakat',
  'Hasil Inventarisasi LH'
]

const whyEcoregion = [
  {
    title: 'Amanah UU No. 32 Tahun 2009 (Pasal 5)',
    text: 'Penetapan Wilayah Ekoregion merupakan tahapan wajib dalam Perencanaan Perlindungan dan Pengelolaan Lingkungan Hidup (RPPLH) yang dilaksanakan oleh Menteri.'
  },
  {
    title: 'Unit Analisis D3TLH & Jasa Ekosistem',
    text: 'Menjadi unit spasial dasar dalam penetapan Daya Dukung dan Daya Tampung Lingkungan Hidup (D3TLH) serta arah RPPLH.'
  },
  {
    title: 'Landasan Perencanaan Tata Ruang',
    text: 'Memberikan pemahaman sifat, potensi, dan limitasi lahan untuk perencanaan tata ruang (spatial planning) tingkat Nasional hingga Kabupaten/Kota.'
  },
  {
    title: 'Sinergi Lintas Batas Administrasi',
    text: 'Memperkuat kerja sama pengelolaan dan perlindungan lingkungan hidup yang melampaui batas administratif provinsi/kabupaten.'
  }
]

const ecoregionTimeline = [
  { year: '2013', title: 'Peta Ekonusa', desc: 'Dikembangkan KLH bersama BIG dan akademisi sebagai cikal bakal pemetaan ekoregion.' },
  { year: '2018', title: 'SK MenLHK No. 8/2018', desc: 'Penetapan Kompleks Ekoregion Darat & Laut berbasis KBA pada skala 1:500.000.' },
  { year: '2021', title: 'SK MenLHK No. 1272/2021', desc: 'Penetapan Karakteristik Bentang Alam (KBA) dan Vegetasi Alami (KVA) skala 1:250.000.' },
  { year: '2025', title: 'Perubahan SK 8/2018', desc: 'Pendetilan 117 Wilayah Ekoregion Darat skala 1:250.000 & pembaruan 18 Ekoregion Laut.' }
]

const methodologySteps = [
  { title: 'KBA (Abiotik)', desc: 'Disusun dari DEM, Geologi, dan Sistem Lahan; merepresentasikan morfologi, morfogenesa, dan litologi.' },
  { title: 'KVA (Biotik)', desc: 'Integrasi KBA dan Iklim; merepresentasikan tipe vegetasi alami dan ekosistem Indonesia.' },
  { title: 'Unit Ekoregion', desc: 'Tumpang susun KBA + KVA sebagai satuan terkecil penciri potensi dan limitasi ekosistem.' },
  { title: 'Wilayah Ekoregion Darat', desc: 'Pengelompokan Unit Ekoregion serumpun (1:250.000) disertai toponimi sosial-budaya/endemik.' }
]

const islandCounts = [
  { name: 'Sumatera', count: 21 },
  { name: 'Jawa', count: 24 },
  { name: 'Kalimantan', count: 9 },
  { name: 'Bali & Nusra', count: 6 },
  { name: 'Sulawesi', count: 19 },
  { name: 'Kep. Maluku', count: 13 },
  { name: 'Papua', count: 25 }
]

// ---------------- 2D LEAFLET STATE ----------------
const mapEl = ref(null)
const coords = ref('-2.50000, 118.00000')
const zoomLevel = ref(5)
const bboxText = ref('-')
const searchQuery = ref('')
const searching = ref(false)

let map = null
let baseTileLayer = null
const tmsInstances = new Map()
let wfsHighlightLayer = null

// ---------------- 3D MAPLIBRE STATE ----------------
const map3dEl = ref(null)
let map3d = null
let middleDragCleanup = null
const sceneProjection = ref('globe') // 'globe' | 'mercator'
const terrainExaggeration = ref(2.0)
const hillshadeEnabled = ref(true)
const hillshadeIntensity = ref(0.55)
const scenePitch = ref(58)
const sceneBearing = ref(-15)
const scenePanelOpen = ref(true)

const expandSubdomains = (url) =>
  url.includes('{s}') ? ['a', 'b', 'c'].map(s => url.replace('{s}', s)) : [url]

const init3DMap = () => {
  if (map3d || !map3dEl.value) return
  maplibregl.setWorkerUrl(maplibreWorkerUrl)
  const center = map ? map.getCenter() : { lat: -2.5, lng: 118 }
  const zoom = map ? Math.max(2, map.getZoom() - 0.5) : 4.5

  const base = basemaps.find(b => b.id === basemap.value)
  const sources = {
    'terrain-dem': {
      type: 'raster-dem',
      tiles: ['https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png'],
      encoding: 'terrarium',
      tileSize: 256,
      maxzoom: 14
    },
    'basemap-src': {
      type: 'raster',
      tiles: expandSubdomains(base.url),
      tileSize: 256
    }
  }
  const styleLayers = [
    {
      id: 'basemap-layer',
      type: 'raster',
      source: 'basemap-src',
      paint: { 'raster-opacity': basemapOpacity.value }
    }
  ]

  for (const l of [...layers].reverse()) {
    sources[`tms-${l.id}`] = {
      type: 'raster',
      tiles: [l.tms],
      tileSize: 256
    }
    styleLayers.push({
      id: `tms-layer-${l.id}`,
      type: 'raster',
      source: `tms-${l.id}`,
      layout: { visibility: l.active && l.visible ? 'visible' : 'none' },
      paint: { 'raster-opacity': l.opacity }
    })
  }

  styleLayers.push({
    id: 'terrain-hillshade',
    type: 'hillshade',
    source: 'terrain-dem',
    layout: { visibility: hillshadeEnabled.value ? 'visible' : 'none' },
    paint: {
      'hillshade-exaggeration': hillshadeIntensity.value,
      'hillshade-shadow-color': 'rgba(15, 23, 42, 0.45)',
      'hillshade-highlight-color': 'rgba(255, 255, 255, 0.30)',
      'hillshade-accent-color': 'rgba(15, 23, 42, 0.25)',
      'hillshade-illumination-direction': 315
    }
  })

  map3d = new maplibregl.Map({
    container: map3dEl.value,
    center: [center.lng, center.lat],
    zoom,
    pitch: scenePitch.value,
    bearing: sceneBearing.value,
    maxPitch: 85,
    dragRotate: true,
    pitchWithRotate: true,
    touchPitch: true,
    touchZoomRotate: true,
    style: {
      version: 8,
      projection: { type: sceneProjection.value },
      sky: {
        'sky-color': '#1e3a8a',
        'horizon-color': '#cbd5e1',
        'atmosphere-blend': 0.85
      },
      sources,
      layers: styleLayers,
      terrain: { source: 'terrain-dem', exaggeration: terrainExaggeration.value }
    }
  })

  map3d.on('load', () => {
    map3d?.resize()
  })
  map3d.on('move', () => {
    if (!map3d) return
    scenePitch.value = Math.round(map3d.getPitch())
    sceneBearing.value = Math.round(map3d.getBearing())
  })
  map3d.on('mousemove', (e) => {
    coords.value = `${e.lngLat.lat.toFixed(5)}, ${e.lngLat.lng.toFixed(5)}`
  })
  map3d.on('moveend', () => {
    if (!map3d || viewMode.value !== '3d') return
    zoomLevel.value = Math.round(map3d.getZoom())
    const b = map3d.getBounds()
    bboxText.value = `${b.getWest().toFixed(3)}, ${b.getSouth().toFixed(3)}, ${b.getEast().toFixed(3)}, ${b.getNorth().toFixed(3)}`
  })
  map3d.on('click', (e) => {
    queryWfsAtPoint({ lat: e.lngLat.lat, lng: e.lngLat.lng }, map3d, true)
  })

  // Middle-mouse (scroll wheel click + drag) tilt & rotate like ArcGIS Pro 3D Scene
  const canvas = map3d.getCanvas()
  let isMiddleDragging = false
  let dragStartX = 0
  let dragStartY = 0
  let dragStartBearing = 0
  let dragStartPitch = 0

  const onMiddleMouseDown = (e) => {
    if (e.button !== 1 || !map3d) return
    e.preventDefault()
    e.stopPropagation()
    isMiddleDragging = true
    dragStartX = e.clientX
    dragStartY = e.clientY
    dragStartBearing = map3d.getBearing()
    dragStartPitch = map3d.getPitch()
    canvas.style.cursor = 'grabbing'
  }
  const onMiddleMouseMove = (e) => {
    if (!isMiddleDragging || !map3d) return
    const dx = e.clientX - dragStartX
    const dy = e.clientY - dragStartY
    const nextBearing = dragStartBearing + dx * 0.35
    const nextPitch = Math.max(0, Math.min(85, dragStartPitch - dy * 0.35))
    map3d.jumpTo({ bearing: nextBearing, pitch: nextPitch })
  }
  const onMiddleMouseUp = () => {
    if (!isMiddleDragging) return
    isMiddleDragging = false
    canvas.style.cursor = ''
  }
  const onMiddleAuxClick = (e) => {
    if (e.button === 1) e.preventDefault()
  }

  canvas.addEventListener('mousedown', onMiddleMouseDown)
  canvas.addEventListener('auxclick', onMiddleAuxClick)
  window.addEventListener('mousemove', onMiddleMouseMove)
  window.addEventListener('mouseup', onMiddleMouseUp)
  window.addEventListener('blur', onMiddleMouseUp)

  middleDragCleanup = () => {
    canvas.removeEventListener('mousedown', onMiddleMouseDown)
    canvas.removeEventListener('auxclick', onMiddleAuxClick)
    window.removeEventListener('mousemove', onMiddleMouseMove)
    window.removeEventListener('mouseup', onMiddleMouseUp)
    window.removeEventListener('blur', onMiddleMouseUp)
  }
}

const setSceneProjection = (type) => {
  sceneProjection.value = type
  if (map3d) map3d.setProjection({ type })
}

const updateTerrainExaggeration = (val) => {
  const num = Math.max(0.5, Math.min(5, Number(val)))
  terrainExaggeration.value = num
  if (map3d && map3d.isStyleLoaded()) {
    map3d.setTerrain({ source: 'terrain-dem', exaggeration: num })
  }
}

const toggleHillshade = () => {
  hillshadeEnabled.value = !hillshadeEnabled.value
  if (map3d && map3d.getLayer('terrain-hillshade')) {
    map3d.setLayoutProperty('terrain-hillshade', 'visibility', hillshadeEnabled.value ? 'visible' : 'none')
  }
}

const updateHillshadeIntensity = (val) => {
  const num = Number(val)
  hillshadeIntensity.value = num
  if (map3d && map3d.getLayer('terrain-hillshade')) {
    map3d.setPaintProperty('terrain-hillshade', 'hillshade-exaggeration', num)
  }
}

const adjust3DCamera = (dPitch, dBearing) => {
  if (!map3d) return
  const nextPitch = Math.max(0, Math.min(85, map3d.getPitch() + dPitch))
  const nextBearing = map3d.getBearing() + dBearing
  map3d.easeTo({ pitch: nextPitch, bearing: nextBearing, duration: 350 })
}

const flyToRelief = (lng, lat, zoom = 11) => {
  if (!map3d) return
  map3d.flyTo({ center: [lng, lat], zoom, pitch: 72, bearing: -20, duration: 1400 })
}

const sync3DLayers = () => {
  if (!map3d || !map3d.isStyleLoaded()) return
  for (const l of layers) {
    const lid = `tms-layer-${l.id}`
    if (!map3d.getLayer(lid)) continue
    map3d.setLayoutProperty(lid, 'visibility', l.active && l.visible ? 'visible' : 'none')
    map3d.setPaintProperty(lid, 'raster-opacity', l.opacity)
  }
}

const setViewMode = async (mode) => {
  if (mode === viewMode.value) return
  viewMode.value = mode
  await nextTick()
  if (mode === '3d') {
    if (!map3d) {
      init3DMap()
    } else {
      const c = map.getCenter()
      map3d.resize()
      map3d.jumpTo({ center: [c.lng, c.lat], zoom: Math.max(2, map.getZoom() - 0.5), pitch: 52 })
      sync3DLayers()
    }
  } else if (map) {
    map.invalidateSize()
    if (map3d) {
      const c = map3d.getCenter()
      map.setView([c.lat, c.lng], Math.round(map3d.getZoom() + 0.5))
    }
  }
}

const reset3DTilt = () => {
  map3d?.easeTo({ pitch: 0, bearing: 0, duration: 500 })
}

// ---------------- 2D LAYER SYNC ----------------
const applyBasemap = () => {
  const b = basemaps.find(x => x.id === basemap.value)
  if (map) {
    if (baseTileLayer) map.removeLayer(baseTileLayer)
    baseTileLayer = L.tileLayer(b.url, {
      attribution: b.attr,
      maxZoom: 19,
      opacity: basemapOpacity.value
    }).addTo(map)
    baseTileLayer.bringToBack()
  }
  if (map3d && map3d.getSource('basemap-src')) {
    map3d.getSource('basemap-src').setTiles(expandSubdomains(b.url))
  }
}

const syncTmsLayers = () => {
  if (map) {
    // Re-add in reverse order so index 0 in activeLayers sits on top
    for (const tl of tmsInstances.values()) {
      map.removeLayer(tl)
    }
    tmsInstances.clear()
    const ordered = [...layers].reverse()
    for (const l of ordered) {
      if (l.active && l.visible) {
        if (l.isLocalUpload && l.geojsonData) {
          const gjLayer = L.geoJSON(l.geojsonData, {
            style: { color: l.color || '#7C3AED', weight: 2, fillColor: l.color || '#7C3AED', fillOpacity: l.opacity * 0.45 },
            pointToLayer: (_, latlng) => L.circleMarker(latlng, { radius: 6, color: l.color || '#7C3AED', fillColor: l.color || '#7C3AED', fillOpacity: l.opacity }),
            onEachFeature: (feat, ly) => {
              const rows = Object.entries(feat.properties || {}).slice(0, 10).map(([k, v]) => `<tr><td class="pr-2 font-bold text-slate-500">${escapeHtml(k)}</td><td>${escapeHtml(v ?? '-')}</td></tr>`).join('')
              if (rows) ly.bindPopup(`<table class="text-[11px]">${rows}</table>`)
            }
          }).addTo(map)
          tmsInstances.set(l.id, gjLayer)
        } else if (l.isWms && l.wmsUrl) {
          const wmsLayer = L.tileLayer.wms(l.wmsUrl, {
            layers: l.wmsLayers || '',
            format: 'image/png',
            transparent: true,
            opacity: l.opacity
          }).addTo(map)
          tmsInstances.set(l.id, wmsLayer)
        } else {
          const tl = L.tileLayer(l.tms, {
            tileSize: 256,
            opacity: l.opacity,
            maxZoom: 18
          }).addTo(map)
          tmsInstances.set(l.id, tl)
        }
      }
    }
  }
  sync3DLayers()
}

watch(basemap, applyBasemap)
watch(basemapOpacity, (val) => {
  if (baseTileLayer) baseTileLayer.setOpacity(val)
  if (map3d && map3d.getLayer('basemap-layer')) {
    map3d.setPaintProperty('basemap-layer', 'raster-opacity', val)
  }
})

const toggleLayerActive = (l) => {
  l.active = !l.active
  if (l.active) l.visible = true
  syncTmsLayers()
}
const toggleLayerVisible = (l) => {
  l.visible = !l.visible
  syncTmsLayers()
}
const removeLayer = (l) => {
  l.active = false
  if (openOpacityId.value === l.id) openOpacityId.value = null
  syncTmsLayers()
}
const updateLayerOpacity = (l) => {
  const tl = tmsInstances.get(l.id)
  if (tl) tl.setOpacity(l.opacity)
  if (map3d && map3d.getLayer(`tms-layer-${l.id}`)) {
    map3d.setPaintProperty(`tms-layer-${l.id}`, 'raster-opacity', l.opacity)
  }
}
const clearAllLayers = () => {
  layers.forEach(l => { l.active = false })
  openOpacityId.value = null
  syncTmsLayers()
}
const moveLayer = (activeIdx, dir) => {
  const act = activeLayers.value
  const targetIdx = activeIdx + dir
  if (targetIdx < 0 || targetIdx >= act.length) return
  const a = layers.indexOf(act[activeIdx])
  const b = layers.indexOf(act[targetIdx])
  const tmp = layers[a]
  layers[a] = layers[b]
  layers[b] = tmp
  syncTmsLayers()
}
const openLayerInMap = (l) => {
  l.active = true
  l.visible = true
  activeTab.value = 'webgis'
  syncTmsLayers()
}

// ---------------- ZOOM & SEARCH ----------------
const zoomIn = () => (viewMode.value === '3d' ? map3d?.zoomIn() : map?.zoomIn())
const zoomOut = () => (viewMode.value === '3d' ? map3d?.zoomOut() : map?.zoomOut())
const resetView = () => {
  if (viewMode.value === '3d') {
    map3d?.flyTo({ center: [118, -2.5], zoom: 4.5, pitch: 52, bearing: -12 })
  } else {
    map?.setView([-2.5, 118], 5)
  }
}

const toggleFullscreen = () => {
  if (!document.fullscreenElement) {
    rootEl.value?.requestFullscreen?.()
  } else {
    document.exitFullscreen?.()
  }
}

const searchLocation = async () => {
  const q = searchQuery.value.trim()
  if (!q) return
  searching.value = true
  try {
    const res = await fetch(`https://nominatim.openstreetmap.org/search?format=json&limit=1&countrycodes=id&q=${encodeURIComponent(q)}`)
    const data = await res.json()
    if (data?.length) {
      const lat = parseFloat(data[0].lat)
      const lon = parseFloat(data[0].lon)
      if (viewMode.value === '3d' && map3d) {
        map3d.flyTo({ center: [lon, lat], zoom: 10, pitch: 55 })
      } else if (map) {
        map.flyTo([lat, lon], 10, { duration: 1.0 })
        L.popup().setLatLng([lat, lon]).setContent(`<div class="text-xs font-bold">${data[0].display_name}</div>`).openOn(map)
      }
    }
  } catch {
    // ignore
  } finally {
    searching.value = false
  }
}

// ---------------- MEASUREMENT TOOLS (2D) ----------------
const measureMode = ref(null) // null | 'distance' | 'area'
const measureResult = ref('')
let measurePoints = []
let measureLayerGroup = null

const activeToolPanel = ref(null) // null | 'measure' | 'draw' | 'upload' | 'route'
const savedMeasurements = ref([])
let lastMeasureNumeric = 0
let lastMeasureUnit = ''

const toggleToolPanel = (panel) => {
  if (activeToolPanel.value === panel) {
    closeToolPanel()
    return
  }
  stopDrawingMode()
  routePickTarget.value = null
  if (panel !== 'measure') measureMode.value = null
  else if (!measureMode.value) measureMode.value = 'distance'
  activeToolPanel.value = panel
  showDrawPanel.value = panel === 'draw'
  showRoutePanel.value = panel === 'route'
}

const closeToolPanel = () => {
  activeToolPanel.value = null
  showDrawPanel.value = false
  showRoutePanel.value = false
  routePickTarget.value = null
  stopDrawingMode()
  measureMode.value = null
}

const clearMeasure = () => {
  measurePoints = []
  measureResult.value = ''
  lastMeasureNumeric = 0
  lastMeasureUnit = ''
  measureLayerGroup?.clearLayers()
}

const toggleMeasure = (mode) => {
  measureMode.value = mode
  clearMeasure()
}

const addMeasurePoint = (latlng) => {
  if (!map) return
  if (!measureLayerGroup) measureLayerGroup = L.layerGroup().addTo(map)
  measurePoints.push([latlng.lng, latlng.lat])
  L.circleMarker(latlng, { radius: 4, color: '#4F46E5', fillColor: '#fff', fillOpacity: 1, weight: 2 }).addTo(measureLayerGroup)

  if (measureMode.value === 'distance' && measurePoints.length >= 2) {
    const line = turf.lineString(measurePoints)
    const km = turf.length(line, { units: 'kilometers' })
    L.polyline(measurePoints.map(p => [p[1], p[0]]), { color: '#4F46E5', weight: 2.5, dashArray: '5,5' }).addTo(measureLayerGroup)
    if (km < 1) {
      lastMeasureNumeric = Number((km * 1000).toFixed(2))
      lastMeasureUnit = 'm'
      measureResult.value = `${lastMeasureNumeric} m`
    } else {
      lastMeasureNumeric = Number(km.toFixed(3))
      lastMeasureUnit = 'km'
      measureResult.value = `${lastMeasureNumeric} km`
    }
  } else if (measureMode.value === 'area' && measurePoints.length >= 3) {
    const ring = [...measurePoints, measurePoints[0]]
    const poly = turf.polygon([ring])
    const m2 = turf.area(poly)
    const ha = m2 / 10000
    measureLayerGroup.eachLayer(ly => { if (ly instanceof L.Polygon) measureLayerGroup.removeLayer(ly) })
    L.polygon(measurePoints.map(p => [p[1], p[0]]), { color: '#4F46E5', weight: 2, fillOpacity: 0.15 }).addTo(measureLayerGroup)
    lastMeasureNumeric = Number(ha.toFixed(3))
    lastMeasureUnit = 'ha'
    measureResult.value = ha >= 100 ? `${(m2 / 1e6).toFixed(2)} km² (${ha.toFixed(1)} ha)` : `${ha.toFixed(2)} ha`
  }
}

const saveCurrentMeasurement = () => {
  if (!measureResult.value || !measurePoints.length) return
  const isArea = measureMode.value === 'area'
  const geom = isArea
    ? { type: 'Polygon', coordinates: [[...measurePoints, measurePoints[0]]] }
    : { type: 'LineString', coordinates: [...measurePoints] }
  savedMeasurements.value.push({
    id: Date.now(),
    type: isArea ? 'Luas' : 'Jarak',
    valueText: measureResult.value,
    numericValue: lastMeasureNumeric,
    unit: lastMeasureUnit,
    geometry: geom
  })
  clearMeasure()
}

const exportMeasurements = async (fmt) => {
  if (!savedMeasurements.value.length) return
  if (fmt === 'csv') {
    const header = 'No,Tipe,Hasil,Nilai,Satuan\n'
    const rows = savedMeasurements.value
      .map((m, i) => `${i + 1},"${m.type}","${m.valueText}",${m.numericValue},"${m.unit}"`)
      .join('\n')
    const blob = new Blob([header + rows], { type: 'text/csv;charset=utf-8' })
    const a = document.createElement('a')
    a.href = URL.createObjectURL(blob)
    a.download = 'hasil_pengukuran_webgis.csv'
    a.click()
    return
  }
  const fc = {
    type: 'FeatureCollection',
    features: savedMeasurements.value.map((m, i) => ({
      type: 'Feature',
      properties: { id: i + 1, tipe: m.type, hasil: m.valueText, nilai: m.numericValue, satuan: m.unit },
      geometry: m.geometry
    }))
  }
  if (fmt === 'geojson') {
    const blob = new Blob([JSON.stringify(fc, null, 2)], { type: 'application/geo+json' })
    const a = document.createElement('a')
    a.href = URL.createObjectURL(blob)
    a.download = 'hasil_pengukuran_webgis.geojson'
    a.click()
  } else if (fmt === 'shp') {
    try {
      const res = await api.post('/sdi/tools/geojson-to-shp', { name: 'pengukuran_webgis', geojson: fc }, { responseType: 'blob' })
      const a = document.createElement('a')
      a.href = URL.createObjectURL(new Blob([res.data]))
      a.download = 'pengukuran_webgis_shp.zip'
      a.click()
    } catch {
      window.alert('Gagal mengonversi ke SHP (.zip). Pastikan backend berjalan.')
    }
  }
}

// ---------------- WFS IDENTIFY ----------------
const escapeHtml = (val) =>
  String(val).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')

let ekoregionLookupCache = null
let ekoregionLookupPromise = null

const loadEkoregionLookup = async () => {
  if (ekoregionLookupCache) return ekoregionLookupCache
  if (!ekoregionLookupPromise) {
    ekoregionLookupPromise = fetch('/ekoregion/ekoregion_lookup.json')
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        ekoregionLookupCache = data
        return data
      })
      .catch(() => null)
  }
  return ekoregionLookupPromise
}

const normalizeLookupKey = (val) =>
  String(val || '')
    .trim()
    .replace(/\s+/g, ' ')
    .toLowerCase()

const findEkoregionInfo = (layerId, props) => {
  if (!ekoregionLookupCache || !props) return null
  const p = Object.fromEntries(Object.entries(props).map(([k, v]) => [k.toLowerCase(), v]))

  const lookupIn = (dict, rawVal) => {
    const key = normalizeLookupKey(rawVal)
    if (!key || !dict) return null
    if (dict[key]) return dict[key]
    const matchedKey = Object.keys(dict).find((k) => normalizeLookupKey(k) === key)
    return matchedKey ? dict[matchedKey] : null
  }

  if (layerId === '248') {
    const item = lookupIn(ekoregionLookupCache.kba, p.kba_250 || p.kba || p.nama_kba)
    return item ? { badge: 'Karakteristik Bentang Alam (KBA)', title: item.nama, deskripsi: item.deskripsi, fungsi: item.fungsi } : null
  }
  if (layerId === '268') {
    const item = lookupIn(ekoregionLookupCache.kva, p.kva_250 || p.kva || p.nama_kva)
    return item ? { badge: 'Karakteristik Vegetasi Alami (KVA)', title: item.nama, deskripsi: item.deskripsi, fungsi: item.fungsi } : null
  }
  if (layerId === '137' || layerId === '148') {
    let item = lookupIn(
      ekoregionLookupCache.ue,
      p.unit_250 || p.ue || p.unit_ekoregion || p.nama_ue || p.ekoregion
    )
    if (!item && (p.kba_250 || p.kba) && (p.kva_250 || p.kva)) {
      const kbaKey = normalizeLookupKey(p.kba_250 || p.kba)
      const kvaKey = normalizeLookupKey(p.kva_250 || p.kva)
      item = Object.values(ekoregionLookupCache.ue || {}).find(
        (u) => normalizeLookupKey(u.kba) === kbaKey && normalizeLookupKey(u.kva) === kvaKey
      ) || null
    }
    return item ? { badge: 'Unit Ekoregion (UE)', title: item.nama, deskripsi: item.deskripsi, fungsi: item.fungsi } : null
  }
  return null
}

const formatFeaturePopup = (layerName, color, props, layerId = null) => {
  const info = findEkoregionInfo(layerId, props)
  const infoBlock = info
    ? `<div class="rounded-lg border border-emerald-200 bg-emerald-50/70 p-2.5 space-y-2 max-h-52 overflow-y-auto">
        <div>
          <div class="text-[9px] font-extrabold uppercase tracking-wider text-emerald-700">${escapeHtml(info.badge)}</div>
          <div class="text-[11px] font-bold text-slate-900 leading-snug">${escapeHtml(info.title)}</div>
        </div>
        ${
          info.deskripsi
            ? `<div>
                <div class="text-[10px] font-extrabold text-slate-700 uppercase">Deskripsi</div>
                <p class="text-[11px] text-slate-700 leading-relaxed mt-0.5">${escapeHtml(info.deskripsi)}</p>
              </div>`
            : ''
        }
        ${
          info.fungsi
            ? `<div>
                <div class="text-[10px] font-extrabold text-slate-700 uppercase">Fungsi</div>
                <p class="text-[11px] text-slate-700 leading-relaxed mt-0.5">${escapeHtml(info.fungsi)}</p>
              </div>`
            : ''
        }
      </div>`
    : ''

  const entries = Object.entries(props || {}).filter(
    ([k, v]) => v !== null && v !== '' && !k.startsWith('_') && k !== 'the_geom'
  )
  const rows = entries
    .map(
      ([k, v]) =>
        `<tr class="border-t border-slate-100">
          <td class="py-1 pr-2 text-[10px] font-bold text-slate-500 uppercase align-top whitespace-nowrap">${escapeHtml(k)}</td>
          <td class="py-1 text-[11px] text-slate-800 break-words">${escapeHtml(v)}</td>
        </tr>`
    )
    .join('')
  return `
    <div class="text-xs space-y-2 min-w-[250px] max-w-[380px]">
      <div class="flex items-center gap-1.5 border-b border-slate-200 pb-1.5">
        <span class="w-2.5 h-2.5 rounded-full shrink-0" style="background:${color}"></span>
        <span class="font-extrabold text-slate-900">${escapeHtml(layerName)}</span>
      </div>
      ${infoBlock}
      ${rows ? `<div class="max-h-44 overflow-y-auto"><table class="w-full text-left">${rows}</table></div>` : '<div class="text-[11px] text-slate-500">Fitur ditemukan.</div>'}
    </div>`
}

const queryWfsAtPoint = async (latlng, targetMap = map, is3d = false, customCandidates = null) => {
  if (!identifyMode.value) return
  const list = customCandidates || visibleLayers.value
  if (!list.length) return

  if (!is3d && wfsHighlightLayer && targetMap) {
    targetMap.removeLayer(wfsHighlightLayer)
    wfsHighlightLayer = null
  }

  const z = is3d ? Math.round(targetMap.getZoom()) : targetMap.getZoom()
  const delta = z >= 13 ? 0.002 : z >= 9 ? 0.01 : 0.05
  const bbox = `${latlng.lng - delta},${latlng.lat - delta},${latlng.lng + delta},${latlng.lat + delta}`

  const popup = is3d
    ? new maplibregl.Popup({ maxWidth: '400px' }).setLngLat([latlng.lng, latlng.lat]).setHTML('<div class="text-xs text-slate-600">Mengambil atribut WFS...</div>').addTo(targetMap)
    : L.popup({ maxWidth: 400 }).setLatLng(latlng).setContent('<div class="text-xs text-slate-600">Mengambil atribut WFS...</div>').openOn(targetMap)

  const setHtml = (html) => (is3d ? popup.setHTML(html) : popup.setContent(html))
  const lookupPromise = loadEkoregionLookup()

  for (const target of list) {
    if (!target.wfs) continue
    const wfsUrl = `${target.wfs}?bbox=${bbox}&geomsel=geometry&geomcol=the_geom&_rown=1&_page=1`
    try {
      const fetchOpts = target.isSdi ? {} : { headers: { Authorization: `Asa-Token ${asaToken.value.trim()}` } }
      const res = await fetch(wfsUrl, fetchOpts)
      wfsLastStatus.value = `HTTP ${res.status} (${target.name})`
      if (!res.ok) continue
      const geojson = await res.json()
      const features = geojson?.features || []
      if (features.length > 0) {
        const feat = features[0]
        await lookupPromise
        if (!is3d && feat.geometry) {
          wfsHighlightLayer = L.geoJSON(feat, {
            style: { color: '#0B63CE', weight: 2.5, fillColor: '#3B82F6', fillOpacity: 0.25 }
          }).addTo(targetMap)
        }
        setHtml(formatFeaturePopup(target.name, target.color, feat.properties, target.id))
        return
      }
    } catch {
      wfsLastStatus.value = `Network/CORS error`
    }
  }

  setHtml('<div class="text-xs text-slate-500">Tidak ada fitur WFS ditemukan di titik ini.</div>')
}

// ---------------- ENTERPRISE SPLIT SCREEN ----------------
const showSplitModal = ref(false)
const isSplitActive = ref(false)
const splitSelectedLayers = ref([])
const splitSelectedBasemaps = ref([])
const splitLayout = ref('cols')
const splitPanes = ref([])
const splitMapEls = new Map()
let splitMaps = []
let isSyncingSplit = false

const splitTotalSelected = computed(() => splitSelectedLayers.value.length + splitSelectedBasemaps.value.length)

const availableSplitLayouts = computed(() => {
  const n = splitTotalSelected.value
  if (n === 2) {
    return [
      { id: '2col', label: '2 Kolom', iconGrid: 'grid-cols-2', iconCells: ['col-span-1', 'col-span-1'] },
      { id: '2row', label: '2 Baris', iconGrid: 'grid-rows-2', iconCells: ['row-span-1', 'row-span-1'] }
    ]
  }
  if (n === 3) {
    return [
      { id: '3col', label: '3 Kolom', iconGrid: 'grid-cols-3', iconCells: ['col-span-1', 'col-span-1', 'col-span-1'] },
      { id: '3row', label: '3 Baris', iconGrid: 'grid-rows-3', iconCells: ['row-span-1', 'row-span-1', 'row-span-1'] },
      { id: '1top2', label: '1 Atas + 2', iconGrid: 'grid-cols-2 grid-rows-2', iconCells: ['col-span-2', 'col-span-1', 'col-span-1'] },
      { id: '2top1', label: '2 Atas + 1', iconGrid: 'grid-cols-2 grid-rows-2', iconCells: ['col-span-1', 'col-span-1', 'col-span-2'] }
    ]
  }
  if (n === 4) {
    return [
      { id: '4col', label: '4 Kolom', iconGrid: 'grid-cols-4', iconCells: ['col-span-1', 'col-span-1', 'col-span-1', 'col-span-1'] },
      { id: '2x2', label: '2×2 Grid', iconGrid: 'grid-cols-2 grid-rows-2', iconCells: ['col-span-1', 'col-span-1', 'col-span-1', 'col-span-1'] },
      { id: '1top3', label: '1 Atas + 3', iconGrid: 'grid-cols-3 grid-rows-2', iconCells: ['col-span-3', 'col-span-1', 'col-span-1', 'col-span-1'] }
    ]
  }
  return []
})

watch(availableSplitLayouts, (list) => {
  if (list.length && !list.some(x => x.id === splitLayout.value)) {
    splitLayout.value = list[0].id
  }
})

const splitGridClass = computed(() => {
  const id = splitLayout.value
  if (id === '2col') return 'grid-cols-2 grid-rows-1'
  if (id === '2row') return 'grid-cols-1 grid-rows-2'
  if (id === '3col') return 'grid-cols-3 grid-rows-1'
  if (id === '3row') return 'grid-cols-1 grid-rows-3'
  if (id === '1top2' || id === '2top1' || id === '2x2') return 'grid-cols-2 grid-rows-2'
  if (id === '4col') return 'grid-cols-4 grid-rows-1'
  if (id === '1top3') return 'grid-cols-3 grid-rows-2'
  return 'grid-cols-2'
})

const splitPaneSpanClass = (idx) => {
  if (splitLayout.value === '1top2' && idx === 0) return 'col-span-2'
  if (splitLayout.value === '2top1' && idx === 2) return 'col-span-2'
  if (splitLayout.value === '1top3' && idx === 0) return 'col-span-3'
  return ''
}

const openSplitModal = () => {
  splitSelectedLayers.value = activeLayers.value.slice(0, 3).map(l => l.id)
  splitSelectedBasemaps.value = splitSelectedLayers.value.length < 2 ? [basemap.value] : []
  showSplitModal.value = true
}

const toggleSplitLayer = (id) => {
  const i = splitSelectedLayers.value.indexOf(id)
  if (i >= 0) splitSelectedLayers.value.splice(i, 1)
  else if (splitTotalSelected.value < 4) splitSelectedLayers.value.push(id)
}

const toggleSplitBasemap = (id) => {
  const i = splitSelectedBasemaps.value.indexOf(id)
  if (i >= 0) splitSelectedBasemaps.value.splice(i, 1)
  else if (splitTotalSelected.value < 4) splitSelectedBasemaps.value.push(id)
}

const setSplitMapEl = (idx, el) => {
  if (el) splitMapEls.set(idx, el)
}

const destroySplitMaps = () => {
  splitMaps.forEach(m => m.remove())
  splitMaps = []
  splitMapEls.clear()
}

const startSplitScreen = async () => {
  const panes = []
  for (const lid of splitSelectedLayers.value) {
    const l = layers.find(x => x.id === lid)
    if (l) panes.push({ key: `l-${l.id}`, type: 'layer', layer: l, title: `${l.name} (${l.scale})` })
  }
  for (const bid of splitSelectedBasemaps.value) {
    const b = basemaps.find(x => x.id === bid)
    if (b) panes.push({ key: `b-${b.id}`, type: 'basemap', basemap: b, title: b.fullLabel })
  }
  if (panes.length < 2) return

  destroySplitMaps()
  showSplitModal.value = false
  isSplitActive.value = true
  splitPanes.value = panes
  await nextTick()

  const center = map ? map.getCenter() : L.latLng(-2.5, 118)
  const zoom = map ? map.getZoom() : 5
  const baseDefault = basemaps.find(b => b.id === basemap.value)

  panes.forEach((p, idx) => {
    const el = splitMapEls.get(idx)
    if (!el) return
    const m = L.map(el, { center, zoom, zoomControl: true, attributionControl: false })
    const bm = p.type === 'basemap' ? p.basemap : baseDefault
    L.tileLayer(bm.url, { maxZoom: 19 }).addTo(m)
    if (p.type === 'layer') {
      L.tileLayer(p.layer.tms, { tileSize: 256, opacity: 0.85, maxZoom: 18 }).addTo(m)
      m.on('click', (e) => queryWfsAtPoint(e.latlng, m, false, [p.layer]))
    }

    m.on('moveend zoomend', () => {
      if (isSyncingSplit) return
      isSyncingSplit = true
      const c = m.getCenter()
      const z = m.getZoom()
      coords.value = `${c.lat.toFixed(5)}, ${c.lng.toFixed(5)}`
      zoomLevel.value = z
      splitMaps.forEach((other, oIdx) => {
        if (oIdx !== idx) other.setView(c, z, { animate: false })
      })
      setTimeout(() => { isSyncingSplit = false }, 40)
    })

    splitMaps.push(m)
    setTimeout(() => m.invalidateSize(), 100)
  })
}

const exitSplitScreen = async () => {
  destroySplitMaps()
  isSplitActive.value = false
  await nextTick()
  if (viewMode.value === '3d') map3d?.resize()
  else map?.invalidateSize()
}

// ---------------- LIFECYCLE ----------------
const scaleBarPx = ref(80)
const scaleBarLabel = ref('100 km')
const numericScaleText = ref('1 : 4.600.000')

const computeScaleMetrics = (zoom, lat) => {
  const metersPerPx = (156543.03392 * Math.cos((lat * Math.PI) / 180)) / Math.pow(2, zoom)
  const denom = Math.max(100, Math.round((metersPerPx * 96) / 0.0254))
  numericScaleText.value = `1 : ${denom.toLocaleString('id-ID')}`

  const targetMeters = metersPerPx * 90
  const steps = [10, 20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000, 50000, 100000, 200000, 500000, 1000000]
  let chosen = steps[steps.length - 1]
  for (const s of steps) {
    if (s >= targetMeters * 0.6) { chosen = s; break }
  }
  scaleBarPx.value = Math.max(40, Math.min(130, Math.round(chosen / metersPerPx)))
  scaleBarLabel.value = chosen >= 1000 ? `${chosen / 1000} km` : `${chosen} m`
}

const updateMapMeta = () => {
  if (!map) return
  zoomLevel.value = map.getZoom()
  const c = map.getCenter()
  computeScaleMetrics(zoomLevel.value, c.lat)
  const b = map.getBounds()
  bboxText.value = `${b.getWest().toFixed(3)}, ${b.getSouth().toFixed(3)}, ${b.getEast().toFixed(3)}, ${b.getNorth().toFixed(3)}`
}

// ---------------- 8 WEBGIS TOOLS: DIGITASI, UPLOAD, GPS, RUTE, CETAK ----------------
const showDrawPanel = ref(false)
const activeDrawTool = ref(null)
const drawnItems = ref([])
const drawnLayerMap = new Map()
const drawnCount = computed(() => drawnItems.value.length)
let drawLayerGroup = null

const stopDrawingMode = () => {
  if (!map?.pm) return
  map.pm.disableDraw()
  map.pm.disableGlobalEditMode()
  activeDrawTool.value = null
}

const startDraw = (shape) => {
  if (!map?.pm) return
  if (activeDrawTool.value === shape) {
    stopDrawingMode()
    return
  }
  map.pm.disableGlobalEditMode()
  activeDrawTool.value = shape
  const pmShape = shape === 'Arrow' ? 'Line' : shape
  map.pm.enableDraw(pmShape, { snappable: true, snapDistance: 15 })
}

const clearDrawings = () => {
  drawLayerGroup?.clearLayers()
  drawnLayerMap.clear()
  drawnItems.value = []
  stopDrawingMode()
}

const updateDrawnItemStyle = (item) => {
  const ly = drawnLayerMap.get(item.id)
  if (!ly) return
  if (typeof ly.setStyle === 'function') {
    ly.setStyle({
      color: item.color,
      fillColor: item.color,
      opacity: item.opacity,
      fillOpacity: Math.min(0.85, item.opacity * 0.55)
    })
  }
}

const toggleDrawnItemVisible = (item) => {
  item.visible = !item.visible
  const ly = drawnLayerMap.get(item.id)
  if (!ly || !drawLayerGroup) return
  if (item.visible) drawLayerGroup.addLayer(ly)
  else drawLayerGroup.removeLayer(ly)
}

const removeDrawnItem = (id) => {
  const ly = drawnLayerMap.get(id)
  if (ly && drawLayerGroup) drawLayerGroup.removeLayer(ly)
  drawnLayerMap.delete(id)
  drawnItems.value = drawnItems.value.filter(x => x.id !== id)
}

const getDrawnFeatureCollection = () => ({
  type: 'FeatureCollection',
  features: drawnItems.value
    .map((item) => {
      const ly = drawnLayerMap.get(item.id)
      if (!ly) return null
      const gj = ly.toGeoJSON()
      gj.properties = {
        ...(gj.properties || {}),
        id: item.id,
        nama: item.name,
        tipe: item.kindLabel,
        warna: item.color
      }
      return gj
    })
    .filter(Boolean)
})

const geojsonToKml = (fc) => {
  const placemarks = (fc.features || []).map((f, i) => {
    const g = f.geometry || {}
    let geomXml = ''
    if (g.type === 'Point') {
      geomXml = `<Point><coordinates>${g.coordinates[0]},${g.coordinates[1]},0</coordinates></Point>`
    } else if (g.type === 'LineString') {
      const pts = g.coordinates.map(c => `${c[0]},${c[1]},0`).join(' ')
      geomXml = `<LineString><coordinates>${pts}</coordinates></LineString>`
    } else if (g.type === 'Polygon') {
      const pts = (g.coordinates[0] || []).map(c => `${c[0]},${c[1]},0`).join(' ')
      geomXml = `<Polygon><outerBoundaryIs><LinearRing><coordinates>${pts}</coordinates></LinearRing></outerBoundaryIs></Polygon>`
    }
    return `<Placemark><name>Fitur ${i + 1}</name>${geomXml}</Placemark>`
  }).join('\n')
  return `<?xml version="1.0" encoding="UTF-8"?>\n<kml xmlns="http://www.opengis.net/kml/2.2"><Document><name>Digitasi GEOSTEVIA</name>${placemarks}</Document></kml>`
}

const downloadDrawn = async (fmt) => {
  const fc = getDrawnFeatureCollection()
  if (!fc.features.length) return
  if (fmt === 'geojson') {
    const blob = new Blob([JSON.stringify(fc, null, 2)], { type: 'application/geo+json' })
    const a = document.createElement('a')
    a.href = URL.createObjectURL(blob)
    a.download = 'digitasi_webgis.geojson'
    a.click()
  } else if (fmt === 'kml') {
    const blob = new Blob([geojsonToKml(fc)], { type: 'application/vnd.google-earth.kml+xml' })
    const a = document.createElement('a')
    a.href = URL.createObjectURL(blob)
    a.download = 'digitasi_webgis.kml'
    a.click()
  } else if (fmt === 'shp') {
    try {
      const res = await api.post('/sdi/tools/geojson-to-shp', { name: 'digitasi_webgis', geojson: fc }, { responseType: 'blob' })
      const a = document.createElement('a')
      a.href = URL.createObjectURL(new Blob([res.data]))
      a.download = 'digitasi_webgis_shp.zip'
      a.click()
    } catch {
      window.alert('Gagal mengonversi ke SHP (.zip). Pastikan backend berjalan.')
    }
  }
}

const addDataTab = ref('file')
const serviceForm = reactive({
  type: 'tms',
  name: '',
  url: '',
  layers: ''
})
const addingService = ref(false)

const addExternalServiceLayer = async () => {
  const rawUrl = serviceForm.url.trim()
  if (!rawUrl) return
  addingService.value = true
  try {
    const id = `svc-${Date.now()}`
    const layerName = serviceForm.name.trim() || `Service ${serviceForm.type.toUpperCase()}`

    if (serviceForm.type === 'wfs' || serviceForm.type === 'arcgis_feature') {
      let fetchUrl = rawUrl
      if (serviceForm.type === 'arcgis_feature' && !rawUrl.includes('f=geojson')) {
        const sep = rawUrl.includes('?') ? '&' : '?'
        fetchUrl = `${rawUrl.replace(/\/$/, '')}${rawUrl.includes('/query') ? '' : '/query'}${sep}where=1%3D1&outFields=*&f=geojson`
      }
      const res = await fetch(fetchUrl)
      if (!res.ok) throw new Error(`HTTP ${res.status}`)
      const fc = await res.json()
      layers.unshift({
        id,
        name: layerName,
        year: 2026,
        scale: serviceForm.type.toUpperCase(),
        color: '#0284C7',
        description: `Layer service ${serviceForm.type.toUpperCase()} (${rawUrl}).`,
        isLocalUpload: true,
        geojsonData: fc,
        active: true,
        visible: true,
        opacity: 0.85
      })
      syncTmsLayers()
      const tmp = L.geoJSON(fc)
      if (tmp.getBounds().isValid() && map) map.fitBounds(tmp.getBounds(), { padding: [30, 30], maxZoom: 15 })
    } else if (serviceForm.type === 'wms') {
      layers.unshift({
        id,
        name: layerName,
        year: 2026,
        scale: 'OGC WMS',
        color: '#059669',
        description: `OGC WMS Service (${rawUrl}).`,
        isWms: true,
        wmsUrl: rawUrl,
        wmsLayers: serviceForm.layers.trim(),
        active: true,
        visible: true,
        opacity: 0.85
      })
      syncTmsLayers()
    } else {
      let tileUrl = rawUrl
      if (serviceForm.type === 'arcgis_map' && !rawUrl.includes('{z}')) {
        tileUrl = `${rawUrl.replace(/\/$/, '')}/tile/{z}/{y}/{x}`
      }
      layers.unshift({
        id,
        name: layerName,
        year: 2026,
        scale: serviceForm.type.toUpperCase(),
        color: '#0B63CE',
        description: `Tile Service (${tileUrl}).`,
        tms: tileUrl,
        active: true,
        visible: true,
        opacity: 0.85
      })
      syncTmsLayers()
    }
    serviceForm.name = ''
    serviceForm.url = ''
    serviceForm.layers = ''
    closeToolPanel()
  } catch (err) {
    window.alert(`Gagal memuat service: ${err?.message || 'Periksa URL atau CORS server.'}`)
  } finally {
    addingService.value = false
  }
}

const handleWebgisUpload = async (e) => {
  const file = e.target.files?.[0]
  e.target.value = ''
  if (!file) return
  const ext = file.name.split('.').pop()?.toLowerCase()
  let fc = null
  try {
    if (ext === 'geojson' || ext === 'json') {
      fc = JSON.parse(await file.text())
    } else {
      const fd = new FormData()
      fd.append('file', file)
      const { data } = await api.post('/sdi/tools/vector-to-geojson', fd, {
        headers: { 'Content-Type': 'multipart/form-data' }
      })
      fc = data
    }
    const id = `upload-${Date.now()}`
    const newLayer = {
      id,
      name: file.name.replace(/\.[^.]+$/, ''),
      year: 2026,
      scale: ext?.toUpperCase() || 'VECTOR',
      color: '#7C3AED',
      description: `Layer lokal hasil upload (${file.name}).`,
      isLocalUpload: true,
      geojsonData: fc,
      active: true,
      visible: true,
      opacity: 0.85
    }
    layers.unshift(newLayer)
    syncTmsLayers()
    const tmp = L.geoJSON(fc)
    if (tmp.getBounds().isValid() && map) {
      map.fitBounds(tmp.getBounds(), { padding: [30, 30], maxZoom: 15 })
    }
    closeToolPanel()
  } catch (err) {
    window.alert(err?.response?.data?.detail || 'Gagal membaca file spasial. Gunakan .geojson, .zip (SHP), .gpkg, atau .kml.')
  }
}

// 6. Lokasi Saya (GPS)
let userLocationLayer = null
const locateMe = () => {
  if (!navigator.geolocation) {
    window.alert('Browser tidak mendukung Geolocation.')
    return
  }
  navigator.geolocation.getCurrentPosition(
    (pos) => {
      const { latitude, longitude, accuracy } = pos.coords
      if (viewMode.value === '3d' && map3d) {
        map3d.flyTo({ center: [longitude, latitude], zoom: 15 })
      } else if (map) {
        if (userLocationLayer) map.removeLayer(userLocationLayer)
        userLocationLayer = L.layerGroup([
          L.circle([latitude, longitude], { radius: accuracy, color: '#0B63CE', fillColor: '#3B82F6', fillOpacity: 0.15, weight: 1 }),
          L.circleMarker([latitude, longitude], { radius: 7, color: '#fff', fillColor: '#0B63CE', fillOpacity: 1, weight: 2.5 })
            .bindPopup(`<div class="text-xs font-bold">Lokasi Anda<br><span class="font-normal text-slate-500">Akurasi ±${Math.round(accuracy)} m</span></div>`)
        ]).addTo(map)
        map.flyTo([latitude, longitude], 15)
      }
    },
    () => window.alert('Gagal mendapatkan lokasi GPS. Pastikan izin lokasi diaktifkan.'),
    { enableHighAccuracy: true, timeout: 10000 }
  )
}

// 7. Rute Perjalanan
const showRoutePanel = ref(false)
const routePickTarget = ref(null)
const routeOrigin = ref(null)
const routeDest = ref(null)
const routeOriginText = ref('')
const routeDestText = ref('')
const routeModeId = ref('car')
const routeProfile = ref('driving')
const routeUseToll = ref(true)
const routingLoading = ref(false)
const routeSummary = ref(null)
let routeLayerGroup = null

const routeModes = [
  { id: 'car', label: 'Mobil', profile: 'driving', icon: Car },
  { id: 'moto', label: 'Sepeda Motor', profile: 'driving', icon: Bike },
  { id: 'bike', label: 'Sepeda', profile: 'cycling', icon: Bike },
  { id: 'walk', label: 'Berjalan Kaki', profile: 'foot', icon: Footprints }
]

const swapRoutePoints = () => {
  const tmpPt = routeOrigin.value
  const tmpTxt = routeOriginText.value
  routeOrigin.value = routeDest.value
  routeOriginText.value = routeDestText.value
  routeDest.value = tmpPt
  routeDestText.value = tmpTxt
  if (routeOrigin.value && routeDest.value) calculateRoute()
}

const geocodePlace = async (query) => {
  const res = await fetch(`https://nominatim.openstreetmap.org/search?format=json&limit=1&countrycodes=id&q=${encodeURIComponent(query)}`)
  const data = await res.json()
  if (data?.length) {
    return { lat: parseFloat(data[0].lat), lng: parseFloat(data[0].lon) }
  }
  return null
}

const setRoutePoint = (target, latlng) => {
  const pt = { lat: latlng.lat, lng: latlng.lng }
  const label = `${latlng.lat.toFixed(4)}, ${latlng.lng.toFixed(4)}`
  if (target === 'origin') {
    routeOrigin.value = pt
    routeOriginText.value = label
  } else {
    routeDest.value = pt
    routeDestText.value = label
  }
  routePickTarget.value = null
  if (routeOrigin.value && routeDest.value) calculateRoute()
}

const useMyLocationAsOrigin = () => {
  navigator.geolocation?.getCurrentPosition((pos) => {
    setRoutePoint('origin', { lat: pos.coords.latitude, lng: pos.coords.longitude })
  })
}

const clearRoute = () => {
  routeLayerGroup?.clearLayers()
  routeOrigin.value = null
  routeDest.value = null
  routeOriginText.value = ''
  routeDestText.value = ''
  routeSummary.value = null
  routePickTarget.value = null
}

const calculateRoute = async () => {
  if (!map) return
  routingLoading.value = true
  try {
    if (!routeOrigin.value && routeOriginText.value.trim()) {
      routeOrigin.value = await geocodePlace(routeOriginText.value.trim())
    }
    if (!routeDest.value && routeDestText.value.trim()) {
      routeDest.value = await geocodePlace(routeDestText.value.trim())
    }
    if (!routeOrigin.value || !routeDest.value) {
      throw new Error('Titik asal/tujuan tidak ditemukan')
    }
    const tollParam = !routeUseToll.value && routeProfile.value === 'driving' ? '&exclude=toll' : ''
    const url = `https://router.project-osrm.org/route/v1/${routeProfile.value}/${routeOrigin.value.lng},${routeOrigin.value.lat};${routeDest.value.lng},${routeDest.value.lat}?overview=full&geometries=geojson${tollParam}`
    const res = await fetch(url)
    const data = await res.json()
    const route = data?.routes?.[0]
    if (!route) throw new Error('Rute tidak ditemukan')

    if (!routeLayerGroup) routeLayerGroup = L.layerGroup().addTo(map)
    routeLayerGroup.clearLayers()

    const line = L.geoJSON(route.geometry, { style: { color: '#0B63CE', weight: 5, opacity: 0.85 } }).addTo(routeLayerGroup)
    L.circleMarker([routeOrigin.value.lat, routeOrigin.value.lng], { radius: 7, color: '#fff', fillColor: '#16A34A', fillOpacity: 1, weight: 2 }).bindTooltip('Asal A').addTo(routeLayerGroup)
    L.circleMarker([routeDest.value.lat, routeDest.value.lng], { radius: 7, color: '#fff', fillColor: '#E11D48', fillOpacity: 1, weight: 2 }).bindTooltip('Tujuan B').addTo(routeLayerGroup)
    map.fitBounds(line.getBounds(), { padding: [50, 50] })

    const mins = Math.round(route.duration / 60)
    const durationText = mins >= 60 ? `${Math.floor(mins / 60)} jam ${mins % 60} mnt` : `${mins} mnt`
    routeSummary.value = { distanceKm: (route.distance / 1000).toFixed(2), durationText }
  } catch {
    window.alert('Rute tidak ditemukan untuk titik yang dipilih.')
  } finally {
    routingLoading.value = false
  }
}

// 8. Cetak Peta
const printLayoutMode = ref(false)
const printTitle = ref('Peta Wilayah Ekoregion Indonesia — GEOSTEVIA')
const openPrintLayout = () => {
  printLayoutMode.value = !printLayoutMode.value
}
const triggerPrint = () => {
  window.print()
}

watch(activeTab, async (t) => {
  if (t === 'webgis') {
    await nextTick()
    if (viewMode.value === '3d') map3d?.resize()
    else map?.invalidateSize()
  }
})

onMounted(() => {
  map = L.map(mapEl.value, {
    center: [-2.5, 118],
    zoom: 5,
    zoomControl: false,
    attributionControl: false
  })
  drawLayerGroup = L.featureGroup().addTo(map)
  map.on('pm:create', (e) => {
    if (showDrawPanel.value && drawLayerGroup) {
      const id = Date.now()
      const shape = e.shape || 'Feature'
      const kindMap = {
        Marker: 'Titik',
        Line: 'Garis',
        Polygon: 'Area',
        Circle: 'Lingkaran',
        Text: 'Teks'
      }
      const kindLabel = activeDrawTool.value === 'Arrow' ? 'Panah' : (kindMap[shape] || shape)
      const defaultColor = '#0B63CE'
      if (typeof e.layer.setStyle === 'function') {
        e.layer.setStyle({ color: defaultColor, fillColor: defaultColor, opacity: 0.9, fillOpacity: 0.45 })
      }
      drawLayerGroup.addLayer(e.layer)
      drawnLayerMap.set(id, e.layer)
      drawnItems.value.unshift({
        id,
        name: `${kindLabel} ${drawnItems.value.length + 1}`,
        kindLabel,
        color: defaultColor,
        opacity: 0.9,
        visible: true
      })
    }
  })

  map.on('mousemove', (e) => {
    coords.value = `${e.latlng.lat.toFixed(5)}, ${e.latlng.lng.toFixed(5)}`
  })
  map.on('zoomend moveend', updateMapMeta)
  map.on('click', (e) => {
    if (isDrawingAnalysisAoi.value) {
      addAnalysisDrawPoint(e.latlng)
    } else if (routePickTarget.value) {
      setRoutePoint(routePickTarget.value, e.latlng)
    } else if (measureMode.value) {
      addMeasurePoint(e.latlng)
    } else if (!activeDrawTool.value) {
      queryWfsAtPoint(e.latlng, map, false)
    }
  })
  map.on('dblclick', () => {
    if (isDrawingAnalysisAoi.value) {
      finishAnalysisDraw()
    }
  })

  applyBasemap()
  syncTmsLayers()
  updateMapMeta()

  const apiBase = api.defaults.baseURL || '/api/v1'
  api.get('/sdi/datasets/public').then(({ data }) => {
    for (const ds of (data || [])) {
      if (!ds.publish_tms && !ds.publish_wms) continue
      const id = `sdi-${ds.id}`
      if (layers.some(x => x.id === id)) continue
      layers.push({
        id,
        name: `${ds.name} (SDI)`,
        year: ds.created_at ? new Date(ds.created_at).getFullYear() : 2026,
        scale: ds.data_type === 'raster' ? 'Raster COG' : (ds.geometry_type || 'Vector'),
        color: ds.symbology?.fillColor || '#0B63CE',
        description: ds.description || `Dataset spasial SDI (${ds.source_format.toUpperCase()}).`,
        tms: `${apiBase}/ogc/tms/${ds.slug}/{z}/{x}/{y}.png`,
        wfs: ds.publish_wfs && ds.data_type === 'vector' ? `${apiBase}/ogc/wfs/${ds.slug}` : null,
        isSdi: true,
        active: false,
        visible: true,
        opacity: ds.symbology?.opacity ?? 0.8
      })
    }
  }).catch(() => {})

  nextTick(() => map?.invalidateSize())
  setTimeout(() => map?.invalidateSize(), 150)
})

onBeforeUnmount(() => {
  destroySplitMaps()
  if (map) { map.remove(); map = null }
  if (middleDragCleanup) { middleDragCleanup(); middleDragCleanup = null }
  if (map3d) { map3d.remove(); map3d = null }
})
</script>

<style scoped>
:deep(.leaflet-container) {
  background: #f1f5f9 !important;
}

@media print {
  .no-print {
    display: none !important;
  }
  .print-only-header {
    display: block !important;
  }
  .print-scale-box {
    bottom: 16px !important;
  }
}
</style>
