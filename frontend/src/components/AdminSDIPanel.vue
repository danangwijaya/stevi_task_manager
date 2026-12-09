<template>
  <div class="space-y-5">
    <!-- Top Header & KPI Cards -->
    <div class="flex flex-wrap items-center justify-between gap-3">
      <div>
        <h2 class="text-lg font-black text-slate-900 font-heading tracking-tight">
          Manajemen Data Spasial (SDI &amp; OGC Hub)
        </h2>
        <p class="text-xs text-slate-500">
          Unggah dataset vektor (SHP, GDB, GPKG, GeoJSON) &amp; raster (GeoTIFF/COG), kelola publikasi OGC (WMS, TMS, WFS), dan pratinjau langsung.
        </p>
      </div>
      <div class="flex items-center gap-2">
        <button
          @click="fetchDatasets"
          :disabled="loading"
          class="px-3 py-2 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 text-xs font-bold text-slate-700 flex items-center gap-1.5 cursor-pointer disabled:opacity-50"
        >
          <RefreshCw :size="14" :class="loading ? 'animate-spin' : ''" />
          <span>Muat Ulang</span>
        </button>
        <button
          @click="openUploadModal"
          class="px-4 py-2 rounded-xl bg-[#0B63CE] hover:bg-blue-700 text-white text-xs font-extrabold shadow-sm flex items-center gap-1.5 cursor-pointer transition-colors"
        >
          <UploadCloud :size="15" />
          <span>Upload Dataset Spasial</span>
        </button>
      </div>
    </div>

    <!-- KPI Row -->
    <div class="grid grid-cols-2 lg:grid-cols-4 gap-3">
      <div class="bg-white rounded-2xl border border-slate-200/80 p-3.5 shadow-2xs">
        <div class="text-[10px] font-extrabold uppercase tracking-wider text-slate-400">Total Dataset</div>
        <div class="text-2xl font-black text-slate-900 mt-1">{{ datasets.length }}</div>
      </div>
      <div class="bg-white rounded-2xl border border-slate-200/80 p-3.5 shadow-2xs">
        <div class="text-[10px] font-extrabold uppercase tracking-wider text-blue-600">Dataset Vektor</div>
        <div class="text-2xl font-black text-slate-900 mt-1">{{ vectorCount }}</div>
      </div>
      <div class="bg-white rounded-2xl border border-slate-200/80 p-3.5 shadow-2xs">
        <div class="text-[10px] font-extrabold uppercase tracking-wider text-emerald-600">Raster (GeoTIFF/COG)</div>
        <div class="text-2xl font-black text-slate-900 mt-1">{{ rasterCount }}</div>
      </div>
      <div class="bg-white rounded-2xl border border-slate-200/80 p-3.5 shadow-2xs">
        <div class="text-[10px] font-extrabold uppercase tracking-wider text-purple-600">Service OGC Aktif</div>
        <div class="text-2xl font-black text-slate-900 mt-1">{{ publishedCount }}</div>
      </div>
    </div>

    <!-- Main 2-Column Workspace: Dataset Table + Live Preview -->
    <div class="grid grid-cols-1 xl:grid-cols-12 gap-4 items-start">
      <!-- Left: Dataset Catalog -->
      <div class="xl:col-span-7 bg-white rounded-2xl border border-slate-200/90 shadow-xs overflow-hidden">
        <div class="px-4 py-3 border-b border-slate-100 flex flex-wrap items-center justify-between gap-2 bg-slate-50/70">
          <div class="relative flex-1 min-w-[200px]">
            <Search :size="14" class="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
            <input
              v-model="searchQuery"
              type="text"
              placeholder="Cari nama dataset, slug, atau format..."
              class="w-full pl-8 pr-3 py-1.5 text-xs rounded-xl border border-slate-200 bg-white outline-none focus:border-blue-500"
            />
          </div>
          <div class="flex items-center gap-1 text-[11px] font-bold">
            <button
              v-for="f in ['all', 'vector', 'raster']"
              :key="f"
              @click="typeFilter = f"
              class="px-2.5 py-1 rounded-lg cursor-pointer transition-colors"
              :class="typeFilter === f ? 'bg-slate-800 text-white' : 'text-slate-600 hover:bg-slate-200/70'"
            >
              {{ f === 'all' ? 'Semua' : (f === 'vector' ? 'Vektor' : 'Raster') }}
            </button>
          </div>
        </div>

        <div v-if="loading && !datasets.length" class="p-10 text-center text-xs text-slate-500">
          Memuat katalog dataset spasial...
        </div>
        <div v-else-if="!filteredDatasets.length" class="p-10 text-center space-y-2">
          <Database :size="28" class="mx-auto text-slate-300" />
          <div class="text-xs font-bold text-slate-600">Belum ada dataset spasial</div>
          <div class="text-[11px] text-slate-400">Klik "Upload Dataset Spasial" untuk mengunggah SHP, GDB, GPKG, GeoJSON, atau GeoTIFF.</div>
        </div>
        <div v-else class="divide-y divide-slate-100 max-h-[600px] overflow-y-auto">
          <div
            v-for="ds in filteredDatasets"
            :key="ds.id"
            @click="selectDataset(ds)"
            class="p-3.5 hover:bg-slate-50/80 transition-colors cursor-pointer"
            :class="selectedDataset?.id === ds.id ? 'bg-blue-50/50 border-l-4 border-l-[#0B63CE]' : ''"
          >
            <div class="flex items-start justify-between gap-2">
              <div class="min-w-0">
                <div class="flex items-center gap-2 flex-wrap">
                  <span class="text-xs font-extrabold text-slate-900 truncate">{{ ds.name }}</span>
                  <span
                    class="text-[9.5px] font-extrabold uppercase px-1.5 py-0.5 rounded-md"
                    :class="ds.data_type === 'raster' ? 'bg-emerald-100 text-emerald-800' : 'bg-blue-100 text-blue-800'"
                  >
                    {{ ds.source_format }}
                  </span>
                  <span class="text-[10px] font-mono text-slate-400">EPSG:{{ ds.srid }}</span>
                </div>
                <div class="text-[11px] text-slate-500 mt-0.5 truncate">
                  {{ ds.data_type === 'raster'
                    ? `Raster ${ds.raster_meta?.width || 0}×${ds.raster_meta?.height || 0} · ${ds.raster_meta?.bands || 1} band`
                    : `${ds.geometry_type || 'Vector'} · ${ds.feature_count?.toLocaleString() || 0} fitur · ${ds.fields_schema?.length || 0} kolom`
                  }}
                </div>
              </div>

              <div class="flex items-center gap-1 shrink-0" @click.stop>
                <button
                  @click="symbologyDataset = ds"
                  class="px-2 py-1 rounded-lg bg-purple-50 hover:bg-purple-100 text-purple-800 border border-purple-200 text-[10px] font-extrabold flex items-center gap-1 cursor-pointer"
                  title="Kelola Simbologi / Import SLD & LYRX"
                >
                  <Palette :size="12" />
                  <span>Simbologi</span>
                </button>
                <button
                  v-if="ds.data_type === 'vector'"
                  @click="editingDataset = ds"
                  class="px-2 py-1 rounded-lg bg-amber-50 hover:bg-amber-100 text-amber-800 border border-amber-200 text-[10px] font-extrabold flex items-center gap-1 cursor-pointer"
                  title="Edit Geometri & Tabel Atribut"
                >
                  <Pencil :size="12" />
                  <span>CRUD</span>
                </button>
                <button
                  @click="selectDataset(ds)"
                  class="p-1.5 rounded-lg hover:bg-blue-100 text-blue-700 cursor-pointer"
                  title="Preview Peta & Metadata"
                >
                  <Eye :size="14" />
                </button>
                <button
                  @click="confirmDelete(ds)"
                  class="p-1.5 rounded-lg hover:bg-rose-100 text-rose-600 cursor-pointer"
                  title="Hapus Dataset"
                >
                  <Trash2 :size="14" />
                </button>
              </div>
            </div>

            <!-- OGC Service Toggles -->
            <div class="flex flex-wrap items-center gap-2 mt-2.5 pt-2 border-t border-slate-100" @click.stop>
              <span class="text-[10px] font-bold text-slate-400 uppercase mr-1">Publish OGC:</span>
              <button
                @click="toggleService(ds, 'publish_wms')"
                class="px-2 py-0.5 rounded-md text-[10px] font-extrabold border cursor-pointer transition-colors"
                :class="ds.publish_wms ? 'bg-emerald-600 text-white border-emerald-600' : 'bg-white text-slate-500 border-slate-200 hover:bg-slate-100'"
              >
                WMS
              </button>
              <button
                @click="toggleService(ds, 'publish_tms')"
                class="px-2 py-0.5 rounded-md text-[10px] font-extrabold border cursor-pointer transition-colors"
                :class="ds.publish_tms ? 'bg-emerald-600 text-white border-emerald-600' : 'bg-white text-slate-500 border-slate-200 hover:bg-slate-100'"
              >
                TMS
              </button>
              <button
                v-if="ds.data_type === 'vector'"
                @click="toggleService(ds, 'publish_wfs')"
                class="px-2 py-0.5 rounded-md text-[10px] font-extrabold border cursor-pointer transition-colors"
                :class="ds.publish_wfs ? 'bg-emerald-600 text-white border-emerald-600' : 'bg-white text-slate-500 border-slate-200 hover:bg-slate-100'"
              >
                WFS
              </button>
              <button
                @click="toggleService(ds, 'is_public')"
                class="ml-auto px-2 py-0.5 rounded-md text-[10px] font-bold border cursor-pointer transition-colors"
                :class="ds.is_public ? 'bg-blue-50 text-blue-700 border-blue-200' : 'bg-amber-50 text-amber-700 border-amber-200'"
              >
                {{ ds.is_public ? 'Publik' : 'Privat' }}
              </button>
            </div>
          </div>
        </div>
      </div>

      <!-- Right: Live Preview Map & Inspector -->
      <div class="xl:col-span-5 bg-white rounded-2xl border border-slate-200/90 shadow-xs overflow-hidden">
        <div class="px-4 py-3 border-b border-slate-100 flex items-center justify-between bg-slate-50/70">
          <div class="flex items-center gap-2">
            <MapIcon :size="15" class="text-[#0B63CE]" />
            <span class="text-xs font-extrabold text-slate-800">
              {{ selectedDataset ? `Pratinjau: ${selectedDataset.name}` : 'Pratinjau Peta & Metadata' }}
            </span>
          </div>
          <span v-if="previewLoading" class="text-[10px] font-bold text-blue-600 animate-pulse">Memuat layer...</span>
        </div>

        <div ref="previewMapEl" class="w-full h-72 bg-slate-100 relative z-0"></div>

        <div v-if="selectedDataset" class="p-4 space-y-3 text-xs border-t border-slate-100">
          <div v-if="selectedDataset.description" class="text-[11px] text-slate-600 leading-relaxed">
            {{ selectedDataset.description }}
          </div>

          <div class="grid grid-cols-2 gap-2 text-[11px]">
            <div class="bg-slate-50 rounded-xl p-2 border border-slate-100">
              <div class="text-[9.5px] font-bold text-slate-400 uppercase">Slug Identifier</div>
              <div class="font-mono font-bold text-slate-800 truncate">{{ selectedDataset.slug }}</div>
            </div>
            <div class="bg-slate-50 rounded-xl p-2 border border-slate-100">
              <div class="text-[9.5px] font-bold text-slate-400 uppercase">BBOX (EPSG:4326)</div>
              <div class="font-mono text-[10px] text-slate-700 truncate">
                {{ selectedDataset.bbox ? selectedDataset.bbox.map(n => n.toFixed(3)).join(', ') : '-' }}
              </div>
            </div>
          </div>

          <!-- Schema or Raster Band Stats -->
          <div v-if="selectedDataset.data_type === 'vector' && selectedDataset.fields_schema?.length" class="space-y-1">
            <div class="text-[10px] font-extrabold text-slate-500 uppercase">
              Skema Atribut ({{ selectedDataset.fields_schema.length }} kolom)
            </div>
            <div class="flex flex-wrap gap-1 max-h-24 overflow-y-auto">
              <span
                v-for="col in selectedDataset.fields_schema"
                :key="col.name"
                class="px-2 py-0.5 rounded-md bg-slate-100 text-[10px] font-mono text-slate-700"
              >
                {{ col.name }} <span class="text-slate-400">({{ col.type }})</span>
              </span>
            </div>
          </div>

          <div v-else-if="selectedDataset.data_type === 'raster' && selectedDataset.raster_meta?.band_stats?.length" class="space-y-1">
            <div class="text-[10px] font-extrabold text-slate-500 uppercase">
              Statistik Band Raster ({{ selectedDataset.raster_meta.dtype }})
            </div>
            <div class="space-y-1 max-h-28 overflow-y-auto">
              <div
                v-for="b in selectedDataset.raster_meta.band_stats"
                :key="b.band"
                class="flex items-center justify-between px-2.5 py-1 rounded-lg bg-slate-50 border border-slate-100 text-[10.5px] font-mono"
              >
                <span class="font-bold text-emerald-700">Band {{ b.band }}</span>
                <span class="text-slate-600">min {{ b.min.toFixed(2) }} · max {{ b.max.toFixed(2) }} · avg {{ b.mean.toFixed(2) }}</span>
              </div>
            </div>
          </div>

          <!-- OGC Service Endpoints -->
          <div class="rounded-xl bg-blue-50/70 border border-blue-200/80 p-3 space-y-2 text-[11px] text-blue-950">
            <div class="flex items-center justify-between">
              <span class="font-extrabold uppercase text-[10px] tracking-wider text-blue-800">Endpoint Layanan OGC</span>
              <span v-if="copiedText" class="text-[10px] font-bold text-emerald-700">{{ copiedText }}</span>
            </div>
            <div v-if="selectedDataset.publish_tms" class="space-y-0.5">
              <div class="flex items-center justify-between">
                <span class="font-bold text-[10px] text-slate-600">TMS Tile URL:</span>
                <button @click="copyUrl(`${fullApiBase}/ogc/tms/${selectedDataset.slug}/{z}/{x}/{y}.png`)" class="text-[10px] font-bold text-blue-700 hover:underline cursor-pointer">Salin</button>
              </div>
              <div class="font-mono text-[10px] bg-white/80 px-2 py-1 rounded border border-blue-100 break-all text-blue-800">
                {{ `${fullApiBase}/ogc/tms/${selectedDataset.slug}/{z}/{x}/{y}.png` }}
              </div>
            </div>
            <div v-if="selectedDataset.publish_wms" class="space-y-0.5">
              <div class="flex items-center justify-between">
                <span class="font-bold text-[10px] text-slate-600">WMS Endpoint (Layer: {{ selectedDataset.slug }}):</span>
                <button @click="copyUrl(`${fullApiBase}/ogc/wms?SERVICE=WMS&REQUEST=GetCapabilities`)" class="text-[10px] font-bold text-blue-700 hover:underline cursor-pointer">Salin</button>
              </div>
              <div class="font-mono text-[10px] bg-white/80 px-2 py-1 rounded border border-blue-100 break-all text-blue-800">
                {{ `${fullApiBase}/ogc/wms?SERVICE=WMS&REQUEST=GetCapabilities` }}
              </div>
            </div>
            <div v-if="selectedDataset.publish_wfs && selectedDataset.data_type === 'vector'" class="space-y-0.5">
              <div class="flex items-center justify-between">
                <span class="font-bold text-[10px] text-slate-600">WFS Endpoint (typeName: {{ selectedDataset.slug }}):</span>
                <button @click="copyUrl(`${fullApiBase}/ogc/wfs/${selectedDataset.slug}?SERVICE=WFS&REQUEST=GetFeature`)" class="text-[10px] font-bold text-blue-700 hover:underline cursor-pointer">Salin</button>
              </div>
              <div class="font-mono text-[10px] bg-white/80 px-2 py-1 rounded border border-blue-100 break-all text-blue-800">
                {{ `${fullApiBase}/ogc/wfs/${selectedDataset.slug}?SERVICE=WFS&REQUEST=GetFeature` }}
              </div>
            </div>
            <div v-if="!selectedDataset.publish_tms && !selectedDataset.publish_wms && !selectedDataset.publish_wfs" class="text-[10.5px] text-slate-500">
              Aktifkan minimal satu toggle WMS, TMS, atau WFS di daftar kiri untuk mempublikasikan endpoint OGC.
            </div>
          </div>
        </div>
        <div v-else class="p-6 text-center text-xs text-slate-400">
          Pilih salah satu dataset di sebelah kiri untuk melihat pratinjau peta dan detail skemanya.
        </div>
      </div>
    </div>

    <!-- UPLOAD MODAL -->
    <div v-if="uploadModalOpen" class="fixed inset-0 z-[1000] bg-slate-900/50 backdrop-blur-xs flex items-center justify-center p-4">
      <div class="bg-white rounded-2xl shadow-2xl border border-slate-200 w-full max-w-lg overflow-hidden">
        <div class="px-5 py-3.5 border-b border-slate-100 flex items-center justify-between bg-slate-50/80">
          <div class="flex items-center gap-2">
            <UploadCloud :size="18" class="text-[#0B63CE]" />
            <span class="text-sm font-black text-slate-900">Upload Dataset Spasial</span>
          </div>
          <button @click="uploadModalOpen = false" class="text-slate-400 hover:text-slate-700 cursor-pointer">
            <X :size="16" />
          </button>
        </div>

        <form @submit.prevent="submitUpload" class="p-5 space-y-3.5 text-xs">
          <div>
            <label class="block font-bold text-slate-700 mb-1">File Spasial *</label>
            <input
              type="file"
              accept=".zip,.gpkg,.geojson,.json,.tif,.tiff"
              @change="onFileSelected"
              required
              class="w-full text-xs border border-slate-200 rounded-xl p-2 bg-slate-50 cursor-pointer"
            />
            <div class="text-[10.5px] text-slate-400 mt-1">
              Mendukung: <b>.zip</b> (Shapefile / File Geodatabase .gdb), <b>.gpkg</b> (GeoPackage), <b>.geojson</b>, dan <b>.tif/.tiff</b> (GeoTIFF Raster).
            </div>
          </div>

          <div>
            <label class="block font-bold text-slate-700 mb-1">Nama Dataset</label>
            <input
              v-model="uploadForm.name"
              type="text"
              placeholder="Contoh: Batas DAS Nasional 2026"
              class="w-full px-3 py-2 rounded-xl border border-slate-200 outline-none focus:border-blue-500"
            />
          </div>

          <div>
            <label class="block font-bold text-slate-700 mb-1">Deskripsi</label>
            <textarea
              v-model="uploadForm.description"
              rows="2"
              placeholder="Deskripsi singkat sumber data, tahun, atau skala..."
              class="w-full px-3 py-2 rounded-xl border border-slate-200 outline-none focus:border-blue-500"
            ></textarea>
          </div>

          <div>
            <label class="block font-bold text-slate-700 mb-1">Nama Layer (Opsional untuk .gpkg / .gdb multi-layer)</label>
            <input
              v-model="uploadForm.layer_name"
              type="text"
              placeholder="Kosongkan untuk membaca layer pertama"
              class="w-full px-3 py-2 rounded-xl border border-slate-200 outline-none focus:border-blue-500"
            />
          </div>

          <div class="bg-slate-50 rounded-xl p-3 border border-slate-100 space-y-2">
            <div class="text-[10px] font-extrabold text-slate-500 uppercase">Pengaturan Publikasi Awal</div>
            <div class="flex flex-wrap gap-4">
              <label class="flex items-center gap-1.5 cursor-pointer font-bold text-slate-700">
                <input type="checkbox" v-model="uploadForm.publish_wms" class="accent-[#0B63CE]" /> WMS
              </label>
              <label class="flex items-center gap-1.5 cursor-pointer font-bold text-slate-700">
                <input type="checkbox" v-model="uploadForm.publish_tms" class="accent-[#0B63CE]" /> TMS
              </label>
              <label class="flex items-center gap-1.5 cursor-pointer font-bold text-slate-700">
                <input type="checkbox" v-model="uploadForm.publish_wfs" class="accent-[#0B63CE]" /> WFS (Vektor)
              </label>
              <label class="flex items-center gap-1.5 cursor-pointer font-bold text-slate-700 ml-auto">
                <input type="checkbox" v-model="uploadForm.is_public" class="accent-emerald-600" /> Akses Publik
              </label>
            </div>
          </div>

          <div v-if="uploadError" class="p-2.5 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-[11px] font-bold">
            {{ uploadError }}
          </div>

          <div class="flex items-center justify-end gap-2 pt-2">
            <button type="button" @click="uploadModalOpen = false" class="px-4 py-2 rounded-xl border border-slate-200 text-slate-600 font-bold cursor-pointer">
              Batal
            </button>
            <button
              type="submit"
              :disabled="uploading"
              class="px-5 py-2 rounded-xl bg-[#0B63CE] hover:bg-blue-700 text-white font-extrabold cursor-pointer disabled:opacity-50"
            >
              {{ uploading ? 'Mengunggah & Memproses...' : 'Upload & Simpan' }}
            </button>
          </div>
        </form>
      </div>
    </div>

    <!-- TAHAP 2: SPATIAL & ATTRIBUTE CRUD EDITOR -->
    <AdminSDIEditor
      v-if="editingDataset"
      :dataset="editingDataset"
      @close="editingDataset = null"
      @updated="onEditorUpdated"
    />

    <!-- TAHAP 3: SYMBOLOGY STUDIO MODAL -->
    <AdminSDISymbologyModal
      v-if="symbologyDataset"
      :dataset="symbologyDataset"
      @close="symbologyDataset = null"
      @updated="onSymbologyUpdated"
    />
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onBeforeUnmount, nextTick } from 'vue'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import api from '../services/api'
import AdminSDIEditor from './AdminSDIEditor.vue'
import AdminSDISymbologyModal from './AdminSDISymbologyModal.vue'
import {
  UploadCloud,
  RefreshCw,
  Search,
  Database,
  Eye,
  Trash2,
  Map as MapIcon,
  Pencil,
  Palette,
  X
} from 'lucide-vue-next'

