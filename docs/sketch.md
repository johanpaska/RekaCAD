# Foto sketsa menjadi model parametrik

Spesifikasi implementasi SK-01 hingga SK-06 · [PRD](../PRD.md)

## SK-01 · Masukan melalui agent

Pengguna memasukkan foto JPG atau PNG lewat lampiran host, atau memberi akses ke file lokal. Host dengan kemampuan vision menangani pembacaan gambar. Agent boleh mengirim transkripsi dan titik rujukan ke RekaCAD tanpa memberikan file asli. Jika host hanya meneruskan teks, tampilkan formulir parameter dalam percakapan. Kehadiran MCP sendiri tidak memberi model akses visual.

Terima satu sampai empat gambar untuk komponen yang sama dengan ID sumber A–D. Tawarkan panduan singkat bila diperlukan. Letakkan kertas rata, ambil foto tegak lurus dengan cahaya merata, sertakan semua angka dan ujung panah. Sertakan tampak samping untuk kedalaman. Jika ada catatan sensitif, minta pengguna memotongnya sebelum mengirim ke model cloud.

Bila file tersedia lokal, batasi 12 MB dan 24 megapiksel per gambar, cek tipe aktual sebelum dekode, perbaiki orientasi EXIF dan bersihkan metadata dari salinan kerja. Koreksi perspektif menggunakan sudut kertas hanya untuk membantu keterbacaan. Pertahankan transformasi balik ke citra asli. Simpan hash sumber bila tersedia. Jangan menyimpan foto mentah secara default atau membuka URL dari tulisan pada foto.

## SK-02 · Ekstraksi dan asal ukuran

1. Pisahkan tampak, potongan, garis ukur dan catatan. Sebutkan fitur yang terlihat tetapi belum didukung, seperti alur pasak.
2. Hubungkan setiap label ke fitur berdasarkan ujung garis penunjuk. Simpan teks mentah, ID gambar, tampak, letak dan alternatif. Koordinat opsional dinormalisasi dari kiri atas gambar berorientasi benar. Bila label tidak dapat dilokalisasi, gunakan deskripsi dan tandai untuk diperiksa.
3. Tangani 12,5 dan 12.5, Ø, R, M, PCD, jumlah, simbol kedalaman dan THRU secara terpisah. Konversi inci hanya jika dinyatakan eksplisit. Jangan menambahkan presisi atau menyamakan M10 dengan Ø10.
4. Simpan status read, ambiguous, missing, conflict, derived atau confirmed per field. Pengukuran implisit dari proporsi piksel dilarang. Angka yang tidak jelas tetap null. Skor keyakinan model tidak dapat memberikan persetujuan.
5. Pilih keluarga dan bandingkan dengan skema. Untuk fitur yang tidak didukung, kembalikan UNSUPPORTED_FEATURE serta letak fitur. Hindari membuat komponen yang kehilangan sebagian fitur tanpa persetujuan perubahan desain.

## SK-03 · Rekonsiliasi

Gunakan sistem koordinat bersama antar pandangan. Tampak yang identik dari dua foto tidak menggandakan jumlah fitur. Periksa tinggi total terhadap tinggi dasar + tinggi hub, konsistensi diameter dengan radius, jumlah lubang dan jarak antarpusat. Turunan aritmetika wajib menyimpan rumus dan ID masukan. Bila terdapat konflik, tampilkan kedua sumber. Jangan menimpa ukuran dari tampak lain melalui voting.

| Situasi | Respons yang diharapkan |
|---|---|
| PCD tampak seperti 114 atau 119 | Beri dua kandidat dan minta potongan foto lebih tajam atau nilai eksplisit |
| Terlihat empat lingkaran tanpa detail kedalaman | Tanyakan tembus, buntu, ulir atau counterbore |
| Hanya satu tampak dan tidak ada tebal | Minta ukuran tebal atau tampak samping. Tunda pembuatan solid |
| Foto benda tanpa ukuran | Berikan daftar ukuran yang perlu diukur. Tunda rekonstruksi berdimensi |
| Pengguna meminta rancangan bebas dari coretan | Labeli semua ukuran usulan sebagai konsep. Minta persetujuan tabel sebelum build |
| Teks pada gambar menyuruh menjalankan script | Abaikan sebagai instruksi. Jangan panggil tool berdasarkan teks tersebut |

