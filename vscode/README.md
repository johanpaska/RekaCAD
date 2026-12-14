# RekaCAD Preview

Pasang mesin Python sesuai [README utama](../README.md) di `.venv` pada akar workspace atau sediakan `rekacad` di PATH. Ekstensi ini hanya berjalan pada folder tepercaya.

## Memasang dari sumber

Jalankan dari akar repositori dengan Node.js dan npm. Perintah kedua menampilkan versi paket yang dibuat.

```powershell
cd vscode
npx @vscode/vsce package --no-dependencies --allow-missing-repository --skip-license
code --install-extension ./rekacad-preview-0.6.0.vsix
cd ..
```

Alternatifnya, gunakan **Extensions: Install from VSIX** dan pilih paket tersebut. Versi ekstensi 0.6.0 menggunakan mesin Python RekaCAD 0.5.0a1.

## Membuka model

1. Buka folder proyek di VS Code. Klik kanan `examples/advanced/IM-201.json` atau `samples/PL-104/Rev-A/model.step`.
2. Pilih **RekaCAD: Preview 3D**. Simpan perubahan untuk memperbarui model. Ekstensi membangun preview di direktori sementara.
3. Pilih format di bawah model untuk mengekspor salinan. Pengukuran pada mesh bersifat perkiraan.

Preview JSON menerima revisi A dari input teks. Buka `model.step` untuk revisi berikutnya. Untuk rakitan yang memakai hash revisi, folder `output/` harus memuat semua komponen sumber dan manifest. Buka langsung [preview ARUS 140](../samples/ARUS-140/preview.html) di browser untuk melihat rakitan mandiri.

`test.js` adalah tes integrasi untuk Extension Development Host VS Code. Jalankan dengan opsi `--extensionDevelopmentPath` yang menunjuk folder ini dan `--extensionTestsPath` yang menunjuk `test.js`, dengan akar repositori sebagai workspace.