const datasets = ref([])
const loading = ref(false)
const searchQuery = ref('')
const typeFilter = ref('all')
const selectedDataset = ref(null)
const editingDataset = ref(null)
const symbologyDataset = ref(null)
const previewLoading = ref(false)

const uploadModalOpen = ref(false)
const uploading = ref(false)
const uploadError = ref('')
const selectedFile = ref(null)
const uploadForm = reactive({
  name: '',
  description: '',
  layer_name: '',
  publish_wms: true,
  publish_tms: true,
  publish_wfs: true,
  is_public: true
})

const previewMapEl = ref(null)
let previewMap = null
let previewOverlay = null

const apiBaseUrl = computed(() => api.defaults.baseURL || '/api/v1')
const fullApiBase = computed(() => {
  const b = apiBaseUrl.value
  return b.startsWith('http') ? b : `${window.location.origin}${b}`
})
const copiedText = ref('')
const copyUrl = async (txt) => {
  try {
    await navigator.clipboard.writeText(txt)
    copiedText.value = 'Tersalin!'
    setTimeout(() => (copiedText.value = ''), 2000)
  } catch {
    // ignore
  }
}
const vectorCount = computed(() => datasets.value.filter(d => d.data_type === 'vector').length)
const rasterCount = computed(() => datasets.value.filter(d => d.data_type === 'raster').length)
const publishedCount = computed(() =>
  datasets.value.filter(d => d.publish_wms || d.publish_tms || d.publish_wfs).length
)

