<template>
  <div
    @mousedown.stop
    @click.stop
    class="bg-white/95 backdrop-blur-xs rounded-2xl shadow-xl border border-slate-200 overflow-hidden pointer-events-auto max-h-[52vh] flex flex-col"
  >
    <!-- Header -->
    <div class="px-3.5 py-2.5 border-b border-slate-100 flex items-center justify-between bg-slate-50/90">
      <div class="flex items-center gap-2">
        <div class="w-7 h-7 rounded-lg bg-[#0B63CE] text-white flex items-center justify-center shadow-xs">
          <BarChart3 :size="15" />
        </div>
        <div>
          <div class="text-xs font-extrabold text-slate-900 leading-tight">Analisis Ekoregion &amp; JLH</div>
          <div class="text-[10px] text-slate-500">Pilih area kajian (AOI)</div>
        </div>
      </div>
      <div class="flex items-center gap-1">
        <router-link
          to="/analisis"
          class="inline-flex items-center gap-1 text-[10px] font-semibold px-2 py-1 rounded-lg bg-white border border-slate-200 text-slate-700 hover:bg-slate-100"
          title="Konfigurasi Sumber Data &amp; Riwayat"
        >
          <SlidersHorizontal :size="11" />
          <span>Setup</span>
        </router-link>
        <button @click="$emit('close')" class="text-slate-400 hover:text-slate-700 cursor-pointer p-1 rounded-lg hover:bg-slate-100">
          <X :size="15" />
        </button>
      </div>
    </div>

    <div class="p-2.5 overflow-y-auto space-y-2 text-xs">
      <!-- 6 Iconic AOI Mode Selector (WebGIS Route-style) -->
      <div class="bg-slate-100/90 p-1 rounded-xl grid grid-cols-3 gap-1">
        <button
          v-for="m in modes"
          :key="m.id"
          type="button"
          @click="selectMode(m.id)"
          :class="aoiMode === m.id
            ? 'bg-[#0B63CE] text-white shadow-sm'
            : 'text-slate-600 hover:bg-white/80 hover:text-slate-900'"
          class="flex flex-col items-center justify-center gap-1 py-2 px-1 rounded-lg transition cursor-pointer"
        >
          <component :is="m.icon" :size="16" />
          <span class="text-[10px] font-bold leading-none">{{ m.label }}</span>
        </button>
      </div>

      <!-- Mode 1: Wilayah Ekoregion (Pulau -> WE) -->
      <div v-if="aoiMode === 'we'" class="space-y-2">
        <div>
          <label class="flex items-center gap-1 text-[11px] font-semibold text-slate-600 mb-1">
            <Compass :size="12" class="text-[#0B63CE]" />
            <span>Pulau</span>
          </label>
          <select v-model="selectedPulauWe" @change="loadWeByPulau" class="w-full border border-slate-200 rounded-xl px-2.5 py-2 text-xs bg-white">
            <option value="">-- Pilih Pulau --</option>
            <option v-for="p in pulauOptions" :key="p.value" :value="p.value">{{ p.label }}</option>
          </select>
        </div>

        <div>
          <label class="flex items-center gap-1 text-[11px] font-semibold text-slate-600 mb-1">
            <Trees :size="12" class="text-[#0B63CE]" />
            <span>Wilayah Ekoregion (WE)</span>
          </label>
          <select
            v-model="selectedWe"
            :disabled="!selectedPulauWe || loadingOptions"
            class="w-full border border-slate-200 rounded-xl px-2.5 py-2 text-xs bg-white disabled:bg-slate-50 disabled:text-slate-400"
          >
            <option value="">{{ loadingOptions ? 'Memuat WE...' : '-- Pilih WE --' }}</option>
            <option v-for="o in weOptions" :key="o.value" :value="o.value">{{ o.label }}</option>
          </select>
        </div>
      </div>

      <!-- Mode 2: DAS (Pulau -> DAS) -->
      <div v-if="aoiMode === 'das'" class="space-y-2">
        <div>
          <label class="flex items-center gap-1 text-[11px] font-semibold text-slate-600 mb-1">
            <Compass :size="12" class="text-[#0B63CE]" />
            <span>Pulau</span>
          </label>
          <select v-model="selectedPulauDas" @change="loadDasByPulau" class="w-full border border-slate-200 rounded-xl px-2.5 py-2 text-xs bg-white">
            <option value="">-- Pilih Pulau --</option>
            <option v-for="p in pulauOptions" :key="p.value" :value="p.value">{{ p.label }}</option>
          </select>
        </div>

        <div>
          <label class="flex items-center gap-1 text-[11px] font-semibold text-slate-600 mb-1">
            <Waves :size="12" class="text-[#0B63CE]" />
            <span>Daerah Aliran Sungai (DAS)</span>
          </label>
          <select
            v-model="selectedDas"
            :disabled="!selectedPulauDas || loadingOptions"
            class="w-full border border-slate-200 rounded-xl px-2.5 py-2 text-xs bg-white disabled:bg-slate-50 disabled:text-slate-400"
          >
            <option value="">{{ loadingOptions ? 'Memuat daftar DAS...' : '-- Pilih DAS --' }}</option>
            <option v-for="o in dasOptions" :key="o.value" :value="o.value">{{ o.label }}</option>
          </select>
        </div>
      </div>

      <!-- Mode 3: Batas Administrasi (Tanpa Radio: Provinsi wajib, Kab/Kota opsional) -->
      <div v-if="aoiMode === 'admin'" class="space-y-2">
        <div>
          <label class="flex items-center gap-1 text-[11px] font-semibold text-slate-600 mb-1">
            <Building2 :size="12" class="text-[#0B63CE]" />
            <span>Provinsi</span>
          </label>
          <select
            v-model="selectedProv"
            @change="loadKabOptions"
            class="w-full border border-slate-200 rounded-xl px-2.5 py-2 text-xs bg-white"
          >
            <option value="">-- Pilih Provinsi --</option>
            <option v-for="o in provOptions" :key="o.value" :value="o.value">{{ o.label }}</option>
          </select>
        </div>

        <div>
          <label class="flex items-center gap-1 text-[11px] font-semibold text-slate-600 mb-1">
            <MapPin :size="12" class="text-[#0B63CE]" />
            <span>Kabupaten/Kota (Opsional)</span>
          </label>
          <select
            v-model="selectedKab"
            :disabled="!selectedProv"
            class="w-full border border-slate-200 rounded-xl px-2.5 py-2 text-xs bg-white disabled:bg-slate-50 disabled:text-slate-400"
          >
            <option value="">Semua Kab/Kota (Analisis Provinsi)</option>
            <option v-for="o in kabOptions" :key="o.value" :value="o.value">{{ o.label }}</option>
          </select>
        </div>
      </div>

      <!-- Mode 4: Gambar Sendiri di Peta -->
      <div v-if="aoiMode === 'draw'" class="space-y-2">
        <div class="flex gap-2">
          <button
            type="button"
            @click="$emit('start-draw-aoi')"
            :class="isDrawingAoi ? 'bg-amber-500 text-white' : 'bg-slate-900 text-white hover:bg-slate-800'"
            class="flex-1 py-2 px-3 rounded-xl text-xs font-bold cursor-pointer inline-flex items-center justify-center gap-1.5"
          >
            <PenTool :size="14" />
            <span>{{ isDrawingAoi ? 'Klik titik (2× klik selesai)' : 'Gambar Poligon AOI' }}</span>
          </button>
          <button
            v-if="drawnAoi"
            type="button"
            @click="$emit('clear-draw-aoi')"
            class="px-2.5 py-2 rounded-xl border border-slate-200 text-slate-600 hover:bg-slate-100 cursor-pointer"
            title="Hapus gambar"
          >
            <RotateCcw :size="14" />
          </button>
        </div>
        <div v-if="drawnAoi" class="flex items-center gap-1.5 text-[11px] text-emerald-700 font-semibold">
          <CheckCircle2 :size="13" />
          <span>Poligon AOI siap dianalisis</span>
        </div>
      </div>

      <!-- Mode 5: Upload AOI / WKT -->
      <div v-if="aoiMode === 'upload'" class="space-y-2">
        <label class="flex items-center justify-center gap-2 border border-dashed border-slate-300 rounded-xl p-2.5 bg-slate-50 hover:bg-slate-100 cursor-pointer text-[11px] font-semibold text-slate-700">
          <UploadCloud :size="16" class="text-[#0B63CE]" />
          <span>Pilih .zip SHP, GeoJSON, KML, atau GPKG</span>
          <input
            type="file"
            accept=".zip,.geojson,.json,.kml,.gpkg"
            @change="handleFileUpload"
            class="hidden"
          />
        </label>
        <div class="flex gap-1.5">
          <textarea
            v-model="wktText"
            rows="2"
            placeholder="Atau tempel WKT: POLYGON((...))"
            class="flex-1 border border-slate-200 rounded-xl p-2 text-[11px] font-mono bg-white"
          ></textarea>
          <button
            type="button"
            @click="parseWkt"
            class="px-3 rounded-xl bg-slate-900 text-white text-[11px] font-bold hover:bg-slate-800 cursor-pointer"
          >
            Pakai
          </button>
        </div>
        <div v-if="parsedUploadAoi" class="flex items-center gap-1.5 text-[11px] text-emerald-700 font-semibold">
          <CheckCircle2 :size="13" />
          <span>AOI terbaca ({{ formatNum(parsedUploadAoi.area_ha) }} ha)</span>
        </div>
      </div>

      <!-- Mode 6: Input Koordinat (DD / DMS) -->
      <div v-if="aoiMode === 'coords'" class="space-y-2">
        <div class="flex items-center justify-between gap-2">
          <div class="bg-slate-100 p-0.5 rounded-lg flex gap-0.5">
            <button
              type="button"
              @click="coordType = 'dd'"
              :class="coordType === 'dd' ? 'bg-white text-slate-900 shadow-xs' : 'text-slate-500'"
              class="px-2.5 py-1 rounded-md text-[11px] font-bold cursor-pointer"
            >
              DD
            </button>
            <button
              type="button"
              @click="coordType = 'dms'"
              :class="coordType === 'dms' ? 'bg-white text-slate-900 shadow-xs' : 'text-slate-500'"
              class="px-2.5 py-1 rounded-md text-[11px] font-bold cursor-pointer"
            >
              DMS
            </button>
          </div>
          <select v-model="coordGeomMode" class="border border-slate-200 rounded-lg px-2 py-1 text-[11px] bg-white font-semibold">
            <option value="point_buffer">Titik + Buffer</option>
            <option value="polygon">Poligon</option>
          </select>
        </div>

        <div v-if="coordGeomMode === 'point_buffer'" class="flex items-center justify-between gap-2 bg-slate-50 px-2.5 py-1.5 rounded-xl border border-slate-200">
          <span class="text-[11px] font-semibold text-slate-600">Radius Buffer (km)</span>
          <input v-model.number="bufferKm" type="number" min="0.5" step="0.5" class="w-20 border border-slate-200 rounded-lg px-2 py-1 text-xs bg-white text-right" />
        </div>

        <div class="space-y-1.5 max-h-32 overflow-y-auto">
          <div v-for="(pt, idx) in coordPoints" :key="idx" class="flex items-center gap-1.5">
            <input
              v-model="pt.lat"
              type="text"
              :placeholder="coordType === 'dd' ? 'Lat (-0.523)' : `0° 31' 22&quot; S`"
              class="flex-1 border border-slate-200 rounded-lg px-2 py-1.5 text-[11px] bg-white"
            />
            <input
              v-model="pt.lon"
              type="text"
              :placeholder="coordType === 'dd' ? 'Lon (109.341)' : `109° 20' 27&quot; E`"
              class="flex-1 border border-slate-200 rounded-lg px-2 py-1.5 text-[11px] bg-white"
            />
            <button
              v-if="coordGeomMode === 'polygon' && coordPoints.length > 1"
              type="button"
              @click="coordPoints.splice(idx, 1)"
              class="text-rose-500 text-xs font-bold px-1"
            >
              ×
            </button>
          </div>
        </div>

        <div class="flex gap-1.5">
          <button
            v-if="coordGeomMode === 'polygon'"
            type="button"
            @click="coordPoints.push({ lat: '', lon: '' })"
            class="px-2.5 py-1.5 rounded-xl border border-slate-200 text-[11px] font-semibold hover:bg-slate-50"
          >
            + Titik
          </button>
          <button
            type="button"
            @click="parseCoords"
            class="flex-1 py-1.5 rounded-xl bg-slate-900 text-white text-[11px] font-bold hover:bg-slate-800 cursor-pointer"
          >
            Validasi Koordinat
          </button>
        </div>

        <div v-if="parsedCoordAoi" class="flex items-center gap-1.5 text-[11px] text-emerald-700 font-semibold">
          <CheckCircle2 :size="13" />
          <span>Valid ({{ formatNum(parsedCoordAoi.area_ha) }} ha)</span>
        </div>
      </div>

      <!-- Error -->
      <div v-if="errorMsg" class="bg-rose-50 border border-rose-200 text-rose-700 rounded-xl px-2.5 py-2 text-[11px]">
        {{ errorMsg }}
      </div>

      <!-- Run Button -->
      <button
        type="button"
        @click="runAnalysis"
        :disabled="running"
        class="w-full py-2.5 rounded-xl bg-[#0B63CE] hover:bg-blue-700 text-white text-xs font-extrabold shadow-sm transition disabled:opacity-50 cursor-pointer inline-flex items-center justify-center gap-1.5"
      >
        <Play :size="13" />
        <span>{{ running ? `Memproses (${runProgress}%)...` : 'Jalankan Analisis' }}</span>
      </button>

      <!-- Live Progress Bar -->
      <div v-if="running" class="space-y-1">
        <div class="w-full h-1.5 bg-slate-100 rounded-full overflow-hidden">
          <div class="h-full bg-[#0B63CE] transition-all duration-300" :style="{ width: `${runProgress}%` }"></div>
        </div>
        <div class="text-[10px] text-slate-500 text-center truncate">{{ runStage }}</div>
      </div>

      <!-- GFW-Style Map Summary Card -->
      <div v-if="result" class="border-t border-slate-200 pt-3 space-y-3">
        <div class="flex items-center justify-between">
          <span class="text-[11px] font-extrabold uppercase tracking-wide text-slate-800 truncate">
            {{ result.aoi_label || result.title }}
          </span>
          <span class="text-[10px] font-bold text-slate-500 shrink-0">{{ formatNum(result.summary.aoi_area_ha) }} ha</span>
        </div>

        <p class="text-[11px] text-slate-700 leading-relaxed bg-slate-50 rounded-xl p-2.5 border border-slate-100">
          Wilayah ini memiliki rata-rata <strong>IJR {{ result.summary.mean_jlh.ijr }}</strong> dan
          <strong>PGN {{ result.summary.mean_jlh.pgn }}</strong>, dihuni sekitar
          <strong>{{ formatNum(result.summary.population_summary?.total_2026) }} jiwa</strong>, serta terdapat
          <strong>{{ formatNum(result.summary.wiup_summary?.total_wiup_ha) }} ha</strong> tumpang susun WIUP.
        </p>

        <!-- Mini 6 JLH Bar Chart -->
        <div class="bg-white rounded-xl border border-slate-200 p-2 space-y-1.5">
          <div class="text-[10px] font-extrabold uppercase tracking-wider text-slate-500">
            PROFIL 6 JASA LINGKUNGAN (1–5)
          </div>
          <div class="grid grid-cols-6 gap-1.5 items-end h-12 border-b border-slate-100 pb-1">
            <div
              v-for="k in ['pga','pya','pku','ppk','phk','pgn']"
              :key="k"
              class="flex flex-col items-center justify-end h-full"
            >
              <span class="text-[9px] font-bold text-slate-700">{{ result.summary.mean_jlh[k] }}</span>
              <div
                class="w-full rounded-t-xs bg-[#0B63CE]"
                :style="{ height: `${Math.max(4, ((result.summary.mean_jlh[k] || 0) / 5) * 28)}px` }"
              ></div>
            </div>
          </div>
          <div class="grid grid-cols-6 gap-1.5 text-center text-[9px] font-bold text-slate-500 uppercase">
            <span>PGA</span><span>PYA</span><span>PKU</span><span>PPK</span><span>PHK</span><span>PGN</span>
          </div>
        </div>

        <!-- Zonasi Stacked Bar + Legend -->
        <div class="space-y-1.5">
          <div class="w-full h-2.5 rounded-full overflow-hidden flex bg-slate-100">
            <div
              v-for="z in result.summary.zonasi_summary"
              :key="z.code"
              :style="{ width: `${z.pct}%`, backgroundColor: z.color }"
              :title="`${z.code} ${z.name}: ${z.pct}%`"
            ></div>
          </div>
          <div
            v-for="z in result.summary.zonasi_summary"
            :key="z.code"
            class="flex items-center gap-1.5 text-[11px]"
          >
            <span class="w-2.5 h-2.5 rounded-xs shrink-0" :style="{ backgroundColor: z.color }"></span>
            <span class="font-bold w-6">{{ z.code }}</span>
            <span class="flex-1 truncate text-slate-600">{{ z.name }}</span>
            <span class="font-bold text-slate-800">{{ z.pct }}%</span>
          </div>
        </div>

        <router-link
          :to="`/analisis/${result.job_id}`"
          class="w-full py-2.5 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-xs font-extrabold tracking-wide uppercase transition inline-flex items-center justify-center gap-1.5 shadow-sm"
        >
          <span>Dashboard</span>
          <ExternalLink :size="12" />
        </router-link>
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import {
  BarChart3,
  Building2,
  CheckCircle2,
  Compass,
  Crosshair,
  ExternalLink,
  MapPin,
  PenTool,
  Play,
  RotateCcw,
  SlidersHorizontal,
  Trees,
  UploadCloud,
  Waves,
  X,
} from 'lucide-vue-next'
import api from '../services/api'

