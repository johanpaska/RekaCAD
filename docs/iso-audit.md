# Audit gambar teknik 0.4 alpha · 13 Desember 2026

**Keputusan: DRAFT. Kesesuaian ISO lengkap belum dibuktikan.** Bukti yang diperiksa berupa kode, gambar PDF/DXF, solid STEP dan metadata edisi dari [ISO Open Data](https://www.iso.org/open-data.html). Metadata mengidentifikasi edisi serta lingkup, tidak menggantikan naskah normatif berlisensi. Nilai implementasi di bawah merupakan profil RekaCAD yang perlu ditinjau per klausul. Tidak ada sertifikasi atau izin produksi.

## Temuan dan perubahan

| Prioritas | Temuan 0.3 | Perubahan 0.4 dan batas |
|---|---|---|
| Kritis | Diameter dari tepi lingkaran dengan radius sama dikelompokkan meskipun belum tentu satu fitur. Nilai langkah bor dapat berbeda dari tebal material. | Pengelompokan umum dihapus. Pola bor XY negatif harus cocok dengan seluruh pusat dan diameter tepi terlihat, termasuk mulut recess. Hanya pola terpilih yang diberi dimensi jarak. Tetap periksa jenis lubang, kedalaman efektif dan datum. |
| Kritis | Daftar parameter model tidak cukup untuk merekonstruksi seluruh part dari gambar. | Ditambahkan penampang A-A dari irisan aktual, jarak pusat untuk pola grid dan lingkaran PCD untuk pola polar. Tabel membedakan langkah bor, diameter dan kedalaman counterbore, serta sudut countersink. Tidak semua fitur berdimensi lengkap. |
| Tinggi | Bingkai 8 mm di semua sisi, etiket selebar halaman, metadata hilang. | Profil lanskap memakai batas kiri 20 mm dan tiga sisi 10 mm, garis bingkai 0,7 mm, tanda tengah dan blok identitas 180 mm di kanan bawah. Kolom kosong berupa tanda minus. Belum memeriksa sistem zona dan tanda potong lengkap. |
| Tinggi | Pola garis PDF dan DXF berbeda. | Garis tampak 0,50 mm, garis tipis 0,25 mm, pola sumbu dan tersembunyi ditentukan pada ukuran kertas. Periksa plot style DXF di perangkat tujuan. |
| Tinggi | Pembaca dapat menyangka draf sudah disetujui. | Etiket DRAFT dan inspection.json memuat drawing_review, daftar metadata kosong dan pemeriksaan manual. Nama pemeriksa bukan persetujuan. |

## Acuan untuk audit manual

- [ISO 5457:1999](https://www.iso.org/standard/29017.html) dan [Amd 1:2010](https://www.iso.org/standard/46218.html) untuk lembar, bingkai dan orientasi. [ISO 7200:2004](https://www.iso.org/standard/35446.html) untuk data etiket.
- [ISO 5456-2:1996](https://www.iso.org/standard/11502.html) untuk tata letak tampak dan simbol metode. Sudut I menempatkan tampak atas di bawah dan kanan di kiri. Sudut III membalik posisi tersebut. [ISO 5455:1979](https://www.iso.org/standard/11500.html) untuk skala.
- [ISO 128-2:2022](https://www.iso.org/standard/83355.html) dan [ISO 128-3:2022](https://www.iso.org/standard/83356.html) untuk garis, tampak dan penampang. A-A menunjukkan material di bidang XZ pada Y tertentu. Tidak menampilkan geometri di belakang bidang. Periksa pengecualian rusuk dan komponen khusus secara manual.
- [ISO 129-1:2018](https://www.iso.org/standard/64007.html) dengan [Amd 1:2020](https://www.iso.org/standard/75971.html) untuk penyajian dimensi. [ISO 3098-1:2015](https://www.iso.org/standard/65679.html) untuk lettering. Font Vera dan gaya DXF belum dikualifikasi sesuai ISO 3098.
- [ISO 1101:2017](https://www.iso.org/standard/66777.html), [ISO 5459:2024](https://www.iso.org/standard/87855.html) dan [ISO 21920-1:2021](https://www.iso.org/standard/72196.html) untuk toleransi geometrik, datum dan tekstur permukaan. Belum diterapkan otomatis. Jangan menambahkan kelas toleransi tanpa persyaratan fungsional.

## Bukti dan gerbang rilis

[Hasil pemeriksaan PDF](audit/pdf.json) mencatat 12 ukuran lembar, posisi empat garis bingkai serta checksum PDF. File paket diperiksa terhadap manifest. DXF dibaca ulang dengan ezdxf. Contoh PL-104 memiliki jarak pusat 124 dan 62 mm, empat lubang Ø9 dengan counterbore Ø16 sedalam 8 mm. Irisan Y = -31 mm menghasilkan luas 3011 mm². Untuk membandingkan, luas persegi 160 × 22 dikurangi dua takikan bertingkat 2 × (16 × 8 + 9 × 14) dan dua chamfer 1 × 1 / 2 menghasilkan 3011 mm².

Sebelum persetujuan, dua pemeriksa memeriksa lembar cetak aktual, arah dan simbol, keterbacaan, posisi setiap fitur, kelengkapan bahan, toleransi, datum, kekasaran, standar perusahaan dan revisi. Catat edisi, klausul dan bukti. Tahan rilis apabila ada kesalahan kritis. Laporan FreeCAD versi sebelumnya tidak berlaku otomatis untuk keluaran ini.
