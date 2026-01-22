# UVAnimTools

UVAnimTools adalah addon Blender untuk membuat texture atlas dari MP4 dan langsung membuat UV animation material dari atlas tersebut. Cocok untuk workflow VFX, game, atau motion graphics berbasis sprite/atlas.

## Fitur Utama

- Konversi MP4 ke image sequence 1080p 30fps menggunakan FFmpeg.
- Generate texture atlas berbasis grid dengan Pillow.
- Auto load atlas ke Blender dan simpan metadata jumlah frame.
- Generate material UV animation lengkap dengan node Mapping + keyframes.
- Install FFmpeg dan Pillow otomatis di Windows, plus tombol remove dependencies.

## Requirement

- Blender 2.79 (seri 2.7x).
- FFmpeg (auto install di Windows, manual di OS lain).
- Pillow untuk Blender Python (auto install di Windows, manual di OS lain).
- Windows only: buat folder `C:\addons\blender` (dipakai sebagai temp saat install Pillow).

## Instalasi Addon

1. Download atau clone folder addon ini.
2. Di Blender: File > User Preferences > Add-ons > Install Add-on.
3. Pilih file zip atau folder addon ini, lalu Enable addon `UVAnimTools`.

## Pengaturan (Preferences)

File > User Preferences > Add-ons > UVAnimTools:

- `FFmpeg Path`: isi `ffmpeg` jika FFmpeg sudah ada di PATH, atau pilih `ffmpeg.exe`.

## Cara Pakai: Atlas Texture Maker

Menu: View3D > Sidebar > UVAnimTools > Atlas Texture Maker

1. Pastikan FFmpeg dan Pillow terpasang:
   - Windows: klik `Install FFmpeg` dan `Install Pillow`.
   - OS lain: install manual (lihat bagian Troubleshooting).
2. Set `MP4 File`.
3. Set `Output Folder`.
4. Atur `Atlas Size` dan `Grid`.
   - `Atlas Size` harus habis dibagi `Grid`.
   - Maksimum frame = Grid x Grid.
5. Opsi tambahan:
   - `Start Number`: nomor awal frame (0, 1, dst).
   - `Overwrite`: timpa output lama.
   - `Frames as JPG`: output lebih kecil dari PNG.
   - `Fill Background Black`: isi slot kosong atlas dengan backgroud hitam.
   - `Load Atlas to Blender`: auto load PNG ke Blender.
6. Klik `Generate Texture Atlas`.

Output:

- Folder frame: `<nama_mp4>_frames`
- Atlas: `<nama_mp4>_atlas_<atlas_size>.png`

Catatan:

- Frame selalu diekspor ke 1920x1080 dan 30fps (sesuai pipeline FFmpeg di addon).

## Cara Pakai: UV Animation Maker

Menu: View3D > Sidebar > UVAnimTools > UV Animation Maker

1. Pilih `Target Object` (mesh dengan UV map).
2. Pilih `Atlas Image` (hasil dari fitur atlas).
3. Set `Atlas Size` dan `Grid` sesuai atlas yang telah digenerate.
4. Pilih `UV Scale Mode`:
   - `Stretch to Grid`: UV di-stretch supaya memenuhi 1 tile.
   - `Scale to Grid (No Stretch)`: UV di-scale proporsional, tidak stretch.
5. Set `Start Frame`.
6. Klik `Generate UV Animation`.

Yang terjadi:

- Material `uv_animation` dibuat/diupdate.
- Node Mapping diberi keyframe per frame untuk pindah tile.
- Scene frame_start/frame_end diset sesuai jumlah frame atlas.

## Troubleshooting

- "ffmpeg not found": set `FFmpeg Path` ke `ffmpeg.exe` atau install FFmpeg.
- "Pillow is not installed": klik `Install Pillow` (Windows) atau install manual di Blender Python.
- "Atlas Size must be divisible by Grid": pilih ukuran atlas yang habis dibagi grid.
- "MP4 file is invalid or not found": pastikan file MP4 valid dan path benar.

## Instalasi Manual (Non-Windows)

1. Install FFmpeg dan pastikan tersedia di PATH atau set `FFmpeg Path`.
2. Install Pillow di Python Blender:
   - Jalankan: `<blender_python.exe> -m pip install Pillow`
   - Lokasi Blender Python berbeda tiap OS; cek di folder instalasi Blender.
