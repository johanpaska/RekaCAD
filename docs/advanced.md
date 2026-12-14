# Pemodelan satu solid kompleks

![Hasil ekspor tiga contoh](advanced.png)

Jalankan contoh dari README. Buka `output/<part_id>/Rev-A/preview.html` untuk memutar model. Gunakan `inspection.json` untuk memeriksa jumlah operasi, perubahan volume, ukuran dan hasil pembacaan ulang STEP. Semua dimensi contoh adalah demonstrasi dalam mm. Kinerja fluida, kekuatan dan kelayakan proses belum diuji.

## Tiga pola desain

- [IM-201](../examples/advanced/IM-201.json) memakai profil putar untuk cakram dan hub. Tiga penampang persegi panjang berubah posisi, lebar dan sudut sepanjang Z. `angle` dalam derajat mengitari pusat lokal stasiun. `ruled: false` menghaluskan interpolasi. `copies` mengulang seluruh loft atau loft_cut 1 sampai 24 kali mengitari Z global dengan langkah 360/n. Setiap salinan harus mengubah volume dan menyisakan satu solid. Untuk revisi jumlah sudu, gunakan replace pada `/features/VANES/copies`.
- [TB-202](../examples/advanced/TB-202.json) memakai diameter luar 16 dan `wall` 2. Tanpa wall penampang terisi penuh. `bend_radius` 24 diukur ke garis tengah dan berlaku di semua sudut. Tiap belokan memangkas kedua garis sebesar R tan(sudut belok / 2). Harus ada sisa garis lurus di antara belokan. Radius harus lebih besar dari setengah diameter. Hapus titik segaris saat radius diberikan. Tanpa radius, sambungan memakai perilaku sudut tajam lama. Pada sweep_cut, wall membuat alat potong berbentuk cincin.
- [HS-203](../examples/advanced/HS-203.json) memakai `draft_deg` 4 pada ekstrusi, dilanjutkan shell yang membuka muka paling atas dan membentuk dinding 3 mm ke dalam. Pilih satu muka datar ekstrem dengan >X, <X, >Y, <Y, >Z atau <Z. Tambahkan dudukan dan lubang setelah shell. Draft ekstrusi add/cut dibatasi antara -45 dan 45 derajat. Nilai positif memperkecil profil ke arah ekstrusi.

## Referensi dan keputusan

[jdilla1277/agentcad](https://github.com/jdilla1277/agentcad) menjalankan skrip build123d atau CadQuery dan menyediakan pengukuran, validasi serta pratinjau. [n3r/AgentCAD](https://github.com/n3r/AgentCAD) menggabungkan model parametrik dengan pemeriksaan kernel dan assembly. [lizaixi01/AgentCAD](https://github.com/lizaixi01/AgentCAD) menjelaskan keputusan memisahkan pemodelan 3D dari alat gambar setelah pengujian agen.

RekaCAD mempertahankan spesifikasi JSON tervalidasi untuk CLI dan MCP. Agen dapat menggabungkan operasi dan merevisi parameter lewat ID tanpa menjalankan skrip dari input. Implementasi memakai [CadQuery](https://cadquery.readthedocs.io/en/latest/classreference.html). [build123d](https://build123d.readthedocs.io/en/latest/operations.html) menjadi referensi tambahan untuk komposisi operasi solid. Pemeriksaan round-trip STEP dan mesh tertutup tidak menjamin ketebalan minimum di semua titik atau bebas dari semua perpotongan diri. Assembly dengan mate dan deteksi interferensi masih terpisah dari lingkup ini.
