# RekaCAD
## Parametric CAD & Engineering Drawings for AI Agents

PRD 1.1 · 13 Desember 2026 · Usulan produk untuk Johan Paska, Informatika Industri POLMAN  
**RekaCAD adalah toolkit lokal untuk AI agent.** Pengguna bekerja langsung di Antigravity, Claude Code, Codex atau host lain yang mendukung MCP atau perintah terminal. Agent menerima instruksi teks atau foto sketsa, mengklarifikasi ukuran dan memanggil fungsi CAD. Pengguna mendapat model 3D yang dapat diputar, file STEP dan gambar teknik yang bisa diperiksa. Viewer HTML hanya artefak lokal. Tidak diperlukan portal, akun RekaCAD atau langganan model tambahan.

**Status** · Dokumen kebutuhan dan prototipe terpisah. Demo geometri dan validator plugin sudah diuji. Alur lengkap dari foto ke gambar teknik adalah target implementasi.

[Spesifikasi sketsa dan uji vision](docs/sketch.md) · [Instruksi skill](plugin/skills/rekacad/SKILL.md) · [Contoh data setelah klarifikasi](examples/sketch/confirmed.json)

![Contoh RC-001 yang dihasilkan dari CadQuery](examples/flange/model.png)

[Buka model interaktif](examples/flange/preview.html) · [STEP](examples/flange/RC-001.step) · [GLB](examples/flange/RC-001.glb) · [Kode percobaan](examples/flange/demo.py) · [Hasil ukur](examples/flange/result.json)

## 1. Peluang dan batas produk

RekaCAD menggabungkan kata “reka” dan Computer-Aided Design. Nama dipilih oleh pemilik proyek. Periksa merek dan ketersediaan nama package sebelum distribusi publik.

Mahasiswa, drafter dan teknisi sering memperbarui ukuran komponen serupa. Perubahan kecil dapat meninggalkan dimensi lama di PDF, posisi lubang berbeda di DXF, atau model dari revisi sebelumnya. RekaCAD membuat satu spesifikasi parametrik yang bisa dibaca manusia, lalu menghasilkan satu paket revisi yang konsisten. AI menerjemahkan percakapan menjadi usulan parameter. Mesin lokal menghitung geometri dan membuktikan apa yang berhasil diperiksa.

**Ukuran keberhasilan utama** adalah proporsi paket yang disetujui drafter pada pemeriksaan pertama tanpa memperbaiki dimensi secara manual. Target pilot minimal 27 dari 30 paket dengan nol kesalahan kritis. Simpan semua kasus gagal dalam penyebut. Uji angka ini sebelum menggunakannya dalam CV.

| Pengguna | Pekerjaan yang ingin diselesaikan | Bukti keberhasilan |
|---|---|---|
| Mahasiswa POLMAN | Melihat hubungan antara ukuran, model dan proyeksi | Bisa memutar model dan mencocokkan setiap ukuran dengan gambar |
| Drafter jig dan fixture | Mengubah pola lubang tanpa menggambar ulang | Perubahan terlokalisasi, semua berkas membawa revisi yang sama |
| Pemeriksa engineering | Menentukan apakah gambar cukup jelas untuk ditinjau | Bisa melacak sumber dimensi, isu terbuka dan hasil ukur |
| Pengembang agent | Memanggil CAD dari beberapa klien | Kontrak JSON dan kode galat sama melalui CLI dan MCP |

**Cakupan awal** meliputi flange latihan generik tanpa rating tekanan dan pelat pemasangan persegi panjang, satu solid per desain. Satuan input eksplisit, penyimpanan internal mm, derajat dan kg/m³. Bahasa percakapan Indonesia dan Inggris ditangani oleh agent. Proses CAD setelah instalasi dapat berjalan offline.

**Ditunda** sampai ada bukti kebutuhan pengguna — arbitrary STEP ke gambar berdimensi penuh, impor foto tanpa konfirmasi, assembly, ulir kompleks, GD&T otomatis, file native SLDPRT, CAM/G-code, FEA, sertifikasi tekanan, desain keselamatan kritis dan portal akun. STEP membawa geometri pertukaran. Riwayat fitur parametrik tetap berada di file desain.

## 2. Bukti kelayakan dan keputusan teknis

