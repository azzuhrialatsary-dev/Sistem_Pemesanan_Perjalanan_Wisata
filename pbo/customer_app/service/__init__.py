"""
>>> DITAMBAHKAN (SOLID): package baru `services`.

Isi package ini adalah "lapisan bisnis" yang dipisah dari views.py dan models.py:
  - interfaces.py      -> abstraksi kecil (ISP, DIP, LSP)
  - formatters.py      -> format Rupiah di satu tempat (SRP / DRY)
  - payment.py         -> pemroses pembayaran yang bisa diganti (OCP, LSP, DIP)
  - booking_service.py -> alur booking & pembayaran (SRP, DIP)
  - paket_filter.py    -> pencarian/filter paket (SRP, OCP)
  - riwayat.py         -> tab riwayat booking (OCP)
  - auth_service.py    -> logika login email/username (SRP)
  - trip_service.py    -> logika Trip Matchmaker (SRP, DIP)
  - container.py       -> tempat merakit dependency (DIP)
"""