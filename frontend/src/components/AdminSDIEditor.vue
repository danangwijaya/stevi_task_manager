<template>
  <div class="fixed inset-0 z-[1100] bg-slate-900/60 backdrop-blur-xs flex items-center justify-center p-2 sm:p-4">
    <div class="bg-white rounded-2xl shadow-2xl border border-slate-200 w-full h-full max-w-[1520px] max-h-[92vh] flex flex-col overflow-hidden">
      <!-- TOP BAR -->
      <div class="px-4 py-2.5 border-b border-slate-200 bg-slate-50 flex flex-wrap items-center justify-between gap-2 shrink-0">
        <div class="flex items-center gap-2.5 min-w-0">
          <div class="w-8 h-8 rounded-xl bg-[#0B63CE] text-white flex items-center justify-center shrink-0">
            <Pencil :size="15" />
          </div>
          <div class="min-w-0">
            <div class="text-sm font-black text-slate-900 truncate">
              Editor Spasial &amp; Atribut: {{ dataset.name }}
            </div>
            <div class="text-[11px] text-slate-500 flex items-center gap-2">
              <span>{{ totalFeatures.toLocaleString() }} fitur</span>
              <span>·</span>
              <span>{{ schema.length }} kolom atribut</span>
              <span v-if="savingStatus" class="text-emerald-700 font-bold">· {{ savingStatus }}</span>
            </div>
          </div>
        </div>

        <div class="flex flex-wrap items-center gap-1.5">
          <button
            @click="showAddCol = !showAddCol"
            class="px-2.5 py-1.5 rounded-xl border border-slate-200 bg-white hover:bg-slate-100 text-xs font-bold text-slate-700 flex items-center gap-1 cursor-pointer"
          >
            <Plus :size="13" />
            <span>Tambah Kolom</span>
          </button>

          <div class="flex items-center border border-slate-200 rounded-xl bg-white overflow-hidden text-[11px] font-bold">
            <span class="px-2 py-1.5 bg-slate-100 text-slate-500 flex items-center gap-1">
              <Download :size="12" /> Export:
            </span>
            <button @click="exportAs('geojson')" class="px-2 py-1.5 hover:bg-blue-50 text-blue-700 cursor-pointer">GeoJSON</button>
            <button @click="exportAs('gpkg')" class="px-2 py-1.5 hover:bg-blue-50 text-blue-700 border-l border-slate-100 cursor-pointer">GPKG</button>
            <button @click="exportAs('shp')" class="px-2 py-1.5 hover:bg-blue-50 text-blue-700 border-l border-slate-100 cursor-pointer">SHP</button>
          </div>

          <button
            @click="$emit('close')"
            class="px-3 py-1.5 rounded-xl bg-slate-800 hover:bg-slate-900 text-white text-xs font-bold flex items-center gap-1 cursor-pointer"
          >
            <X :size="14" />
            <span>Tutup</span>
          </button>
        </div>
      </div>

      <!-- Add Column Inline Bar -->
      <div v-if="showAddCol" class="px-4 py-2 bg-blue-50/70 border-b border-blue-200 flex flex-wrap items-center gap-2 text-xs shrink-0">
        <span class="font-bold text-blue-900">Kolom Baru:</span>
        <input
          v-model="newColName"
          type="text"
          placeholder="Nama kolom (misal: keterangan)"
          class="px-2.5 py-1 rounded-lg border border-blue-200 bg-white outline-none text-xs"
        />
        <input
          v-model="newColDefault"
          type="text"
          placeholder="Nilai default (opsional)"
          class="px-2.5 py-1 rounded-lg border border-blue-200 bg-white outline-none text-xs"
        />
        <button @click="addColumn" class="px-3 py-1 rounded-lg bg-[#0B63CE] text-white font-bold cursor-pointer">Simpan Kolom</button>
        <button @click="showAddCol = false" class="px-2 py-1 text-slate-500 hover:text-slate-800 cursor-pointer">Batal</button>
      </div>

      <!-- MAIN SPLIT: MAP (LEFT) + ATTRIBUTE TABLE (RIGHT) -->
      <div class="flex-1 grid grid-cols-1 lg:grid-cols-12 min-h-0 overflow-hidden">
        <!-- Map Editor -->
        <div class="lg:col-span-6 relative min-h-[340px] border-b lg:border-b-0 lg:border-r border-slate-200">
          <div ref="mapEl" class="absolute inset-0 z-0"></div>

          <!-- LEFT STACK: ROUNDED ZOOM + VERTICAL DIGITIZING DOCK (NEVER OVERLAPS) -->
          <div class="absolute top-3 left-3 z-[500] flex flex-col items-start gap-2 pointer-events-none">
            <!-- Rounded Zoom Stack -->
            <div class="bg-white/95 backdrop-blur-xs rounded-2xl shadow-lg border border-slate-200 p-1 flex flex-col items-center gap-0.5 pointer-events-auto">
              <button @click="map?.zoomIn()" class="group relative w-8 h-8 rounded-xl hover:bg-slate-100 flex items-center justify-center text-slate-700 cursor-pointer">
                <Plus :size="15" />
                <span class="pointer-events-none opacity-0 group-hover:opacity-100 transition-opacity absolute left-full ml-2 top-1/2 -translate-y-1/2 whitespace-nowrap bg-slate-900 text-white text-[11px] font-bold px-2.5 py-1 rounded-lg shadow-lg">Perbesar</span>
              </button>
              <button @click="fitDatasetBounds" class="group relative w-8 h-8 rounded-xl hover:bg-slate-100 flex items-center justify-center text-slate-700 cursor-pointer">
                <Home :size="14" />
                <span class="pointer-events-none opacity-0 group-hover:opacity-100 transition-opacity absolute left-full ml-2 top-1/2 -translate-y-1/2 whitespace-nowrap bg-slate-900 text-white text-[11px] font-bold px-2.5 py-1 rounded-lg shadow-lg">Zoom ke Dataset</span>
              </button>
              <button @click="map?.zoomOut()" class="group relative w-8 h-8 rounded-xl hover:bg-slate-100 flex items-center justify-center text-slate-700 cursor-pointer">
                <Minus :size="15" />
                <span class="pointer-events-none opacity-0 group-hover:opacity-100 transition-opacity absolute left-full ml-2 top-1/2 -translate-y-1/2 whitespace-nowrap bg-slate-900 text-white text-[11px] font-bold px-2.5 py-1 rounded-lg shadow-lg">Perkecil</span>
              </button>
            </div>

            <!-- TASKING MANAGER STYLE VERTICAL DIGITIZING DOCK -->
            <div class="flex flex-col items-center gap-0.5 bg-white/95 backdrop-blur-xs rounded-2xl shadow-lg border border-slate-200 p-1 pointer-events-auto">
            <button
              @click="setTool(null)"
              class="group relative w-8 h-8 rounded-xl flex items-center justify-center cursor-pointer transition-colors"
              :class="activeTool === null ? 'bg-slate-800 text-white shadow-xs' : 'text-slate-700 hover:bg-slate-100'"
            >
              <MousePointer :size="15" />
              <span class="pointer-events-none opacity-0 group-hover:opacity-100 transition-opacity absolute left-full ml-2 top-1/2 -translate-y-1/2 whitespace-nowrap bg-slate-900 text-white text-[11px] font-bold px-2.5 py-1 rounded-lg shadow-lg">Pilih / Geser Peta</span>
            </button>

            <button
              @click="setTool('draw_poly')"
              class="group relative w-8 h-8 rounded-xl flex items-center justify-center cursor-pointer transition-colors"
              :class="activeTool === 'draw_poly' ? 'bg-slate-800 text-white shadow-xs' : 'text-slate-700 hover:bg-slate-100'"
            >
              <Pentagon :size="15" />
              <span class="pointer-events-none opacity-0 group-hover:opacity-100 transition-opacity absolute left-full ml-2 top-1/2 -translate-y-1/2 whitespace-nowrap bg-slate-900 text-white text-[11px] font-bold px-2.5 py-1 rounded-lg shadow-lg">Gambar Poligon (Snapping)</span>
            </button>

            <button
              @click="setTool('draw_line')"
              class="group relative w-8 h-8 rounded-xl flex items-center justify-center cursor-pointer transition-colors"
              :class="activeTool === 'draw_line' ? 'bg-slate-800 text-white shadow-xs' : 'text-slate-700 hover:bg-slate-100'"
            >
              <Spline :size="15" />
              <span class="pointer-events-none opacity-0 group-hover:opacity-100 transition-opacity absolute left-full ml-2 top-1/2 -translate-y-1/2 whitespace-nowrap bg-slate-900 text-white text-[11px] font-bold px-2.5 py-1 rounded-lg shadow-lg">Gambar Garis</span>
            </button>

            <button
              @click="setTool('draw_point')"
              class="group relative w-8 h-8 rounded-xl flex items-center justify-center cursor-pointer transition-colors"
              :class="activeTool === 'draw_point' ? 'bg-slate-800 text-white shadow-xs' : 'text-slate-700 hover:bg-slate-100'"
            >
              <MapPin :size="15" />
              <span class="pointer-events-none opacity-0 group-hover:opacity-100 transition-opacity absolute left-full ml-2 top-1/2 -translate-y-1/2 whitespace-nowrap bg-slate-900 text-white text-[11px] font-bold px-2.5 py-1 rounded-lg shadow-lg">Gambar Titik</span>
            </button>

            <div class="w-5 h-px bg-slate-200 my-0.5"></div>

            <button
              @click="setTool('split_line')"
              class="group relative w-8 h-8 rounded-xl flex items-center justify-center cursor-pointer transition-colors"
              :class="activeTool === 'split_line' ? 'bg-slate-800 text-white shadow-xs' : 'text-slate-700 hover:bg-slate-100'"
            >
              <Scissors :size="15" />
              <span class="pointer-events-none opacity-0 group-hover:opacity-100 transition-opacity absolute left-full ml-2 top-1/2 -translate-y-1/2 whitespace-nowrap bg-slate-900 text-white text-[11px] font-bold px-2.5 py-1 rounded-lg shadow-lg">Split Garis (Potong Poligon)</span>
            </button>

            <button
              @click="setTool('split_poly')"
              class="group relative w-8 h-8 rounded-xl flex items-center justify-center cursor-pointer transition-colors"
              :class="activeTool === 'split_poly' ? 'bg-slate-800 text-white shadow-xs' : 'text-slate-700 hover:bg-slate-100'"
            >
              <Layers :size="15" />
              <span class="pointer-events-none opacity-0 group-hover:opacity-100 transition-opacity absolute left-full ml-2 top-1/2 -translate-y-1/2 whitespace-nowrap bg-slate-900 text-white text-[11px] font-bold px-2.5 py-1 rounded-lg shadow-lg">Split Area (Ukir Poligon)</span>
            </button>

            <button
              @click="setTool('merge')"
              class="group relative w-8 h-8 rounded-xl flex items-center justify-center cursor-pointer transition-colors"
              :class="activeTool === 'merge' ? 'bg-slate-800 text-white shadow-xs' : 'text-slate-700 hover:bg-slate-100'"
            >
              <Combine :size="15" />
              <span class="pointer-events-none opacity-0 group-hover:opacity-100 transition-opacity absolute left-full ml-2 top-1/2 -translate-y-1/2 whitespace-nowrap bg-slate-900 text-white text-[11px] font-bold px-2.5 py-1 rounded-lg shadow-lg">Merge (Gabung Poligon)</span>
            </button>

            <button
              @click="setTool('edit')"
              class="group relative w-8 h-8 rounded-xl flex items-center justify-center cursor-pointer transition-colors"
              :class="activeTool === 'edit' ? 'bg-slate-800 text-white shadow-xs' : 'text-slate-700 hover:bg-slate-100'"
            >
              <Edit3 :size="15" />
              <span class="pointer-events-none opacity-0 group-hover:opacity-100 transition-opacity absolute left-full ml-2 top-1/2 -translate-y-1/2 whitespace-nowrap bg-slate-900 text-white text-[11px] font-bold px-2.5 py-1 rounded-lg shadow-lg">Edit Vertex (Snapping)</span>
            </button>

            <button
              @click="setTool('delete')"
              class="group relative w-8 h-8 rounded-xl flex items-center justify-center cursor-pointer transition-colors"
              :class="activeTool === 'delete' ? 'bg-red-600 text-white shadow-xs' : 'text-red-700 hover:bg-red-50'"
            >
              <Trash2 :size="15" />
              <span class="pointer-events-none opacity-0 group-hover:opacity-100 transition-opacity absolute left-full ml-2 top-1/2 -translate-y-1/2 whitespace-nowrap bg-slate-900 text-white text-[11px] font-bold px-2.5 py-1 rounded-lg shadow-lg">Hapus Fitur</span>
            </button>

            <div class="w-5 h-px bg-slate-200 my-0.5"></div>

            <button
              @click="undoLast"
              :disabled="!undoStack.length"
              class="group relative w-8 h-8 rounded-xl flex items-center justify-center text-slate-700 hover:bg-slate-100 disabled:opacity-35 cursor-pointer"
            >
              <Undo2 :size="15" />
              <span class="pointer-events-none opacity-0 group-hover:opacity-100 transition-opacity absolute left-full ml-2 top-1/2 -translate-y-1/2 whitespace-nowrap bg-slate-900 text-white text-[11px] font-bold px-2.5 py-1 rounded-lg shadow-lg">Undo</span>
            </button>

            <button
              @click="redoLast"
              :disabled="!redoStack.length"
              class="group relative w-8 h-8 rounded-xl flex items-center justify-center text-slate-700 hover:bg-slate-100 disabled:opacity-35 cursor-pointer"
            >
              <Redo2 :size="15" />
              <span class="pointer-events-none opacity-0 group-hover:opacity-100 transition-opacity absolute left-full ml-2 top-1/2 -translate-y-1/2 whitespace-nowrap bg-slate-900 text-white text-[11px] font-bold px-2.5 py-1 rounded-lg shadow-lg">Redo</span>
            </button>
            </div>
          </div>

          <!-- BOTTOM-RIGHT: BASEMAP & SATELLITE IMAGERY SELECTOR -->
          <div class="absolute bottom-3 right-3 z-[500] pointer-events-auto">
            <div v-if="basemapPanelOpen" class="bg-white/95 backdrop-blur-xs rounded-2xl shadow-xl border border-slate-200 p-3 w-80 max-w-[calc(100vw-40px)] space-y-2.5 mb-2">
              <div class="flex items-center justify-between">
                <span class="text-[10.5px] font-extrabold uppercase tracking-wider text-slate-700">Citra Satelit &amp; Peta Dasar</span>
                <button @click="basemapPanelOpen = false" class="text-slate-400 hover:text-slate-700 cursor-pointer"><X :size="14" /></button>
              </div>
              <div class="grid grid-cols-3 gap-2">
                <button
                  v-for="b in editorBasemaps"
                  :key="b.id"
                  @click="selectEditorBasemap(b.id)"
                  class="flex flex-col items-center gap-1 cursor-pointer group"
                >
                  <div
                    class="w-full h-11 rounded-xl overflow-hidden border-2 transition-all bg-slate-100"
                    :class="activeBasemap === b.id ? 'border-[#0B63CE] ring-2 ring-blue-500/25' : 'border-slate-200 group-hover:border-slate-400'"
                  >
                    <img :src="b.thumb" :alt="b.label" class="w-full h-full object-cover" />
                  </div>
                  <span class="text-[10px] font-bold leading-tight text-center" :class="activeBasemap === b.id ? 'text-[#0B63CE]' : 'text-slate-600'">{{ b.label }}</span>
                </button>
              </div>
            </div>
            <div class="flex justify-end">
              <button
                @click="basemapPanelOpen = !basemapPanelOpen"
                class="group relative w-12 h-12 rounded-xl overflow-hidden border-2 border-white shadow-lg bg-slate-200 cursor-pointer hover:scale-105 transition-transform"
                title="Ganti Citra Satelit / Basemap"
              >
                <img :src="currentBasemapObj.thumb" :alt="currentBasemapObj.label" class="w-full h-full object-cover" />
                <span class="absolute inset-x-0 bottom-0 bg-slate-900/75 text-white text-[8.5px] font-extrabold text-center py-0.5 truncate px-0.5">
                  {{ currentBasemapObj.short }}
                </span>
              </button>
            </div>
          </div>

          <!-- MERGE FLOATING BAR (Choose target polygon attributes) -->
          <div
            v-if="activeTool === 'merge'"
            class="absolute bottom-4 left-1/2 -translate-x-1/2 z-[500] bg-slate-900/95 text-white rounded-xl shadow-xl px-3.5 py-2 flex flex-wrap items-center gap-2.5 text-xs max-w-[92%]"
          >
            <span class="font-bold">Merge ({{ mergeSelectedIds.length }} dipilih):</span>
            <select
              v-if="mergeSelectedFeatures.length"
              v-model="mergeTargetId"
              class="px-2 py-1 rounded-lg bg-slate-800 border border-slate-600 text-white text-[11px] font-bold max-w-[210px]"
              title="Pilih atribut poligon acuan"
            >
              <option v-for="mf in mergeSelectedFeatures" :key="mf.id" :value="mf.id">
                Ikuti {{ formatMergeLabel(mf) }}
              </option>
            </select>
            <span v-else class="text-slate-300 text-[11px]">Klik 2+ poligon di peta</span>
            <button
              @click="executeMerge"
              :disabled="mergeSelectedIds.length < 2"
              class="px-3 py-1 rounded-lg bg-emerald-500 hover:bg-emerald-600 text-white font-extrabold cursor-pointer disabled:opacity-40"
            >
              Gabung Poligon
            </button>
          </div>

          <!-- ACTIVE TOOL HINT -->
          <div
            v-else-if="activeTool"
            class="absolute bottom-3 left-3 z-[500] bg-slate-900/90 text-white rounded-xl px-3 py-1.5 shadow-md text-[10.5px]"
          >
            <span v-if="activeTool === 'split_line'">Gambar garis memotong poligon, klik titik terakhir 2× untuk membelah.</span>
            <span v-else-if="activeTool === 'split_poly'">Gambar poligon memotong area yang ada untuk membelahnya.</span>
            <span v-else-if="activeTool === 'edit'">Geser vertex putih untuk ubah bentuk · Geser titik transparan di tengah garis untuk <b>tambah vertex</b> · <b>Klik kanan</b> pada vertex untuk <b>hapus vertex</b>.</span>
            <span v-else-if="activeTool === 'delete'">Klik langsung fitur di peta untuk menghapusnya.</span>
            <span v-else>Klik di peta untuk mulai menggambar (snapping aktif).</span>
          </div>
        </div>

        <!-- Attribute Table -->
        <div class="lg:col-span-6 flex flex-col min-h-0 bg-white">
          <div class="px-3.5 py-2.5 border-b border-slate-100 flex items-center justify-between gap-2 bg-slate-50/60 shrink-0">
            <div class="relative flex-1">
              <Search :size="13" class="absolute left-2.5 top-1/2 -translate-y-1/2 text-slate-400" />
              <input
                v-model="search"
                @keyup.enter="loadFeatures(1)"
                type="text"
                placeholder="Cari nilai atribut (tekan Enter)..."
                class="w-full pl-8 pr-3 py-1.5 text-xs rounded-lg border border-slate-200 bg-white outline-none focus:border-blue-500"
              />
            </div>
            <div class="flex items-center gap-1 text-[11px] font-bold text-slate-600 shrink-0">
              <button
                @click="loadFeatures(page - 1)"
                :disabled="page <= 1"
                class="px-2 py-1 rounded-lg border border-slate-200 bg-white disabled:opacity-40 cursor-pointer"
              >
                &lt;
              </button>
              <span class="px-1.5">{{ page }} / {{ totalPages }}</span>
              <button
                @click="loadFeatures(page + 1)"
                :disabled="page >= totalPages"
                class="px-2 py-1 rounded-lg border border-slate-200 bg-white disabled:opacity-40 cursor-pointer"
              >
                &gt;
              </button>
            </div>
          </div>

          <div class="flex-1 overflow-auto">
            <table class="w-full text-left border-collapse text-xs">
              <thead class="sticky top-0 bg-slate-100 z-10 text-[10px] font-extrabold uppercase text-slate-600">
                <tr>
                  <th class="px-2.5 py-2 border-b border-slate-200 w-16">Aksi</th>
                  <th class="px-2.5 py-2 border-b border-slate-200 w-14">FID</th>
                  <th
                    v-for="col in schema"
                    :key="col.name"
                    class="px-2.5 py-2 border-b border-slate-200 min-w-[130px] group"
                  >
                    <div class="flex items-center justify-between gap-1">
                      <span class="truncate">{{ col.name }}</span>
                      <button
                        @click="removeColumn(col.name)"
                        class="opacity-0 group-hover:opacity-100 text-rose-500 hover:text-rose-700 cursor-pointer"
                        title="Hapus kolom ini"
                      >
                        <X :size="11" />
                      </button>
                    </div>
                  </th>
                </tr>
              </thead>
              <tbody class="divide-y divide-slate-100">
                <tr
                  v-for="feat in features"
                  :key="feat.id"
                  @click="selectFeature(feat)"
                  class="hover:bg-blue-50/40 transition-colors cursor-pointer"
                  :class="selectedFeatureId === feat.id ? 'bg-amber-50/80' : ''"
                >
                  <td class="px-2 py-1.5 whitespace-nowrap" @click.stop>
                    <div class="flex items-center gap-1">
                      <button
                        @click="zoomToFeature(feat)"
                        class="p-1 rounded hover:bg-blue-100 text-blue-700 cursor-pointer"
                        title="Zoom ke fitur"
                      >
                        <Crosshair :size="13" />
                      </button>
                      <button
                        @click="deleteFeatureRow(feat)"
                        class="p-1 rounded hover:bg-rose-100 text-rose-600 cursor-pointer"
                        title="Hapus fitur"
                      >
                        <Trash2 :size="13" />
                      </button>
                    </div>
                  </td>
                  <td class="px-2.5 py-1.5 font-mono text-[11px] font-bold text-slate-500">{{ feat.fid }}</td>
                  <td
                    v-for="col in schema"
                    :key="col.name"
                    class="px-2 py-1 border-l border-slate-100"
                    @click.stop="startCellEdit(feat, col.name)"
                  >
                    <input
                      v-if="editingCell.id === feat.id && editingCell.col === col.name"
                      v-model="editingCell.value"
                      @blur="commitCellEdit(feat, col.name)"
                      @keyup.enter="$event.target.blur()"
                      @keyup.esc="editingCell.id = null"
                      autofocus
                      class="w-full px-1.5 py-0.5 text-xs rounded border border-blue-500 bg-white outline-none"
                    />
                    <div v-else class="text-[11px] text-slate-800 truncate max-w-[200px]" :title="String(feat.properties?.[col.name] ?? '')">
                      {{ feat.properties?.[col.name] ?? '-' }}
                    </div>
                  </td>
                </tr>
                <tr v-if="!features.length">
                  <td :colspan="schema.length + 2" class="p-8 text-center text-xs text-slate-400">
                    Tidak ada fitur pada halaman ini. Gunakan toolbar di peta untuk menggambar fitur baru.
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onBeforeUnmount, nextTick } from 'vue'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import '@geoman-io/leaflet-geoman-free'
import '@geoman-io/leaflet-geoman-free/dist/leaflet-geoman.css'
import * as turf from '@turf/turf'
import { imageMapLayer } from 'esri-leaflet'
import api from '../services/api'
import {
  Pencil,
  Plus,
  Minus,
  Home,
  Download,
  X,
  Search,
  Crosshair,
  Trash2,
  MousePointer,
  Pentagon,
  Spline,
  MapPin,
  Scissors,
  Layers,
  Combine,
  Edit3,
  Undo2,
  Redo2
} from 'lucide-vue-next'

