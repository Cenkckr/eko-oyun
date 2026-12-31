# backlog.md — Yarım Kalan İş Kalkanı (Anti-Half-Done Shield)

> [!IMPORTANT] **Anti-Half-Done & Hafif Pano Kuralı**
> - Ne zaman bir görev oturum sonuna kadar yetişmez, engellenir veya yarıda bırakılırsa; nerede kalındığını, nelerin tamamlandığını ve bir sonraki somut kabul kriterini buraya yazmak ZORUNLUDUR.
> - `✅ Tamamlanan Görevler Arşivi (Done)` bölümünde **yalnızca son 8 görev** (her biri 1–2 satır) tutulur; daha eski ve detaylı kayıtlar `reports/PROGRESS.md` dosyasına taşınır (hedef tavan: `<= 150 satır / 15 KB`).

---

## 🚀 Aktif / Yürütülen Görev (In Progress)
*(Şu an üzerinde çalışılan tek odak görevi)*

- **Aktif Görev:** Yok (Eko Oyun v4.4: Dahili konturlu Chibi karakterler düzeltildi ve PNG ile gözle doğrulandı).
- **Sonraki Odak:** Kullanıcı geri bildirimine göre ek kostümler, özel dizi sahneleri veya yeni oyun mekanikleri.

---

## 🛑 Yarım Kalan İş / Askıdaki Görevler (Anti-Half-Done Checkpoint)
*(Oturum biterken veya kesinti anında doldurulan alan)*

- **Beklemede Olan Görev:** Yok

<!--
Örnek format:
### [Görev Adı] — Durdurulma Tarihi: YYYY-MM-DD HH:MM
- **Tamamlanan Kısımlar:** Yapılan işlerin özeti ve dosya yolları.
- **Kaldığı Yer & Blokaj:** Hangi fonksiyon/test aşamasında kesildi, neden durdu?
- **Doğrulama Durumu:** Testler geçti mi, hata mesajı var mı?
- **Sonraki Somut Kabul Kriteri (Next Action):** Bir sonraki oturumda yapılacak ilk 1-2 net eylem.
-->

---

## 📋 Bekleyen Görevler (Backlog Items)
*(Öncelik sırasına göre planlanan geliştirmeler)*

- [ ] 1. Kullanıcı geri bildirimine göre yeni oyun senaryoları ve gelişmiş RL/nöro-evrim deneyleri

---

## ✅ Tamamlanan Görevler Arşivi (Done)
*(Yalnızca son 8 görev — detaylar ve eskiler `reports/PROGRESS.md` içinde)*

- [x] **[2026-12-31 15:50] v4.4 Chibi İç Kontur & Bel Yırtılması Düzeltmesi:** Dahili+dış `O: "#23191d"` kontur, saf 1×2 dikey gözler, dar gövde + sarkık 1px eller + bitişik ayaklar; `torsoCut` bel yırtılması bütün-sprite `bounceY` ile değiştirildi; 10 karakter PNG sheet olarak render edilip gözle doğrulandı (`53 passed`, `mypy`/`ruff` temiz, `EkoOyun.exe` 12.1 MB).
- [x] **[2026-12-31 15:45] v4.3 Chibi Mobil Pixel-Art Karakter Yenilemesi:** Referans görseldeki Chibi oranlarıyla (büyük kafa, 1×2 dikey renkli göz, pembe yanak allığı, kompakt gövde, sıcak koyu kahve-kömür `#1c1518` kontur, yumuşak gölge) 10 karakterin tamamı yeniden çizildi; sıkı palet doğrulama testi eklendi (`53 passed`, `mypy`/`ruff` temiz, `EkoOyun.exe` 12.1 MB).
- [x] **[2026-12-31 15:42] v4.2 24×24 HD 16-bit Pixel-Art Karakterler:** `pixel_arena.js` içindeki 10 ikonik sprite 16×16'dan 24×24'e (3 tonlu gölgelendirme, otomatik 1-piksel koyu kontur, zemin gölgesi, ayakları sabit nefes alma ve parıltı efektleri) yükseltildi; `96×96` çerçeveli RPG portreler ve `84×84` kart portreleri (`53 passed`, `mypy`/`ruff` temiz, `EkoOyun.exe` 12.1 MB).
- [x] **[2026-12-31 15:40] v4.1 `📺 Eko Dizi` Canlı Sezon (Ana Mod):** `series_service.py` (4 tema, 5 bölümlük kürasyon: 3 düello + 4'lü Pazar + Eleme Konseyi, canlı Türkçe spiker/gerilim puanı, tahmin & seri ödülü), Ana Menü öne çıkan TV kartı, açılış jeneriği, maraton modu, seyirci tepkileri (`52 passed`, `mypy`/`ruff` temiz, `EkoOyun.exe` yenilendi).
- [x] **[2026-12-31 15:29] v4 Tam Ekran 16-bit Pixel-Art Oyun Modu (Çift Mod):** `game_service.py` (`GameDuelSession`, `HumanMarketSession`, `GameProfileManager`, `GameService`), 7 biyom + `TitleBackdropStage` + 16-bit chiptune BGM (`pixel_arena.js`), mobil-tarzı tıkla-oyna UI (`game.css`, `game_app.js`), Şampiyona/Roguelike/Lonca+4'lü Pazar/Hızlı Düello, Oyun⇄Simülatör geçişi (`48 passed`, `mypy`/`ruff` temiz, `EkoOyun.exe` 11.6 MB).
- [x] **[2026-12-31 15:20] Pixel-Art Arena & İkonik Karakter Kadrosu:** `pixel_arena.js` (10 adet 16×16 sprite: Geralt, Paul Atreides, Littlefinger, Tyrion, Neo, Jack Sparrow, Sherlock Holmes, Ezio, Evrim/Siber nesiller), 60 FPS düello & 4'lü Pazar sahneleri, canlı stüdyo avatar önizlemesi ve 8-bit Web Audio SFX (`42 passed`, `EkoOyun.exe` yenilendi).
- [x] **[2026-12-31 15:10] v3 Tam Paket (RL v2, Nöro-Evrim, Sinyal/Blöf, 4'lü Pazar, Bot Stüdyo, `EkoOyun.exe`):** Kalıcı `QLearner` v2 (+220 Elo), `evo_mode=genome|neuro|mixed`, Cheap Talk blöf, `MarketTableEngine`, `Bot Tasarla` stüdyosu, 7 sekmeli masaüstü arayüzü, `39 passed` ve `11.5 MB` tek dosyalık `dist/EkoOyun.exe` tamamlandı.
- [x] **[2026-12-31 15:03] `? Kurallar & Rehber` Butonu ve Modalı:** Masaüstü uygulaması (`ui.html`) ve bağımsız HTML rapora (`report_html.py`) oyunun amacını, kuralları, 9 ajanı/aileyi ve İnsan vs Bot ipuçlarını açıklayan modal eklendi; `.gitignore` içine `*.lnk` işlendi.
