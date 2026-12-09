<template>
  <div class="fixed inset-0 z-[1150] bg-slate-900/60 backdrop-blur-xs flex items-center justify-center p-3">
    <div class="bg-white rounded-2xl shadow-2xl border border-slate-200 w-full max-w-3xl max-h-[90vh] flex flex-col overflow-hidden">
      <!-- Header -->
      <div class="px-5 py-3.5 border-b border-slate-200 bg-slate-50 flex items-center justify-between gap-2 shrink-0">
        <div class="flex items-center gap-2.5">
          <div class="w-8 h-8 rounded-xl bg-purple-600 text-white flex items-center justify-center">
            <Palette :size="16" />
          </div>
          <div>
            <div class="text-sm font-black text-slate-900">Manajer Simbologi: {{ dataset.name }}</div>
            <div class="text-[11px] text-slate-500">
              {{ dataset.data_type === 'raster' ? 'Perlakuan Raster (Band, Ramp & Stretch)' : 'Vektor (Single, Categorized, Graduated, Label, SLD & LYRX)' }}
            </div>
          </div>
        </div>
        <button @click="$emit('close')" class="text-slate-400 hover:text-slate-700 cursor-pointer">
          <X :size="16" />
        </button>
      </div>

      <!-- Body -->
      <div class="flex-1 overflow-y-auto p-5 space-y-4 text-xs">
        <!-- VECTOR SYMBOLOGY -->
        <template v-if="dataset.data_type === 'vector'">
          <!-- Import / Export Bar -->
          <div class="flex flex-wrap items-center justify-between gap-2 bg-slate-50 p-3 rounded-xl border border-slate-200">
            <div class="flex items-center gap-2">
              <label class="px-3 py-1.5 rounded-lg bg-white border border-slate-300 hover:bg-slate-100 text-[11px] font-bold text-slate-700 cursor-pointer flex items-center gap-1.5">
                <UploadCloud :size="13" />
                <span>Import .SLD / .LYRX</span>
                <input type="file" accept=".sld,.lyrx,.lyr" class="hidden" @change="importSymbologyFile" />
              </label>
              <button
                @click="exportSld"
                class="px-3 py-1.5 rounded-lg bg-white border border-slate-300 hover:bg-slate-100 text-[11px] font-bold text-slate-700 cursor-pointer flex items-center gap-1.5"
              >
                <Download :size="13" />
                <span>Export .SLD</span>
              </button>
            </div>
            <span class="text-[10px] text-slate-400">Mendukung OGC SLD 1.0 &amp; ArcGIS Pro .lyrx</span>
          </div>

          <!-- Mode Tabs -->
          <div class="grid grid-cols-4 gap-1 bg-slate-100 p-1 rounded-xl font-bold">
            <button
              v-for="t in vectorModes"
              :key="t.id"
              @click="form.mode = t.id"
              class="py-1.5 rounded-lg text-[11px] cursor-pointer transition-all"
              :class="form.mode === t.id ? 'bg-white text-purple-700 shadow-2xs' : 'text-slate-600 hover:text-slate-900'"
            >
              {{ t.label }}
            </button>
          </div>

          <!-- 1. Single Symbol -->
          <div v-if="form.mode === 'single'" class="grid grid-cols-2 sm:grid-cols-3 gap-3 bg-slate-50 p-4 rounded-xl border border-slate-200">
            <div>
              <label class="block font-bold text-slate-600 mb-1">Warna Isi (Fill)</label>
              <div class="flex items-center gap-1.5">
                <input type="color" v-model="form.fillColor" class="w-9 h-8 rounded cursor-pointer border border-slate-200 shrink-0" />
                <input
                  type="text"
                  v-model="form.fillColor"
                  placeholder="#0B63CE"
                  class="w-24 px-2 py-1 rounded-lg border border-slate-200 bg-white font-mono text-[11px] uppercase"
                />
              </div>
            </div>
            <div>
              <label class="block font-bold text-slate-600 mb-1">Opasitas Isi ({{ Math.round((form.fillOpacity ?? 0.5) * 100) }}%)</label>
              <input type="range" min="0" max="1" step="0.05" v-model.number="form.fillOpacity" class="w-full accent-purple-600" />
            </div>
            <div>
              <label class="block font-bold text-slate-600 mb-1">Warna Garis (Stroke)</label>
              <div class="flex items-center gap-1.5">
                <input type="color" v-model="form.strokeColor" class="w-9 h-8 rounded cursor-pointer border border-slate-200 shrink-0" />
                <input
                  type="text"
                  v-model="form.strokeColor"
                  placeholder="#0B63CE"
                  class="w-24 px-2 py-1 rounded-lg border border-slate-200 bg-white font-mono text-[11px] uppercase"
                />
              </div>
            </div>
            <div>
              <label class="block font-bold text-slate-600 mb-1">Tebal Garis ({{ form.strokeWidth }} px)</label>
              <input type="range" min="0.5" max="6" step="0.2" v-model.number="form.strokeWidth" class="w-full accent-purple-600" />
            </div>
            <div>
              <label class="block font-bold text-slate-600 mb-1">Radius Titik ({{ form.pointRadius || 6 }} px)</label>
              <input type="range" min="2" max="14" step="1" v-model.number="form.pointRadius" class="w-full accent-purple-600" />
            </div>
          </div>

          <!-- 2. Categorized / 3. Graduated -->
          <div v-else-if="form.mode === 'categorized' || form.mode === 'graduated'" class="space-y-3">
            <div class="grid grid-cols-1 sm:grid-cols-4 gap-2 bg-slate-50 p-3 rounded-xl border border-slate-200 items-end">
              <div>
                <label class="block text-[10px] font-bold text-slate-500 uppercase mb-1">Kolom Atribut</label>
                <select v-model="form.field" class="w-full px-2.5 py-1.5 rounded-lg border border-slate-200 bg-white">
                  <option value="" disabled>-- Pilih Kolom --</option>
                  <option v-for="col in dataset.fields_schema || []" :key="col.name" :value="col.name">{{ col.name }}</option>
                </select>
              </div>
              <div v-if="form.mode === 'graduated'">
                <label class="block text-[10px] font-bold text-slate-500 uppercase mb-1">Metode &amp; Kelas</label>
                <div class="flex gap-1">
                  <select v-model="gradMethod" class="flex-1 px-2 py-1.5 rounded-lg border border-slate-200 bg-white">
                    <option value="quantile">Quantile</option>
                    <option value="equal_interval">Equal Interval</option>
                  </select>
                  <input type="number" min="2" max="12" v-model.number="gradClasses" class="w-14 px-2 py-1.5 rounded-lg border border-slate-200 bg-white" />
                </div>
              </div>
              <div>
                <label class="block text-[10px] font-bold text-slate-500 uppercase mb-1">Palet Warna</label>
                <select v-model="selectedPalette" class="w-full px-2.5 py-1.5 rounded-lg border border-slate-200 bg-white">
                  <option value="ekoregion">Ekoregion (Kontras)</option>
                  <option value="spectral">Spectral</option>
                  <option value="viridis">Viridis</option>
                  <option value="greens">Greens</option>
                  <option value="blues">Blues</option>
                  <option value="reds">Reds</option>
                </select>
              </div>
              <button
                @click="generateClasses"
                :disabled="!form.field || classifying"
                class="px-3 py-1.5 rounded-lg bg-purple-600 hover:bg-purple-700 text-white font-extrabold cursor-pointer disabled:opacity-50"
              >
                {{ classifying ? 'Menghitung...' : (form.mode === 'categorized' ? 'Generate Kategori' : 'Hitung Kelas') }}
              </button>
            </div>

            <!-- Rules Table -->
            <div class="border border-slate-200 rounded-xl overflow-hidden max-h-60 overflow-y-auto">
              <table class="w-full text-left text-[11px]">
                <thead class="bg-slate-100 text-[10px] uppercase text-slate-500 sticky top-0">
                  <tr>
                    <th class="px-3 py-2 w-14">Simbol</th>
                    <th class="px-3 py-2">{{ form.mode === 'categorized' ? 'Nilai' : 'Rentang' }}</th>
                    <th class="px-3 py-2">Label Legenda</th>
                    <th class="px-3 py-2 w-20">Opasitas</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-slate-100">
                  <tr v-for="(r, idx) in form.rules || []" :key="idx">
                    <td class="px-3 py-1.5">
                      <div class="flex items-center gap-1.5">
                        <input type="color" v-model="r.fillColor" class="w-7 h-6 rounded cursor-pointer border border-slate-200 shrink-0" />
                        <input
                          type="text"
                          v-model="r.fillColor"
                          placeholder="#16A34A"
                          class="w-20 px-1.5 py-0.5 rounded border border-slate-200 bg-white font-mono text-[10px] uppercase"
                        />
                      </div>
                    </td>
                    <td class="px-3 py-1.5 font-mono text-slate-600">
                      {{ form.mode === 'categorized' ? r.value : `${r.min} – ${r.max}` }}
                    </td>
                    <td class="px-3 py-1.5">
                      <input v-model="r.label" class="w-full px-2 py-0.5 rounded border border-slate-200 bg-white" />
                    </td>
                    <td class="px-3 py-1.5">
                      <input type="number" min="0" max="1" step="0.1" v-model.number="r.fillOpacity" class="w-14 px-1.5 py-0.5 rounded border border-slate-200" />
                    </td>
                  </tr>
                  <tr v-if="!form.rules?.length">
                    <td colspan="4" class="p-6 text-center text-slate-400">
                      Pilih kolom lalu klik Generate untuk membuat aturan simbologi otomatis.
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

          <!-- 4. Labeling -->
          <div v-if="form.mode === 'single' || form.mode === 'categorized' || form.mode === 'graduated'" class="bg-slate-50 p-3 rounded-xl border border-slate-200 flex flex-wrap items-center gap-3">
            <label class="flex items-center gap-1.5 font-bold text-slate-700 cursor-pointer">
              <input type="checkbox" v-model="form.labelEnabled" class="accent-purple-600" />
              <span>Aktifkan Label Peta</span>
            </label>
            <select v-if="form.labelEnabled" v-model="form.labelField" class="px-2.5 py-1 rounded-lg border border-slate-200 bg-white text-xs">
              <option value="">-- Pilih Kolom Label --</option>
              <option v-for="col in dataset.fields_schema || []" :key="col.name" :value="col.name">{{ col.name }}</option>
            </select>
          </div>
        </template>

        <!-- RASTER SYMBOLOGY -->
        <template v-else>
          <div class="grid grid-cols-2 gap-1 bg-slate-100 p-1 rounded-xl font-bold">
            <button
              @click="form.mode = 'raster_pseudocolor'"
              class="py-1.5 rounded-lg text-[11px] cursor-pointer transition-all"
              :class="form.mode === 'raster_pseudocolor' ? 'bg-white text-emerald-700 shadow-2xs' : 'text-slate-600'"
            >
              Singleband Pseudocolor
            </button>
            <button
              @click="form.mode = 'raster_rgb'"
              class="py-1.5 rounded-lg text-[11px] cursor-pointer transition-all"
              :class="form.mode === 'raster_rgb' ? 'bg-white text-emerald-700 shadow-2xs' : 'text-slate-600'"
            >
              Multiband RGB (True/False Color)
            </button>
          </div>

          <div v-if="form.mode === 'raster_pseudocolor'" class="grid grid-cols-2 gap-3 bg-slate-50 p-4 rounded-xl border border-slate-200">
            <div>
              <label class="block font-bold text-slate-600 mb-1">Band</label>
              <select v-model.number="form.band" class="w-full px-2.5 py-1.5 rounded-lg border border-slate-200 bg-white">
                <option v-for="b in rasterBands" :key="b" :value="b">Band {{ b }}</option>
              </select>
            </div>
            <div>
              <label class="block font-bold text-slate-600 mb-1">Color Ramp</label>
              <select v-model="form.ramp" class="w-full px-2.5 py-1.5 rounded-lg border border-slate-200 bg-white">
                <option value="viridis">Viridis</option>
                <option value="terrain">Terrain (Elevasi)</option>
                <option value="ndvi">NDVI (Vegetasi)</option>
                <option value="blues">Blues (Hidrologi)</option>
                <option value="inferno">Inferno (Panas/Kerentanan)</option>
                <option value="grayscale">Grayscale</option>
              </select>
            </div>
            <div>
              <label class="block font-bold text-slate-600 mb-1">Stretch Min</label>
              <input type="number" step="any" v-model.number="form.min" class="w-full px-2.5 py-1.5 rounded-lg border border-slate-200 bg-white" />
            </div>
            <div>
              <label class="block font-bold text-slate-600 mb-1">Stretch Max</label>
              <input type="number" step="any" v-model.number="form.max" class="w-full px-2.5 py-1.5 rounded-lg border border-slate-200 bg-white" />
            </div>
            <div class="col-span-2 flex items-center justify-between">
              <button @click="resetRasterStats" class="text-[11px] font-bold text-emerald-700 hover:underline cursor-pointer">
                Reset Min/Max dari Statistik Band
              </button>
              <div class="flex items-center gap-2">
                <span class="font-bold text-slate-600">Opasitas ({{ Math.round((form.opacity ?? 0.85) * 100) }}%)</span>
                <input type="range" min="0.1" max="1" step="0.05" v-model.number="form.opacity" class="accent-emerald-600" />
              </div>
            </div>
          </div>

          <div v-else class="grid grid-cols-3 gap-3 bg-slate-50 p-4 rounded-xl border border-slate-200">
            <div v-for="(lbl, idx) in ['Red Band', 'Green Band', 'Blue Band']" :key="lbl">
              <label class="block font-bold text-slate-600 mb-1">{{ lbl }}</label>
              <select v-model.number="rgbBands[idx]" class="w-full px-2.5 py-1.5 rounded-lg border border-slate-200 bg-white">
                <option v-for="b in rasterBands" :key="b" :value="b">Band {{ b }}</option>
              </select>
            </div>
            <div class="col-span-3 flex items-center justify-between pt-2">
              <span class="font-bold text-slate-600">Opasitas ({{ Math.round((form.opacity ?? 0.85) * 100) }}%)</span>
              <input type="range" min="0.1" max="1" step="0.05" v-model.number="form.opacity" class="w-48 accent-emerald-600" />
            </div>
          </div>
        </template>

        <div v-if="errorMsg" class="p-2.5 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-[11px] font-bold">
          {{ errorMsg }}
        </div>
      </div>

      <!-- Footer -->
      <div class="px-5 py-3 border-t border-slate-200 bg-slate-50 flex items-center justify-end gap-2 shrink-0">
        <button @click="$emit('close')" class="px-4 py-2 rounded-xl border border-slate-200 bg-white text-slate-600 text-xs font-bold cursor-pointer">
          Batal
        </button>
        <button
          @click="saveSymbology"
          :disabled="saving"
          class="px-5 py-2 rounded-xl bg-purple-600 hover:bg-purple-700 text-white text-xs font-extrabold cursor-pointer disabled:opacity-50"
        >
          {{ saving ? 'Menyimpan...' : 'Simpan Simbologi' }}
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed } from 'vue'
import api from '../services/api'
import { Palette, X, UploadCloud, Download } from 'lucide-vue-next'

