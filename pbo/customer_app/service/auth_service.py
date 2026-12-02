"""
>>> DITAMBAHKAN (SRP): logika "login pakai email ATAU username"
dipindah dari views.login_view. View hanya mengurus form & redirect.
"""

from django.contrib.auth import authenticate


class AuthService:
    def __init__(self, user_model):
        self._user_model = user_model   # DIP: model user disuntik dari luar

    def _cari_username(self, identitas):
        if '@' in identitas:
            pengguna = self._user_model.objects.filter(email__iexact=identitas).first()
            if pengguna:
                return pengguna.username
        return identitas

    def login(self, request, identitas, password):
        """Mengembalikan user bila berhasil, None bila gagal."""
        username = self._cari_username((identitas or '').strip())
        # (baris authenticate dobel di kode lama sudah dihapus)
        return authenticate(request, username=username, password=password)