const filteredDatasets = computed(() => {
  const q = searchQuery.value.trim().toLowerCase()
  return datasets.value.filter(d => {
    if (typeFilter.value !== 'all' && d.data_type !== typeFilter.value) return false
    if (!q) return true
    return (
      d.name.toLowerCase().includes(q) ||
      d.slug.toLowerCase().includes(q) ||
      d.source_format.toLowerCase().includes(q)
    )
  })
})

const initPreviewMap = () => {
  if (previewMap || !previewMapEl.value) return
  previewMap = L.map(previewMapEl.value, {
    center: [-2.5, 118],
    zoom: 4,
    attributionControl: false
  })
  L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}', {
    maxZoom: 19
  }).addTo(previewMap)
}

const fetchDatasets = async () => {
  loading.value = true
  try {
    const { data } = await api.get('/sdi/datasets')
    datasets.value = data || []
    if (selectedDataset.value) {
      const refreshed = datasets.value.find(d => d.id === selectedDataset.value.id)
      if (refreshed) selectedDataset.value = refreshed
    }
  } catch (err) {
    console.error('Failed to fetch SDI datasets', err)
  } finally {
    loading.value = false
  }
}

const resolveFeatureStyle = (ds, props) => {
  const sym = ds.symbology || {}
  const mode = sym.mode || 'single'
  if (mode === 'categorized' && sym.field && Array.isArray(sym.rules)) {
    const val = String(props?.[sym.field] ?? '')
    const match = sym.rules.find(r => String(r.value) === val)
    if (match) {
      return {
        color: match.strokeColor || '#1E293B',
        weight: match.strokeWidth ?? 1.2,
        fillColor: match.fillColor || '#0B63CE',
        fillOpacity: match.fillOpacity ?? 0.65
      }
    }
  } else if (mode === 'graduated' && sym.field && Array.isArray(sym.rules)) {
    const num = Number(props?.[sym.field])
    if (!Number.isNaN(num)) {
      const match = sym.rules.find(r => num >= Number(r.min) && num <= Number(r.max))
      if (match) {
        return {
          color: match.strokeColor || '#1E293B',
          weight: match.strokeWidth ?? 1.2,
          fillColor: match.fillColor || '#0B63CE',
          fillOpacity: match.fillOpacity ?? 0.7
        }
      }
    }
  }
  return {
    color: sym.strokeColor || '#0B63CE',
    weight: sym.strokeWidth ?? 1.8,
    fillColor: sym.fillColor || '#0B63CE',
    fillOpacity: sym.fillOpacity ?? 0.45
  }
}

