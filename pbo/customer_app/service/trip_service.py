"""
>>> DITAMBAHKAN (SRP / DIP): logika Trip Matchmaker dipindah dari views.py.
Fungsi _proses_gabung dan _trip_untuk_dijelajahi sebelumnya ada di views.py,
sekarang jadi service sehingga bisa dipakai ulang & dites tanpa HTTP.
"""

from django.utils import timezone


class TripService:
    def __init__(self, trip_model, join_model):
        # DIP: model disuntik lewat constructor, bukan di-import keras di dalam logika
        self._trip = trip_model
        self._join = join_model

    def trip_untuk_dijelajahi(self, user, dilewati):
        """Trip yang muncul sebagai kartu swipe: belum lewat, masih ada slot,
        bukan milik sendiri, belum pernah diajukan, dan belum di-swipe kiri."""
        qs = (self._trip.objects
              .filter(tanggal_berangkat__gte=timezone.localdate())
              .exclude(id__in=dilewati)
              .select_related('user'))
        if user.is_authenticated:
            sudah = list(self._join.objects.filter(user=user)
                         .values_list('trip_post_id', flat=True))
            qs = qs.exclude(user=user).exclude(id__in=sudah)
        return [t for t in qs.order_by('-created_at') if t.sisa_kuota_teman() > 0]

    def ajukan_gabung(self, trip, user):
        """Aturan pengajuan gabung. Mengembalikan (berhasil, pesan)."""
        if trip.user == user:
            return False, "Tidak bisa mengajukan gabung ke trip buatan sendiri."
        if self._join.objects.filter(trip_post=trip, user=user).exists():
            return False, "Kamu sudah pernah mengajukan gabung ke trip ini."
        if trip.sisa_kuota_teman() <= 0:
            return False, "Kuota trip ini sudah penuh."
        self._join.objects.create(trip_post=trip, user=user)
        return True, "Pengajuan gabung berhasil dikirim, menunggu persetujuan."