const props = defineProps({
  dataset: { type: Object, required: true }
})
const emit = defineEmits(['close', 'updated'])

const mapEl = ref(null)
let map = null
let featureGroup = null
let basemapLayer = null
const layerByFeatureId = new Map()

const basemapPanelOpen = ref(false)
const activeBasemap = ref('esri-sat')
const editorBasemaps = [
  {
    id: 'esri-sat',
    short: 'ESRI Sat',
    label: 'ESRI Satelit',
    url: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
    thumb: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/4/8/13'
  },
  {
    id: 'google-sat',
    short: 'Google Sat',
    label: 'Google Satelit',
    url: 'https://mt1.google.com/vt/lyrs=s&x={x}&y={y}&z={z}',
    thumb: 'https://mt1.google.com/vt/lyrs=s&x=13&y=8&z=4'
  },
  {
    id: 'google-hyb',
    short: 'G-Hybrid',
    label: 'Google Hybrid',
    url: 'https://mt1.google.com/vt/lyrs=y&x={x}&y={y}&z={z}',
    thumb: 'https://mt1.google.com/vt/lyrs=y&x=13&y=8&z=4'
  },
  {
    id: 'bing-sat',
    short: 'Bing Sat',
    label: 'Bing Aerial',
    isBing: true,
    thumb: 'https://ecn.t0.tiles.virtualearth.net/tiles/a3102.jpeg?g=14122'
  },
  {
    id: 'sentinel-arcgis',
    short: 'Sentinel-2',
    label: 'Sentinel-2 ArcGIS',
    isSentinel: true,
    thumb: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/5/16/25'
  },
  {
    id: 'esri-light',
    short: 'Light Gray',
    label: 'ESRI Light Gray',
    url: 'https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}',
    thumb: 'https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/4/8/13'
  }
]
const currentBasemapObj = computed(() => editorBasemaps.find(b => b.id === activeBasemap.value) || editorBasemaps[0])