const props = defineProps({
  dataset: { type: Object, required: true }
})
const emit = defineEmits(['close', 'updated'])

const vectorModes = [
  { id: 'single', label: 'Single Symbol' },
  { id: 'categorized', label: 'Categorized' },
  { id: 'graduated', label: 'Graduated' }
]

const initSym = props.dataset.symbology || {}
const form = reactive({
  mode: initSym.mode || (props.dataset.data_type === 'raster' ? 'raster_pseudocolor' : 'single'),
  fillColor: initSym.fillColor || '#0B63CE',
  fillOpacity: initSym.fillOpacity ?? 0.45,
  strokeColor: initSym.strokeColor || '#0B63CE',
  strokeWidth: initSym.strokeWidth ?? 1.8,
  pointRadius: initSym.pointRadius ?? 6,
  field: initSym.field || '',
  rules: initSym.rules ? JSON.parse(JSON.stringify(initSym.rules)) : [],
  labelEnabled: Boolean(initSym.labelEnabled),
  labelField: initSym.labelField || '',
  band: initSym.band || 1,
  ramp: initSym.ramp || 'viridis',
  min: initSym.min ?? (props.dataset.raster_meta?.band_stats?.[0]?.min ?? 0),
  max: initSym.max ?? (props.dataset.raster_meta?.band_stats?.[0]?.max ?? 255),
  opacity: initSym.opacity ?? 0.85
})

