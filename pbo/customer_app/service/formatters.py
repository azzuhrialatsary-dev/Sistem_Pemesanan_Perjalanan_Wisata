"""
>>> DITAMBAHKAN (SRP / DRY): satu tempat untuk format Rupiah.

Sebelumnya rumus  f"Rp {x:,.0f}".replace(',', '.')  ditulis ulang 3x
di models.py (Paket, Booking, TripPost) dan 1x lagi di views.py
(harga_maks_label). Kalau format berubah, harus ubah 4 tempat.
Sekarang cukup di sini.
"""


def format_rupiah(angka, dengan_prefix=True):
    teks = f"{angka:,.0f}".replace(',', '.')
    return f"Rp {teks}" if dengan_prefix else teks