const createBingLayer = () => {
  const BingLayer = L.TileLayer.extend({
    getTileUrl(coords) {
      let quadKey = ''
      for (let i = coords.z; i > 0; i--) {
        let digit = 0
        const mask = 1 << (i - 1)
        if ((coords.x & mask) !== 0) digit++
        if ((coords.y & mask) !== 0) digit += 2
        quadKey += digit
      }
      const sub = (coords.x + coords.y) % 4
      return `https://ecn.t${sub}.tiles.virtualearth.net/tiles/a${quadKey}.jpeg?g=14122`
    }
  })
  return new BingLayer('', { maxZoom: 19 })
}

const applyEditorBasemap = async () => {
  if (!map) return
  if (basemapLayer) {
    map.removeLayer(basemapLayer)
    basemapLayer = null
  }
  const b = currentBasemapObj.value
  if (b.isBing) {
    basemapLayer = createBingLayer().addTo(map)
  } else if (b.isSentinel) {
    try {
      const res = await api.getArcgisToken()
      const token = res.data?.token
      basemapLayer = imageMapLayer({
        url: 'https://sentinel.imagery1.arcgis.com/arcgis/rest/services/Sentinel2L2A/ImageServer',
        token,
        from: new Date('2025-01-01T00:00:00Z'),
        to: new Date('2025-12-31T23:59:59Z'),
        renderingRule: { rasterFunction: 'Natural Color with DRA' },
        mosaicRule: { mosaicMethod: 'esriMosaicAttribute', sortField: 'cloudcover', sortValue: '0' },
        format: 'jpgpng',
        maxZoom: 18
      }).addTo(map)
    } catch {
      window.alert('Token ArcGIS Sentinel-2 tidak tersedia. Beralih ke ESRI Satelit.')
      activeBasemap.value = 'esri-sat'
      basemapLayer = L.tileLayer(editorBasemaps[0].url, { maxZoom: 19 }).addTo(map)
    }
  } else {
    basemapLayer = L.tileLayer(b.url, { maxZoom: 19 }).addTo(map)
  }
  basemapLayer?.bringToBack?.()
}