Percobaan lokal RC-001 pada Linux, Python 3.14 dan CadQuery 2.8.0 membuat flange bertingkat berdiameter luar 150 mm, dasar 16 mm, hub Ø80 setinggi 12 mm, lubang tengah Ø50 dan 6 lubang tembus Ø12 pada PCD Ø114. Tinggi total 28 mm. Ini spesimen geometri, tanpa klaim kesesuaian standar flange atau fungsi sambungan.

| Uji yang dijalankan | Hasil |
|---|---|
| Impor ulang STEP dengan kernel yang sama | 1 solid valid, bounding box 150 × 150 × 28 mm |
| Bandingkan dengan rumus silinder dikurangi lubang | 277.226,702 mm³, selisih absolut kurang dari 0,001 mm³ |
| Permukaan silinder pada radius 57 mm | 6 permukaan dengan luas sesuai lubang Ø12 tembus dasar |
| Estimasi massa dengan asumsi 2.700 kg/m³ | 0,7485 kg. Densitas aktual perlu konfirmasi |
| Mesh dan tampilan | STL tertutup, GLB dalam meter, HTML interaktif dilihat di Chrome |
| Antigravity CLI 1.5.15 | [Validasi ketat](docs/plugin-validation.txt) lulus untuk 1 skill dan 0 MCP server |

Reproduksi dari folder examples/flange dengan Python 3.14 di Linux menggunakan virtual environment terpisah, instal requirements-demo.txt lalu jalankan python demo.py. Script menulis ulang contoh RC-001 dan preview.html. Paket demo memakai Plotly untuk melihat mesh secara offline. Daftar versi berasal dari lingkungan percobaan. Uji lintas platform terpisah masih diperlukan.

**Belum terbukti** — gambar kerja 2D, pemeriksaan di aplikasi CAD kedua, revisi otomatis, server MCP, instalasi klien dan listing publik. Contoh plugin memandu peninjauan sketsa dan spesifikasi. Tidak ada koneksi dari skill ke demo.py.

## 3. Repo yang layak dijadikan fondasi

