# RekaCAD 0.3.0a1

[Buka katalog delapan contoh](output/index.html) · [Panduan membuat komponen sendiri](docs/workshop.md) · [Hasil uji 0.3](docs/checks-v03.txt)

RekaCAD mendukung solid dari urutan fitur, impor STEP satu solid, serta templat flange dan pelat. Setiap keluaran berstatus **DRAFT**. Periksa [daftar tugas](TASKS.md), [PRD](PRD.md), [protokol sketsa](docs/sketch.md) dan [hasil verifikasi](docs/verification.md).

## Mulai di Linux x64 dengan Python 3.14

Di komputer pengembangan, lingkungan .venv sudah tersedia. Jalankan dari folder proyek yang diizinkan. Gunakan direktori baru untuk proyek baru.

```sh
source .venv/bin/activate
rekacad doctor
rekacad call build_part examples/workshop/BR-101.json
rekacad call build_part examples/requests/hub_flange.json
rekacad call revise_part examples/requests/revise-v03.json
rekacad call build_part examples/requests/mounting_plate.json
```

Untuk instalasi dari sumber di lingkungan baru, jalankan perintah berikut sebelum mencoba demo.

```sh
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.lock
python -m pip install --no-deps -e .
```

Alternatif instalasi dari wheel lokal ada di dist. Paket berisi viewer yang sudah dibundel. Node hanya diperlukan untuk mengubah viewer dengan npm ci dan npm run build. Kunci Python berasal dari Linux dan memuat alat uji.

## Memeriksa hasil

Buka output/RC-001/Rev-A/preview.html di browser WebGL. Gunakan drag, scroll, tombol tampak standar atau reset. STEP memakai mm, GLB memakai meter. Cetak drawing.pdf A4 lanskap pada ukuran aktual. DXF menyimpan geometri dalam mm di model space 1:1 dan layout kertas terpisah. Gunakan design.json sebagai sumber parametrik. inspection.json memuat nilai terukur dan manifest.json mencatat checksum. File lama dipertahankan.

Setiap panggilan memakai objek JSON dari berkas relatif atau stdin. Contoh interaktif berikut memakai hash dari paket contoh.

```sh
echo '{"family":"hub_flange"}' | rekacad call describe_part
HASH=$(python -c 'import json; print(json.load(open("output/RC-001/Rev-B/manifest.json"))["hash"])')
echo "{\"part_id\":\"RC-001\",\"hash\":\"$HASH\",\"minimum_clearance_mm\":10}" | rekacad call inspect_part
echo "{\"part_id\":\"RC-001\",\"hash\":\"$HASH\",\"formats\":[\"step\",\"pdf\",\"dxf\"]}" | rekacad call export_package
```

Gunakan request_id unik per operasi per part. Permintaan identik mengembalikan hasil tersimpan. Contoh revise-v03.json mengacu pada hash Rev A yang dibuat dengan 0.3. Jika folder RC-001 berasal dari 0.2, gunakan revise.json untuk riwayat lama atau ganti base_hash dengan hash terbaru. Untuk desain lain ambil base_hash dari build terakhir. Perubahan hanya menerima replace pada parameter numerik yang diizinkan. Ekspor memeriksa paket yang telah dibuat. Periksa issues sebelum memakai hasil. Gambar yang ambigu atau tidak muat ditahan, sementara model 3D dapat tersedia sebagai draf.

## Sketsa

Vision berasal dari host. Jika lampiran tidak terlihat, gunakan tabel teks. Perintah rekacad check-images nama.jpg memeriksa satu hingga empat JPG/PNG lokal dan mengembalikan ukuran serta SHA-256. Sertakan hash sumber pada observasi bila tersedia. Mesin tidak menyimpan foto mentah. Transkripsi, koreksi dan data rancangan tetap tersimpan di output. Perhatikan kebijakan layanan cloud sebelum mengirim foto.

```sh
rekacad call review_spec examples/requests/partial.json
rekacad call review_spec examples/requests/resolved.json
```

Contoh sintetis pertama menghasilkan INPUT_REQUIRED dan exit 1. Contoh kedua menunggu konfirmasi. Manusia memeriksa tabel dan menjalankan rekacad approve-sketch SK-001 HASH_REVIEW di terminal interaktif. Gunakan nilai review_hash dari review terakhir. Kirim spec persis seperti hasil review, request_id baru, source_kind bernilai sketch, dan confirmation_ref yang diterbitkan ke build_part. Koreksi memerlukan review ulang. Gunakan ID terpisah untuk desain teks dan sketsa. Konfirmasi lokal adalah mekanisme alur kerja pada mesin tepercaya, bukan autentikasi terhadap pengguna yang dapat mengubah berkas proyek.

## Integrasi

Jalankan rekacad mcp dengan stdio dan direktori kerja proyek. Untuk Codex dan Claude Code, daftarkan executable absolut .venv/bin/rekacad dengan satu argumen mcp pada konfigurasi server lokal klien. Untuk Antigravity aktifkan lingkungan dan jalankan agy plugin validate --strict ./plugin lalu agy plugin install ./plugin pada profil tujuan. Pastikan PATH desktop juga dapat menemukan rekacad. Hapus dengan agy plugin uninstall rekacad. Instalasi plugin tidak memasang mesin Python.

## Pemeriksaan pengembang

Jalankan pytest -q, ruff check rekacad tests dan python tests/corpus.py. Perintah corpus menulis ulang khusus folder output/corpus. Worker Linux dibatasi 60 detik dan 2 GiB ruang alamat. Log kegagalan native terakhir berada di output/.last-error.log. Hanya gunakan direktori proyek tepercaya. Cadangkan revisi sebelum menghapus data. Untuk rollback gunakan lingkungan terpisah dan wheel sebelumnya yang telah diuji.

Demo awal dengan dimensi tetap masih ada di examples/flange/demo.py bersama requirements-demo.txt. Jalankan hanya di folder kosong karena skrip lama menulis ulang file contoh.