const props = defineProps({
  drawnAoi: { type: Object, default: null },
  isDrawingAoi: { type: Boolean, default: false },
})

const emit = defineEmits(['close', 'start-draw-aoi', 'clear-draw-aoi', 'result-ready'])

const modes = [
  { id: 'we', label: 'Ekoregion', icon: Trees },
  { id: 'das', label: 'DAS', icon: Waves },
  { id: 'admin', label: 'Administrasi', icon: Building2 },
  { id: 'draw', label: 'Gambar', icon: PenTool },
  { id: 'upload', label: 'Upload', icon: UploadCloud },
  { id: 'coords', label: 'Koordinat', icon: Crosshair },
]

const aoiMode = ref('we')
const running = ref(false)
const runProgress = ref(0)
const runStage = ref('')
const loadingOptions = ref(false)
const errorMsg = ref('')
const result = ref(null)

const pulauOptions = ref([])
const selectedPulauWe = ref('')
const weOptions = ref([])
const selectedWe = ref('')

const selectedPulauDas = ref('')
const dasOptions = ref([])
const selectedDas = ref('')

const provOptions = ref([])
const kabOptions = ref([])
const selectedProv = ref('')
const selectedKab = ref('')

const wktText = ref('')
const parsedUploadAoi = ref(null)

