# Kontribusi

## Pasang

    git clone <repo> && cd wayangge
    python3 -m venv .venv && .venv/bin/pip install -e .
    cp .env.example .env
    bash scripts/check.sh

## Sebelum commit

bash scripts/check.sh wajib lulus: kompilasi, kontrak ML, gerbang wiring, lint.

## Gaya

- Bahasa kode dan komentar: Indonesia, ringkas.
- Tanpa dependensi baru bila stdlib cukup.
- Satu commit satu maksud.
- Perubahan perilaku agent wajib disertai contoh di tests/.

## Paling dibutuhkan

- Tanda verified yang lebih tegas di ml/evidence.py.
- Playbook teknologi baru.
- Kelas bug yang belum tercakup di hunt/attack.py.