const rgbBands = reactive([...(initSym.bands || [1, 2, 3])])
const gradMethod = ref('quantile')
const gradClasses = ref(5)
const selectedPalette = ref('ekoregion')
const classifying = ref(false)
const saving = ref(false)
const errorMsg = ref('')

const rasterBands = computed(() => {
  const count = props.dataset.raster_meta?.bands || 1
  return Array.from({ length: count }, (_, i) => i + 1)
})

const resetRasterStats = () => {
  const stat = props.dataset.raster_meta?.band_stats?.[(form.band || 1) - 1]
  if (stat) {
    form.min = Number(stat.min.toFixed(2))
    form.max = Number(stat.max.toFixed(2))
  }
}

const generateClasses = async () => {
  if (!form.field) return
  classifying.value = true
  errorMsg.value = ''
  try {
    const method = form.mode === 'categorized' ? 'unique' : gradMethod.value
    const { data } = await api.get(`/sdi/datasets/${props.dataset.id}/classify`, {
      params: {
        field: form.field,
        method,
        classes: gradClasses.value,
        palette: selectedPalette.value
      }
    })
    form.rules = data.rules || []
  } catch (err) {
    errorMsg.value = err?.response?.data?.detail || 'Gagal menghitung klasifikasi simbologi.'
  } finally {
    classifying.value = false
  }
}

