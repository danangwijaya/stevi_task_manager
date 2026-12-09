<template>
  <div class="flex-1 overflow-y-auto bg-white scroll-smooth text-slate-700">
    <!-- Minimal Scientific Header (Allen Coral Atlas Methods style) -->
    <header class="border-b border-slate-200 px-6 lg:px-12 py-12">
      <div class="max-w-5xl mx-auto flex flex-col sm:flex-row sm:items-end justify-between gap-6">
        <div class="space-y-2.5 max-w-2xl">
          <div class="text-xs font-bold uppercase tracking-widest text-[#0E4D3A]">
            Metode &amp; Standar Teknis · KLH / BPLH
          </div>
          <h1 class="text-3xl sm:text-5xl font-bold text-slate-900 tracking-tight">
            Penetapan Wilayah Ekoregion Indonesia
          </h1>
          <p class="text-base sm:text-lg text-slate-600 leading-relaxed">
            Metodologi penyusunan Peta Wilayah Ekoregion Darat (1:250.000) dan Ekoregion Laut (1:500.000),
            landasan hukum, perubahan dari SK MenLHK No. 8 Tahun 2018, serta pemanfaatannya.
          </p>
        </div>

        <button
          @click="$emit('open-webgis')"
          class="text-xs font-bold text-[#0E4D3A] hover:underline flex items-center gap-1.5 cursor-pointer shrink-0"
        >
          <MapIcon :size="15" />
          <span>Buka Peta WebGIS →</span>
        </button>
      </div>
    </header>

    <!-- Two-Column Editorial Layout -->
    <div class="max-w-5xl mx-auto px-6 lg:px-12 py-12 flex flex-col lg:flex-row gap-12">
      <!-- Clean Sticky Left TOC -->
      <aside class="lg:w-64 shrink-0">
        <nav class="lg:sticky lg:top-8 space-y-2 text-sm">
          <div class="font-bold uppercase tracking-wider text-slate-400 mb-3">Daftar Isi</div>
          <a
            v-for="item in tocItems"
            :key="item.id"
            :href="`#${item.id}`"
            class="block py-1 text-slate-600 hover:text-[#0E4D3A] transition-colors font-medium"
          >
            {{ item.num }}. {{ item.label }}
          </a>
        </nav>
      </aside>

      <!-- Main Content (Clean prose & figures, minimal boxes) -->
      <main class="flex-1 min-w-0 space-y-16 leading-relaxed">
        <!-- 01. APA ITU EKOREGION? -->
        <section id="sec-01" class="space-y-6 scroll-mt-8">
          <h2 class="text-2xl sm:text-3xl font-bold text-slate-900 border-b border-slate-200 pb-2">
            1. Apa Itu Ekoregion?
          </h2>

          <div class="space-y-4">
            <h3 class="text-lg sm:text-xl font-bold text-slate-900">Definisi Wilayah Ekoregion</h3>
            <blockquote class="border-l-2 border-[#0E4D3A] pl-4 text-base text-slate-700 leading-relaxed italic">
              “Ekoregion adalah wilayah geografis yang memiliki kesamaan ciri iklim, tanah, air, flora, dan fauna asli,
              serta pola interaksi manusia dengan alam yang menggambarkan integritas sistem alam dan lingkungan hidup.”
              <footer class="not-italic text-xs font-semibold text-slate-500 mt-1">— Pasal 1, UU No. 32 Tahun 2009</footer>
            </blockquote>
            <p class="text-base text-slate-600 leading-relaxed">
              Ekoregion merupakan integrasi tiga komponen utama: <strong>Abiotic</strong> (iklim, tanah, air, geologi, bentang alam),
              <strong>Biotic</strong> (flora, fauna, vegetasi alami), dan <strong>Culture</strong> (pola interaksi manusia dengan alam).
            </p>
          </div>

          <div class="space-y-4">
            <h3 class="text-lg sm:text-xl font-bold text-slate-900">Studi Literasi</h3>
            <div class="grid md:grid-cols-12 gap-6 items-start">
              <div class="md:col-span-7 space-y-3 text-base text-slate-600 leading-relaxed">
                <p v-for="lit in literatureStudies" :key="lit.author">
                  <strong class="text-slate-800">{{ lit.paper }} ({{ lit.author }}):</strong>
                  <span class="italic"> “{{ lit.quote }}”</span>
                </p>
                <p class="text-slate-800 font-medium">
                  Kesimpulan: Ekoregion mewakili asosiasi ekosistem yang memiliki kesamaan fungsi lingkungan hidup.
                </p>
              </div>
              <figure class="md:col-span-5 cursor-zoom-in" @click="openZoom('/ekoregion/studi-literasi.png', 'Studi Literasi Ekoregion')">
                <img src="/ekoregion/studi-literasi.png" alt="Studi Literasi" class="w-full rounded-lg border border-slate-200 bg-slate-50" />
                <figcaption class="text-sm text-slate-500 mt-1.5">Ilustrasi asosiasi ekosistem (klik untuk perbesar)</figcaption>
              </figure>
            </div>
          </div>

          <div class="space-y-2">
            <h3 class="text-lg sm:text-xl font-bold text-slate-900">Pertimbangan Penetapan (Pasal 7 Ayat 2 UU 32/2009)</h3>
            <ol class="grid sm:grid-cols-3 gap-x-6 gap-y-1.5 text-base text-slate-600 leading-relaxed list-decimal list-inside">
              <li v-for="p in nineConsiderations" :key="p">{{ p }}</li>
            </ol>
          </div>

          <div class="space-y-2">
            <h3 class="text-lg sm:text-xl font-bold text-slate-900">Pembagian Wilayah Ekoregion</h3>
            <ul class="text-base text-slate-600 leading-relaxed list-disc list-inside space-y-1">
              <li><strong>Wilayah Ekoregion Darat:</strong> Pembagian wilayah ekoregion pada wilayah daratan (117 Wilayah, skala 1:250.000).</li>
              <li><strong>Wilayah Ekoregion Laut:</strong> Pembagian wilayah ekoregion pada wilayah perairan/laut (18 Wilayah, skala 1:500.000).</li>
            </ul>
          </div>
        </section>

        <!-- 02. MENGAPA HARUS EKOREGION? -->
        <section id="sec-02" class="space-y-6 scroll-mt-8">
          <h2 class="text-2xl sm:text-3xl font-bold text-slate-900 border-b border-slate-200 pb-2">
            2. Mengapa Harus Ekoregion?
          </h2>

          <div class="grid md:grid-cols-2 gap-8 text-base text-slate-600 leading-relaxed">
            <div class="space-y-2">
              <h3 class="text-lg sm:text-xl font-bold text-slate-900">Amanah UU No. 32 Tahun 2009</h3>
              <ul class="list-disc list-inside space-y-1.5">
                <li><strong>Pasal 5:</strong> Penetapan Wilayah Ekoregion adalah tahapan wajib dalam penyusunan Perencanaan PPLH.</li>
                <li><strong>Pasal 7 Ayat (1):</strong> Dilaksanakan oleh Menteri yang membidangi PPLH.</li>
                <li><strong>Pasal 8:</strong> Dasar Inventarisasi LH tingkat Wilayah Ekoregion untuk menentukan Daya Dukung &amp; Daya Tampung LH serta cadangan SDA.</li>
              </ul>
            </div>

            <div class="space-y-2">
              <h3 class="text-lg sm:text-xl font-bold text-slate-900">Amanah PP No. 26 Tahun 2025 (RPPLH)</h3>
              <ul class="list-disc list-inside space-y-1.5">
                <li><strong>3 Tahapan Perencanaan LH:</strong> Inventarisasi LH (Bab II), Penetapan Wilayah Ekoregion (Bab III, Pasal 13–18), dan Penyusunan RPPLH.</li>
                <li><strong>Basis Ekoregion:</strong> RPPLH disusun berdasarkan karakter wilayah ekoregion dan D3TLH, bukan semata batas administratif.</li>
                <li><strong>Kewenangan &amp; Masa Berlaku:</strong> Pusat (Nasional &amp; Pulau), Provinsi (lintas Kab/Kota), Kab/Kota (lokal); berlaku hingga 30 tahun, evaluasi per 5 tahun, penetapan daerah maks. 3 tahun.</li>
              </ul>
            </div>
          </div>

          <div class="space-y-3">
            <h3 class="text-lg sm:text-xl font-bold text-slate-900">Pengesahan SK MenLHK No. 1272 Tahun 2021</h3>
            <p class="text-base text-slate-600 leading-relaxed">
              Menetapkan Peta Karakteristik Bentang Alam (KBA) dan Karakteristik Vegetasi Alami (KVA) skala 1:250.000
              yang memuat informasi Fungsi Lingkungan Hidup sebagai dasar penyusunan Wilayah Ekoregion skala 1:250.000.
            </p>
            <div class="grid sm:grid-cols-2 gap-6">
              <figure class="cursor-zoom-in" @click="openZoom('/ekoregion/sk1272-kba.png', 'SK MenLHK No. 1272/2021 — KBA 1:250.000')">
                <img src="/ekoregion/sk1272-kba.png" alt="SK 1272 KBA" class="w-full h-44 object-contain rounded-lg border border-slate-200 bg-slate-50" />
                <figcaption class="text-sm text-slate-500 mt-1.5">Peta KBA (SK 1272/2021)</figcaption>
              </figure>
              <figure class="cursor-zoom-in" @click="openZoom('/ekoregion/sk1272-kva.png', 'SK MenLHK No. 1272/2021 — KVA 1:250.000')">
                <img src="/ekoregion/sk1272-kva.png" alt="SK 1272 KVA" class="w-full h-44 object-contain rounded-lg border border-slate-200 bg-slate-50" />
                <figcaption class="text-sm text-slate-500 mt-1.5">Peta KVA (SK 1272/2021)</figcaption>
              </figure>
            </div>
          </div>

          <div class="space-y-3">
            <h3 class="text-lg sm:text-xl font-bold text-slate-900">Arti Penting Ekoregion dalam PPLH</h3>
            <p class="text-base text-slate-600 leading-relaxed">
              Pemahaman sifat dan karakteristik wilayah secara integratif (fisik, biologis, dan sosial budaya) menjadi acuan mendasar
              dalam perencanaan tata ruang (<em>spatial planning</em>) tingkat Nasional, Provinsi, dan Kabupaten/Kota.
            </p>
            <div class="grid sm:grid-cols-2 gap-6">
              <figure class="cursor-zoom-in" @click="openZoom('/ekoregion/struktur-vertikal-1.png', 'Struktur Vertikal Ekosistem')">
                <img src="/ekoregion/struktur-vertikal-1.png" alt="Struktur Vertikal 1" class="w-full h-48 object-contain rounded-lg border border-slate-200 bg-slate-50" />
                <figcaption class="text-sm text-slate-500 mt-1.5">Struktur Vertikal Ekosistem</figcaption>
              </figure>
              <figure class="cursor-zoom-in" @click="openZoom('/ekoregion/struktur-vertikal-2.png', 'Keterkaitan Ekosistem & Ruang')">
                <img src="/ekoregion/struktur-vertikal-2.png" alt="Struktur Vertikal 2" class="w-full h-48 object-contain rounded-lg border border-slate-200 bg-slate-50" />
                <figcaption class="text-sm text-slate-500 mt-1.5">Integrasi Fisik, Biologis &amp; Sosial Budaya</figcaption>
              </figure>
            </div>
          </div>

          <div class="space-y-2">
            <h3 class="text-lg sm:text-xl font-bold text-slate-900">Tujuan Pemetaan Wilayah Ekoregion</h3>
            <ul class="text-base text-slate-600 leading-relaxed list-disc list-inside space-y-1">
              <li v-for="(goal, i) in mappingGoals" :key="i">{{ goal }}</li>
            </ul>
          </div>
        </section>

        <!-- 03. BAGAIMANA EKOREGION DISUSUN? -->
        <section id="sec-03" class="space-y-8 scroll-mt-8">
          <h2 class="text-2xl sm:text-3xl font-bold text-slate-900 border-b border-slate-200 pb-2">
            3. Bagaimana Ekoregion Disusun?
          </h2>

          <!-- Perkembangan -->
          <div class="space-y-2">
            <h3 class="text-lg sm:text-xl font-bold text-slate-900">Perkembangan Ekoregion Indonesia</h3>
            <ul class="text-base text-slate-600 leading-relaxed space-y-1.5 list-disc list-inside">
              <li v-for="t in ecoregionTimeline" :key="t.year">
                <strong class="text-slate-800">{{ t.year }} — {{ t.title }}:</strong> {{ t.desc }}
              </li>
            </ul>
          </div>

          <!-- Peta KBA & KVA -->
          <div class="space-y-3">
            <h3 class="text-lg sm:text-xl font-bold text-slate-900">Peta Dasar Penyusun: KBA &amp; KVA (1:250.000)</h3>
            <div class="grid sm:grid-cols-2 gap-6">
              <figure class="cursor-zoom-in" @click="openZoom('/ekoregion/peta-kba.png', 'Peta Karakteristik Bentang Alam (KBA) 1:250.000')">
                <img src="/ekoregion/peta-kba.png" alt="Peta KBA" class="w-full h-52 object-contain rounded-lg border border-slate-200 bg-slate-50" />
                <figcaption class="text-sm text-slate-500 mt-1.5">Peta Karakteristik Bentang Alam (KBA) 1:250.000</figcaption>
              </figure>
              <figure class="cursor-zoom-in" @click="openZoom('/ekoregion/peta-kva.png', 'Peta Karakteristik Vegetasi Alami (KVA) 1:250.000')">
                <img src="/ekoregion/peta-kva.png" alt="Peta KVA" class="w-full h-52 object-contain rounded-lg border border-slate-200 bg-slate-50" />
                <figcaption class="text-sm text-slate-500 mt-1.5">Peta Karakteristik Vegetasi Alami (KVA) 1:250.000</figcaption>
              </figure>
            </div>
          </div>

          <!-- Unit Ekoregion -->
          <div class="space-y-4">
            <h3 class="text-lg sm:text-xl font-bold text-slate-900">Penyusunan, Penjelasan &amp; Arti Penting Unit Ekoregion</h3>
            <p class="text-base text-slate-600 leading-relaxed">
              <strong>Unit Ekoregion</strong> disusun dari tumpang susun <strong>KBA</strong> (Geomorfologi &amp; Geologi: morfologi, morfogenesa, litologi)
              dan <strong>KVA</strong> (hubungan bentang alam, ketinggian tempat, dan iklim yang membentuk tipe ekosistem sesuai Tabel Diversitas Kuswata Kartawinata).
            </p>
            <div class="grid sm:grid-cols-2 gap-6">
              <figure class="cursor-zoom-in" @click="openZoom('/ekoregion/unit-karst-diagram.png', 'Penyusunan Unit Ekoregion Karst')">
                <img src="/ekoregion/unit-karst-diagram.png" alt="Unit Karst" class="w-full h-48 object-contain rounded-lg border border-slate-200 bg-slate-50" />
                <figcaption class="text-sm text-slate-500 mt-1.5">Contoh penyusunan Unit Ekoregion Karst (KBA + KVA)</figcaption>
              </figure>
              <figure class="cursor-zoom-in" @click="openZoom('/ekoregion/unit-ekoregion-konsep.png', 'Konsep Unit Ekoregion')">
                <img src="/ekoregion/unit-ekoregion-konsep.png" alt="Konsep Unit Ekoregion" class="w-full h-48 object-contain rounded-lg border border-slate-200 bg-slate-50" />
                <figcaption class="text-sm text-slate-500 mt-1.5">Hubungan Bentang Alam, Iklim, dan Kehidupan</figcaption>
              </figure>
            </div>

            <div class="grid sm:grid-cols-3 gap-4">
              <figure class="cursor-zoom-in" @click="openZoom('/ekoregion/unit-kba-foto.jpg', 'Contoh KBA')">
                <img src="/ekoregion/unit-kba-foto.jpg" alt="KBA" class="w-full h-32 object-cover rounded-lg border border-slate-200" />
                <figcaption class="text-sm text-slate-500 mt-1">Komponen KBA (Bentang Alam)</figcaption>
              </figure>
              <figure class="cursor-zoom-in" @click="openZoom('/ekoregion/unit-kva-foto.jpg', 'Contoh KVA')">
                <img src="/ekoregion/unit-kva-foto.jpg" alt="KVA" class="w-full h-32 object-cover rounded-lg border border-slate-200" />
                <figcaption class="text-sm text-slate-500 mt-1">Komponen KVA (Vegetasi Alami)</figcaption>
              </figure>
              <figure class="cursor-zoom-in" @click="openZoom('/ekoregion/unit-karst-foto.jpg', 'Unit Ekoregion Terbentuk')">
                <img src="/ekoregion/unit-karst-foto.jpg" alt="Unit" class="w-full h-32 object-cover rounded-lg border border-slate-200" />
                <figcaption class="text-sm text-slate-500 mt-1">Unit Ekoregion Karst</figcaption>
              </figure>
            </div>

            <div class="grid md:grid-cols-12 gap-6 items-center pt-2">
              <div class="md:col-span-6 space-y-2">
                <h4 class="text-base font-bold text-slate-900">Arti Penting Unit Ekoregion</h4>
                <ul class="text-base text-slate-600 leading-relaxed list-disc list-inside space-y-1">
                  <li v-for="u in unitImportance" :key="u">{{ u }}</li>
                </ul>
              </div>
              <figure class="md:col-span-6 cursor-zoom-in" @click="openZoom('/ekoregion/unit-ekoregion-arti.png', 'Arti Penting Unit Ekoregion')">
                <img src="/ekoregion/unit-ekoregion-arti.png" alt="Arti Penting Unit" class="w-full h-44 object-contain rounded-lg border border-slate-200 bg-slate-50" />
                <figcaption class="text-sm text-slate-500 mt-1.5">Peran Unit Ekoregion bagi Jasa LH &amp; D3TLH</figcaption>
              </figure>
            </div>
          </div>

          <!-- Deliniasi Awal, Exercise Tumpang Susun, Atribut, Toponimi -->
          <div class="space-y-4">
            <h3 class="text-lg sm:text-xl font-bold text-slate-900">
              Deliniasi Awal (1:250.000), Uji Tumpang Susun &amp; Penambahan Atribut
            </h3>
            <p class="text-base text-slate-600 leading-relaxed">
              Unit Ekoregion yang serumpun dan memiliki kesamaan Fungsi Lingkungan Hidup dikelompokkan menjadi deliniasi awal Wilayah Ekoregion Darat.
              Hasil uji tumpang susun menunjukkan bahwa <strong>DAS, Suku, dan Bahasa</strong> tidak dapat digunakan sebagai parameter delineator,
              sehingga ditambahkan sebagai <strong>atribut informasi</strong> bersama Wilayah Administrasi, Flora/Fauna Endemik, dan Fungsi LH.
            </p>
            <div class="grid grid-cols-2 sm:grid-cols-4 gap-4">
              <figure class="cursor-zoom-in" @click="openZoom('/ekoregion/deliniasi-awal.jpg', 'Deliniasi Awal Wilayah Ekoregion Darat')">
                <img src="/ekoregion/deliniasi-awal.jpg" alt="Deliniasi Awal" class="w-full h-32 object-cover rounded-lg border border-slate-200" />
                <figcaption class="text-sm text-slate-500 mt-1">Deliniasi Awal</figcaption>
              </figure>
              <figure class="cursor-zoom-in" @click="openZoom('/ekoregion/exercise-das.jpg', 'Uji Tumpang Susun: DAS')">
                <img src="/ekoregion/exercise-das.jpg" alt="Exercise DAS" class="w-full h-32 object-cover rounded-lg border border-slate-200" />
                <figcaption class="text-sm text-slate-500 mt-1">Uji Tumpang Susun: DAS</figcaption>
              </figure>
              <figure class="cursor-zoom-in" @click="openZoom('/ekoregion/exercise-suku.jpg', 'Uji Tumpang Susun: Suku')">
                <img src="/ekoregion/exercise-suku.jpg" alt="Exercise Suku" class="w-full h-32 object-cover rounded-lg border border-slate-200" />
                <figcaption class="text-sm text-slate-500 mt-1">Uji Tumpang Susun: Suku</figcaption>
              </figure>
              <figure class="cursor-zoom-in" @click="openZoom('/ekoregion/exercise-bahasa.jpg', 'Uji Tumpang Susun: Bahasa')">
                <img src="/ekoregion/exercise-bahasa.jpg" alt="Exercise Bahasa" class="w-full h-32 object-cover rounded-lg border border-slate-200" />
                <figcaption class="text-sm text-slate-500 mt-1">Uji Tumpang Susun: Bahasa</figcaption>
              </figure>
            </div>
          </div>

          <!-- Toponimi -->
          <div class="grid md:grid-cols-12 gap-6 items-center">
            <div class="md:col-span-7 space-y-2">
              <h3 class="text-lg sm:text-xl font-bold text-slate-900">Penentuan Toponimi</h3>
              <p class="text-base text-slate-600 leading-relaxed">
                Penamaan menghindari istilah ilmiah agar mudah dipahami masyarakat awam, serta mengangkat unsur sosial-budaya atau kekhasan endemik.
                Contoh: <em>Kompleks Organik/Koral Sumba (SK 8/2018)</em> → <strong>Wilayah Ekoregion Nusa Savana Tanah Humba</strong>.
              </p>
            </div>
            <figure class="md:col-span-5 cursor-zoom-in" @click="openZoom('/ekoregion/toponimi-sumba.jpg', 'Nusa Savana Tanah Humba')">
              <img src="/ekoregion/toponimi-sumba.jpg" alt="Toponimi Sumba" class="w-full h-40 object-cover rounded-lg border border-slate-200" />
              <figcaption class="text-sm text-slate-500 mt-1">Wilayah Ekoregion Nusa Savana Tanah Humba</figcaption>
            </figure>
          </div>

          <!-- Hasil & Kendala Darat -->
          <div class="grid md:grid-cols-12 gap-6 items-start">
            <figure class="md:col-span-7 cursor-zoom-in" @click="openZoom('/ekoregion/peta-ekoregion-darat.png', 'Hasil Pemetaan Wilayah Ekoregion Darat (117 Wilayah, 1:250.000)')">
              <img src="/ekoregion/peta-ekoregion-darat.png" alt="Peta Ekoregion Darat" class="w-full h-56 object-contain rounded-lg border border-slate-200 bg-slate-50" />
              <figcaption class="text-sm text-slate-500 mt-1.5">Hasil Pemetaan Wilayah Ekoregion Darat (117 Wilayah · 1:250.000)</figcaption>
            </figure>
            <div class="md:col-span-5 space-y-2 text-base text-slate-600 leading-relaxed">
              <h4 class="font-bold text-slate-900">Kendala Penyusunan Ekoregion Darat</h4>
              <ol class="list-decimal list-inside space-y-1.5">
                <li>Tidak semua data spasial (Pasal 7 ayat 2 UU 32/2009) dapat digunakan sebagai delineator dan belum semuanya tersedia.</li>
                <li>Tidak semua data Pasal 7 ayat 2 tersedia untuk informasi atribut.</li>
                <li>Masih perlu penambahan data untuk memperkaya informasi wilayah.</li>
              </ol>
            </div>
          </div>

          <!-- Ekoregion Laut -->
          <div class="space-y-4 pt-4 border-t border-slate-200">
            <h3 class="text-lg sm:text-xl font-bold text-slate-900">Wilayah Ekoregion Laut (1:500.000)</h3>
            <p class="text-base text-slate-600 leading-relaxed">
              Disusun menggunakan parameter <strong>Delineator</strong> (Global Marine Ecoregion, Batimetri, Oseanografi: arus, suhu, salinitas)
              dan parameter <strong>Deskriptor</strong> (WPP NRI, ZEE, Batas NKRI, Kehati: mangrove, lamun, karang).
              Saat ini masih mengacu pada SK MenLHK No. 8 Tahun 2018 (18 Wilayah) dengan penyesuaian batas daratan.
            </p>
            <div class="grid md:grid-cols-12 gap-6 items-start">
              <figure class="md:col-span-7 cursor-zoom-in" @click="openZoom('/ekoregion/peta-ekoregion-laut.png', 'Hasil Pemetaan Wilayah Ekoregion Laut (18 Wilayah, 1:500.000)')">
                <img src="/ekoregion/peta-ekoregion-laut.png" alt="Peta Ekoregion Laut" class="w-full h-52 object-contain rounded-lg border border-slate-200 bg-slate-50" />
                <figcaption class="text-sm text-slate-500 mt-1.5">Hasil Pemetaan Wilayah Ekoregion Laut (18 Wilayah · 1:500.000)</figcaption>
              </figure>
              <div class="md:col-span-5 space-y-2 text-base text-slate-600 leading-relaxed">
                <h4 class="font-bold text-slate-900">Kendala Pembaharuan Ekoregion Laut</h4>
                <ol class="list-decimal list-inside space-y-1.5">
                  <li>Minimnya ketersediaan data spasial maupun non-spasial kelautan.</li>
                  <li>Minimnya kajian ilmiah terkait Ekoregion Laut dan kesamaan biogeofisik/sosial-budaya laut.</li>
                  <li>Memerlukan dukungan data tambahan untuk memperkaya atribut Ekoregion Laut.</li>
                </ol>
              </div>
            </div>
          </div>
        </section>

        <!-- 04. APA SAJA YANG BERUBAH? -->
        <section id="sec-04" class="space-y-6 scroll-mt-8">
          <h2 class="text-2xl sm:text-3xl font-bold text-slate-900 border-b border-slate-200 pb-2">
            4. Apa Saja yang Berubah? (SK 8/2018 → 2025)
          </h2>

          <p class="text-base text-slate-600 leading-relaxed">
            Nomenklatur <em>Kompleks Ekoregion</em> diubah menjadi <strong>Wilayah Ekoregion</strong> (sesuai UU 32/2009),
            dengan pendetilan skala darat dari <strong>177 Kompleks (1:500.000)</strong> menjadi <strong>117 Wilayah (1:250.000)</strong>.
          </p>

          <div class="grid sm:grid-cols-2 gap-6">
            <figure class="cursor-zoom-in" @click="openZoom('/ekoregion/perubahan-lama-177.png', 'SK 8/2018 — 177 Kompleks Ekoregion (1:500.000)')">
              <img src="/ekoregion/perubahan-lama-177.png" alt="177 Kompleks" class="w-full h-44 object-contain rounded-lg border border-slate-200 bg-slate-50" />
              <figcaption class="text-sm text-slate-500 mt-1.5">Sebelumnya: 177 Kompleks (1:500.000)</figcaption>
            </figure>
            <figure class="cursor-zoom-in" @click="openZoom('/ekoregion/perubahan-baru-117.png', 'Pembaruan 2025 — 117 Wilayah Ekoregion (1:250.000)')">
              <img src="/ekoregion/perubahan-baru-117.png" alt="117 Wilayah" class="w-full h-44 object-contain rounded-lg border border-slate-200 bg-slate-50" />
              <figcaption class="text-sm text-slate-500 mt-1.5">Pembaruan: 117 Wilayah (1:250.000)</figcaption>
            </figure>
          </div>

          <div class="space-y-3">
            <div class="flex items-center justify-between">
              <h3 class="text-lg sm:text-xl font-bold text-slate-900">Sebaran 117 Wilayah Ekoregion Darat per Kepulauan</h3>
              <button @click="$emit('open-darat')" class="text-xs font-bold text-[#0B63CE] hover:underline cursor-pointer">
                Tampilkan di WebGIS →
              </button>
            </div>
            <div class="grid grid-cols-2 sm:grid-cols-4 gap-4">
              <figure
                v-for="isl in islandMaps"
                :key="isl.name"
                class="cursor-zoom-in"
                @click="openZoom(isl.img, `${isl.name} (${isl.count} Wilayah)`)"
              >
                <img :src="isl.img" :alt="isl.name" class="w-full h-28 object-contain rounded-lg border border-slate-200 bg-slate-50" loading="lazy" />
                <figcaption class="text-sm text-slate-700 font-semibold mt-1">{{ isl.name }} ({{ isl.count }})</figcaption>
              </figure>
            </div>
          </div>
        </section>

        <!-- 05. KAPAN EKOREGION DIGUNAKAN? -->
        <section id="sec-05" class="space-y-6 scroll-mt-8 pb-10">
          <h2 class="text-2xl sm:text-3xl font-bold text-slate-900 border-b border-slate-200 pb-2">
            5. Kapan Ekoregion Digunakan?
          </h2>

          <div class="grid md:grid-cols-2 gap-8">
            <div class="space-y-3">
              <h3 class="text-lg sm:text-xl font-bold text-slate-900">Dalam Tata Ruang (Skala Makro)</h3>
              <p class="text-base text-slate-600 leading-relaxed">
                Overlay Peta Wilayah Ekoregion dan Unit Ekoregion menghasilkan tipologi pembangunan berbasis
                <em>landscape-seascape</em> (contoh: 3 Tipologi Pulau Jawa) untuk menyeimbangkan ekonomi dan daya dukung lingkungan.
              </p>
              <figure class="cursor-zoom-in" @click="openZoom('/ekoregion/tipologi-jawa.png', '3 Tipologi Pulau Jawa')">
                <img src="/ekoregion/tipologi-jawa.png" alt="Tipologi Jawa" class="w-full h-44 object-contain rounded-lg border border-slate-200 bg-slate-50" />
                <figcaption class="text-sm text-slate-500 mt-1">3 Tipologi/Cluster Pulau Jawa</figcaption>
              </figure>
            </div>

            <div class="space-y-3">
              <h3 class="text-lg sm:text-xl font-bold text-slate-900">Dalam Tapak Proyek (Skala Mikro)</h3>
              <p class="text-base text-slate-600 leading-relaxed">
                Overlay tapak proyek (contoh: IUP Nikel) dengan Unit Ekoregion (1:250.000) mengidentifikasi karakteristik lahan
                serta risiko dampak lingkungan (perubahan topografi, erosi, dan pelindian logam berat).
              </p>
              <div class="grid grid-cols-2 gap-3">
                <figure class="cursor-zoom-in" @click="openZoom('/ekoregion/tapak-iup.png', 'Tapak Proyek IUP')">
                  <img src="/ekoregion/tapak-iup.png" alt="Tapak IUP" class="w-full h-36 object-contain rounded-lg border border-slate-200 bg-slate-50" />
                  <figcaption class="text-sm text-slate-500 mt-1">Tapak IUP</figcaption>
                </figure>
                <figure class="cursor-zoom-in" @click="openZoom('/ekoregion/tapak-unit-ekoregion.png', 'Overlay Unit Ekoregion')">
                  <img src="/ekoregion/tapak-unit-ekoregion.png" alt="Overlay Unit" class="w-full h-36 object-contain rounded-lg border border-slate-200 bg-slate-50" />
                  <figcaption class="text-sm text-slate-500 mt-1">Overlay Unit Ekoregion</figcaption>
                </figure>
              </div>
            </div>
          </div>

          <footer class="text-sm text-slate-500 border-t border-slate-200 pt-4">
            Sumber: Paparan Expose Penetapan Wilayah Ekoregion Indonesia (Perubahan SK 8 Tahun 2018) — KLH/BPLH (2025).
          </footer>
        </section>
      </main>
    </div>

    <!-- Image Lightbox Modal -->
    <div v-if="lightboxImg" class="fixed inset-0 z-[1100] bg-slate-950/80 backdrop-blur-xs flex items-center justify-center p-4" @click.self="lightboxImg = null">
      <div class="bg-white rounded-2xl shadow-2xl max-w-5xl w-full overflow-hidden">
        <div class="px-4 py-3 border-b border-slate-200 flex items-center justify-between">
          <span class="text-xs font-bold text-slate-800">{{ lightboxImg.caption }}</span>
          <button @click="lightboxImg = null" class="text-slate-400 hover:text-slate-700 cursor-pointer"><X :size="18" /></button>
        </div>
        <div class="p-4 bg-slate-50 flex justify-center">
          <img :src="lightboxImg.src" :alt="lightboxImg.caption" class="max-h-[80vh] object-contain rounded-lg" />
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { Map as MapIcon, X } from 'lucide-vue-next'

