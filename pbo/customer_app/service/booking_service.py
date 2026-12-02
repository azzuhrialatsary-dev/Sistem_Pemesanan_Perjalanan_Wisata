"""
>>> DITAMBAHKAN (SOLID): alur booking dipindah dari views.py ke service.

  - SRP : view cukup mengurus HTTP (request/response). Aturan bisnis
          "buat booking, kurangi kuota, bayar, terbitkan tiket" ada di sini.
  - DIP : BookingService menerima dependency lewat constructor
          (PaymentProcessor, KuotaManager, TiketIssuer) -> mudah diganti
          dan mudah dites memakai objek palsu (fake).
  - ISP : tiap dependency adalah kontrak kecil, bukan satu "god interface".
"""

from django.db import transaction

from .interfaces import KuotaManager, PaymentProcessor, TiketIssuer


# ---------------------------------------------------------
# Implementasi konkret Django ORM untuk kontrak di interfaces.py
# ---------------------------------------------------------
class DjangoKuotaManager(KuotaManager):
    def ambil(self, jadwal_id, jumlah):
        from ..models import Jadwal
        # >>> select_for_update: kunci baris supaya dua user yang booking
        # bersamaan tidak sama-sama lolos cek kuota (perbaikan race condition).
        jadwal = Jadwal.objects.select_for_update().get(id=jadwal_id)
        jadwal.kurangi_kuota(jumlah)  # melempar ValueError bila tidak cukup
        return jadwal

    def kembalikan(self, jadwal_id, jumlah):
        from ..models import Jadwal
        jadwal = Jadwal.objects.select_for_update().get(id=jadwal_id)
        jadwal.tambah_kuota(jumlah)


class DjangoTiketIssuer(TiketIssuer):
    def terbitkan(self, booking):
        from ..models import Tiket
        tiket, _ = Tiket.objects.get_or_create(booking=booking)
        return tiket


# ---------------------------------------------------------
# Service utama
# ---------------------------------------------------------
class BookingService:
    def __init__(self, kuota_manager: KuotaManager,
                payment_processor: PaymentProcessor,
                tiket_issuer: TiketIssuer):
        # DIP: yang disimpan adalah abstraksi, bukan class konkret.
        self._kuota = kuota_manager
        self._payment = payment_processor
        self._tiket = tiket_issuer

    @transaction.atomic
    def buat_booking(self, user, jadwal, jumlah):
        """Buat booking + kurangi kuota dalam satu transaksi.
        Melempar ValueError(pesan) bila kuota tidak cukup."""
        from ..models import Booking
        jadwal_terbaru = self._kuota.ambil(jadwal.id, jumlah)
        return Booking.objects.create(
            user=user, jadwal=jadwal_terbaru, jumlah_peserta=jumlah,
        )

    @transaction.atomic
    def bayar(self, booking):
        """Proses pembayaran, ubah status, terbitkan tiket.
        Mengembalikan True/False."""
        if booking.status == 'paid':          # sudah lunas, jangan dobel
            return True
        if not self._payment.proses(booking):
            return False
        booking.status = 'paid'
        booking.save()
        self._tiket.terbitkan(booking)
        return True