const selectEditorBasemap = async (id) => {
  activeBasemap.value = id
  basemapPanelOpen.value = false
  await applyEditorBasemap()
}

const fitDatasetBounds = () => {
  if (map && props.dataset.bbox?.length === 4) {
    const [minx, miny, maxx, maxy] = props.dataset.bbox
    map.fitBounds([[miny, minx], [maxy, maxx]], { padding: [30, 30], maxZoom: 14 })
  }
}

const features = ref([])
const schema = ref([...(props.dataset.fields_schema || [])])
const totalFeatures = ref(props.dataset.feature_count || 0)
const page = ref(1)
const pageSize = 50
const search = ref('')
const selectedFeatureId = ref(null)
const savingStatus = ref('')

const activeTool = ref(null) // null | 'draw_poly' | 'draw_line' | 'draw_point' | 'split_line' | 'split_poly' | 'merge' | 'edit' | 'delete'
const mergeSelectedIds = ref([])
const mergeTargetId = ref(null)
const undoStack = ref([])
const redoStack = ref([])

const mergeSelectedFeatures = computed(() =>
  features.value.filter(f => mergeSelectedIds.value.includes(f.id))
)

const formatMergeLabel = (feat) => {
  const firstVal = Object.values(feat.properties || {}).find(v => v !== null && v !== '')
  return firstVal ? `FID ${feat.fid} (${String(firstVal).slice(0, 24)})` : `FID ${feat.fid}`
}

