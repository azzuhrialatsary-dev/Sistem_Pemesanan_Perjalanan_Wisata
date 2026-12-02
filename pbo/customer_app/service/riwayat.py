"""
>>> DITAMBAHKAN (OCP): tab riwayat booking.

Dulu views.riwayat_booking memakai if / elif / else untuk tiap tab.
Menambah tab baru berarti MENGUBAH fungsi itu (melanggar OCP).
Sekarang tiap tab = satu class; tab baru cukup menambah class lalu
mendaftarkannya di REGISTRY_TAB.
"""

from django.db.models import Q

from .interfaces import RiwayatTab


class TabAktif(RiwayatTab):
    kode = 'aktif'

    def ambil(self, qs, hari_ini):
        # belum dibayar, atau sudah lunas tapi belum berangkat
        return qs.filter(
            Q(status='unpaid') | Q(status='paid', jadwal__tanggal_berangkat__gte=hari_ini)
        ).order_by('jadwal__tanggal_berangkat')


class TabSelesai(RiwayatTab):
    kode = 'selesai'

    def ambil(self, qs, hari_ini):
        return qs.filter(
            Q(status='completed') | Q(status='paid', jadwal__tanggal_berangkat__lt=hari_ini)
        ).order_by('-jadwal__tanggal_berangkat')


class TabDibatalkan(RiwayatTab):
    kode = 'dibatalkan'

    def ambil(self, qs, hari_ini):
        return qs.filter(status='cancelled').order_by('-jadwal__tanggal_berangkat')


REGISTRY_TAB = {t.kode: t for t in (TabAktif(), TabSelesai(), TabDibatalkan())}


class RiwayatService:
    def __init__(self, registry=REGISTRY_TAB):
        self._registry = registry

    def tab_valid(self, tab):
        return tab if tab in self._registry else 'aktif'

    def ambil(self, queryset, tab, hari_ini):
        return self._registry[self.tab_valid(tab)].ambil(queryset, hari_ini)
