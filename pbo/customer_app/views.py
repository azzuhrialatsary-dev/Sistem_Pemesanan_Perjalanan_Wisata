import math

from django.contrib.auth.views import redirect_to_login
from django.http import JsonResponse
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login as auth_login, logout as auth_logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages

from django.core.paginator import Paginator
from django.db.models import Count, Max, Q
from django.utils.dateparse import parse_date

from .models import User, Paket, Jadwal, Booking, TripPost, TripJoinRequest
from .forms import RegisterForm, BookingForm, TripPostForm, get_peserta_formset

# >>> DITAMBAHKAN (DIP/SRP): view bergantung pada service lewat container,
# bukan menulis aturan bisnis sendiri.
from .services.container import (
    get_auth_service, get_booking_service, get_paket_filter_service,
    get_riwayat_service, get_trip_service,
)
from .services.formatters import format_rupiah

# =========================================================
# HALAMAN UMUM (TIDAK BUTUH LOGIN)
# =========================================================

KATEGORI_BERANDA = [
    ('pantai', 'Pantai', 'waves'),
    ('gunung', 'Gunung', 'mountain'),
    ('budaya', 'Budaya', 'landmark'),
    ('kuliner', 'Kuliner', 'utensils-crossed'),
]


def home(request):
    paket_populer = Paket.objects.order_by('-rating', '-created_at')[:6]

    jumlah = dict(
        Paket.objects.order_by().values_list('kategori').annotate(n=Count('id'))
    )
    kategori_list = [
        {'kode': kode, 'label': label, 'ikon': ikon, 'jumlah': jumlah.get(kode, 0)}
        for kode, label, ikon in KATEGORI_BERANDA
    ]

    return render(request, 'customer/home.html', {
        'paket_populer': paket_populer,
        'kategori_list': kategori_list,
        'total_paket': Paket.objects.count(),
        'banner_paket': Paket.objects.exclude(foto='').exclude(foto__isnull=True)[:2],
    })


PAKET_PER_HALAMAN = 6

# >>> DITAMBAHKAN (OCP): daftar urutan valid dibaca dari service, bukan di-hardcode lagi
from .services.paket_filter import URUTAN_PAKET as URUTAN_PAKET_TERSEDIA

# >>> DIHAPUS (SRP/OCP): URUTAN_PAKET pindah ke services/paket_filter.py


def _ke_int(nilai, default):
    try:
        return int(nilai)
    except (TypeError, ValueError):
        return default


def _ke_tanggal(nilai):
    try:
        return parse_date(nilai or '')
    except ValueError:
        return None


