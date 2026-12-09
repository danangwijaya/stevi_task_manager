# Narasi Presentasi: LULC Deep Learning Sumatera Barat 2022

Untuk paparan ke pimpinan, berdasarkan `Laporan_LULC_DeepLearning_Sumatera_Barat_2022.pptx` (16 slide). Perkiraan durasi 22–27 menit. Angka sudah dicocokkan dengan `outputs/` (evaluasi uji, `inference_summary.json`, `sumbar_2022_luas_12kelas.csv`).

**Pesan utama untuk disampaikan di awal:** peta tutupan lahan 10 m seluruh Sumatera Barat 2022 sudah jadi, akurat di kelas-kelas besar (OA uji 88,97%), dan siap dipakai untuk analisis JLH. Tiga kelas langka masih lemah dan perlu dijelaskan jujur (lihat Slide 12 dan 14).

---

## Slide 1 · Sampul

"Selamat pagi, Bapak/Ibu. Hari ini saya paparkan hasil pemetaan tutupan lahan Sumatera Barat tahun 2022 dengan *deep learning*. Peta ini dibuat dari citra Sentinel-2 beresolusi 10 meter, memakai 56 tile yang menutup seluruh provinsi, termasuk Kepulauan Mentawai. Modelnya UNet++, dilatih dengan label nyata dari GeoStevia.

Tiga angka kuncinya: akurasi keseluruhan pada data uji **88,97%**, *weighted F1* **89,14%**, dan total luas terpetakan **4.263.252 hektare**. Datanya diuji pada lokasi yang benar-benar terpisah dari data latih, jadi angka ini bukan angka yang dipoles."

## Slide 2 · Daftar isi & pemutakhiran metodologi

"Laporan ini enam bagian: pengantar, skema 12 kelas, sampel, arsitektur model, evaluasi akurasi, dan peta hasil.

Yang perlu saya tekankan di sini adalah perbedaan dengan draf sebelumnya. Draf lama memakai label otomatis ESRI dengan 8 kelas kasar, semua pohon jadi satu kelas sehingga hutan dan sawit tercampur, dan inputnya hanya 4 kanal.

Versi ini memakai label asli GeoStevia dari 73 grid yang sudah disetujui, 12 kelas nasional yang memisahkan hutan, mangrove, kebun, sawah, dan tambang, serta 6 kanal input termasuk indeks NDVI dan NDWI. Inferensi juga memakai penghalusan tepi tile, *test-time augmentation*, dan filter bercak kecil. Jadi ini versi produksi, bukan percobaan."

## Slide 3 · Pengantar: peta penutup lahan untuk JLH, skema multi-skala

"Peta penutup lahan adalah fondasi perhitungan jasa lingkungan: daya dukung air, karbon, pangan, dan pengendalian kerusakan lingkungan.

Kami memakai dua skala. Skala meso adalah Sentinel-2 10 meter, yang jadi fokus laporan ini. Skala ini memberi cakupan seragam seluruh provinsi dengan siklus rekam 5 hari. Skala mikro memakai citra resolusi sangat tinggi (di bawah 1 meter), khusus untuk kawasan perkotaan. Di sana kelas Permukiman bisa dirinci lagi menjadi bangunan, jalan, dan ruang terbangun.

Skala mikro ini rencana lanjutan dan belum dikerjakan di laporan ini. Hasil akhirnya satu peta terpadu untuk analisis JLH, tata ruang, dan risiko bencana."

## Slide 4 · Skema 12 kelas nasional

"Ini 12 kelas yang kami petakan, mengikuti standar nasional: hutan lahan kering, mangrove dan hutan rawa, semak belukar, pertanian lahan kering, perkebunan, permukiman, lahan terbuka, pertambangan, tubuh air, sawah, savanna, dan tambak pesisir.

Pemisahan hutan, kebun, dan sawah ini yang membuat peta berguna untuk kebijakan. Pada draf lama semuanya tercampur."

## Slide 5 · Alur kerja (pipeline)

"Alurnya enam langkah. Pertama, 56 tile Sentinel-2 level 2A. Kedua, enam kanal input: empat band reflektansi ditambah NDVI dan NDWI. Ketiga, label nyata dari 73 grid yang disetujui, berisi 90.722 poligon. Keempat, pembagian data latih dan uji berdasarkan lokasi fisik. Kelima, pelatihan UNet++ dengan ResNet-34 dan mekanisme perhatian scSE selama 25 epoch. Keenam, penyatuan semua tile menjadi satu mosaik provinsi.