| Repo dan lisensi indikatif | Keputusan | Alasan dan risiko |
|---|---|---|
| [CadQuery/cadquery](https://github.com/CadQuery/cadquery) · Apache-2.0 menurut LICENSE | Gunakan sebagai API pemodelan utama | Operasi workplane, boolean, pola dan STEP terbukti pada RC-001. Hindari seleksi muka berdasarkan indeks yang mudah berubah |
| [CadQuery/OCP](https://github.com/CadQuery/OCP) · Apache-2.0 untuk binding | Akses terbatas lewat modul kernel | Menjembatani Open CASCADE untuk validasi B-Rep, properti massa dan hidden line removal. Pin bersama CadQuery. Lisensi OCCT harus ditinjau terpisah |
| [build123d/build123d](https://github.com/build123d/build123d) · Apache-2.0 | Alternatif jika proyeksi menjadi hambatan | Bandingkan project_to_viewport dan pembuatan gambar pada sampel yang sama. Hindari merawat dua pembangun solid pada MVP |
| [mozman/ezdxf](https://github.com/mozman/ezdxf) · MIT | Penulis dan pembaca ulang DXF | Kendalikan layer, dimstyle, unit dan entitas. Pemeriksaan di pembaca lain tetap diperlukan |
| [FreeCAD/FreeCAD](https://github.com/FreeCAD/FreeCAD/tree/main/src/Mod/TechDraw) · LGPL-2.1 | Rujukan TechDraw dan aplikasi verifikasi | Gunakan untuk membandingkan proyeksi dan impor. FreeCAD juga memakai OCCT sehingga periksa di CAD berkernel lain bila tersedia |
| [modelcontextprotocol/python-sdk](https://github.com/modelcontextprotocol/python-sdk) · MIT | Adapter MCP stdio | Satu proses lokal per klien, kontrak tipe dan pengujian capability. Kunci versi stabil |
| [google/model-viewer](https://github.com/google/model-viewer) · Apache-2.0 | Kandidat viewer GLB versi rilis | Orbit dan zoom tanpa membangun editor. Bundel aset lokal dan uji pembatasan file browser |
| [rishigundakaram/cadquery-mcp-server](https://github.com/rishigundakaram/cadquery-mcp-server) | Referensi pengalaman tool | README menyebut generator masih stub saat diperiksa. Pelajari kontrak verifikasi. Jangan bergantung pada fitur itu |

**Keputusan** — gunakan CadQuery + OCP, ezdxf, renderer PDF vektor seperti ReportLab, Pydantic, CLI Typer dan SDK MCP resmi. Uji kecil sebelum mengunci renderer PDF untuk memastikan ukuran fisik, simbol Ø, garis sumbu, font tertanam dan pemotongan halaman. Simpan daftar dependency, versi dan lisensi termasuk pustaka native dalam SBOM. Rekomendasi lisensi kode sendiri Apache-2.0, putuskan setelah audit distribusi binary. Rujukan [lisensi OCCT](https://dev.opencascade.org/resources/licensing).

## 4. Alur pengguna

### 4.1 Dari sketsa tangan ke model 3D

Prioritas P0 untuk beta. Pengguna memotret gambar tangan dan melampirkannya di host yang mendukung vision. Agent mencatat tulisan asli, arah panah, fitur dan satuan. RekaCAD memeriksa kelengkapan data dan hubungan antarukuran. Nilai yang meragukan tetap kosong sampai pengguna mengonfirmasinya. Contoh angka PCD “11?” harus memicu pertanyaan. Model dilarang mengambil keputusan hanya dari proporsi foto. Untuk sketsa konsep tanpa angka, agent boleh mengusulkan dimensi dengan label usulan untuk disetujui pengguna.

Setelah tabel ukuran disetujui, mesin membangun solid dan menghasilkan preview. Pengguna membandingkan sketsa, tabel dan tampilan 3D sebelum meminta PDF dan DXF. Jika foto tidak dapat dibaca host, minta tabel ukuran melalui chat. Dokumen [SK-01 sampai SK-06](docs/sketch.md) merupakan bagian normatif PRD dan merinci penanganan foto, data contoh, verifikasi serta evaluasi 60 sketsa.

### 4.2 Dari instruksi teks dan revisi

1. Pengguna meminta flange latihan seperti RC-001. Agent membaca skema jenis komponen dan meminta ukuran yang belum tersedia. Jika pengguna menulis “M12”, tanyakan lubang ulir atau clearance dan acuan yang diinginkan. Jangan mengubahnya otomatis menjadi Ø12.
2. Agent menampilkan ukuran, satuan, asumsi dan orientasi. Contoh yang lengkap dapat langsung dibangun sebagai draf. Bila informasi kritis kurang, kembalikan daftar pertanyaan sekaligus.
3. Core memeriksa spesifikasi, membangun satu solid, mengukur kembali geometri, lalu menghasilkan STEP dan preview. Pengguna dapat memutar, memperbesar dan kembali ke arah standar.
4. Mesin gambar menyusun proyeksi dan dimensi dari fitur. Jika gambar tidak muat, coba skala berikutnya, lalu lembar A3 bila diizinkan. Laporkan kegagalan jika tetap bertabrakan.
5. Pengguna meminta “ubah PCD 114 ke 120, lainnya tetap”. Tampilkan enam pusat yang bergeser dari radius 57 menjadi 60 mm, sisa tepi luar dari 12 menjadi 9 mm dan massa yang seharusnya tetap sama. Tampilkan peringatan sesuai profil proses.
6. Pemeriksa membandingkan revisi A dan B. Hanya pemeriksa manusia yang dapat menandai persetujuan atas hash paket tertentu. Perubahan apa pun membatalkan status persetujuan sebelumnya pada versi baru.

## 5. Arsitektur dan kontrak

~~~mermaid
flowchart TD
  T[Instruksi teks] --> A[Agent dan skill]
  S[Foto sketsa] --> V[Vision di host]
  V --> A
  A --> B[MCP stdio atau CLI]
  B --> C[Skema dan aturan desain]
  C --> Q{Ukuran siap digunakan?}
  Q -->|Belum| U[Klarifikasi pengguna]
  U --> A
  Q -->|Ya| D[Worker CAD terisolasi]
  D --> E[Solid B-Rep dan peta fitur]
  E --> F[STEP dan pemeriksaan ulang]
  E --> G[Proyeksi dan tata letak dimensi]
  E --> H[Mesh GLB dan preview]
  G --> I[PDF dan DXF]
  I --> J[Audit revisi dan manifest]
  F --> J
  H --> J
~~~

Satu library Python menerima input tervalidasi. CLI dan MCP memanggil fungsi yang sama. Skill hanya menyimpan petunjuk tentang kapan bertanya dan cara membaca hasil. Setiap operasi CAD berjalan di subprocess dengan batas waktu. Proses induk menangani kegagalan native dan membersihkan output sementara. Di awal, antrekan lokal cukup satu pekerjaan aktif.

**Contoh kontrak desain yang diusulkan**

~~~json
{
  "schema_version": "1.0",
  "part_id": "RC-001",
  "revision": "A",
  "family": "hub_flange",
  "units": "mm",
  "base": {"diameter": 150, "thickness": 16},
  "hub": {"diameter": 80, "height": 12},
  "bore": {"diameter": 50, "through": true},
  "pattern": {"id": "H1", "count": 6, "pcd": 114, "diameter": 12, "start_deg": 0, "through": true, "spacing": "equal"},
  "material": {"density_kg_m3": 2700, "source": "assumption"},
  "sheet": {"size": "A4", "projection": "first_angle", "scale": "auto"}
}
~~~

Titik nol terletak di pusat permukaan bawah. Sumbu +Z menuju hub, sudut nol di +X, bertambah berlawanan arah jarum jam dilihat dari +Z. Untuk pelat, titik nol pada sudut kiri bawah nominal sebelum fillet. Simpan peta ID semantik seperti H1 dan BORE ke sumbu, bidang dan kurva hasil. Cocokkan bentuk berdasarkan tipe, arah dan lokasi dengan toleransi numerik. Jika beberapa kandidat cocok, hentikan anotasi terkait.

| Tool yang direncanakan | Masukan | Hasil |
|---|---|---|
| describe_part | family | JSON Schema, contoh, satuan, fitur didukung |
| review_spec | family, observations, source_kind | daftar konflik, field kosong, tabel usulan dan hash |
| build_part | spec, request_id, confirmation_ref bila dari gambar | part_id, revisi, hash, hasil ukur dan preview |
| revise_part | part_id, base_hash, patch | perubahan tervalidasi, revisi baru atau konflik |
| inspect_part | part_id, hash, profile | daftar pemeriksaan, nilai aktual, batas dan severity |
| export_package | part_id, hash, formats, sheet | path relatif, checksum, status per format dan laporan |

**Aturan integrasi** · Host mengakses tools/list saat memulai sesi. Jika tool tidak tersedia, gunakan perintah CLI ekuivalen hanya bila instalasi terdeteksi. Host tanpa keduanya hanya bisa menyusun spesifikasi. Pada review_spec dengan source_kind sketch, ambiguitas menghasilkan INPUT_REQUIRED, kemudian AWAITING_CONFIRMATION setelah semua nilai terisi. build_part harus memeriksa referensi konfirmasi terhadap hash spesifikasi dan sumber. Tolak hash kedaluwarsa dengan CONFIRMATION_REQUIRED. Jangan percaya flag persetujuan buatan model. Antarmuka lokal untuk konfirmasi menampilkan nilai final dan merekam tindakan pengguna sebelum menerbitkan referensi sekali pakai. Uji pemanggilan berulang dengan request_id yang sama sebelum mengonsumsi referensi baru.

**Keluaran paket** · Setiap folder revisi memuat design.json, evidence.json, model.step, model.glb, preview.html, drawing.pdf, drawing.dxf, inspection.json dan manifest.json sesuai format yang diminta. STL opsional. Evidence menyimpan asal dan koreksi parameter. Simpan hash manifest secara terpisah agar manifest tidak perlu memuat hash dirinya sendiri.

Contoh revisi hanya mengizinkan JSON Patch replace pada jalur parameter yang didaftarkan. Tolak perubahan ID, hash, status persetujuan atau jalur berkas. Permintaan berulang dengan request_id dan input identik mengembalikan hasil lama. Hash dihitung dari spesifikasi kanonik, versi engine dan profil gambar. Catat hash konten setiap berkas terpisah karena timestamp ekspor dapat berubah.

Balasan normal berisi status, ringkasan dimensi, daftar isu dan path. Hindari mengirim isi STEP atau mesh ke model. Tulis log ke stderr. CLI menggunakan JSON pada stdout. Tool MCP mengembalikan structured content serta ringkasan teks. Batasi maksimal satu percobaan ulang dengan koreksi yang eksplisit. Tidak boleh diam-diam memperkecil fillet atau mengubah toleransi.

| Kode | Tindakan |
|---|---|
| INPUT_REQUIRED | Kumpulkan field yang belum jelas dan tanyakan kepada pengguna |
| FEATURE_COLLISION | Kembalikan ID fitur, jarak dan kondisi pelanggaran |
| INVALID_SOLID / WORKER_TIMEOUT | Simpan diagnostik lokal, jangan publikasikan paket parsial |
| ANNOTATION_AMBIGUOUS / SHEET_OVERFLOW | Izinkan model draf, blokir status gambar lengkap |
| REVISION_CONFLICT | Tampilkan beda terhadap versi terbaru dan minta rekonsiliasi |
| EXPORT_MISMATCH | Karantina ekspor gagal dan pertahankan revisi terakhir yang valid |

## 6. Persyaratan fungsional dan kriteria penerimaan

| ID | Prioritas | Perilaku wajib dan cara membuktikan |
|---|---|---|
| SK-01–06 | P0 | Foto melalui host vision, asal ukuran, konfirmasi berbasis hash, uji anotasi ambigu serta fallback teks. Wajib lolos gerbang di dokumen sketsa |
| CAD-01 | P0 | Flange bertingkat dan pelat empat lubang dengan radius sudut. Terima parameter eksplisit. Cek positif, finite, rentang, pola dan tabrakan |
| CAD-02 | P0 | Ekspor STEP lalu baca kembali. Satu solid valid, volume positif dan cocok dengan rumus, ukuran fitur sesuai desain |
| VIS-01 | P0 | Preview GLB dapat diputar dan diperbesar, tombol reset serta tampak depan, atas dan samping. Periksa skala mm ke meter dengan bounding box |
| DRW-01 | P0 | Buat lembar PDF vektor A4 proyeksi sudut pertama, etiket, simbol proyeksi, center mark, garis tampak dan tersembunyi. Cocokkan dengan lembar acuan |
| DRW-02 | P0 | Flange memakai tampak aksial dan potongan melalui sumbu. Pelat menampilkan dua offset pusat, ketebalan dan radius. Setiap fitur wajib punya anotasi unik |
| DXF-01 | P0 | DXF gambar berlayer, model space mm 1:1, layout terpisah. Periksa unit, lingkaran, text style, dimensi dan audit pembacaan ulang |
| REV-01 | P0 | Patch membuat folder revisi baru secara atomik. Uji kegagalan di tengah ekspor dan dua perubahan bersamaan |
| QA-01 | P0 | Setiap paket memuat spesifikasi, laporan, manifest, versi kernel, checksum dan status DRAFT. Tutup ekspor lengkap jika pemeriksaan kritis gagal |
| AGT-01 | P0 | Skenario buat, revisi dan ekspor melalui CLI dan MCP memberikan hasil geometri setara pada klien yang diuji |
| EX-01 | P1 | A3, proyeksi sudut ketiga, bushing dan poros bertingkat sesudah uji penerimaan P0 |
| EX-02 | P1 | DXF khusus profil datar 1:1 tanpa etiket atau anotasi. Hanya untuk fitur yang dapat direpresentasikan dalam satu kontur potong dan lubang tembus |
| EX-03 | P2 | Operasi custom terbatas, penampang interaktif dan viewer MCP Apps |

## 7. Mutu gambar teknik dan kesiapan industri

**Profil gambar** memuat satuan, proyeksi, orientasi, kertas, skala yang diizinkan, garis, tinggi huruf, presisi, simbol, font dan etiket. Profil kampus dan perusahaan disimpan terpisah. Gunakan contoh yang diizinkan pemiliknya. Informasi material, toleransi, perlakuan panas dan kekasaran yang tidak diberikan ditandai belum ditentukan. Blokir persetujuan jika wajib menurut profil.

| Acuan yang perlu dipelajari | Implementasi dan pemeriksaan |
|---|---|
| ISO 128, ISO 5456-2 | Jenis garis, arah pandang, potongan. Pada sudut pertama, tampak atas di bawah tampak depan dan tampak kanan di kiri. Cocokkan simbol dengan tata letak |
| ISO 129-1 | Penyajian ukuran, pemimpin dan panah. Baca nominal dari geometri 3D, jangan dari panjang pada kertas |
| ISO 5455 dan ISO 5457 | Skala dan lembar. Uji cetak ukuran aktual, cek margin, garis ukur dan tinggi teks |
| ISO 7200 | Pemetaan kolom identitas, nomor gambar, status, pembuat, pemeriksa dan revisi |
| ISO 10303 | Pertukaran STEP. Catat skema aktual dari header. Jangan mengklaim AP242 atau PMI tanpa pengujian ekspor yang sesuai |
| ISO 1101 dan ISO 5459 | Acuan lanjutan GD&T dan datum jika ditambahkan. Penetapan datum fungsional memerlukan keputusan engineer |

Periksa bagian, edisi, status dan adopsi SNI yang berlaku melalui [katalog ISO](https://www.iso.org/standards.html) dan dokumen berlisensi institusi. Tabel ini adalah rencana penelusuran persyaratan. Klaim kepatuhan memerlukan pemetaan klausul, bukti uji dan tinjauan pemegang otoritas gambar.

**Algoritme gambar** — pilih arah yang mengungkap fitur utama, jalankan proyeksi paralel dengan HLR, pertahankan busur dan garis analitik. Hitung potongan dari irisan solid pada bidang melalui sumbu. Arsir hanya material. Tempatkan dimensi dari peta fitur, sisihkan area teks dan etiket, hitung perpotongan, lalu ulangi tata letak pada kandidat skala lain. PDF dan DXF berasal dari satu representasi vektor. Teks dimensi tetap bernilai nominal pada skala 1:2. Tandai gambar isometrik sebagai ilustrasi.

**Daftar periksa RC-001** — Ø150, Ø80, Ø50 tembus, dasar 16, tinggi total 28, 6 × Ø12 tembus terbagi merata di PCD Ø114. Jika 12 ditampilkan sebagai tinggi hub tambahan, jadikan ukuran referensi agar tidak membentuk rantai tertutup. Posisi sudut perlu dimensi hanya bila ada acuan orientasi fungsional. Untuk potongan A–A, garis potong melewati dua lubang berseberangan. Periksa kedua lubang kosong dari arsiran.

**Pemeriksaan geometri** — untuk radius pola r, diameter lubang d dan jumlah n ≥ 2, jarak antarpusat terdekat adalah 2r sin(π/n). Kurangi d untuk jarak bebas. Sisa tepi luar adalah (D − PCD − d)/2 dan sisa ke hub adalah (PCD − d − D_hub)/2. Pada RC-001 hasilnya 45, 12 dan 11 mm. Nilai nol atau negatif gagal pada keluarga ini. Ambang jarak bebas proses hanya menghasilkan peringatan sesuai profil yang disetujui. Pada pelat berfillet, hitung jarak ke kontur aktual. Jangan menyimpulkan kekuatan komponen dari volume dan jarak bebas.

## 8. Operasi, privasi dan distribusi

- Jalankan proses lokal dengan stdio dan akses terbatas ke folder proyek yang dipilih. Tolak jalur absolut dari input, traversal, symlink keluar dan perintah Python atau shell dari model. Pakai skema tertutup dengan batas jumlah fitur, panjang teks dan nilai numerik.
- Terapkan batas awal 60 detik per operasi dan memori worker 2 GB yang diukur pada platform target. Implementasikan pembatasan sesuai OS. Nonaktifkan unduhan saat membangun model. Render teks pengguna sebagai teks biasa.
- Simpan sementara di direktori unik lalu rename setelah validasi. Jangan menimpa revisi. Hapus temp saat gagal. Berikan manifest, log tanpa isi desain sensitif dan opsi penghapusan manual.
- Engine lokal tidak mengirim desain ke internet. Agent cloud masih dapat menerima prompt dan hasil tool. Sediakan mode ringkasan minimum dan dokumentasikan batas privasi. Telemetri eksternal mati secara bawaan.
- Uji pada Windows 11 x64 dan Linux x64 dengan satu versi Python yang tersedia wheel lengkap. Catat ukuran unduhan, waktu instalasi dan penggunaan RAM. Tambahkan macOS setelah tersedia pengujian. Sediakan perintah doctor untuk memeriksa dependency dan direktori tulis.
- Rilis versi terkunci, checksum dan catatan perubahan. Uji instalasi bersih dan rollback ke versi sebelumnya. Tanda tangan paket bila infrastruktur tersedia.

## 9. Antigravity Marketplace dan klien lain

| Host target | Antarmuka utama | Verifikasi wajib sebelum klaim dukungan |
|---|---|---|
| Antigravity | Plugin berisi skill dan konfigurasi MCP lokal | Pasang dari direktori, uji lampiran di host yang mendukung, konfirmasi, daftar tool dan hapus plugin |
| Claude Code | Server stdio proyek dan petunjuk skill opsional | Uji pemanggilan tool, izin folder, revisi dan input gambar bila tersedia |
| Codex | Server stdio dan skill opsional | Uji jalur dengan spasi, gambar atau tabel, penolakan akses dan pemeriksaan hasil |
| Klien lain | MCP standar atau CLI JSON | Penemuan tool, galat terstruktur, demonstrasi alur teks tanpa vision |

Perintah peluncuran yang direncanakan adalah `rekacad mcp`. Host menjalankan executable lokal dan menggunakan stdio. Instalasi plugin tidak boleh mengunduh engine diam-diam. Bila executable tidak ditemukan, berikan petunjuk instalasi versi teruji. Versi prototipe saat ini hanya menyertakan skill.


**Kesimpulan per 13 Desember 2026** — Google menyediakan jalur partner melalui formulir dan peninjauan. Pemasangan dari GitHub memungkinkan pilot berjalan sambil menunggu kurasi. Dokumentasi yang ditinjau tidak menetapkan biaya, SLA, atau jaminan kelayakan pengembang individu. Halaman pertama formulir meminta email. Pertanyaan lanjutan belum diverifikasi.

1. Rilis core sebagai paket Python berversi setelah nama dan dukungan wheel terkonfirmasi. Buktikan instalasi dan jalankan satu model contoh dari CLI.
2. Tambahkan server stdio ke mcp_config.json dengan perintah yang menunjuk versi terkunci. Pastikan PATH pada aplikasi desktop benar dan dokumentasikan instalasi offline. Hindari server OAuth untuk MVP lokal.
3. Sediakan plugin.json, README.md, logo lokal persegi, author, version, description, displayName, name, suggestedPrompts, skill, panduan uninstall, batas penggunaan dan contoh hasil. Hindari menyimpan rahasia di manifest.
4. Jalankan agy plugin validate --strict ./plugin. Kemudian uji di profil bersih dengan agy plugin install ./plugin. Cek daftar tool, izin, membuat file, revisi dan uninstall. Contoh saat ini baru melewati tahap validasi.
5. Siapkan sebuah repo distribusi dengan plugin di root. Format instalasi yang didokumentasikan adalah agy plugin install https://github.com/OWNER/REPO. Jangan mengiklankan URL sebelum repo tersedia.
6. Setelah uji beta, kirim [Antigravity Plugin Interest Form](https://forms.gle/2EX5RFYPoJe1UgxR9) oleh pemilik proyek. Sertakan tautan rilis, demo singkat, dukungan dan kebijakan data bila diminta. Tunggu konfirmasi sebelum memakai badge atau deep link Marketplace.
7. Setelah diterima dan ID dikonfirmasi, bentuk instalasi katalog partner adalah agy plugin install rekacad@antigravity-plugins-partners. Ini target masa depan.

Panduan resmi [Build plugins](https://antigravity.google/docs/build-plugins/) · [Instalasi](https://antigravity.google/docs/plugins/) · [Marketplace](https://antigravity.google/docs/marketplace/) · [MCP](https://antigravity.google/docs/mcp/).

**Kompatibilitas** — untuk [Claude Code](https://code.claude.com/docs/en/mcp) dan [Codex](https://developers.openai.com/codex/mcp/), prioritaskan konfigurasi server MCP lokal bawaan masing-masing. Sediakan contoh client-specific yang diuji pada versi tercatat. Klien yang hanya dapat menjalankan terminal memakai CLI. Model tanpa host yang dapat memanggil tool tidak dapat menjalankan CAD secara mandiri.

## 10. Uji penerimaan dan rencana rilis

| Area | Gerbang rilis yang diusulkan |
|---|---|
| Geometri | 30 desain valid, 15 per keluarga, dan 20 input cacat. Semua kasus valid menghasilkan satu solid. Semua kasus cacat ditolak dengan alasan yang tepat |
| Pertukaran | Ukuran linear setelah impor STEP berbeda maksimal 0,01 mm dan volume relatif maksimal 0,01% terhadap acuan. Ini ambang uji software, bukan toleransi pemesinan |
| Drawing | 30 PDF dan DXF diperiksa pada ukuran sebenarnya. Nol salah nilai, proyeksi terbalik, ukuran wajib hilang, tumpang tindih teks atau blok terpotong |
| Revisi | 10 rangkaian revisi berulang, termasuk PCD 114 ke 120, perubahan ketebalan dan konflik versi. Tidak ada file lama tertimpa |
| Interoperabilitas | Buka semua STEP di FreeCAD dan minimal 5 sampel di CAD kedua yang tersedia di kampus. Catat versi dan hasil pengukuran. Uji DXF pada pembaca lain |
| Vision | Jalankan SK-06 secara independen untuk setiap pasangan host dan model yang mendukung gambar. Simpan contoh gagal dan hasil koreksi |
| Agent | 10 prompt tetap per klien di Antigravity, Claude Code dan Codex. Target 9 dari 10 alur selesai per klien dan nol ukuran kritis dikarang |
| Kinerja | Pada laptop acuan 4 core, RAM 16 GB, target p95 build hangat di bawah 5 detik dan paket lengkap di bawah 15 detik dari 30 pengulangan. Laporkan cold start terpisah |
| Keamanan | Uji timeout, input tak terbatas, jalur keluar, crash native dan file terkunci. Tidak ada perubahan di luar direktori output |
| Pilot | Dua pemeriksa, setidaknya satu drafter atau dosen gambar teknik. Simpan checklist per revisi. Bila ada kesalahan kritis, tahan rilis dan tambah kasus regresi |

Contoh negatif wajib — diameter lubang nol, satuan hilang, PCD memotong hub, radius pelat terlalu besar, teks etiket panjang, gambar terlalu padat, JSON Patch ke properti terlarang dan revisi lama. Tambahkan uji perubahan invarian, misalnya memperbesar ketebalan dasar tidak boleh memindahkan pusat lubang.

### Tahapan untuk satu pengembang

| Tahap | Estimasi kerja penuh | Hasil yang menentukan lanjut atau tunda |
|---|---|---|
| Eksperimen awal | 3–5 hari | Selesaikan satu potongan A–A dan PDF manual terukur dari RC-001. Tinjau bersama dosen sebelum memperluas cakupan |
| Core | 1–2 minggu | Skema, dua keluarga, validasi dan revisi, CLI serta STEP dan GLB |
| Gambar | 3–5 minggu | Tata letak, dimensi, potongan, PDF, DXF dan perbandingan lembar acuan |
| Integrasi | 1–2 minggu | MCP, plugin tipis, distribusi terkunci dan pengujian klien |
| Sketsa | 2–4 minggu | Data sketsa berizin, review_spec, dialog dan bukti konfirmasi, evaluasi vision per host |
| Pilot | 2–3 minggu | Uji lintas CAD, laporan cacat, review drafter, rilis beta dan kesiapan pengajuan |

Estimasi sekitar 10–17 minggu kerja penuh, di luar antrean Marketplace dan pengembangan untuk kebutuhan khusus perusahaan. Bila waktu terbatas, rilis demo satu keluarga dengan gambar terukur terlebih dahulu. Hambatan terbesar adalah pemilihan ukuran yang benar dan keterbacaan gambar setelah revisi.

### Definisi selesai untuk demo portofolio

Rekam satu alur 90 detik dari permintaan flange, pertanyaan ukuran yang kurang, pemutaran model, potongan, revisi PCD, pembukaan STEP di CAD lain, hingga perbandingan PDF. Lampirkan spesifikasi, hasil ukur, lembar yang sudah diperiksa, versi klien dan satu contoh kesalahan yang berhasil dicegah. Publikasikan angka yang benar-benar diukur. Hindari klaim siap produksi sebelum ada validasi sesuai proses perusahaan.