def daftar_paket(request):
    semua = Paket.objects.all()

    # batas slider diambil dari data paket yang ada
    batas = semua.aggregate(durasi=Max('durasi_hari'), harga=Max('harga'))
    durasi_max_db = batas['durasi'] or 7
    harga_max_db = max(500000, math.ceil((batas['harga'] or 0) / 500000) * 500000)

    # ---- baca filter dari URL ----
    destinasi = request.GET.get('destinasi', '').strip()
    kategori_valid = dict(Paket.KATEGORI_CHOICES)
    kategori_dipilih = [k for k in request.GET.getlist('kategori') if k in kategori_valid]
    # 'tanggal' (satu tanggal) berasal dari search bar di beranda
    tanggal_dari = _ke_tanggal(request.GET.get('tanggal_dari') or request.GET.get('tanggal'))
    tanggal_sampai = _ke_tanggal(request.GET.get('tanggal_sampai'))
    durasi_maks = min(_ke_int(request.GET.get('durasi_maks'), durasi_max_db), durasi_max_db)
    harga_maks = min(_ke_int(request.GET.get('harga_maks'), harga_max_db), harga_max_db)
    # >>> DIUBAH (OCP): validasi 'urut' kini ditangani PaketFilterService
    urut = request.GET.get('urut', 'populer')
    service_filter = get_paket_filter_service()
    if urut not in URUTAN_PAKET_TERSEDIA:
        urut = 'populer'

    # ---- terapkan filter ----
    # >>> DIUBAH (SRP/OCP): blok if-if-if filter dipindah ke PaketFilterService.
    # Menambah filter baru = menambah class AturanFilterPaket, view ini tidak berubah.
    paket_list = service_filter.cari(semua, {
        'destinasi': destinasi,
        'kategori': kategori_dipilih,
        'tanggal_dari': tanggal_dari,
        'tanggal_sampai': tanggal_sampai,
        'durasi_maks': durasi_maks,
        'harga_maks': harga_maks,
    }, urut)

    # ---- halaman ----
    paginator = Paginator(paket_list, PAKET_PER_HALAMAN)
    page_obj = paginator.get_page(request.GET.get('page'))

    # pilihan dropdown destinasi
    destinasi_list = list(
        semua.order_by('destinasi').values_list('destinasi', flat=True).distinct()
    )
    if destinasi and destinasi not in destinasi_list:
        destinasi_list.append(destinasi)

    # query string tanpa 'page', dipakai link nomor halaman
    params = request.GET.copy()
    params.pop('page', None)

    return render(request, 'customer/tours_list.html', {
        'page_obj': page_obj,
        'total': paginator.count,
        'query_string': params.urlencode(),
        'destinasi_list': destinasi_list,
        'destinasi_dicari': destinasi,
        'kategori_pilihan': Paket.KATEGORI_CHOICES,
        'kategori_dipilih': kategori_dipilih,
        'tanggal_dari': tanggal_dari.isoformat() if tanggal_dari else '',
        'tanggal_sampai': tanggal_sampai.isoformat() if tanggal_sampai else '',
        'durasi_maks': durasi_maks,
        'durasi_max_db': durasi_max_db,
        'harga_maks': harga_maks,
        'harga_max_db': harga_max_db,
        # >>> DIUBAH (SRP/DRY): memakai format_rupiah() terpusat
        'harga_maks_label': format_rupiah(harga_maks, dengan_prefix=False),
        'urut': urut,
    })


def detail_paket(request, paket_id):
    paket = get_object_or_404(Paket, id=paket_id)
    itinerary_list = paket.itinerary.all()
    jadwal_list = paket.jadwal.all()

    return render(request, 'customer/tour_detail.html', {
        'paket': paket,
        'itinerary_list': itinerary_list,
        'jadwal_list': jadwal_list,
    })


# =========================================================
# AUTENTIKASI
# =========================================================

