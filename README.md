# Français — carnet de vocabulaire

Kişisel Fransızca kelime defteri ve aralıklı tekrar (SRS) uygulaması. Tek sayfa, bağımlılıksız.

- `index.html` — uygulama (Accueil · Dictionnaire · Ajouter · Statistiques)
- `data/seed.json` — temel sözlük (1965 kart), `tools/build_seed.py` ile üretilir
- `sources/` — ham kaynaklar (TXT listeleri + kelime defteri PDF'inden çıkarılan `kelime_defteri.json`)

## Veriyi yeniden üretmek
```
python3 tools/extract_pdf.py      # PDF → sources/kelime_defteri.json (pdfplumber)
python3 tools/build_seed.py sources data/seed.json
```

## Tekrar algoritması
Basamaklar: 1 · 3 · 7 · 14 · 30 · 60 gün. Yeni/öğrenmedeki kart: Je ne savais pas → 2 dk, Difficile → 1 g,
Bien → 3 g, Facile → 7 g. Tekrardaki kart: Difficile bir basamak geri, Bien bir ileri, Facile iki ileri;
Je ne savais pas öğrenme aşamasına döndürür. 14 gün ve üstü = « acquis ».

Kullanıcı verisi (düzenlemeler, eklenen kelimeler, ilerleme) tarayıcıda ve Claude artifact veritabanında
saklanır; İstatistik sayfasından JSON olarak dışa/içe aktarılabilir.

## Telefona kurmak (PWA)
GitHub Pages'te yayınlanır: repo → Settings → Pages → Branch `main` / root.
Sonra iPhone'da Safari ile `https://atestokhay.github.io/francais/` adresini aç → Paylaş → **Ana Ekrana Ekle**.
Uygulama tam ekran ve çevrimdışı açılır; veriler o cihazda saklanır (İstatistik → Exporter ile yedek al).