const selectDataset = async (ds) => {
  selectedDataset.value = ds
  await nextTick()
  initPreviewMap()
  if (!previewMap) return
  previewMap.invalidateSize()

  if (previewOverlay) {
    previewMap.removeLayer(previewOverlay)
    previewOverlay = null
  }

  if (ds.bbox && ds.bbox.length === 4) {
    const [minx, miny, maxx, maxy] = ds.bbox
    previewMap.fitBounds([[miny, minx], [maxy, maxx]], { padding: [20, 20], maxZoom: 14 })
  }

  previewLoading.value = true
  try {
    if (ds.data_type === 'raster') {
      const tileUrl = `${apiBaseUrl.value}/sdi/datasets/${ds.id}/tiles/{z}/{x}/{y}.png?v=${Date.now()}`
      previewOverlay = L.tileLayer(tileUrl, { opacity: ds.symbology?.opacity ?? 0.9, maxZoom: 18 }).addTo(previewMap)
    } else {
      const { data: fc } = await api.get(`/sdi/datasets/${ds.id}/preview`, { params: { limit: 500 } })
      previewOverlay = L.geoJSON(fc, {
        style: (feat) => resolveFeatureStyle(ds, feat?.properties),
        pointToLayer: (feat, latlng) => {
          const st = resolveFeatureStyle(ds, feat?.properties)
          return L.circleMarker(latlng, {
            radius: ds.symbology?.pointRadius || 6,
            ...st
          })
        },
        onEachFeature: (feat, layer) => {
          const rows = Object.entries(feat.properties || {})
            .slice(0, 8)
            .map(([k, v]) => `<tr><td class="pr-2 font-bold text-slate-500">${k}</td><td>${v ?? '-'}</td></tr>`)
            .join('')
          layer.bindPopup(`<table class="text-[11px]">${rows}</table>`)
          if (ds.symbology?.labelEnabled && ds.symbology?.labelField) {
            const lbl = feat.properties?.[ds.symbology.labelField]
            if (lbl !== undefined && lbl !== null && lbl !== '') {
              layer.bindTooltip(String(lbl), { permanent: true, direction: 'center', className: 'text-[10px] font-bold bg-white/80 px-1 rounded border-0 shadow-none' })
            }
          }
        }
      }).addTo(previewMap)
    }
  } catch (err) {
    console.error('Preview failed', err)
  } finally {
    previewLoading.value = false
  }
}

