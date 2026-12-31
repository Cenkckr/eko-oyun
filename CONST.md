# CONST.md — Değişmez Proje Gerçekleri ve Sistem Sabitleri

> [!NOTE]
> Bu dosya projenin teknik mimarisini, değiştirilemez kurallarını, sistem sabitlerini ve temel kısıtlarını tanımlar.
> Bu dosyadaki kurallar ve sınırlar kullanıcı onayı olmaksızın gevşetilemez veya çiğnenemez.

---

## 1. Proje Kimliği ve Temel Amaç
- **Proje Adı:** eko oyun
- **Oluşturulma Tarihi:** 2026-12-31 14:28
- **Açıklama:** Deterministik (seed destekli), eksik-bilgili ve hibrit evrimsel çok ajanlı kaynak ticaretli strateji (IPD + bilateral kaynak takası) simülasyon arenası (Python 3.12). Sabit kıyaslama ajanları ile evrimleşen genomlu ajanlar sezonlar boyunca yarışır, Elo sıralanır ve çevrimdışı HTML raporu üretilir.

---

## 2. Değişmez Mimari Kurallar ve Kısıtlar
- **Çalışma Zamanı Bağımsızlığı:** Saf Python 3.12+ standart kütüphanesi kullanılır; çalışma zamanında sıfır harici bağımlılık vardır (yalnızca geliştirme/doğrulama için `pytest`, `ruff`, `mypy`).
- **Tam Determinizm:** Aynı `seed` ve konfigürasyon her zaman birebir aynı maç tekrarlarını (`replays.json`), Elo sıralamalarını ve evrim soy ağaçlarını üretir; ajan RNG'leri motor RNG'sinden ve birbirinden `_derive_seed` ile izoledir.
- **Eksik Bilgi Sınırı:** `RoundObservation` asla rakibin gizli değerlemesini (`v_energy`, `v_data`), altın bakiyesini veya envanter miktarlarını sızdırmaz.
- **Mutabakat Sırası ve Kural Bütünlüğü:** Her turda doğrulanmış bilateral ticaret mutabakatı IPD ödemelerinden önce uygulanır; katı doğrulayıcı (`validator.py`) kuralları çiğnenemez.
- **Çevrimdışı Raporlama:** `arena_report.html` dış CDN veya sunucu bağımlılığı olmadan tek dosya olarak çalışır.

---

## 3. Sistem Sabitleri ve Konfigürasyon Sınırları
- **Başlangıç Durumu:** `initial_gold = 100.0`, `initial_energy = 10`, `initial_data = 10`, `valuation_sum = 20.0` (her oyuncunun başlangıç net değeri daima `300.0`), `rounds_per_match = 20`.
- **IPD Ödeme Kısıtı:** `T (15.0) > R (8.0) > P (-3.0) > S (-4.0)` ve `2R (16.0) > T + S (11.0)` koşulları `GameConfig.__post_init__` ile zorlanır.
- **Ticaret Sınırları:** `min_price = 4.0`, `max_price = 20.0`, `max_trade_qty = 3`; `D/D` durumunda takas bloke edilir, asimetrik `C/D` takasında `trade_exploit_surcharge = 2.0 / birim` uygulanır, non-strict ihlal cezası `violation_penalty = 10.0`.
- **Turnuva ve Evrim Sabitleri:** Başlangıç Elo `1500.0`, `K = 32.0` (sıfır-toplamlı güncelleme); hibrit havuzdaki 4 sabit Anchor ajan (`FairTrader`, `SharkBot`, `BayesianMerchant`, `AdaptiveGrim`) asla elenmez; 10 genli `StrategyGenome` değerleri `GENE_BOUNDS` aralığında tutulur.

---

## 4. AGENTS.md (SSOT) Referansı
- Bu dosyada tanımlanan sabitler ve kurallar, `AGENTS.md` dosyasındaki tek kaynak ajan yönergelerinin ayrılmaz bir parçasıdır. Ajan, aldığı her kararda bu dosyadaki değişmez kısıtlarla çelişmediğini teyit etmek zorundadır.