const showAddCol = ref(false)
const newColName = ref('')
const newColDefault = ref('')
const editingCell = reactive({ id: null, col: '', value: '' })

const totalPages = computed(() => Math.max(1, Math.ceil(totalFeatures.value / pageSize)))

const setSaved = (msg = 'Tersimpan') => {
  savingStatus.value = msg
  setTimeout(() => {
    if (savingStatus.value === msg) savingStatus.value = ''
  }, 2500)
}

const styleForFeature = (featId) => {
  const isMergeSel = activeTool.value === 'merge' && mergeSelectedIds.value.includes(featId)
  const isSelected = featId === selectedFeatureId.value
  return {
    color: isMergeSel ? '#059669' : isSelected ? '#D97706' : '#0B63CE',
    weight: isMergeSel || isSelected ? 3 : 1.8,
    fillColor: isMergeSel ? '#10B981' : isSelected ? '#F59E0B' : '#3B82F6',
    fillOpacity: isMergeSel || isSelected ? 0.52 : 0.35
  }
}

const refreshHighlight = () => {
  for (const [fid, layer] of layerByFeatureId.entries()) {
    if (typeof layer.setStyle === 'function') {
      layer.setStyle(styleForFeature(fid))
    }
  }
}

const renderFeaturesOnMap = () => {
  if (!map || !featureGroup) return
  featureGroup.clearLayers()
  layerByFeatureId.clear()

  for (const feat of features.value) {
    const geoLayer = L.geoJSON(
      { type: 'Feature', id: feat.id, properties: feat.properties, geometry: feat.geometry },
      {
        style: () => styleForFeature(feat.id),
        pointToLayer: (_, latlng) => L.circleMarker(latlng, { radius: 6, ...styleForFeature(feat.id) })
      }
    )
    geoLayer.eachLayer((sub) => {
      sub._sdiFeatureId = feat.id
      sub.on('click', async (ev) => {
        if (activeTool.value === 'delete') {
          L.DomEvent.stopPropagation(ev)
          await deleteFeatureRow(feat, true)
          return
        }
        if (activeTool.value === 'merge') {
          L.DomEvent.stopPropagation(ev)
          const idx = mergeSelectedIds.value.indexOf(feat.id)
          if (idx === -1) {
            mergeSelectedIds.value.push(feat.id)
            if (!mergeTargetId.value) mergeTargetId.value = feat.id
          } else {
            mergeSelectedIds.value.splice(idx, 1)
            if (mergeTargetId.value === feat.id) {
              mergeTargetId.value = mergeSelectedIds.value[0] || null
            }
          }
          refreshHighlight()
          return
        }
        selectedFeatureId.value = feat.id
        refreshHighlight()
      })
      sub.on('pm:edit', async (e) => {
        const prevGeom = JSON.parse(JSON.stringify(feat.geometry))
        undoStack.value.push({ type: 'geom', id: feat.id, geometry: prevGeom })
        redoStack.value = []
        await saveGeometryChange(feat.id, e.layer.toGeoJSON().geometry)
      })
      sub.on('pm:dragend', async (e) => {
        const prevGeom = JSON.parse(JSON.stringify(feat.geometry))
        undoStack.value.push({ type: 'geom', id: feat.id, geometry: prevGeom })
        redoStack.value = []
        await saveGeometryChange(feat.id, e.layer.toGeoJSON().geometry)
      })
      featureGroup.addLayer(sub)
      layerByFeatureId.set(feat.id, sub)
    })
  }
}

