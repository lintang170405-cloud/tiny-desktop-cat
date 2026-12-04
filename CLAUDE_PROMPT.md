# PROMPT UNTUK CLAUDE — TINY DESKTOP CAT V4

Saya melampirkan project Tiny Desktop Cat V4. Tolong baca semua file yang ada, terutama `desktop_cat.py`, `assets_bundle.zip`, `installer.iss`, dan `.github/workflows/build-windows.yml`.

## Tujuan
Saya ingin menghasilkan **satu installer Windows biasa bernama `TinyDesktopCat_Setup_v4.exe`**, seperti installer aplikasi desktop pada umumnya.

## Ketentuan wajib
1. Jangan gunakan VBS.
2. Jangan meminta saya menjalankan CMD, terminal, BAT, atau memasang Python di laptop.
3. Jangan mengubah identitas visual kucing atau mengganti sprite yang disertakan.
4. Pertahankan animasi walk cycle 8 frame, gerakan ekor, auto-walk, transparansi, ukuran mungil, drag, dan menu.
5. Pertahankan mekanisme satu instance: jika kucing disembunyikan, klik shortcut Desktop harus memunculkannya lagi, bukan membuat duplikat.
6. Pertahankan pilihan **Sembunyikan** dan **Keluar aplikasi** yang berbeda.
7. Installer harus membuat shortcut Desktop, Start Menu, dan Startup Windows, serta entry Uninstall.
8. Aplikasi final harus berjalan tanpa Python, CMD, BAT, atau VBS.
9. Project sengaja diringkas: semua gambar runtime berada di `assets_bundle.zip`. Jangan menambah puluhan file sprite satu per satu kecuali benar-benar diperlukan.
10. Jika menggunakan GitHub Actions, pastikan workflow Windows mengemas `assets_bundle.zip` bersama EXE dan menghasilkan artifact `TinyDesktopCat_Setup_v4.exe`.

## Yang saya minta
- Audit kode dan seluruh path asset.
- Perbaiki bug build/runtime jika ditemukan.
- Jalankan pemeriksaan yang memang bisa dilakukan di lingkungan yang tersedia.
- Jika lingkungan kamu tidak bisa menghasilkan EXE Windows final, jangan mengaku sudah membuatnya. Berikan workflow cloud Windows yang benar dan instruksi GUI tanpa CMD untuk mendapatkan Setup EXE.
- Jangan mengubah fitur tanpa menjelaskan alasannya.