const coordType = ref('dd')
const coordGeomMode = ref('point_buffer')
const bufferKm = ref(5)
const coordPoints = ref([{ lat: '', lon: '' }])
const parsedCoordAoi = ref(null)

function formatNum(v) {
  return Number(v || 0).toLocaleString('id-ID', { maximumFractionDigits: 2 })
}

async function ensurePulauOptions() {
  if (pulauOptions.value.length) return
  try {
    const res = await api.get('/analysis/aoi/options', { params: { mode: 'pulau' } })
    pulauOptions.value = res.data.options || []
    if (!pulauOptions.value.length) {
      errorMsg.value = 'Daftar Pulau kosong. Periksa Batas WE di Setup Data.'
    }
  } catch (err) {
    errorMsg.value = err?.response?.data?.detail || 'Gagal memuat daftar Pulau (pastikan backend sudah restart).'
  }
}

async function selectMode(m) {
  aoiMode.value = m
  errorMsg.value = ''
  if (m === 'we' || m === 'das') {
    await ensurePulauOptions()
  } else if (m === 'admin' && !provOptions.value.length) {
    try {
      const res = await api.get('/analysis/aoi/options', { params: { mode: 'admin_prov' } })
      provOptions.value = res.data.options || []
    } catch (err) {
      errorMsg.value = err?.response?.data?.detail || 'Gagal memuat daftar Provinsi.'
    }
  }
}