const setTool = (tool) => {
  if (!map?.pm) return
  map.pm.disableDraw()
  map.pm.disableGlobalEditMode()
  map.pm.disableGlobalRemovalMode()
  mergeSelectedIds.value = []
  mergeTargetId.value = null

  if (activeTool.value === tool && tool !== null) {
    activeTool.value = null
    refreshHighlight()
    return
  }
  activeTool.value = tool
  refreshHighlight()

  if (tool === 'draw_poly' || tool === 'split_poly') {
    map.pm.enableDraw('Polygon', { snappable: true, snapDistance: 15 })
  } else if (tool === 'draw_line' || tool === 'split_line') {
    map.pm.enableDraw('Line', { snappable: true, snapDistance: 15 })
  } else if (tool === 'draw_point') {
    map.pm.enableDraw('Marker', { snappable: true, snapDistance: 15 })
  } else if (tool === 'edit') {
    map.pm.enableGlobalEditMode({
      snappable: true,
      snapDistance: 15,
      preventMarkerRemoval: false,
      hideMiddleMarkers: false,
      allowSelfIntersection: true
    })
  }
}

const loadFeatures = async (targetPage = 1) => {
  page.value = Math.max(1, targetPage)
  const { data } = await api.get(`/sdi/datasets/${props.dataset.id}/features`, {
    params: { page: page.value, page_size: pageSize, search: search.value || undefined }
  })
  features.value = data.items || []
  totalFeatures.value = data.total || 0
  renderFeaturesOnMap()
}

