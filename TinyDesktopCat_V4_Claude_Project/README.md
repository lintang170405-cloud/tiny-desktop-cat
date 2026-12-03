# Tiny Desktop Cat V4 — Compact Claude Package

Paket ini sengaja diringkas agar mudah diunggah ke Claude: hanya 7 file/folder utama, dan semua sprite runtime berada di satu file `assets_bundle.zip`.

## Isi project
- `desktop_cat.py` — source aplikasi.
- `assets_bundle.zip` — semua sprite pose dan 8 frame walk cycle.
- `cat.ico` — ikon aplikasi.
- `installer.iss` — konfigurasi installer Windows.
- `requirements.txt` — dependency build.
- `.github/workflows/build-windows.yml` — workflow build di Windows cloud.
- `CLAUDE_PROMPT.md` — instruksi siap tempel untuk Claude.

## Cara menggunakan dengan Claude
1. Upload ZIP project ini ke Claude.
2. Buka `CLAUDE_PROMPT.md` dan salin isinya sebagai instruksi.
3. Minta Claude mengaudit project dan membantu menghasilkan installer Windows.
4. Jangan jalankan file CMD/BAT/VBS di laptop.

## Cara build via GitHub Actions (jika Claude menyarankan workflow)
1. Buat repository GitHub baru.
2. Upload semua isi project, termasuk folder tersembunyi `.github`.
3. Commit file.
4. Buka tab Actions.
5. Jalankan workflow `Build Tiny Desktop Cat Setup`.
6. Download artifact `TinyDesktopCat-Setup-v4`.

Catatan: file Setup EXE final harus dikompilasi di Windows. Paket ini adalah project sumber yang ringkas, bukan installer EXE final.