def register_view(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            auth_login(request, user)
            messages.success(request, "Akun berhasil dibuat, selamat datang!")
            return redirect('home')
    else:
        form = RegisterForm()

    return render(request, 'accounts/register.html', {'form': form})


def login_view(request):
    if request.method == 'POST':
        identitas = request.POST.get('username', '').strip()
        password = request.POST.get('password')

        # >>> DIUBAH (SRP): logika "login pakai email ATAU username" pindah ke
        # AuthService. Baris authenticate() yang tertulis dobel juga dihapus.
        user = get_auth_service().login(request, identitas, password)

        if user is not None:
            auth_login(request, user)
            next_url = request.GET.get('next') or 'home'
            return redirect(next_url)
        else:
            messages.error(request, "Username atau password salah.")

    return render(request, 'accounts/login.html')


def logout_view(request):
    auth_logout(request)
    return redirect('home')


# =========================================================
# BOOKING, PEMBAYARAN, TIKET (BUTUH LOGIN)
# =========================================================

@login_required
def buat_booking(request, jadwal_id):
    """
    Tahap 1: pengguna pilih jadwal dari halaman detail paket,
    lalu masukkan jumlah peserta di sini.
    Kuota langsung dikurangi saat ini juga (supaya tidak dobel booking
    oleh orang lain), bukan menunggu sampai bayar.
    """
    jadwal = get_object_or_404(Jadwal, id=jadwal_id)

    if request.method == 'POST':
        form = BookingForm(request.POST)
        if form.is_valid():
            jumlah = form.cleaned_data['jumlah_peserta']

            # >>> DIUBAH (SRP/DIP): cek kuota + buat booking + kurangi kuota kini satu
            # transaksi atomik di BookingService (sebelumnya 3 langkah terpisah di view).
            try:
                booking = get_booking_service().buat_booking(request.user, jadwal, jumlah)
                return redirect('isi_peserta', booking_id=booking.id)
            except ValueError:
                jadwal.refresh_from_db()
                messages.error(request, f"Kuota tidak mencukupi. Sisa kuota: {jadwal.kuota_tersisa}")
    else:
        form = BookingForm()

    return render(request, 'customer/booking.html', {
        'jadwal': jadwal,
        'form': form,
    })


@login_required
def isi_peserta(request, booking_id):
    """
    Tahap 2: isi nama dan identitas tiap peserta, jumlah formnya
    menyesuaikan booking.jumlah_peserta.
    """
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)

    jumlah_kosong = max(booking.jumlah_peserta - booking.peserta.count(), 0)
    PesertaFormSet = get_peserta_formset(jumlah_kosong)

    if request.method == 'POST':
        formset = PesertaFormSet(request.POST, instance=booking)
        if formset.is_valid():
            formset.save()
            return redirect('payment', booking_id=booking.id)
    else:
        formset = PesertaFormSet(instance=booking)

    return render(request, 'customer/isi_peserta.html', {
        'booking': booking,
        'formset': formset,
    })


@login_required
def payment(request, booking_id):
    """
    Tahap 3: ringkasan dan tombol "Konfirmasi Pembayaran" (simulasi,
    tanpa payment gateway asli).
    """
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)

    if request.method == 'POST':
        # >>> DIUBAH (DIP/OCP): pembayaran lewat BookingService + PaymentProcessor.
        # Ganti metode bayar cukup lewat container (mis. get_booking_service('transfer')).
        if get_booking_service().bayar(booking):
            messages.success(request, "Pembayaran berhasil dikonfirmasi!")
            return redirect('lihat_tiket', booking_id=booking.id)
        messages.error(request, "Pembayaran gagal, silakan coba lagi.")

    return render(request, 'customer/payment.html', {
        'booking': booking,
    })


@login_required
def lihat_tiket(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)

    if booking.status != 'paid':
        messages.info(request, "Pesanan ini belum lunas.")
        return redirect('payment', booking_id=booking.id)

    return render(request, 'customer/ticket.html', {
        'booking': booking,
        'tiket': booking.tiket,
    })


# >>> DIHAPUS (OCP): TAB_RIWAYAT pindah ke REGISTRY_TAB di services/riwayat.py


@login_required
def riwayat_booking(request):
    # >>> DIUBAH (OCP): if/elif/else per tab diganti RiwayatService + class per tab
    # (services/riwayat.py). Tab baru = class baru, view ini tidak perlu diubah.
    service = get_riwayat_service()
    tab = service.tab_valid(request.GET.get('tab', 'aktif'))

    hari_ini = timezone.localdate()
    semua = (Booking.objects
            .filter(user=request.user)
            .select_related('jadwal', 'jadwal__paket'))

    booking_list = service.ambil(semua, tab, hari_ini)

    return render(request, 'customer/riwayat.html', {
        'tab': tab,
        'booking_list': booking_list,
    })


# =========================================================
# TRIP MATCHMAKER
# =========================================================

TAB_TRIP = ('jelajah', 'posting', 'permintaan')


def _url_tab(tab):
    return f"{reverse('daftar_trip_matchmaker')}?tab={tab}"


def _trip_untuk_dijelajahi(request):
    """Trip yang muncul sebagai kartu swipe: belum lewat, masih ada slot,
    bukan milik sendiri, belum pernah diajukan, dan belum di-swipe kiri."""
    # >>> DIUBAH (SRP/DIP): query dipindah ke TripService.trip_untuk_dijelajahi()
    dilewati = request.session.get('trip_dilewati', [])
    return get_trip_service().trip_untuk_dijelajahi(request.user, dilewati)