const toggleService = async (ds, field) => {
  const nextVal = !ds[field]
  try {
    const { data } = await api.patch(`/sdi/datasets/${ds.id}`, { [field]: nextVal })
    Object.assign(ds, data)
  } catch (err) {
    console.error('Toggle service failed', err)
  }
}

const confirmDelete = async (ds) => {
  if (!window.confirm(`Hapus dataset "${ds.name}" beserta seluruh fitur dan filenya?`)) return
  try {
    await api.delete(`/sdi/datasets/${ds.id}`)
    datasets.value = datasets.value.filter(x => x.id !== ds.id)
    if (selectedDataset.value?.id === ds.id) {
      selectedDataset.value = null
      if (previewOverlay && previewMap) {
        previewMap.removeLayer(previewOverlay)
        previewOverlay = null
      }
    }
  } catch (err) {
    console.error('Delete dataset failed', err)
  }
}

const openUploadModal = () => {
  uploadError.value = ''
  selectedFile.value = null
  uploadForm.name = ''
  uploadForm.description = ''
  uploadForm.layer_name = ''
  uploadForm.publish_wms = true
  uploadForm.publish_tms = true
  uploadForm.publish_wfs = true
  uploadForm.is_public = true
  uploadModalOpen.value = true
}

const onFileSelected = (e) => {
  const f = e.target.files?.[0] || null
  selectedFile.value = f
  if (f && !uploadForm.name) {
    uploadForm.name = f.name.replace(/\.[^.]+$/, '').replace(/[_-]+/g, ' ')
  }
}