async function loadWeByPulau() {
  selectedWe.value = ''
  if (!selectedPulauWe.value) {
    weOptions.value = []
    return
  }
  loadingOptions.value = true
  errorMsg.value = ''
  try {
    const res = await api.get('/analysis/aoi/options', {
      params: { mode: 'we', pulau: selectedPulauWe.value },
    })
    weOptions.value = res.data.options || []
  } catch (err) {
    errorMsg.value = err?.response?.data?.detail || 'Gagal memuat daftar WE.'
  } finally {
    loadingOptions.value = false
  }
}

async function loadDasByPulau() {
  selectedDas.value = ''
  if (!selectedPulauDas.value) {
    dasOptions.value = []
    return
  }
  loadingOptions.value = true
  errorMsg.value = ''
  try {
    const res = await api.get('/analysis/aoi/options', {
      params: { mode: 'das', pulau: selectedPulauDas.value },
    })
    dasOptions.value = res.data.options || []
  } catch (err) {
    errorMsg.value = err?.response?.data?.detail || 'Gagal memuat daftar DAS.'
  } finally {
    loadingOptions.value = false
  }
}

async function loadKabOptions() {
  selectedKab.value = ''
  if (!selectedProv.value) {
    kabOptions.value = []
    return
  }
  const res = await api.get('/analysis/aoi/options', {
    params: { mode: 'admin_kab', prov: selectedProv.value },
  })
  kabOptions.value = res.data.options || []
}