def daftar_trip_matchmaker(request):
    tab = request.GET.get('tab', 'jelajah')
    if tab not in TAB_TRIP:
        tab = 'jelajah'

    # tab Posting Trip dan Permintaan Saya butuh login
    if tab != 'jelajah' and not request.user.is_authenticated:
        return redirect_to_login(request.get_full_path())

    konteks = {'tab': tab}

    if tab == 'jelajah':
        konteks['trip_list'] = _trip_untuk_dijelajahi(request)

    elif tab == 'posting':
        if request.method == 'POST':
            form = TripPostForm(request.POST, request.FILES)
            if form.is_valid():
                trip = form.save(commit=False)
                trip.user = request.user
                trip.save()
                messages.success(request, "Trip berhasil diposting. Tunggu teman yang tertarik bergabung!")
                return redirect(_url_tab('permintaan'))
        else:
            form = TripPostForm()
        konteks['form'] = form

    else:  # permintaan
        konteks['masuk'] = (TripJoinRequest.objects
                            .filter(trip_post__user=request.user)
                            .select_related('user', 'trip_post')
                            .order_by('-created_at'))
        konteks['keluar'] = (TripJoinRequest.objects
                            .filter(user=request.user)
                            .select_related('trip_post', 'trip_post__user')
                            .order_by('-created_at'))

    return render(request, 'customer/matchmaker.html', konteks)


def _proses_gabung(trip, user):
    """Aturan pengajuan gabung. Mengembalikan (berhasil, pesan)."""
    # >>> DIUBAH (SRP/DIP): aturan bisnis dipindah ke TripService.ajukan_gabung()
    return get_trip_service().ajukan_gabung(trip, user)


@login_required
def ajukan_gabung_trip(request, trip_id):
    trip = get_object_or_404(TripPost, id=trip_id)
    berhasil, pesan = _proses_gabung(trip, request.user)
    (messages.success if berhasil else messages.error)(request, pesan)
    return redirect('daftar_trip_matchmaker')


@require_POST
def swipe_trip(request, trip_id):
    """Dipanggil lewat JavaScript saat kartu di-swipe (atau tombol X / hati ditekan)."""
    trip = get_object_or_404(TripPost, id=trip_id)
    arah = request.POST.get('arah')

    if arah == 'kiri':
        dilewati = request.session.get('trip_dilewati', [])
        if trip.id not in dilewati:
            dilewati.append(trip.id)
            request.session['trip_dilewati'] = dilewati
        return JsonResponse({'ok': True})

    if arah == 'kanan':
        if not request.user.is_authenticated:
            login_url = f"{reverse('login')}?next={_url_tab('jelajah')}"
            return JsonResponse({'ok': False, 'login': login_url}, status=401)
        berhasil, pesan = _proses_gabung(trip, request.user)
        return JsonResponse({'ok': berhasil, 'pesan': pesan})

    return JsonResponse({'ok': False, 'pesan': 'Arah swipe tidak valid.'}, status=400)


@login_required
@require_POST
def respon_permintaan_trip(request, req_id, aksi):
    # hanya pembuat trip yang boleh menerima/menolak
    permintaan = get_object_or_404(TripJoinRequest, id=req_id, trip_post__user=request.user)
    nama = permintaan.user.first_name or permintaan.user.username

    if permintaan.status != 'pending':
        messages.info(request, "Permintaan ini sudah diproses.")
    elif aksi == 'terima':
        try:
            permintaan.terima()
            messages.success(request, f"{nama} diterima di trip \"{permintaan.trip_post.judul}\".")
        except ValueError as e:
            messages.error(request, str(e))
    else:
        permintaan.tolak()
        messages.success(request, f"Permintaan dari {nama} ditolak.")

    return redirect(_url_tab('permintaan'))
