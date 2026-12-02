"""
customer_app/koleksi.py

[FILE BARU - DITAMBAHKAN] Modul khusus untuk materi KOLEKSI dan GENERICS.

Isi modul ini:
  GENERICS  : TypeVar, Generic[T], Protocol, fungsi generic
  KOLEKSI   : list, dict, set, tuple, deque, Counter, defaultdict

Modul ini murni Python (tidak bergantung pada Django), jadi bisa diuji
sendiri, lalu dipakai oleh models.py, views.py, dan admin_app/views.py.
"""
from collections import Counter, defaultdict, deque
from typing import (
    Callable, Dict, Generic, Hashable, Iterable, Iterator, List,
    Optional, Protocol, Tuple, TypeVar,
)


# =========================================================
# GENERICS: TYPE VARIABLE
# T = tipe elemen apa saja (Paket, Jadwal, Booking, str, int, dst)
# K = tipe kunci (harus hashable, karena dipakai sebagai kunci dict)
# Satu class/fungsi ditulis SEKALI, lalu dipakai untuk banyak tipe
# data tanpa menulis ulang. Inilah inti dari generics.
# =========================================================
T = TypeVar('T')
K = TypeVar('K', bound=Hashable)


# =========================================================
# GENERICS + POLYMORPHISM: Protocol
# Protocol menyatakan "objek apa pun yang punya get_ringkasan()".
# Paket dan TripPost sama-sama punya method itu, jadi keduanya
# otomatis cocok dengan tipe PunyaRingkasan.
# R dibatasi (bound) hanya untuk tipe yang cocok dengan Protocol.
# =========================================================
class PunyaRingkasan(Protocol):
    def get_ringkasan(self) -> str: ...


R = TypeVar('R', bound=PunyaRingkasan)


def kumpulkan_ringkasan(objek_list: Iterable[R]) -> List[str]:
    """Fungsi generic: terima Paket / TripPost / tipe lain yang punya get_ringkasan()."""
    return [obj.get_ringkasan() for obj in objek_list]


# =========================================================
# GENERICS #1: Repository[T]
# Penyimpan objek generik berbasis DICT (kunci -> objek).
# Repository[Paket] hanya berisi Paket, Repository[Jadwal] hanya
# berisi Jadwal, tapi kodenya cukup ditulis satu kali di sini.
# =========================================================
class Repository(Generic[T]):
    def __init__(self, items: Optional[Iterable[T]] = None,
                 kunci: Callable[[T], Hashable] = lambda obj: obj.pk):
        self._data: Dict[Hashable, T] = {}          # KOLEKSI: dict
        self._kunci = kunci
        for item in items or []:
            self.tambah(item)

    def tambah(self, item: T) -> None:
        self._data[self._kunci(item)] = item

    def ambil(self, kunci: Hashable) -> Optional[T]:
        return self._data.get(kunci)

    def hapus(self, kunci: Hashable) -> bool:
        return self._data.pop(kunci, None) is not None

    def cari(self, syarat: Callable[[T], bool]) -> List[T]:
        """Filter generik: syarat = fungsi yang menerima T lalu mengembalikan bool."""
        return [item for item in self._data.values() if syarat(item)]

    def semua(self) -> List[T]:
        return list(self._data.values())

    def __len__(self) -> int:
        return len(self._data)

    def __iter__(self) -> Iterator[T]:
        return iter(self._data.values())

    def __contains__(self, kunci: Hashable) -> bool:
        return kunci in self._data


# =========================================================
# GENERICS #2: RiwayatTerakhir[T]
# Daftar "terakhir dilihat" dengan batas maksimal. Memakai DEQUE
# (antrian dua arah) dengan maxlen, jadi item paling lama otomatis
# terbuang saat penuh. Dipakai untuk "Paket yang Baru Dilihat".
# =========================================================
class RiwayatTerakhir(Generic[T]):
    def __init__(self, batas: int = 5, awal: Optional[Iterable[T]] = None):
        # KOLEKSI: deque dengan maxlen
        self._antrian: 'deque[T]' = deque(awal or [], maxlen=batas)

    def catat(self, item: T) -> None:
        """Item yang sama dipindah ke posisi terbaru (tidak dobel)."""
        if item in self._antrian:
            self._antrian.remove(item)
        self._antrian.appendleft(item)               # terbaru di depan

    def daftar(self) -> List[T]:
        return list(self._antrian)

    def __len__(self) -> int:
        return len(self._antrian)


# =========================================================
# GENERICS #3: fungsi-fungsi generic pengolah koleksi
# =========================================================
def kelompokkan(items: Iterable[T], kunci: Callable[[T], K]) -> Dict[K, List[T]]:
    """
    Kelompokkan item berdasarkan kunci. Contoh:
      kelompokkan(daftar_paket, lambda p: p.kategori)
      -> {'pantai': [..], 'gunung': [..]}
    Memakai defaultdict(list): kunci baru otomatis dibuatkan list kosong.
    """
    hasil: Dict[K, List[T]] = defaultdict(list)      # KOLEKSI: defaultdict
    for item in items:
        hasil[kunci(item)].append(item)
    return dict(hasil)


def hitung(items: Iterable[T], kunci: Callable[[T], K]) -> 'Counter[K]':
    """Hitung kemunculan tiap kunci (KOLEKSI: Counter)."""
    return Counter(kunci(item) for item in items)


def peringkat(penghitung: 'Counter[K]', jumlah: int = 5) -> List[Tuple[K, int]]:
    """N teratas dari Counter -> list tuple (kunci, jumlah)."""
    return penghitung.most_common(jumlah)


def unik_berurutan(items: Iterable[T]) -> Tuple[T, ...]:
    """
    Buang duplikat tetapi urutan asli tetap terjaga.
    set dipakai untuk mengecek duplikat dengan cepat, hasilnya tuple
    (KOLEKSI: set + tuple) karena datanya tidak perlu diubah lagi.
    """
    terlihat: set = set()
    hasil: List[T] = []
    for item in items:
        if item not in terlihat:
            terlihat.add(item)
            hasil.append(item)
    return tuple(hasil)