# Rakitan statis dan pemeriksaan STEP

Jalankan contoh di README dalam folder kerja tepercaya. Berkas design.json memuat revisi sumber lewat hash. Contoh skema dari describe_part memuat nilai ilustratif. Gunakan hash yang dikembalikan build_part pada proyek aktif. Skrip rotor.py mengisinya otomatis. Rakitan berisi 2 sampai 24 komponen satu solid, tanpa subrakitan. Setiap komponen memiliki ID pemasangan tersendiri, rotasi X lalu Y lalu Z pada sumbu tetap dalam derajat, kemudian translasi origin dalam mm. Nilai explode hanya untuk tampilan. Pengukuran dan irisan dinonaktifkan saat komponen dipisahkan.

## Berkas dan pemeriksaan

- model.step memakai STEP AP242. Pembacaan ulang memeriksa identitas komponen, jumlah muka, solid valid, volume relatif dalam 0,001 persen, pusat volume dan batas posisi dalam 0,01 mm. Pemeriksaan ini tidak memverifikasi setiap permukaan atau PMI.
- model.glb memakai meter. Nama node, volume mesh tertutup dan batas posisi diperiksa dalam mm dengan ambang 0,05 mm untuk batas posisi.
- bom.csv mengelompokkan komponen menurut hash revisi. Kolom mass_kg adalah massa per komponen jika tersedia. Kolom kosong menandakan massa belum diketahui. inspection.json menyimpan jarak setiap pasangan.
- minimum_gap_mm berlaku pada seluruh pasangan. Nilai nol mengizinkan kontak. Toleransi numerik pemeriksaan celah adalah 0,000001 mm dan ambang volume tumpang tindih 0,000001 mm3. Nilai tersebut bukan toleransi manufaktur. Konflik membatalkan publikasi. Gunakan revise_part dengan replace pada /components/UPPER/origin untuk mengganti posisi, atau /components/UPPER/hash untuk mengganti revisi bagian yang sama.

## Hasil uji rotor

ROTOR-301 adalah demonstrasi geometri. Poros, dua cincin dan impeler membentuk rakitan 116 x 116 x 65 mm. Uji RekaCAD terhadap enam pasangan menghasilkan celah minimum 0,10 mm untuk syarat contoh 0,05 mm. Text-to-CAD 0.11.25 pada file STEP yang sama melaporkan nol benturan dengan tiga pasangan yang kotak batasnya bertemu. Kedua pemeriksaan memakai teknologi OCCT. Ini belum menguji CAD dengan kernel berbeda.

Ketika cincin atas ditempatkan pada Z 25 mm, syarat celah menolak kontak. Pada Z 23 mm volume tumpang tindih mencapai sekitar 371,755 mm3. Z 26 mm diterima sebagai revisi baru. Pengujian ini tidak menilai penguncian poros, keseimbangan rotor, beban maupun kinerja fluida.