const importSymbologyFile = async (e) => {
  const f = e.target.files?.[0]
  if (!f) return
  errorMsg.value = ''
  try {
    const fd = new FormData()
    fd.append('file', f)
    const { data } = await api.post(`/sdi/datasets/${props.dataset.id}/symbology/import`, fd, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
    emit('updated', data)
    emit('close')
  } catch (err) {
    errorMsg.value = err?.response?.data?.detail || 'Gagal mengimpor file simbologi.'
  }
}

const exportSld = async () => {
  const res = await api.get(`/sdi/datasets/${props.dataset.id}/symbology/export.sld`, { responseType: 'blob' })
  const url = window.URL.createObjectURL(new Blob([res.data]))
  const a = document.createElement('a')
  a.href = url
  a.download = `${props.dataset.slug}.sld`
  a.click()
  window.URL.revokeObjectURL(url)
}

const saveSymbology = async () => {
  saving.value = true
  errorMsg.value = ''
  try {
    const payload =
      props.dataset.data_type === 'raster'
        ? {
            mode: form.mode,
            band: form.band,
            bands: [...rgbBands],
            ramp: form.ramp,
            min: form.min,
            max: form.max,
            opacity: form.opacity
          }
        : {
            mode: form.mode,
            fillColor: form.fillColor,
            fillOpacity: form.fillOpacity,
            strokeColor: form.strokeColor,
            strokeWidth: form.strokeWidth,
            pointRadius: form.pointRadius,
            field: form.field,
            rules: form.rules,
            labelEnabled: form.labelEnabled,
            labelField: form.labelField
          }

    const { data } = await api.patch(`/sdi/datasets/${props.dataset.id}`, { symbology: payload })
    emit('updated', data)
    emit('close')
  } catch (err) {
    errorMsg.value = err?.response?.data?.detail || 'Gagal menyimpan simbologi.'
  } finally {
    saving.value = false
  }
}
</script>
