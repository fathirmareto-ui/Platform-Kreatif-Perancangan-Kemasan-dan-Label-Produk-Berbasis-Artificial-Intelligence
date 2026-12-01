# KreatifAI • Workspace pengguna

Ekstrak ZIP ke folder baru. Pada Windows dengan Python 3.12 atau 3.13, klik dua kali **Mulai-KreatifAI.bat**. Saat pertama dibuka, koneksi internet diperlukan untuk memasang dependensi. Setelah muncul alamat server, buka http://127.0.0.1:8000/. Jika port 8000 sedang digunakan project sebelumnya, hentikan server lama dengan Ctrl+C sebelum menjalankan versi ini.

Halaman awal memperkenalkan KreatifAI. Klik Login lalu Daftar untuk membuat akun di folder baru. Isi informasi produk dan unggah foto JPG, PNG, atau WebP maksimal 5 MB. Pilih bentuk Kotak · mockup lokal dan hasil Kemasan dan label, lalu pilih tema. Sistem membuat empat kemasan dan empat label menggunakan foto yang diunggah. Buka Preview desain untuk mengunduh PNG. Simpan proyek menambahkannya ke tab Tersimpan. Buat variasi baru membuat proyek baru di riwayat.

Kotak · artwork AI dan kemasan selain kotak memakai ComfyUI pada 127.0.0.1:8188 serta checkpoint v1-5-pruned-emaonly-fp16.safetensors. Nyalakan ComfyUI terlebih dahulu. Folder media/reference_packaging milik instalasi lama dapat disalin jika ingin menggunakan referensi pribadi. Folder proyek baru memiliki database dan media sendiri.

Dibangun dari main (9bf3963), dengan integrasi artwork dari branch ai-artwork (deecccc). Untuk menggabungkan perubahan ke checkout lama, gunakan branch terpisah dan bandingkan perubahan lokal dahulu. File backend admin Rista tidak disertakan di perubahan. Contoh visual halaman depan memakai hasil generator dan foto coffee oleh Rachel Michetti, CC0, dari scikit-image.

## Mengambil branch untuk kerja tim

ZIP menyertakan fitur-user.bundle. Jika checkout Git lama sudah memiliki commit main 9bf3963, buka terminal di checkout tersebut dan jalankan perintah di bawah dengan lokasi unduhan yang sesuai. Perintah ini membuat branch lokal untuk diperiksa sebelum digabungkan bersama Rista.

```powershell
git fetch "C:\lokasi-ekstrak\KreatifAI\fitur-user.bundle" fitur-user-figma:fitur-user-figma
```
