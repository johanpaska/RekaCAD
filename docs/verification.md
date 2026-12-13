# Verifikasi versi 0.3.0a1

Pada Linux dan Python 3.14, 31 tes regresi lulus. Delapan contoh tambahan berhasil dibuat. Sebanyak 18 pemeriksaan tambahan dilaporkan di [checks-v03.txt](checks-v03.txt), meliputi ukuran DXF, checksum, revisi, impor dan input negatif. [FreeCAD 26.3](freecad-v03.json) memeriksa sepuluh STEP termasuk Rev B serta satu impor. Semuanya satu solid valid dengan batas selisih dimensi 0,01 mm dan volume relatif 0,01%. Kedua aplikasi memakai OCCT. Viewer dan katalog ditinjau di Chrome pada viewport desktop dan ponsel. Plugin lolos validasi struktur. Uji ini belum membuktikan kesesuaian ISO, keterbacaan semua anotasi atau kesiapan manufaktur.

# Arsip verifikasi lokal 0.2

Linux x64, Python 3.14.10. Gunakan bersama TASKS.md untuk mengetahui syarat yang masih terbuka.

- 31 pengujian pytest lulus. Termasuk validasi ukuran, jalur keluar, pembatalan konfirmasi, percobaan ulang, kegagalan worker yang disimulasikan, dua revisi bersamaan, deteksi paket berubah dan klien MCP melalui stdio. Lihat pytest.txt.
- 15 flange dan 15 pelat dari tests/corpus.py menghasilkan solid valid, STEP, GLB, HTML, PDF dan DXF. Pengukuran 30 proses baru memiliki median 2,269 detik dan p95 2,569 detik. Ini waktu worker dengan pembuatan gambar dan pemeriksaan ekspor, tanpa antrean dan penulisan manifest. Angka tidak mengukur seluruh alur AI maupun build hangat. Lihat benchmark.json.
- FreeCAD 26.3 membuka ulang 30 STEP korpus dan 3 STEP contoh. Seluruhnya valid dan satu solid. Selisih maksimum dimensi bounding box 0 mm pada presisi yang dilaporkan. Selisih volume relatif maksimum kurang dari 4 × 10⁻¹⁴. FreeCAD juga memakai OCCT. Lihat freecad.json.
- RC-001 A ke B mengubah PCD dari 114 ke 120 mm, radius pusat dari 57 ke 60 mm, sisa tepi 12 ke 9 mm. Volume dan estimasi massa tetap pada presisi pengujian. Densitas 2700 kg/m³ adalah asumsi. PL-001 memakai contoh 180 × 100 × 10 mm dengan R8 dan empat lubang tembus Ø12. Ukuran pelat dipilih untuk demo.
- Sepuluh rangkaian A/B/C mengubah posisi lubang lalu tebal dasar. Uji memeriksa checksum setiap revisi, posisi tetap saat tebal berubah dan penolakan hash lama. Lihat revisions.json.
- Audit DXF internal dilengkapi pemeriksaan visual satu ekspor flange di LibreOffice Draw. Masalah batas gambar dan label blok dimensi diperbaiki. Pembaca lain dapat menampilkan pola garis secara berbeda. Periksa cetakan dan layout sebelum persetujuan.
- Instalasi wheel di lingkungan virtual bersih berhasil membuat flange. Plugin diuji dengan PATH yang mencakup lingkungan virtual. Lihat plugin-install.txt dan plugin-validation.txt. Inventaris Python bersumber dari metadata paket di python-packages.csv. Audit distribusi biner masih diperlukan.

## Batas penggunaan

Gambar memakai templat analitik dua keluarga dan dimensi nominal setelah validasi STEP. Belum ada mesin proyeksi HLR umum. Potongan hanya tersedia untuk pola genap berorientasi awal 0°. Gambar yang tidak muat dapat ditahan. Pemeriksaan label belum menjamin semua garis ukur bebas persilangan. Tidak ada klaim ISO atau persetujuan produksi. Skema hanya menerima mm dan lubang tembus. Konversi satuan membutuhkan konfirmasi di host. Tidak ada pengenalan foto mandiri, autentikasi pemeriksa engineering, atau dukungan assembly.
