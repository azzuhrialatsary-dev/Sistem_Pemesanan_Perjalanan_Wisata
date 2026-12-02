"""
>>> DITAMBAHKAN (SOLID): pemroses pembayaran yang bisa ditukar-tukar.

  - OCP : mau menambah metode bayar baru (transfer bank, e-wallet, Midtrans)
          cukup MENAMBAH class baru di file ini lalu mendaftarkannya di
          REGISTRY_PEMBAYARAN. Tidak ada kode lama yang diubah.
  - LSP : semua class di sini mengikuti kontrak PaymentProcessor
          (return True/False), jadi bisa saling menggantikan.
  - DIP : BookingService hanya tahu PaymentProcessor, bukan class konkretnya.
"""

from .interfaces import PaymentProcessor


class SimulasiPayment(PaymentProcessor):
    """Pembayaran simulasi (sama seperti perilaku lama: selalu sukses)."""

    def proses(self, booking) -> bool:
        return True


class TransferBankPayment(PaymentProcessor):
    """
    Contoh ekstensi OCP: metode lain ditambah tanpa mengubah BookingService.
    Di dunia nyata di sini dipanggil API bank / payment gateway.
    """

    def proses(self, booking) -> bool:
        # TODO: panggil API payment gateway sungguhan.
        return True


# OCP: daftar metode bayar. Tambah baris baru = metode baru.
REGISTRY_PEMBAYARAN = {
    'simulasi': SimulasiPayment,
    'transfer': TransferBankPayment,
}


def buat_payment_processor(kode='simulasi') -> PaymentProcessor:
    return REGISTRY_PEMBAYARAN[kode]()
