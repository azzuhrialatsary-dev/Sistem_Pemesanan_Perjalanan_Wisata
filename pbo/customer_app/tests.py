# from django.test import TestCase

# # Create your tests here.

"""
>>> DITAMBAHKAN (DIP): contoh tes yang memanfaatkan SOLID.
Karena BookingService bergantung pada abstraksi (bukan Django ORM / payment asli),
kita bisa menyuntik objek palsu (Fake) tanpa menyentuh database.
Jalankan:  python manage.py test customer_app
"""

from types import SimpleNamespace

from django.test import SimpleTestCase

from .services.booking_service import BookingService
from .services.formatters import format_rupiah
from .services.interfaces import KuotaManager, PaymentProcessor, TiketIssuer
from .services.payment import SimulasiPayment, TransferBankPayment, buat_payment_processor
from .services.riwayat import REGISTRY_TAB, RiwayatService


# ---- Fake: pengganti dependency (DIP) ----
class FakeKuota(KuotaManager):
    def ambil(self, jadwal_id, jumlah): return SimpleNamespace(id=jadwal_id)
    def kembalikan(self, jadwal_id, jumlah): pass


class FakePayment(PaymentProcessor):
    def __init__(self, hasil): self.hasil = hasil
    def proses(self, booking): return self.hasil


class FakeTiket(TiketIssuer):
    def __init__(self): self.dipanggil = False
    def terbitkan(self, booking): self.dipanggil = True


class FakeBooking:
    def __init__(self): self.status = 'unpaid'; self.disimpan = False
    def save(self): self.disimpan = True


class FormatRupiahTest(SimpleTestCase):
    def test_format(self):
        self.assertEqual(format_rupiah(1500000), "Rp 1.500.000")
        self.assertEqual(format_rupiah(1500000, dengan_prefix=False), "1.500.000")


class PaymentLSPTest(SimpleTestCase):
    def test_semua_processor_bisa_saling_menggantikan(self):
        # LSP: semua turunan PaymentProcessor mengembalikan bool
        for kode in ('simulasi', 'transfer'):
            self.assertIsInstance(buat_payment_processor(kode).proses(FakeBooking()), bool)


class BookingServiceTest(SimpleTestCase):
    def test_bayar_sukses_menerbitkan_tiket(self):
        tiket = FakeTiket(); b = FakeBooking()
        svc = BookingService(FakeKuota(), FakePayment(True), tiket)
        self.assertTrue(svc.bayar(b))
        self.assertEqual(b.status, 'paid'); self.assertTrue(tiket.dipanggil)

    def test_bayar_gagal_tidak_mengubah_status(self):
        tiket = FakeTiket(); b = FakeBooking()
        svc = BookingService(FakeKuota(), FakePayment(False), tiket)
        self.assertFalse(svc.bayar(b))
        self.assertEqual(b.status, 'unpaid'); self.assertFalse(tiket.dipanggil)


class RiwayatOCPTest(SimpleTestCase):
    def test_tab_tidak_dikenal_jatuh_ke_aktif(self):
        self.assertEqual(RiwayatService().tab_valid('ngawur'), 'aktif')

    def test_semua_tab_terdaftar(self):
        self.assertEqual(set(REGISTRY_TAB), {'aktif', 'selesai', 'dibatalkan'})
