# backlog.md — Yarım Kalan İş Kalkanı (Anti-Half-Done Shield)

> [!IMPORTANT] **Anti-Half-Done & Hafif Pano Kuralı**
> - Ne zaman bir görev oturum sonuna kadar yetişmez, engellenir veya yarıda bırakılırsa; nerede kalındığını, nelerin tamamlandığını ve bir sonraki somut kabul kriterini buraya yazmak ZORUNLUDUR.
> - `✅ Tamamlanan Görevler Arşivi (Done)` bölümünde **yalnızca son 8 görev** (her biri 1–2 satır) tutulur; daha eski ve detaylı kayıtlar `reports/PROGRESS.md` dosyasına taşınır (hedef tavan: `<= 150 satır / 15 KB`).

---

## 🚀 Aktif / Yürütülen Görev (In Progress)
*(Şu an üzerinde çalışılan tek odak görevi)*

- **Aktif Görev:** Yok (Pixel-Art oyun motoru, ikonik karakter kadrosu ve 8-bit ses efektleri eklendi).
- **Sonraki Odak:** Kullanıcı geri bildirimine göre yeni karakter sprite'ları, özel arka planlar veya yeni oyun mekanikleri.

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

- [x] **[2026-12-31 15:20] Pixel-Art Arena & İkonik Karakter Kadrosu:** `pixel_arena.js` (10 adet 16×16 sprite: Geralt, Paul Atreides, Littlefinger, Tyrion, Neo, Jack Sparrow, Sherlock Holmes, Ezio, Evrim/Siber nesiller), 60 FPS düello & 4'lü Pazar sahneleri, canlı stüdyo avatar önizlemesi ve 8-bit Web Audio SFX (`42 passed`, `EkoOyun.exe` yenilendi).
- [x] **[2026-12-31 15:10] v3 Tam Paket (RL v2, Nöro-Evrim, Sinyal/Blöf, 4'lü Pazar, Bot Stüdyo, `EkoOyun.exe`):** Kalıcı `QLearner` v2 (+220 Elo), `evo_mode=genome|neuro|mixed`, Cheap Talk blöf, `MarketTableEngine`, `Bot Tasarla` stüdyosu, 7 sekmeli masaüstü arayüzü, `39 passed` ve `11.5 MB` tek dosyalık `dist/EkoOyun.exe` tamamlandı.
- [x] **[2026-12-31 15:03] `? Kurallar & Rehber` Butonu ve Modalı:** Masaüstü uygulaması (`ui.html`) ve bağımsız HTML rapora (`report_html.py`) oyunun amacını, kuralları, 9 ajanı/aileyi ve İnsan vs Bot ipuçlarını açıklayan modal eklendi; `.gitignore` içine `*.lnk` işlendi.
- [x] **[2026-12-31 14:56] Faz 1 (Ekonomi & Denge) + Faz 2 (Yeni Ajanlar, Lab & Soyağacı):** İtibar/Üretim bonusu/Makro şoklar, `QLearner`, `UCBTrader`, `TinyMLP`, `--agent-dir` yükleyici, `sweep`/`what-if`, SVG soyağacı ve 5 sekmeli WebView2 uygulaması tamamlandı (`29 passed`, `ruff`/`mypy` temiz).
- [x] **[2026-12-31 14:49] `pywebview` (WebView2) Masaüstü Uygulaması:** Electron'suz masaüstü kabuğu (`src/eko_oyun/desktop/`), ortak `resolve_round_step` motor yardımcısı, Sezon 1–N seçicili kokpit, oynatılabilir Replay, İnsan vs Bot modu, `eko-oyun app` komutu ve 3 yeni desktop testi tamamlandı.
- [x] **[2026-12-31 14:39] `CONST.md` sabitleri ve GitHub push:** Kesinleşen IPD/ticaret/evrim mimari sabitleri `CONST.md` dosyasına işlendi ve `main` dalı GitHub `origin`'e pushlandı.
- [x] **[2026-12-31 14:38] v1 Çekirdek Arena, 4+6 Hibrit Evrim ve 5 Sezonluk Demo:** Deterministik IPD+ticaret motoru (`src/eko_oyun/`), 4 sabit anchor + 6 evrimleşen genomlu ajan, Round-Robin/İsviçre Elo turnuva yöneticisi, HTML rapor, CLI, 13 pytest testi ve `reports/season5_demo/` çıktıları tamamlandı.
- [x] **[2026-12-31 14:28] Proje başlangıç kurulumu:** `AGENTS.md` (SSOT), `GEMINI.md`/`CLAUDE.md` yönlendiricileri, `CONST.md`, `notes.md`, `backlog.md`, `backlog-log.md`, `reports/` ve yerel Git deposu oluşturuldu.