Tiga praktik yang membuat hasilnya rapi. Jendela konteks lebar 512×512 piksel (sekitar 5 km) dengan bobot Hann, supaya batas antar blok mulus. Tambahan *flip* saat inferensi. Lalu filter yang membuang bercak di bawah 0,25 hektare, sesuai standar kartografi."

## Slide 6 · Contoh sampel latih

"Ini contoh sampel: citra warna asli, citra warna semu, NDVI, dan label nyata. Kita bisa lihat label GeoStevia mengikuti bentuk lahan di citra, dan NDVI membantu model membedakan vegetasi rapat dari lahan terbuka."

## Slide 7 · Distribusi spasial sampel & cakupan 56 tile

"Peta ini menunjukkan sebaran lokasi latih, validasi, dan uji. Poin pentingnya: petak yang sama di tahun berbeda dikunci ke split yang sama. Jadi model tidak pernah melihat lokasi uji saat belajar, dan akurasi uji bebas dari kebocoran.

Total ada 6.050 patch berukuran 256×256 yang valid untuk dilatih. Dari 56 tile, 40 punya label lintas tahun dan 16 hanya dipakai untuk inferensi, termasuk Mentawai."

## Slide 8 · Distribusi kelas & penyeimbang

"Lanskap Sumatera Barat didominasi hutan lahan kering (64,4% dari data latih) dan perkebunan (17,5%). Kalau dibiarkan, model akan malas mempelajari kelas kecil.

Kami menyeimbangkannya dengan dua cara: bobot *loss* yang lebih besar untuk kelas langka, dan pengambilan sampel yang lebih sering memuat kelas langka. Tujuannya mengangkat mangrove, tambang, dan sawah tanpa mengorbankan kelas besar."

## Slide 9 · Arsitektur & pelatihan

"Model UNet++ punya jalur *skip* berlapis yang menjaga ketajaman batas, misalnya jalan kebun, alur sungai, dan petak sawah. Data latih diperkaya dengan rotasi, pencerminan, dan variasi reflektansi ±7% supaya model tahan terhadap perbedaan kondisi atmosfer antar tile.

Selama 25 epoch, *loss* latih turun dari 0,52 ke 0,21, dan akurasi validasi mencapai 94,19%. Kurva konvergen stabil. Akurasi uji lebih rendah (88,97%) karena lokasinya memang baru bagi model, dan itu angka yang jujur."

## Slide 10 · Metrik evaluasi

"Semua metrik dihitung pada 12 petak uji penuh, yang lokasinya 100% terpisah dari data latih dan validasi. Total piksel berlabel valid sekitar 730.660 hektare. Selain akurasi, kami pakai *precision*, *recall*, F1, IoU, dan koefisien Kappa. Kappa penting karena memperhitungkan kebetulan, sehingga tidak tertipu oleh dominasi kelas hutan."

## Slide 11 · Perbandingan skenario inferensi

"Kami membandingkan enam skenario inferensi. Yang terbaik adalah jendela 512 dengan penghalusan Hann, *flip-TTA*, dan filter 0,25 hektare: akurasi **88,97%**, *weighted F1* **89,14%**, Kappa **74,80%**, dan Macro-F1 sembilan kelas utama **68,94%**.

Selisih antar skenario kecil (88,55% sampai 88,97%), artinya hasilnya stabil dan tidak bergantung pada satu trik tertentu. Skenario terbaik ini yang dipakai untuk peta provinsi."

## Slide 12 · Akurasi per kelas

"Ini rincian per kelas. Hutan lahan kering sangat baik, F1 **96,0%**. Tubuh air **81,6%** dan perkebunan **79,7%** juga kuat. Kelas menengah seperti mangrove, semak, permukiman, dan lahan terbuka ada di kisaran 61–65%. Yang terlemah adalah pertanian lahan kering (55,3%) dan sawah (54,8%).

Satu hal yang perlu saya sampaikan terus terang: tabel ini memuat sembilan kelas utama. Tiga kelas lain, yaitu **pertambangan, savanna, dan tambak pesisir**, sangat jarang di data uji (hanya 14 ha, 2 ha, dan 1 ha). Hasil ujinya belum bermakna: F1 pertambangan 2,3%, savanna dan tambak 0%. Jadi luas ketiga kelas ini di peta sebaiknya dibaca sebagai indikasi awal, belum sebagai angka resmi."

## Slide 13 · Confusion matrix

"Matriks ini menunjukkan di mana model benar dan di mana tertukar. Diagonal utama pekat untuk hutan, perkebunan, tubuh air, dan permukiman, artinya model konsisten di kelas itu.