const submitUpload = async () => {
  if (!selectedFile.value) return
  uploading.value = true
  uploadError.value = ''
  try {
    const fd = new FormData()
    fd.append('file', selectedFile.value)
    fd.append('name', uploadForm.name)
    fd.append('description', uploadForm.description)
    fd.append('layer_name', uploadForm.layer_name)
    fd.append('publish_wms', String(uploadForm.publish_wms))
    fd.append('publish_tms', String(uploadForm.publish_tms))
    fd.append('publish_wfs', String(uploadForm.publish_wfs))
    fd.append('is_public', String(uploadForm.is_public))

    const { data } = await api.post('/sdi/datasets/upload', fd, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
    datasets.value.unshift(data)
    uploadModalOpen.value = false
    await selectDataset(data)
  } catch (err) {
    uploadError.value = err?.response?.data?.detail || 'Gagal mengunggah dataset spasial.'
  } finally {
    uploading.value = false
  }
}

const onEditorUpdated = async () => {
  await fetchDatasets()
  if (selectedDataset.value && editingDataset.value && selectedDataset.value.id === editingDataset.value.id) {
    await selectDataset(selectedDataset.value)
  }
}

const onSymbologyUpdated = async (updatedDs) => {
  if (updatedDs?.id) {
    const idx = datasets.value.findIndex(d => d.id === updatedDs.id)
    if (idx !== -1) datasets.value[idx] = updatedDs
    if (selectedDataset.value?.id === updatedDs.id) {
      await selectDataset(updatedDs)
    }
  } else {
    await fetchDatasets()
  }
}

onMounted(async () => {
  await nextTick()
  initPreviewMap()
  await fetchDatasets()
})

onBeforeUnmount(() => {
  if (previewMap) {
    previewMap.remove()
    previewMap = null
  }
})
</script>
