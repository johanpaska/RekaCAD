# RekaCAD

**0.4.0 alpha · Python · CadQuery / OCCT · CLI & MCP**

Toolkit lokal untuk membuat komponen mekanik parametrik, mengukur ulang STEP, dan menyiapkan draf gambar teknik. Tersedia 12 paket contoh siap diperiksa tanpa instalasi. Gambar belum dikualifikasi untuk produksi. Baca [audit ISO](docs/iso-audit.md) sebelum memakai hasilnya.

[![Pelat jig dengan penampang A-A](docs/audit/PL-104.png)](samples/PL-104/Rev-A/drawing.pdf)

## Lanjut dari komputer lain

Gunakan akun GitHub yang memiliki akses repo. Lingkungan acuan Linux x64 dengan Python 3.14. Instalasi pertama memerlukan internet.

```bash
gh repo clone johanpaska/RekaCAD
cd RekaCAD
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.lock
python -m pip install --no-deps -e .
rekacad doctor
rekacad call build_part examples/workshop/PL-104.json
```

Buka output/PL-104/Rev-A/preview.html di browser WebGL. Berkas STEP, GLB, STL, PDF, DXF, spesifikasi, hasil inspeksi dan checksum tersimpan berdampingan. Folder output merupakan ruang kerja lokal yang diabaikan Git. Untuk memindahkan pekerjaan baru, commit spesifikasi yang boleh dibagikan ke examples atau salin paket terpilih ke samples. Jangan menimpa revisi.

## Contoh siap pakai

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

## Fitur versi 0.4

- Penampang A-A dan arsiran yang dipotong sesuai material solid. Atur sheet.section_y dalam mm global untuk mengganti isometri dengan penampang.
- Loft dan loft_cut memakai 2–10 profil XY pada nilai Z yang naik. Lihat [LT-110](examples/workshop/LT-110.json).
- Sweep dan sweep_cut memakai profil lingkaran dan lintasan poligonal XYZ dengan sambungan sudut tajam. Lihat [SW-111](examples/workshop/SW-111.json).
- Pola bor, pemodelan putar, slot, fillet, chamfer, revisi numerik per ID fitur, A3/A4 dan proyeksi sudut pertama atau ketiga.
- Etiket menerima owner, author, checker, date, material_name dan tolerance di dalam sheet. Nilai kosong tetap ditandai. Gambar masih memerlukan pemeriksaan manusia.

## Perintah lain

```bash
rekacad call build_part examples/workshop/LT-110.json
rekacad call build_part examples/workshop/SW-111.json
rekacad import-step examples/flange/RC-001.step IMP-109 --third-angle
pytest -q
ruff check rekacad tests
rekacad mcp
```

MCP berjalan melalui stdio. Gunakan executable absolut .venv/bin/rekacad dengan argumen mcp dan direktori kerja proyek di klien. Plugin Antigravity terletak di plugin. Node hanya diperlukan untuk membangun ulang viewer dengan npm ci dan npm run build.

[Panduan fitur](docs/workshop.md) · [Protokol sketsa](docs/sketch.md) · [PRD](PRD.md) · [Tahapan berikutnya](TASKS.md) · [Verifikasi terdahulu](docs/verification.md)

## Batasan

Satu solid per desain. Impor STEP bersifat baca saja. Host menangani vision, dan konfirmasi sketsa tersedia pada dua templat awal. Belum ada solver constraint umum, assembly, GD&T otomatis, atau jaminan kesesuaian ISO. Kerjakan pada direktori tepercaya. Lisensi distribusi masih perlu diputuskan pemilik.