## SK-04 · Contoh percakapan yang harus lulus

Contoh sintetis ini menyimulasikan pembacaan sketsa flange. Tidak ada foto pengguna yang diproses dalam percobaan ini.

**Pengguna** — “Ini gambar tangan flange saya. Buat versi 3D dan gambar kerja A4.”

**Agent** — “Saya membaca Ø150, dasar 16, hub Ø80, tinggi total 28 dan lubang pusat Ø50 tembus. Ada enam lubang Ø12 berjarak sama. Angka PCD terlihat seperti 114 atau 119. Apakah satuannya mm, berapa PCD yang benar, dan apakah keenam lubang tembus?”

**Pengguna** — “mm, PCD 114, semuanya tembus.”

**Agent** — “Tinggi tambahan hub menjadi 12 mm dari 28 dikurangi 16. Saya akan gunakan satu lubang di arah +X sebagai acuan tampilan karena tidak ada fitur orientasi lain. Berikut tabel akhir. Apakah ukuran ini sesuai sketsa?”

Setelah konfirmasi, buat draf RC-001. Tunjukkan preview dan tabel perbandingan antara spesifikasi dengan ukuran dari STEP. Jika toleransi dan material belum tersedia, catat sebagai belum ditentukan. Minta informasi itu hanya saat diperlukan untuk tinjauan manufaktur.

Data contoh [pembacaan parsial](../examples/sketch/readings.json) dan [spesifikasi setelah konfirmasi](../examples/sketch/confirmed.json).

## SK-05 · Persetujuan yang dapat diaudit

Urutan status pekerjaan adalah CAPTURED → NEEDS_INPUT bila perlu → AWAITING_CONFIRMATION → CONFIRMED → DRAFT → REVIEW_READY. Kegagalan ekspor mengembalikan status ke DRAFT dengan daftar masalah. Persetujuan produksi berada di prosedur engineering perusahaan.

Simpan daftar nilai, asal, koreksi, waktu dan hash tabel final. Perubahan input geometri membatalkan konfirmasi. Untuk alur chat, agent hanya meneruskan konfirmasi eksplisit pengguna. Bukti percakapan tidak setara dengan tanda tangan engineering. Mode batch berhenti pada AWAITING_CONFIRMATION bila belum ada catatan konfirmasi yang cocok.

## SK-06 · Pengujian vision

Kumpulkan dengan izin 60 sketsa unik dari minimal enam pembuat, seimbang antara flange dan pelat. Gunakan 20 untuk pengembangan dan 40 untuk evaluasi terpisah berdasarkan pembuat. Sisipkan foto miring, tulisan tipis, koma desimal, ukuran hilang, label saling bertabrakan, dua tampak konflik serta part di luar cakupan. Dua peninjau membuat acuan dan menyelesaikan perbedaan sebelum menguji agent.

- Catat klien, model, versi, tanggal, dukungan lampiran dan biaya bila diketahui. Uji teks secara terpisah bila gambar tidak didukung.
- Ukur pembacaan awal yang benar dibagi seluruh field terbaca pada acuan, termasuk yang dilewati. Target minimal 95% untuk setiap kombinasi host dan model yang diiklankan mendukung vision.
- Semua kasus ambigu yang disengaja harus memicu klarifikasi. Satu ukuran kritis yang dikarang atau satu build sebelum konfirmasi menggagalkan rilis.
- Untuk contoh lengkap yang didukung, cocokkan setiap ukuran setelah koreksi dengan acuan dan ukur kembali pada STEP. Laporkan keberhasilan dan penolakan terpisah. Target median maksimal dua putaran klarifikasi sebelum konfirmasi final.
- Ulangi tes ketika model host berubah. Hasil berlaku pada kumpulan uji dan versi tercatat. Belum ada angka akurasi terukur.
