# RekaCAD

RekaCAD mengubah spesifikasi JSON menjadi model CAD parametrik, gambar teknik dan rakitan 3D. Buat model melalui CLI atau MCP, periksa hasil ekspor STEP, lalu buka pratinjau interaktif di browser atau VS Code. Geometri diproses secara lokal dengan CadQuery dan Open CASCADE.

**0.5.0a1 · Python 3.12 · Windows x64** — Versi alfa untuk prototipe dan latihan teknik. Gambar berstatus **DRAFT** dan perlu pemeriksaan sebelum produksi. Lihat [audit gambar](docs/iso-audit.md).

[![ARUS 140, kipas aksial sembilan sudu dalam tampilan rakitan dan komponen terpisah](docs/arus-140.jpg)](samples/ARUS-140/ARUS-140.pdf)

### ARUS 140 · Contoh rakitan

Kipas aksial berukuran 140 × 140 × 42,4 mm ini memiliki 19 komponen dari 10 jenis bagian. RekaCAD membaca ulang STEP AP242 dan memeriksa 171 pasangan komponen pada posisi terpasang. Animasi rotor hanya mengilustrasikan gerak. Contoh ini belum menguji aliran udara, beban atau keamanan putaran.

[Gambar A3 dua lembar](samples/ARUS-140/ARUS-140.pdf) · [Pratinjau 3D](samples/ARUS-140/preview.html) · [STEP](samples/ARUS-140/model.step) · [BOM](samples/ARUS-140/bom.csv) · [Hasil pemeriksaan](samples/ARUS-140/inspection.json) · [Kode Python](examples/engineering/arus.py)

Untuk mencoba tanpa memasang Python, unduh berkas `preview.html` lewat **Download raw file** di GitHub atau buka salinan lokal setelah clone. Gunakan browser dengan WebGL. Seret model untuk memutar, lalu buka **Komponen** untuk memisahkan atau mengisolasi bagian.

## Mulai dalam satu proyek