async function handleFileUpload(e) {
  const file = e.target.files?.[0]
  if (!file) return
  errorMsg.value = ''
  const fd = new FormData()
  fd.append('file', file)
  try {
    const res = await api.post('/analysis/aoi/parse-upload', fd)
    parsedUploadAoi.value = res.data
  } catch (err) {
    errorMsg.value = err?.response?.data?.detail || 'Gagal memproses file AOI'
  }
}

async function parseWkt() {
  if (!wktText.value.trim()) return
  errorMsg.value = ''
  const fd = new FormData()
  fd.append('wkt_text', wktText.value.trim())
  try {
    const res = await api.post('/analysis/aoi/parse-upload', fd)
    parsedUploadAoi.value = res.data
  } catch (err) {
    errorMsg.value = err?.response?.data?.detail || 'WKT tidak valid'
  }
}

async function parseCoords() {
  errorMsg.value = ''
  try {
    const res = await api.post('/analysis/aoi/parse-coords', {
      mode: coordGeomMode.value,
      buffer_km: bufferKm.value,
      points: coordPoints.value,
    })
    parsedCoordAoi.value = res.data
  } catch (err) {
    errorMsg.value = err?.response?.data?.detail || 'Koordinat tidak valid'
  }
}

async function runAnalysis() {
  errorMsg.value = ''
  const payload = { aoi_mode: aoiMode.value }

  if (aoiMode.value === 'we') {
    if (!selectedWe.value) return (errorMsg.value = 'Pilih Pulau dan Wilayah Ekoregion terlebih dahulu')
    payload.aoi_value = selectedWe.value
    payload.aoi_label = selectedWe.value
  } else if (aoiMode.value === 'das') {
    if (!selectedDas.value) return (errorMsg.value = 'Pilih Pulau dan DAS terlebih dahulu')
    payload.aoi_value = selectedDas.value
    payload.aoi_label = selectedDas.value
  } else if (aoiMode.value === 'admin') {
    if (!selectedProv.value) return (errorMsg.value = 'Pilih Provinsi terlebih dahulu')
    if (selectedKab.value) {
      payload.admin_level = 'kabupaten'
      payload.admin_prov = selectedProv.value
      payload.aoi_value = selectedKab.value
      payload.aoi_label = `${selectedKab.value}, ${selectedProv.value}`
    } else {
      payload.admin_level = 'provinsi'
      payload.aoi_value = selectedProv.value
      payload.aoi_label = selectedProv.value
    }
  } else if (aoiMode.value === 'draw') {
    if (!props.drawnAoi) return (errorMsg.value = 'Gambar poligon AOI di peta terlebih dahulu')
    payload.aoi_geojson = props.drawnAoi
    payload.aoi_label = 'AOI Gambar Peta'
  } else if (aoiMode.value === 'upload') {
    if (!parsedUploadAoi.value?.geojson) return (errorMsg.value = 'Unggah file AOI atau masukkan WKT terlebih dahulu')
    payload.aoi_geojson = parsedUploadAoi.value.geojson
    payload.aoi_label = parsedUploadAoi.value.geojson?.properties?.label || 'AOI Upload'
  } else if (aoiMode.value === 'coords') {
    if (!parsedCoordAoi.value?.geojson) {
      await parseCoords()
      if (!parsedCoordAoi.value?.geojson) return
    }
    payload.aoi_geojson = parsedCoordAoi.value.geojson
    payload.aoi_label = parsedCoordAoi.value.geojson?.properties?.label || 'AOI Koordinat'
  }

  running.value = true
  runProgress.value = 5
  runStage.value = 'Mengirim pekerjaan...'
  result.value = null
  try {
    const startRes = await api.post('/analysis/run', payload)
    const jobId = startRes.data.job_id

    let jobData = startRes.data
    while (jobData.status === 'running') {
      await new Promise((r) => setTimeout(r, 1200))
      const pollRes = await api.get(`/analysis/jobs/${jobId}`)
      jobData = pollRes.data
      runProgress.value = jobData.progress ?? 50
      runStage.value = jobData.stage || 'Memproses analisis...'
    }

    if (jobData.status === 'failed') {
      throw new Error(jobData.error_message || 'Analisis gagal diproses')
    }

    result.value = jobData
    const gRes = await api.get(`/analysis/jobs/${jobId}/geojson`)
    emit('result-ready', { job: jobData, geojson: gRes.data })
  } catch (err) {
    errorMsg.value = err?.response?.data?.detail || err?.message || 'Gagal menjalankan analisis'
  } finally {
    running.value = false
  }
}

onMounted(() => {
  selectMode('we')
})
</script>
