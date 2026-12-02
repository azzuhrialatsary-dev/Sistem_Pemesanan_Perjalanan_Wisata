# """
# >>> DITAMBAHKAN (SOLID): file baru berisi abstraksi (kontrak) kecil.

# Prinsip yang diterapkan di file ini:
#   - ISP (Interface Segregation): kontrak dipecah kecil-kecil, satu kontrak
#     satu tanggung jawab. Class yang hanya butuh "bayar" tidak dipaksa
#     mengimplementasikan "refund", "kuota", dan lain-lain.
#   - DIP (Dependency Inversion): service di level atas bergantung pada
#     kontrak ini, bukan pada class konkret (Django ORM / simulasi bayar).
#   - LSP (Liskov Substitution): semua turunan WAJIB bisa menggantikan
#     kontraknya tanpa mengubah perilaku yang dijanjikan (lihat docstring).
# """

# from abc import ABC, abstractmethod


# # ---------------------------------------------------------
# # ISP: kontrak untuk objek yang bisa diringkas.
# # Dulu hanya "kebetulan" sama nama (Paket.get_ringkasan & TripPost.get_ringkasan).
# # Sekarang ada kontraknya, jadi Paket dan TripPost dijamin bisa saling
# # menggantikan di kode yang cuma butuh teks ringkasan (LSP).
# # ---------------------------------------------------------
# class Ringkasan:
#     # Catatan: sengaja BUKAN ABC. Model Django punya metaclass sendiri
#     # (ModelBase) yang bentrok dengan ABCMeta, jadi kontrak ini memakai
#     # NotImplementedError sebagai pengganti @abstractmethod.
#     def get_ringkasan(self) -> str:
#         """Selalu mengembalikan str satu baris, tidak pernah None / error."""
#         raise NotImplementedError


# # ---------------------------------------------------------
# # ISP: kontrak pemroses pembayaran (HANYA urusan membayar).
# # ---------------------------------------------------------
# class PaymentProcessor(ABC):
#     @abstractmethod
#     def proses(self, booking) -> bool:
#         """
#         Memproses pembayaran sebuah booking.
#         Kontrak (LSP): mengembalikan True bila sukses, False bila gagal.
#         Tidak boleh melempar error untuk kegagalan biasa.
#         """


# # ---------------------------------------------------------
# # ISP: kontrak pengelola kuota (HANYA urusan kuota jadwal).
# # ---------------------------------------------------------
# class KuotaManager(ABC):
#     @abstractmethod
#     def ambil(self, jadwal_id: int, jumlah: int):
#         """Mengurangi kuota. Melempar ValueError bila kuota tidak cukup.
#         Mengembalikan objek jadwal terbaru."""

#     @abstractmethod
#     def kembalikan(self, jadwal_id: int, jumlah: int) -> None:
#         """Menambah kembali kuota (misal booking dibatalkan)."""


# # ---------------------------------------------------------
# # ISP: kontrak penerbit tiket (HANYA urusan tiket).
# # ---------------------------------------------------------
# class TiketIssuer(ABC):
#     @abstractmethod
#     def terbitkan(self, booking):
#         """Menerbitkan tiket untuk booking yang sudah lunas."""


# # ---------------------------------------------------------
# # ISP: kontrak satu "tab" riwayat booking (dipakai di riwayat.py).
# # ---------------------------------------------------------
# class RiwayatTab(ABC):
#     kode: str = ''

#     @abstractmethod
#     def ambil(self, queryset, hari_ini):
#         """Menyaring & mengurutkan queryset booking untuk tab ini."""


# # ---------------------------------------------------------
# # ISP: kontrak satu aturan filter paket (dipakai di paket_filter.py).
# # ---------------------------------------------------------
# class AturanFilterPaket(ABC):
#     @abstractmethod
#     def terapkan(self, queryset, parameter):
#         """Menerapkan filter ke queryset dan mengembalikan queryset baru."""