const saveGeometryChange = async (featureId, geometry) => {
  savingStatus.value = 'Menyimpan geometri...'
  try {
    const { data } = await api.patch(`/sdi/datasets/${props.dataset.id}/features/${featureId}`, { geometry })
    const idx = features.value.findIndex(f => f.id === featureId)
    if (idx !== -1) features.value[idx] = data
    setSaved('Geometri tersimpan')
    emit('updated')
  } catch {
    savingStatus.value = 'Gagal menyimpan geometri'
  }
}

const handleSplitByGeometry = async (cutterFeature, isLineCutter) => {
  const cutterTurf = isLineCutter
    ? turf.buffer(cutterFeature, 0.00025, { units: 'kilometers' })
    : cutterFeature

  let splitCount = 0
  for (const feat of [...features.value]) {
    const gtype = feat.geometry?.type || ''
    if (!gtype.includes('Polygon')) continue
    const targetTurf = turf.feature(feat.geometry)
    if (!turf.booleanIntersects(targetTurf, cutterTurf)) continue

    try {
      const diff = turf.difference(turf.featureCollection([targetTurf, cutterTurf]))
      if (!diff) continue

      const parts = []
      if (isLineCutter) {
        if (diff.geometry.type === 'Polygon') parts.push(diff.geometry)
        else if (diff.geometry.type === 'MultiPolygon') {
          diff.geometry.coordinates.forEach(rings => parts.push({ type: 'Polygon', coordinates: rings }))
        }
      } else {
        const inter = turf.intersect(turf.featureCollection([targetTurf, cutterTurf]))
        if (diff.geometry) parts.push(diff.geometry)
        if (inter?.geometry) parts.push(inter.geometry)
      }

      if (parts.length < 2) continue
      const prevGeom = JSON.parse(JSON.stringify(feat.geometry))
      undoStack.value.push({ type: 'geom', id: feat.id, geometry: prevGeom })
      redoStack.value = []

      await saveGeometryChange(feat.id, parts[0])
      for (let i = 1; i < parts.length; i++) {
        const { data: created } = await api.post(`/sdi/datasets/${props.dataset.id}/features`, {
          properties: { ...feat.properties },
          geometry: parts[i]
        })
        features.value.push(created)
        totalFeatures.value = created.dataset_feature_count
      }
      splitCount++
    } catch (err) {
      console.warn('Split failed for feature', feat.id, err)
    }
  }

  if (splitCount > 0) {
    renderFeaturesOnMap()
    emit('updated')
    setSaved(`${splitCount} poligon berhasil di-split`)
  } else {
    setSaved('Tidak ada poligon yang terpotong')
  }
}

const executeMerge = async () => {
  if (mergeSelectedIds.value.length < 2) return
  const selected = features.value.filter(f => mergeSelectedIds.value.includes(f.id))
  if (selected.length < 2) return

  const primary = selected.find(f => f.id === mergeTargetId.value) || selected[0]
  const others = selected.filter(f => f.id !== primary.id)

  savingStatus.value = 'Menggabungkan poligon...'
  try {
    let merged = turf.feature(primary.geometry)
    for (const other of others) {
      merged = turf.union(turf.featureCollection([merged, turf.feature(other.geometry)]))
    }
    if (!merged?.geometry) throw new Error('Union failed')

    undoStack.value.push({ type: 'geom', id: primary.id, geometry: JSON.parse(JSON.stringify(primary.geometry)) })
    redoStack.value = []
    await saveGeometryChange(primary.id, merged.geometry)

    for (const other of others) {
      await api.delete(`/sdi/datasets/${props.dataset.id}/features/${other.id}`)
      features.value = features.value.filter(f => f.id !== other.id)
      totalFeatures.value = Math.max(0, totalFeatures.value - 1)
    }
    mergeSelectedIds.value = []
    mergeTargetId.value = null
    renderFeaturesOnMap()
    emit('updated')
    setSaved(`Digabung mengikuti FID ${primary.fid}`)
  } catch {
    savingStatus.value = 'Gagal menggabungkan poligon'
  }
}

