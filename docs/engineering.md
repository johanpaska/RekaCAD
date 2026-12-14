# Analisis dan gambar presisi

Contoh di [examples/engineering](../examples/engineering) memakai asumsi demonstrasi. Hasil perlu validasi engineer sebelum diterapkan ke produk.

## Pemasangan dan gerak

Pada spesifikasi assembly, setiap entri mates memasangkan parent_face dan child_face lewat arah normal lokal +X, -X, +Y, -Y, +Z atau -Z. Setiap arah harus mengidentifikasi satu muka datar. Solver menyelaraskan pusat luas kedua muka, membuat normal berlawanan dan menerapkan gap_mm serta twist_deg. Pemasangan menentukan seluruh pose child, menggantikan origin dan rotation child. Komponen tanpa induk tetap di pose input. Satu child hanya boleh memiliki satu parent. Siklus dan muka ambigu ditolak.

Motion dimulai dari pose hasil mate. Komponen yang ditunjuk dan keturunannya bergerak sebagai kelompok kaku relatif terhadap komponen diam. Pada fraksi t, kelompok berputar sebesar t kali angle_deg pada axis melalui pivot, lalu bergeser sebesar t kali travel, semuanya dalam koordinat global. Mate ke induk diam hanya menetapkan kondisi awal. Pilih Putar di panel Komponen atau geser posisi secara manual. Pisahkan hanya mengubah tampilan.

Pemeriksa menghitung jarak solid OCCT di tengah interval. Batas bawah celah adalah jarak tersebut dikurangi setengah panjang interval dikalikan batas laju titik, yaitu panjang translasi ditambah sudut absolut dalam radian kali radius maksimum dari pivot. Interval dibagi sampai batas bawah melampaui celah wajib. Kontak atau pelanggaran terukur menghasilkan MOTION_CONFLICT. Interval yang belum terbukti aman ketika batas iterasi atau resolusi tercapai menghasilkan MOTION_UNRESOLVED. Keduanya menghentikan publikasi. Gerak dengan kontak geser terus-menerus belum didukung. Ini pemeriksaan geometri kaku tanpa gaya, waktu fisik atau deformasi.

## Analisis dan optimasi

Gunakan tool CLI atau MCP analyze_part dengan part_id, hash dan study seperti contoh beam.py. Instal mesin cad sesuai [panduan](engine.md). Model harus satu solid. Fixed dan loaded memilih masing-masing satu muka datar menurut normal global. Beban adalah gaya total dalam N. Modulus elastisitas dan tegangan luluh memakai MPa. Solver memakai elastisitas linier isotropik, tumpuan jepit dan mesh tetrahedral Netgen untuk CalculiX. Jangan memakai hasil untuk plastisitas, kelelahan, tekuk atau beban dinamis.

Hasil per kandidat ada di output/studies di bawah kunci studi. Buka summary.json, lalu folder kandidat terpilih. Di dalam fea tersedia stress.png, displacement.png, result.glb, result.vtu dan result.json. Bentuk yang berubah ditampilkan dengan pembesaran sesuai deformation_scale. Mesh perlu diuji konvergensinya.

Optimasi mengubah satu parameter positif feature_part. Daftar values_mm menerima sampai delapan alternatif. Geometri awal selalu disertakan. Tiap alternatif dibangun kembali dan pemilihan muka diulang. Seleksi mengambil volume terkecil yang memenuhi seluruh cek solver, min_factor dan max_displacement_mm. Dengan material yang tetap, volume terkecil berarti massa terkecil di antara kandidat. Tool mengembalikan patch untuk revise_part. Contoh beam.py menerapkan patch ke revisi baru secara otomatis. NO_FEASIBLE_DESIGN berarti tidak ada kandidat lolos.

Uji balok 120 x 20 x 10 mm, E 70000 MPa, nu 0,33 dan gaya ujung 100 N menghasilkan lendutan 0,4901 mm. Rumus balok Euler-Bernoulli FL^3/(3EI) memberi 0,4937 mm. Tegangan lentur nominal 6FL/(bh^2) sebesar 36 MPa. Tegangan von Mises puncak FEA 37,46 MPa. Tegangan lokal dekat jepitan peka terhadap mesh dan model tumpuan.

## Gambar selongsong

Sheet.precision pada feature_part mendukung gambar A3 silinder lurus dan selongsong konsentris sumbu Z. Kerataan berlaku untuk muka ujung +Z. Masukkan flatness_mm secara eksplisit. Pilih bore H7 untuk diameter dalam dan shaft h6 atau g6 untuk diameter luar. Diameter diukur pada STEP hasil ekspor. Tabel deviasi ISO 286-2 yang digunakan hanya mencakup ketiga zona untuk diameter 1 hingga 120 mm. Batas atas setiap kelompok diameter termasuk dalam kelompok tersebut. Lihat inspection.json untuk deviasi mikrometer dan ukuran batas mm.

PDF dan DXF menampilkan simbol kerataan serta ukuran batas. Penyajian ini belum merupakan sertifikasi ISO 1101, pengukuran aktual permukaan atau PMI semantik STEP. Verifikasi standar yang berlaku, skala cetak dan pemilihan toleransi sebelum pelepasan gambar.
