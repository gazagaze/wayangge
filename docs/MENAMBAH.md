# Menambah

## Tool baru

1. Taruh di darkcode/tools/, pakai @tool(nama, deskripsi, skema).
2. Isi danger (safe/network/destructive) dan category.
3. Daftarkan modulnya di darkcode/tools/__init__.py.
4. Jalankan bash scripts/check.sh.

Tool berbasis binary: daftarkan di tools/hack_bin.py (SPECS) supaya resolusi venv ikut.

## Kelas bug baru

Di hunt/attack.py: tambah ke SEV, tambah pola parameter di _kelas, tambah penanda tegas di _kena, tambah cabang di _uji. Khusus satu teknologi: masukkan ke HOST_KELAS atau playbooks/<tech>.md.

## Playbook teknologi

playbooks/<nama>.md, lalu tambah alias di ml/playbook.py (ALIAS) dan seed di SEED. Playbook tanpa alias tidak akan kepakai.

## Tes

tests/test_ml_contract.py mengunci bentuk _kelas, _kena, dan reward. Kalau merah karena perubahan disengaja, perbarui tesnya di commit yang sama dan sebut alasannya.