defineEmits(['open-webgis', 'open-darat'])

const lightboxImg = ref(null)
const openZoom = (src, caption) => {
  lightboxImg.value = { src, caption }
}

const tocItems = [
  { id: 'sec-01', num: '1', label: 'Apa Itu Ekoregion?' },
  { id: 'sec-02', num: '2', label: 'Mengapa Harus Ekoregion?' },
  { id: 'sec-03', num: '3', label: 'Bagaimana Ekoregion Disusun?' },
  { id: 'sec-04', num: '4', label: 'Apa Saja yang Berubah?' },
  { id: 'sec-05', num: '5', label: 'Kapan Ekoregion Digunakan?' }
]

const literatureStudies = [
  {
    paper: 'Soil, Site And Land Classification',
    author: 'J. Stan Rowe, 1962',
    quote: 'One of the ways to establish reliable site-production relationships is to identify homogeneous geographical strata where similar ecosystems have developed on materials having similar properties.'
  },
  {
    paper: 'Delineation of Ecosystem Regions',
    author: 'Robert G. Bailey, 1983',
    quote: 'Ecoregions are large ecosystems of regional extent that contain a number of smaller ecosystems. They are geographical zones that represent geographical groups or associations of similarly functioning ecosystem.'
  },
  {
    paper: 'Ecological Regionalization in Canada & US',
    author: 'Robert G. Bailey, 1985',
    quote: 'Ecoregions consist of the generalization of ecosystem structure, based on spatial change in repeating pattern of biotic and abiotic ecosystem properties.'
  }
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

const mappingGoals = [
  'Unit analisis dalam penetapan Daya Dukung dan Daya Tampung Lingkungan Hidup (D3TLH).',
  'Dasar dalam memberikan arah untuk Rencana Perlindungan dan Pengelolaan Lingkungan Hidup (RPPLH).',
  'Memperkuat kerja sama pengelolaan & perlindungan LH lintas batas.',
  'Acuan pengendalian & pelestarian jasa lingkungan antar ekosistem dalam satu ekoregion.',
  'Acuan perencanaan pembangunan yang sesuai dengan karakteristik dan daya dukung wilayah.'
]

const ecoregionTimeline = [
  { year: '2013', title: 'Peta Ekonusa', desc: 'Dikembangkan KLH bersama BIG dan akademisi.' },
  { year: '2018', title: 'SK MenLHK No. 8/2018', desc: 'Kompleks Ekoregion Darat & Laut berbasis KBA skala 1:500.000.' },
  { year: '2021', title: 'SK MenLHK No. 1272/2021', desc: 'Pengesahan KBA & KVA skala 1:250.000 beserta Fungsi Lingkungan Hidup.' },
  { year: '2025', title: 'Perubahan SK 8/2018', desc: '117 Wilayah Ekoregion Darat 1:250.000 & pembaruan 18 Laut 1:500.000.' }
]

const unitImportance = [
  'Memberikan pemahaman detail karakteristik wilayah berdasarkan ekosistemnya (potensi & limitasi).',
  'Memberikan informasi proses dan fungsi lingkungan hidup suatu tempat.',
  'Masukan analisis Jasa Lingkungan Hidup (Penyediaan & Pengaturan) dan D3TLH.',
  'Digunakan dalam perencanaan wilayah dan dasar deliniasi Peta Wilayah Ekoregion Darat.'
]

const islandMaps = [
  { name: 'Sumatera', count: 21, img: '/ekoregion/peta-sumatera.png' },
  { name: 'Jawa', count: 24, img: '/ekoregion/peta-jawa.png' },
  { name: 'Kalimantan', count: 9, img: '/ekoregion/peta-kalimantan.png' },
  { name: 'Bali & Nusra', count: 6, img: '/ekoregion/peta-balinusra.png' },
  { name: 'Sulawesi', count: 19, img: '/ekoregion/peta-sulawesi.png' },
  { name: 'Kep. Maluku', count: 13, img: '/ekoregion/peta-maluku.png' },
  { name: 'Papua', count: 25, img: '/ekoregion/peta-papua.png' }
]
</script>
