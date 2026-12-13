# RekaCAD 0.3 • komponen dari urutan fitur

Buka [koleksi lokal](../samples) untuk melihat bentuk, ukuran, PDF dan DXF. Katalog berisi contoh tetap. Hasil baru tersedia langsung di folder revisinya. Setiap contoh JSON di examples/workshop adalah permintaan build lengkap. Gunakan ID unik saat membuat varian independen. Jalankan dari direktori proyek tepercaya dengan lingkungan virtual aktif.

## Dari bahasa Indonesia ke CAD

Contoh instruksi untuk agent yang sudah terhubung melalui MCP atau CLI.

> Buat dudukan siku seperti BR-101 dari examples/workshop/BR-101.json dengan ID BR-201. Ganti diameter MOUNT menjadi 24 mm. Pertahankan ukuran lain. Gunakan A3 proyeksi sudut pertama. Laporkan dimensi setelah STEP diimpor ulang dan tampilkan PDF.

Agent memilih describe_part untuk feature_part, mengonfirmasi ukuran yang belum jelas, menyusun urutan fitur dan memanggil build_part. Gunakan inspect_part dan export_package untuk memeriksa hasil. Untuk melihat skema, menjalankan contoh dan memproyeksikan STEP asli tanpa agent, jalankan dari root proyek.

```sh
echo '{"family":"feature_part"}' | rekacad call describe_part
rekacad call build_part examples/workshop/BR-101.json
rekacad import-step examples/flange/RC-001.step IMP-109 --third-angle
```

## Komponen latihan

| ID | Latihan |
|---|---|
| BR-101 | Dudukan siku, dua rusuk dari poligon, dua slot dan bor melintang |
| SH-102 | Poros putar, alur keliling, alur pasak dan bor silang |
| BU-103 | Bushing berflens, diameter dalam dan enam bor pada PCD |
| PL-104 | Pelat jig, fillet, chamfer, kantong, bor bertingkat dan lubang buntu |
| PU-105 | Puli dua alur, enam lubang radial sejajar sumbu dan alur pasak |
| VB-106 | Blok V, ekstrusi profil dan empat countersink |
| FR-107 | Garpu dengan dua telinga dan lubang pin koaksial |
| CV-108 | Tutup berongga, bagian menonjol, fillet dan delapan lubang |

## Menyusun fitur

Gunakan family feature_part, schema_version 1.0, satuan mm, revisi awal A, part_id, title dan features. Maksimum 40 fitur dan 128 operasi setelah pola dikembangkan. ID fitur harus unik, diawali huruf kapital, maksimal 12 karakter. Ukuran linear memakai ketelitian input 0,001 mm. Ketelitian input tidak menentukan toleransi mesin.

- origin selalu XYZ global. Koordinat lokal XY mengekstrusi ke +Z, XZ ke -Y, YZ ke +X. depth negatif membalik arah. angle memutar profil dalam derajat.
- add dan cut memakai rect, circle, slot atau polygon. Persegi panjang dan lingkaran berpusat di origin. Slot memanjang sepanjang sumbu pertama, length mencakup kedua ujung. Titik poligon berada di bidang lokal dan ditutup otomatis. Potongan persegi dapat dipakai sebagai pocket.
- drill memakai diameter dan depth bertanda. Masukkan koordinat muka masuk. Untuk counterbore atau countersink, tentukan recess, mouth dan recess_depth. Kedalaman dimulai dari origin, termasuk panjang recess. Bor tidak otomatis tembus dan tidak membuat ulir.
- Untuk grid, tetapkan nx, ny, dx, dy. Titik pertama ada di origin. Untuk polar, tetapkan radius, count dan start_deg. Origin menjadi pusat pola. Profil berputar mengikuti pola.
- revolve dan groove memakai sumbu X, Y atau Z, origin, dan poligon points berisi pasangan jarak aksial dan radius. Rotasi penuh 360 derajat. Radius harus nonnegatif.
- fillet dan chamfer memakai size dan pemilih edges. Contoh |Z memilih tepi lurus sejajar Z. >Z memilih tepi dengan pusat paling tinggi. Periksa lagi hasil seleksi sesudah revisi.
- Setiap operasi harus menghasilkan satu solid valid. NO_EFFECT berarti penambahan atau pemotongan tidak mengubah volume. DISCONNECTED_SOLID berarti hasil terpisah atau habis. FEATURE_FAILED menyebut ID operasi yang perlu dikoreksi. Hindari profil yang memotong dirinya sendiri.

Contoh membuat balok dengan lubang buntu dari terminal.

```sh
rekacad call build_part <<'JSON'
{"request_id":"block-01","spec":{
  "schema_version":"1.0","part_id":"BL-210","revision":"A",
  "family":"feature_part","units":"mm","title":"Blok latihan",
  "sheet":{"size":"A3","projection":"first_angle"},
  "features":[
    {"id":"BODY","op":"add","plane":"XY","origin":[0,0,0],"depth":20,
     "profile":{"kind":"rect","width":90,"height":60}},
    {"id":"H1","op":"drill","plane":"XY","origin":[0,0,20],"depth":-12,"diameter":16}
  ]}}
JSON
```

Revisi angka memakai ID fitur agar tetap stabil. Gunakan hash terbaru dari manifest. Contoh berikut juga bekerja pada folder baru setelah build BR-101. Replay dengan permintaan identik mengembalikan Rev B tersimpan.

```sh
python - <<'PY' | rekacad call revise_part
import json
a=json.load(open("output/BR-101/Rev-A/manifest.json"))
print(json.dumps(dict(part_id="BR-101",base_hash=a["hash"],request_id="b",
 patch=[dict(op="replace",path="/features/MOUNT/diameter",value=24)])))
PY
```

## Membaca gambar dan memeriksa hasil

Profil sheet mendukung A3/A4 lanskap, first_angle/third_angle dan skala otomatis. Gunakan material_name serta tolerance hanya jika sudah ditentukan. Kolom tersebut berupa catatan pada etiket. Massa memerlukan material.density_kg_m3 dan material.source terpisah. DXF menyimpan geometri 1:1 dalam mm, dimensi keseluruhan dan layout kertas. Cetak PDF pada ukuran aktual. Garis dan busur lingkaran diekspor secara analitik, kurva lain diaproksimasi untuk tampilan. Gunakan STEP untuk pertukaran solid.

Proyeksi dihitung dari STEP dengan hidden line removal OCCT. Tiga dimensi utama mengukur batas keseluruhan. Keterangan diameter mengelompokkan lingkaran terlihat pada tiap tampak. Periksa jumlah fitur sebenarnya di design.json. Posisi, datum, toleransi, kekasaran, ulir dan GD&T tetap memerlukan keputusan manusia. Jika feature_table_complete bernilai false, baca detail dari design.json. Kolom clearance_mm kosong untuk bentuk umum menandakan jarak bebas belum dihitung. Tinjau fitur yang mungkin terhapus oleh operasi berikutnya.

Viewer memotong tampilan mesh sepanjang X/Y/Z tanpa menutup bidang potong. Posisi slider sesuai sumbu global GLB. Gunakan sebagai alat inspeksi visual. Potongan teknik A-A berarsir khusus templat hub_flange masih tersedia. File STEP impor hanya menerima satu solid lokal tepercaya hingga 20 MB dan maksimum 1500 muka. Tidak ada pemulihan riwayat parametrik dari STEP. Foto sketsa terkonfirmasi masih khusus dua keluarga awal.
