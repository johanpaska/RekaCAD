# RekaCAD 0.5.0a1 · urutan pengembangan

Versi ini menambahkan rakitan, pemeriksaan gerak, toleransi dan optimasi statis satu parameter. Lihat [panduan teknik](docs/engineering.md) dan [integrasi cad](docs/engine.md). Baca [audit gambar](docs/iso-audit.md). Tahap berikutnya diurutkan menurut risiko salah gambar dan luas penerapan.

1. **Gambar manufaktur**. Kaitkan setiap dimensi dengan ID muka atau sumbu hasil akhir. Deteksi fitur hilang, dimensi ganda dan konflik garis. Tambahkan penampang bertingkat, detail diperbesar dan lembar lanjutan. Uji cetak 1:1 terhadap lembar acuan dua pemeriksa.
2. **Sketsa terkendala**. Tambahkan constraint geometrik dan dimensional, parameter bersama, persamaan dan diagnosis constraint berlebih. Uji perubahan satu parameter tanpa memindahkan datum tetap.
3. **Bentuk lanjut**. [Contoh teruji](docs/advanced.md) mencakup busur tangen, pipa, pola loft berputar, shell satu bukaan dan draft ekstrusi. Tersisa sweep multisection, loft dengan guide curve, peta ketebalan dan deteksi self-intersection menyeluruh.
4. **Assembly dan BOM**. [Rakitan statis](docs/assembly.md) mendukung transformasi XYZ, pemeriksaan celah, exploded view, BOM per hash dan revisi posisi. [Mate dan gerak](docs/engineering.md) mendukung rantai muka datar dan satu kelompok bergerak. Tersisa solver umum, nomor posisi stabil, beberapa mekanisme simultan dan assembly bersarang.
5. **GPS dan proses**. Tersedia H7, h6, g6 dan kontrol kerataan pada silinder sederhana. Tersisa datum fungsional, zona lain ISO 286, kontrol geometrik lain, tekstur permukaan dan ulir terverifikasi. Semua keputusan fungsional memerlukan masukan engineer.
6. **Sheet metal dan pertukaran**. Bend allowance terkalibrasi, flat pattern DXF 1:1, uji lintas kernel dan validasi proses sebelum integrasi manufaktur.

# RekaCAD 0.3.0a1

Implementasi lanjutan EX-01 dan sebagian EX-03 tersedia sebagai alpha terpisah dari penerimaan beta. Mendukung poros, bushing, operasi parametrik umum, proyeksi HLR, A3/A4, sudut I/III, impor STEP dan irisan viewer. Lihat [panduan](docs/workshop.md). EX-02 profil potong manufaktur dan MCP Apps belum tersedia. Audit standar, uji pilot dan rilis publik tetap terbuka.

# RekaCAD 0.2.0a1 • pelaksanaan PRD 1.1

Status 13 Desember 2026. Selesai lokal berarti fungsi yang disebutkan diuji pada Linux. Penerimaan beta masih terbuka.

| Urutan | Pekerjaan | Status dan bukti |
|---|---|---|
| 01 | Isolasi Python, kunci dependensi, doctor | Selesai lokal. requirements.lock dan docs/doctor.json |
| 02 | CAD-01, skema dua keluarga dan validasi | Selesai lokal untuk mm, flange bertingkat dan pelat simetris. 23 kasus negatif di tests/test_engine.py |
| 03 | CAD-02, solid, STEP dan ukur ulang | Selesai lokal. 30 variasi dan 3 contoh dibuka di FreeCAD. docs/freecad.json |
| 04 | VIS-01, GLB dan preview offline | Selesai lokal. Chrome desktop dan viewport ponsel, kontrol kamera, uji skala |
| 05 | DRW-01/02, PDF A4 sudut pertama | Templat dua keluarga tersedia. Potongan flange divalidasi terhadap irisan solid. Perlu acuan dosen, uji cetak dan validasi tabrakan anotasi lebih luas |
| 06 | DXF-01, model space dan layout | Ekspor dan audit tersedia. Satu contoh diperiksa di LibreOffice Draw. Perlu pengujian seluruh gambar di aplikasi drafting lain |
| 07 | REV-01 dan QA-01, revisi dan integritas | Selesai lokal untuk patch terbatas, checksum, konflik, isolasi worker dan timeout. docs/revisions.json |
| 08 | SK-01 sampai SK-05 | Tersedia transkripsi host, validasi JPG/PNG lokal, rekonsiliasi dasar, konfirmasi interaktif dan bukti. Uji memakai data sintetis. Koreksi perspektif dan rekonsiliasi visual lintas tampak belum otomatis |
| 09 | AGT-01, CLI, MCP, plugin | Enam tool diuji dengan SDK stdio. Plugin Antigravity dipasang dan dihapus di profil sementara. Uji percakapan tiga host masih terbuka |
| 10 | Bangun wheel dan uji instalasi | Selesai lokal. docs/clean-install.jsonl dan docs/benchmark.json. Belum diuji di Windows |
| 11 | SK-06, interoperabilitas dan pilot | Terbuka. Perlu 60 sketsa berizin, enam pembuat, CAD kedua, tiga klien dan dua pemeriksa. Lembar penilaian kosong di docs/pilot.csv |
| 12 | Rilis beta | Ditahan sampai gerbang P0 lulus, audit lisensi native, uji rollback, persetujuan pemilik dan peninjauan Marketplace |
| 13 | EX-01 dan EX-02 | Sesudah P0. A3, sudut ketiga, bushing, poros bertingkat, DXF profil datar |
| 14 | EX-03 | Sesudah P1. Operasi custom terbatas, potongan interaktif dan MCP Apps |

## Keputusan pilot

Periksa 30 paket pada ukuran aktual dan catat setiap kegagalan, termasuk kasus yang ditolak. Target minimal 27 diterima pada pemeriksaan pertama dengan nol kesalahan kritis. Ikuti protokol pembagian sketsa di docs/sketch.md dan gerbang rilis di PRD bagian 10. Demo portofolio 90 detik dengan lembar yang telah disetujui masih menunggu pemeriksaan manusia.
