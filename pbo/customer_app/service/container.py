"""
>>> DITAMBAHKAN (DIP): "composition root" -- satu-satunya tempat yang tahu
class konkret mana yang dipakai. View cukup memanggil fungsi get_*() ini.
Mau ganti SimulasiPayment -> TransferBankPayment? Ubah di sini saja.
"""

from .auth_service import AuthService
from .booking_service import BookingService, DjangoKuotaManager, DjangoTiketIssuer
from .paket_filter import PaketFilterService
from .payment import buat_payment_processor
from .riwayat import RiwayatService
from .trip_service import TripService


def get_booking_service(metode_bayar='simulasi'):
    return BookingService(
        kuota_manager=DjangoKuotaManager(),
        payment_processor=buat_payment_processor(metode_bayar),
        tiket_issuer=DjangoTiketIssuer(),
    )


def get_paket_filter_service():
    return PaketFilterService()


def get_riwayat_service():
    return RiwayatService()


def get_auth_service():
    from ..models import User
    return AuthService(User)


def get_trip_service():
    from ..models import TripPost, TripJoinRequest
    return TripService(TripPost, TripJoinRequest)
