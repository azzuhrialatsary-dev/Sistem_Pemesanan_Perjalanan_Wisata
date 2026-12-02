"""
>>> DITAMBAHKAN (SOLID): logika filter paket dipindah dari views.daftar_paket.

  - SRP : view daftar_paket dulu mengurus baca URL, filter, urut, paginasi,
          dan susun konteks sekaligus (+/- 70 baris). Kini filter di sini.
  - OCP : tiap filter = satu class (AturanFilterPaket). Mau tambah filter
          baru (misal rating minimum)? Tambah class + daftarkan di
          ATURAN_DEFAULT. PaketFilterService TIDAK perlu diubah.
"""

from .interfaces import AturanFilterPaket


class FilterDestinasi(AturanFilterPaket):
    def terapkan(self, qs, p):
        return qs.filter(destinasi__icontains=p['destinasi']) if p.get('destinasi') else qs


class FilterKategori(AturanFilterPaket):
    def terapkan(self, qs, p):
        return qs.filter(kategori__in=p['kategori']) if p.get('kategori') else qs


class FilterHargaDurasi(AturanFilterPaket):
    def terapkan(self, qs, p):
        return qs.filter(durasi_hari__lte=p['durasi_maks'], harga__lte=p['harga_maks'])


class FilterTanggal(AturanFilterPaket):
    def terapkan(self, qs, p):
        f = {}
        if p.get('tanggal_dari'):
            f['jadwal__tanggal_berangkat__gte'] = p['tanggal_dari']
        if p.get('tanggal_sampai'):
            f['jadwal__tanggal_berangkat__lte'] = p['tanggal_sampai']
        # satu filter() supaya kedua batas berlaku pada jadwal yang sama
        return qs.filter(**f).distinct() if f else qs


# OCP: daftar aturan yang dijalankan berurutan.
ATURAN_DEFAULT = (FilterHargaDurasi(), FilterDestinasi(), FilterKategori(), FilterTanggal())

# Urutan pindah dari views.py ke sini (tetap berbentuk dict -> mudah ditambah).
URUTAN_PAKET = {
    'populer': ('-rating', '-created_at'),
    'termurah': ('harga', '-rating'),
    'termahal': ('-harga', '-rating'),
    'durasi': ('durasi_hari', '-rating'),
}


class PaketFilterService:
    def __init__(self, aturan=ATURAN_DEFAULT, urutan=URUTAN_PAKET):
        self._aturan = aturan      # DIP: daftar aturan bisa disuntik dari luar
        self._urutan = urutan

    def cari(self, queryset, parameter, urut):
        for aturan in self._aturan:
            queryset = aturan.terapkan(queryset, parameter)
        if urut not in self._urutan:
            urut = 'populer'
        return queryset.order_by(*self._urutan[urut])