Siapkan Git, [uv](https://docs.astral.sh/uv/getting-started/installation/) dan akses repositori. Instalasi pertama memerlukan internet. Jalankan perintah dari akar proyek. Gunakan jalur relatif untuk masukan JSON agar CLI dapat memeriksa batas direktori kerja.

### Windows · PowerShell

```powershell
git clone https://github.com/johanpaska/RekaCAD.git
cd RekaCAD
uv venv --python 3.12
uv pip install -r requirements.lock -e .
.\.venv\Scripts\rekacad.exe doctor
.\.venv\Scripts\rekacad.exe call build_part examples/workshop/PL-104.json
```

### Linux · Bash

```bash
git clone https://github.com/johanpaska/RekaCAD.git
cd RekaCAD
uv venv --python 3.12
uv pip install -r requirements.lock -e .
source .venv/bin/activate
rekacad doctor
rekacad call build_part examples/workshop/PL-104.json
```

`doctor` seharusnya menghasilkan `OK`. Contoh PL-104 menghasilkan `DRAFT` dengan ukuran 160 × 96 × 22 mm. Buka `output/PL-104/Rev-A/preview.html`. Di folder yang sama tersedia STEP, GLB, STL, 3MF, PDF, DXF, spesifikasi, hasil inspeksi dan checksum.

[![Pelat jig dengan penampang A-A](docs/audit/PL-104.png)](samples/PL-104/Rev-A/drawing.pdf)

Untuk membuat varian, salin [spesifikasi PL-104](examples/workshop/PL-104.json), ganti `spec.part_id` dan `request_id`, lalu jalankan `call build_part` pada salinan tersebut. Gunakan `revise_part` dengan `base_hash` untuk mengubah desain yang sudah ada. Git mengabaikan `output/`. Simpan paket revisi jika ingin memindahkan pekerjaan.

## Contoh yang bisa dijalankan

Gunakan lingkungan virtual dari langkah instalasi. Di Linux, ganti `.venv\Scripts\` dengan `.venv/bin/`.

| Contoh | Perintah PowerShell | Hasil |
|---|---|---|
| Impeler | `.venv\Scripts\rekacad call build_part examples/advanced/IM-201.json` | Loft berputar dengan pola sudu |
| Pipa transfer | `.venv\Scripts\rekacad call build_part examples/advanced/TB-202.json` | Sweep dengan radius tekuk |
| Rumah sensor | `.venv\Scripts\rekacad call build_part examples/advanced/HS-203.json` | Shell dan sudut draft |
| Rotor | `.venv\Scripts\python examples/advanced/rotor.py` | Rakitan empat komponen, BOM dan pemeriksaan celah |
| ARUS 140 | `.venv\Scripts\python examples/engineering/arus.py` | Rakitan dan pratinjau di `output/ARUS-140/` |
| Lengan putar | `.venv\Scripts\python examples/engineering/motion.py` | Mate dan pemeriksaan lintasan di `output/SWING-403/Rev-A/` |
| Selongsong | `.venv\Scripts\rekacad call build_part examples/engineering/sleeve.json` | Gambar A3 dengan H7, g6 dan kerataan |
| Impor STEP | `.venv\Scripts\rekacad import-step examples/flange/RC-001.step IMP-109 --third-angle` | Pemeriksaan geometri dan proyeksi sudut ketiga |

ARUS 140 adalah demonstrasi Python mandiri. Skrip membangun ulang isi folder contoh tanpa membuat revisi. Simpan modifikasi di tempat terpisah. Gambar A3 yang disertakan merupakan dokumen pendamping. Skrip menghasilkan model, tabel komponen dan pratinjau, tanpa membuat ulang kedua lembar A3 tersebut.

![Impeler, pipa transfer dan rumah sensor](docs/advanced.png)

## Kemampuan dan batas validasi

- **Komponen parametrik.** Satu solid per komponen. Gunakan ekstrusi, putar, loft, sweep, lubang berpola, slot, fillet, chamfer, shell dan draft. Lihat [panduan fitur](docs/workshop.md) dan [pemodelan lanjut](docs/advanced.md).
- **Rakitan.** Pasang 2–24 komponen berdasarkan hash revisi, periksa interferensi dan ekspor BOM. Mate menyelaraskan pasangan muka datar yang unik. Siklus dan subrakitan belum didukung. Lihat [panduan rakitan](docs/assembly.md).
- **Gerak.** Satu kelompok kaku dapat berputar dan bergeser. Pemeriksa membagi lintasan untuk memperkirakan batas bawah celah. `MOTION_CONFLICT` menunjukkan pelanggaran terukur. `MOTION_UNRESOLVED` berarti lintasan belum terbukti aman. Keduanya menghentikan publikasi.
- **Gambar.** PDF dan DXF mendukung A3/A4, proyeksi sudut pertama atau ketiga dan penampang. Untuk selongsong sederhana tersedia toleransi H7, h6, g6 pada diameter 1–120 mm dan kerataan muka atas. Lihat [cakupan teknik](docs/engineering.md).
- **Pertukaran.** STEP AP242 menyimpan geometri dalam mm tanpa riwayat fitur native atau PMI semantik. GLB memakai meter dan 3MF memakai mm. Pengukuran pada mesh bersifat perkiraan. Impor STEP bersifat baca saja, dibatasi 20 MB, 100 solid dan 1.500 muka. Impor multibody tidak otomatis membuat mate, gambar atau pemeriksaan interferensi.

### Analisis statis dan optimasi opsional

Ikuti [instalasi mesin cad](docs/engine.md) di lingkungan terpisah untuk menjalankan Netgen dan CalculiX. Setelah itu, jalankan `.venv\Scripts\python examples/engineering/beam.py` di Windows. Buka `output/studies/<hash>/summary.json` dan lihat `stress.png` serta `displacement.png` di folder `fea` kandidat terpilih.

Contoh balok membandingkan ketebalan 8, 10 dan 12 mm. Program memilih volume terkecil yang memenuhi batas lendutan dan faktor keamanan, lalu membuat revisi B. Analisis memakai elastisitas linier statis pada satu solid. Periksa asumsi, kondisi batas dan konvergensi mesh sesuai [panduan teknik](docs/engineering.md).

## Integrasi

- **VS Code.** Ikuti [petunjuk ekstensi](vscode/README.md) untuk membuka JSON atau STEP dengan **RekaCAD: Preview 3D** di workspace tepercaya.
- **MCP.** Atur klien agar menjalankan path absolut `.venv/Scripts/rekacad.exe` atau `.venv/bin/rekacad` dengan argumen `mcp` dan direktori kerja proyek. Server menggunakan stdio. Lihat [plugin Antigravity](plugin/README.md) dan [protokol konfirmasi sketsa](docs/sketch.md).
- **text-to-cad.** [Contoh gripper](docs/engine.md) memakai distribusi terpisah dari [earthtojake/text-to-cad](https://github.com/earthtojake/text-to-cad). Tool `check_design` memeriksa STEP revisi terverifikasi. Hasil `NOT_CHECKED` menandakan analisis belum lengkap. Jalankan skrip Python hanya dari sumber tepercaya.

## Pengembangan

```powershell
.venv\Scripts\python -m pytest -q
.venv\Scripts\ruff check rekacad tests examples
```

Viewer hasil bundel sudah tersedia. Untuk mengubahnya, edit `web/viewer.js`, lalu jalankan `npm ci` dan `npm run build`. Sertakan hasil `rekacad/viewer.js` bersama sumbernya. Kode pihak ketiga memiliki [lisensi Three.js](rekacad/THREE-LICENSE.txt) dan [lisensi contoh gripper](examples/mechanism/LICENSE). Lisensi distribusi utama masih menunggu keputusan pemilik.

[PRD](PRD.md) · [Peta pengembangan](TASKS.md) · [Verifikasi terdahulu](docs/verification.md)

## Katalog 12 komponen siap pakai

| Komponen | Spesifikasi | Gambar | Model |
|---|---|---|---|
| Dudukan siku berusuk | [BR-101](examples/workshop/BR-101.json) | [PDF](samples/BR-101/Rev-A/drawing.pdf) | [STEP](samples/BR-101/Rev-A/model.step) |
| Bushing berflens | [BU-103](examples/workshop/BU-103.json) | [PDF](samples/BU-103/Rev-A/drawing.pdf) | [STEP](samples/BU-103/Rev-A/model.step) |
| Tutup inspeksi | [CV-108](examples/workshop/CV-108.json) | [PDF](samples/CV-108/Rev-A/drawing.pdf) | [STEP](samples/CV-108/Rev-A/model.step) |
| Garpu penghubung | [FR-107](examples/workshop/FR-107.json) | [PDF](samples/FR-107/Rev-A/drawing.pdf) | [STEP](samples/FR-107/Rev-A/model.step) |
| Transisi persegi | [LT-110](examples/workshop/LT-110.json) | [PDF](samples/LT-110/Rev-A/drawing.pdf) | [STEP](samples/LT-110/Rev-A/model.step) |
| Pelat pemasangan | [PL-001](examples/requests/mounting_plate.json) | [PDF](samples/PL-001/Rev-A/drawing.pdf) | [STEP](samples/PL-001/Rev-A/model.step) |
| Pelat jig bertingkat | [PL-104](examples/workshop/PL-104.json) | [PDF](samples/PL-104/Rev-A/drawing.pdf) | [STEP](samples/PL-104/Rev-A/model.step) |
| Puli alur ganda | [PU-105](examples/workshop/PU-105.json) | [PDF](samples/PU-105/Rev-A/drawing.pdf) | [STEP](samples/PU-105/Rev-A/model.step) |
| Flange latihan | [RC-001](examples/requests/hub_flange.json) | [PDF](samples/RC-001/Rev-A/drawing.pdf) | [STEP](samples/RC-001/Rev-A/model.step) |
| Poros bertingkat | [SH-102](examples/workshop/SH-102.json) | [PDF](samples/SH-102/Rev-A/drawing.pdf) | [STEP](samples/SH-102/Rev-A/model.step) |
| Pegangan U | [SW-111](examples/workshop/SW-111.json) | [PDF](samples/SW-111/Rev-A/drawing.pdf) | [STEP](samples/SW-111/Rev-A/model.step) |
| Blok prisma V | [VB-106](examples/workshop/VB-106.json) | [PDF](samples/VB-106/Rev-A/drawing.pdf) | [STEP](samples/VB-106/Rev-A/model.step) |

Untuk melihat 3D offline setelah clone, buka samples/PL-104/Rev-A/preview.html. GitHub menampilkan PDF langsung. Unduh folder melalui clone agar tautan relatif berfungsi di browser.