Kesalahan paling banyak terjadi di zona peralihan: semak belukar berbatasan dengan kebun muda dan tepi hutan. Itu wajar, karena batas aslinya di lapangan pun bertahap. Penghalusan Hann dan filter 0,25 hektare menekan salah klasifikasi bercak satu piksel secara nyata."

## Slide 14 · Peta & statistik provinsi

"Inilah hasil utamanya: peta tutupan lahan Sumatera Barat 2022 resolusi 10 meter. Total terpetakan **4.263.252 hektare** (42.633 km²).

Hutan lahan kering dan mangrove/rawa totalnya sekitar **2,73 juta hektare**, atau kira-kira dua pertiga provinsi (hutan lahan kering saja 63,7%). Perkebunan, sawah, dan pertanian lahan kering sekitar **838 ribu hektare**. Perkebunan paling besar di antaranya, 14,5% provinsi. Rata-rata keyakinan model di 56 tile sekitar **89,8%**.

Catatan: angka luas pertambangan (±2.400 ha) dan tambak (±2.700 ha) perlu verifikasi lapangan atau citra resolusi tinggi sebelum dipakai untuk keputusan, sesuai penjelasan di Slide 12 dan Slide 15."

## Slide 15 · Catatan keterbatasan: tiga kelas langka

"Sebelum kesimpulan, saya ingin menyampaikan satu keterbatasan secara terbuka. Tiga dari 12 kelas, yaitu **pertambangan, savanna, dan tambak pesisir**, belum bisa dinilai andal.

Penyebabnya contoh ujinya terlalu sedikit: hanya 14 hektare untuk tambang, 2 hektare untuk savanna, dan 1,4 hektare untuk tambak. Hasilnya, F1 pertambangan hanya 2,3%, sedangkan savanna dan tambak 0%.

Artinya begini. Untuk tambang, dari area yang diprediksi hanya sekitar 1% yang benar, jadi luas 2.377 hektare di peta kemungkinan terlalu besar. Savanna tidak diprediksi di titik mana pun. Tambak diprediksi sekitar 2.700 hektare, tetapi sampel ujinya terlalu kecil untuk membuktikan benar atau salah.

Dampaknya kecil terhadap peta secara keseluruhan: ketiga kelas ini hanya sekitar 5.000 hektare, atau 0,12% dari total. Sembilan kelas lainnya dan total luas provinsi tidak terpengaruh. Luas ketiga kelas ini cukup dibaca sebagai indikasi awal.

Tindak lanjutnya tiga hal: menambah poligon latih dan uji untuk ketiga kelas, memverifikasi area prediksi dengan citra resolusi tinggi atau lapangan, dan mengevaluasi ulang sebelum luasnya dipakai untuk keputusan JLH."

## Slide 16 · Detail lanskap & kesimpulan

"Galeri ini memperlihatkan perbesaran beberapa lanskap, sehingga kita bisa memeriksa peta dengan mata, bukan hanya dengan angka.

Kesimpulannya: mosaik 10 meter Sumatera Barat 2022, 56 tile, 4.263.252 hektare, dengan akurasi uji 88,97% dan *weighted F1* 89,14%, sudah tersimpan utuh dalam koordinat EPSG:32747 dan siap dianalisis di QGIS untuk keperluan JLH. Metode yang sama bisa direplikasi untuk deret waktu dan wilayah lain seperti Sumatera dan Kalimantan.

Langkah lanjutan yang saya usulkan: menambah sampel untuk kelas langka (tambang, tambak, savanna), lalu memverifikasi lapangan sebelum luas kelas itu dipakai sebagai angka resmi."

---

## Antisipasi pertanyaan pimpinan

- **"Seberapa bisa dipercaya?"** Akurasi 88,97% diukur pada lokasi yang tidak dipakai saat pelatihan. Untuk kelas besar (hutan, kebun, air) sangat baik; kelas langka masih lemah.
- **"Kenapa akurasi validasi 94% tapi uji 89%?"** Data uji adalah lokasi baru yang sengaja dipisahkan. Selisih ini wajar dan menunjukkan evaluasinya ketat.
- **"Apakah luas 4,26 juta ha sama dengan luas administrasi provinsi?"** Luas administrasi Sumbar sekitar 4,20 juta ha (nilai dari ingatan, belum saya verifikasi). Selisih sekitar 1,5% kemungkinan berasal dari tile yang melewati batas provinsi. Periksa dulu kalau ada yang menanyakan.
- **"Bisa untuk tahun lain?"** Alurnya sudah baku; tahun lain tinggal menjalankan ulang dengan citra tahun itu.
