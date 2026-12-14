# Mesin text-to-cad untuk RekaCAD

RekaCAD menggunakan distribusi resmi cad 0.11.25 di lingkungan terpisah karena kebutuhan OCCT build123d dan CadQuery berbeda. Contoh [gripper](../examples/mechanism/parallel_jaw_gripper.py) diadaptasi dari [earthtojake/text-to-cad](https://github.com/earthtojake/text-to-cad/tree/644b13f8a41a7acc72084fa234176a861577904b/models/assemblies/src/parallel_jaw_gripper) dengan [lisensi MIT](../examples/mechanism/LICENSE). Adaptasi membatasi perjalanan rahang sesuai diameter benda kerja bila benda ditampilkan.

## Instalasi dan penggunaan di Windows

Setelah instalasi RekaCAD di .venv, jalankan dua baris pertama sekali. Jalankan skrip hanya dari sumber tepercaya. Skrip Python berjalan dengan hak pengguna. Gunakan server lokal untuk dokumen dan animasi. Jangan bagikan URL privat yang dicetak server.

```powershell
uv venv .venv/ttc --python 3.12
uv pip install --python .venv/ttc/Scripts/python.exe "cad[build123d,trimesh,netgen,calculix,mujoco,coacd]==0.11.25"
$r = ".venv/Scripts/rekacad"
& $r cad --help
& $r cad server start
& $r cad script examples/mechanism/parallel_jaw_gripper.py
```

Ambil ID yang dicetak model. Gunakan tujuan baru untuk setiap ekspor yang perlu dipertahankan.

```powershell
$id = Read-Host "ID model"
& $r cad model interference $id --pose open --pose grip --pose closed --json
& $r cad model export $id demo.step demo.glb demo.xbf
& $r import-step demo.step GRIP-DEMO
& $r cad server stop
```

GLB menyimpan klip animasi. STEP mempertahankan geometri statis. Panel VS Code RekaCAD membuka STEP, sedangkan viewer mesin cad menampilkan mekanisme. Perintah lokal meneruskan opsi cad termasuk viewer, export, snapshot, inspect dan solve. Gunakan `cad script` melalui RekaCAD untuk menjalankan model di lingkungan terpisah, karena `cad run` dapat mencoba memasang proyek induk. Integrasi menonaktifkan telemetri cad dan pengecekan pembaruan pada proses yang diluncurkan.

## Pemeriksaan berbasis revisi

Tool CLI dan MCP `check_design` memvalidasi paket melalui manifest, memeriksa STEP dan mencocokkan kembali SHA-256 setelah pemeriksaan. Buat impeler contoh dari akar repositori lalu baca hash revisinya.

```powershell
& $r call build_part examples/advanced/IM-201.json
$m = Get-Content output/IM-201/Rev-A/manifest.json -Raw | ConvertFrom-Json
@{part_id=$m.part_id; hash=$m.hash; process="printing"; technology="fdm"} | ConvertTo-Json | & $r call check_design
```

Pilih `interference` untuk benturan statis, `printing` dengan technology, `cnc` dengan material dan tools dalam mm, `sheet` dengan material dan thickness dalam mm, atau `molding` dengan material dan pull. Temuan ada di report.findings. NOT_CHECKED berarti pemeriksaan tidak lengkap. OK berlaku untuk aturan yang dijalankan dan tidak menjamin kesiapan produksi.

## Bukti dan batas

- Uji impeler IM-205 dengan FDM menghasilkan estimasi dinding minimum 1,7052 mm dan catatan risiko penyempitan lubang pada lapisan pertama.
- Gripper lima bagian memiliki dua sambungan dan satu siklus animasi. Sebelum adaptasi, posisi closed menimbulkan overlap sekitar 640,106 mm3 per rahang. Setelah adaptasi, empat posisi bernama termasuk posisi awal lolos. Posisi closed dan grip berimpit saat benda terpasang. Pengujian ini diskret.
- Belum ada pengujian menyeluruh untuk proses CNC, sheet, molding, FEA, robotika, KiCad, Blender, slicer dan layanan fabrikasi. Beberapa memerlukan program terpisah. Backend implisit omega tidak tersedia pada Windows dalam versi ini.