const undoLast = async () => {
  const item = undoStack.value.pop()
  if (!item) return
  if (item.type === 'geom') {
    const cur = features.value.find(f => f.id === item.id)
    if (cur) {
      redoStack.value.push({ type: 'geom', id: item.id, geometry: JSON.parse(JSON.stringify(cur.geometry)) })
    }
    await saveGeometryChange(item.id, item.geometry)
    renderFeaturesOnMap()
    setSaved('Undo berhasil')
  }
}

const redoLast = async () => {
  const item = redoStack.value.pop()
  if (!item) return
  if (item.type === 'geom') {
    const cur = features.value.find(f => f.id === item.id)
    if (cur) {
      undoStack.value.push({ type: 'geom', id: item.id, geometry: JSON.parse(JSON.stringify(cur.geometry)) })
    }
    await saveGeometryChange(item.id, item.geometry)
    renderFeaturesOnMap()
    setSaved('Redo berhasil')
  }
}

const selectFeature = (feat) => {
  selectedFeatureId.value = feat.id
  refreshHighlight()
}

const zoomToFeature = (feat) => {
  selectFeature(feat)
  if (map && feat.bbox) {
    const [minx, miny, maxx, maxy] = feat.bbox
    map.fitBounds([[miny, minx], [maxy, maxx]], { padding: [40, 40], maxZoom: 16 })
  }
}

const startCellEdit = (feat, colName) => {
  editingCell.id = feat.id
  editingCell.col = colName
  editingCell.value = feat.properties?.[colName] ?? ''
}

const commitCellEdit = async (feat, colName) => {
  if (editingCell.id !== feat.id || editingCell.col !== colName) return
  const nextVal = editingCell.value
  editingCell.id = null
  if ((feat.properties?.[colName] ?? '') === nextVal) return

  savingStatus.value = 'Menyimpan atribut...'
  try {
    const { data } = await api.patch(`/sdi/datasets/${props.dataset.id}/features/${feat.id}`, {
      properties: { [colName]: nextVal }
    })
    feat.properties = data.properties
    setSaved('Atribut tersimpan')
  } catch {
    savingStatus.value = 'Gagal menyimpan atribut'
  }
}

const deleteFeatureRow = async (feat, skipConfirm = false) => {
  if (!skipConfirm && !window.confirm(`Hapus fitur FID ${feat.fid}?`)) return
  await api.delete(`/sdi/datasets/${props.dataset.id}/features/${feat.id}`)
  totalFeatures.value = Math.max(0, totalFeatures.value - 1)
  features.value = features.value.filter(f => f.id !== feat.id)
  renderFeaturesOnMap()
  emit('updated')
  setSaved('Fitur dihapus')
}

const addColumn = async () => {
  if (!newColName.value.trim()) return
  const { data } = await api.post(`/sdi/datasets/${props.dataset.id}/columns`, {
    name: newColName.value.trim(),
    default_value: newColDefault.value
  })
  schema.value = data.fields_schema || []
  newColName.value = ''
  newColDefault.value = ''
  showAddCol.value = false
  await loadFeatures(page.value)
  emit('updated')
  setSaved('Kolom ditambahkan')
}

const removeColumn = async (colName) => {
  if (!window.confirm(`Hapus kolom "${colName}" dari semua fitur?`)) return
  const { data } = await api.delete(`/sdi/datasets/${props.dataset.id}/columns/${encodeURIComponent(colName)}`)
  schema.value = data.fields_schema || []
  await loadFeatures(page.value)
  emit('updated')
  setSaved('Kolom dihapus')
}

const exportAs = async (fmt) => {
  const res = await api.get(`/sdi/datasets/${props.dataset.id}/export`, {
    params: { fmt },
    responseType: 'blob'
  })
  const url = window.URL.createObjectURL(new Blob([res.data]))
  const a = document.createElement('a')
  a.href = url
  a.download = fmt === 'shp' ? `${props.dataset.slug}_shp.zip` : `${props.dataset.slug}.${fmt}`
  a.click()
  window.URL.revokeObjectURL(url)
}

onMounted(async () => {
  await nextTick()
  map = L.map(mapEl.value, { center: [-2.5, 118], zoom: 5, zoomControl: false, attributionControl: false })
  await applyEditorBasemap()

  featureGroup = L.featureGroup().addTo(map)
  fitDatasetBounds()

  map.pm.setGlobalOptions({ snappable: true, snapDistance: 15 })

  map.on('pm:create', async (e) => {
    const gj = e.layer.toGeoJSON()
    map.removeLayer(e.layer)

    if (activeTool.value === 'split_line') {
      await handleSplitByGeometry(gj, true)
      return
    }
    if (activeTool.value === 'split_poly') {
      await handleSplitByGeometry(gj, false)
      return
    }

    savingStatus.value = 'Menambahkan fitur...'
    try {
      const { data } = await api.post(`/sdi/datasets/${props.dataset.id}/features`, {
        properties: {},
        geometry: gj.geometry
      })
      totalFeatures.value = data.dataset_feature_count
      features.value.unshift(data)
      selectedFeatureId.value = data.id
      renderFeaturesOnMap()
      emit('updated')
      setSaved('Fitur baru ditambahkan')
    } catch {
      savingStatus.value = 'Gagal menambah fitur'
    }
  })

  await loadFeatures(1)
})

onBeforeUnmount(() => {
  if (map) {
    map.remove()
    map = null
  }
})
</script>
