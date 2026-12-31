# PROGRESS.md — Oturum ve İlerleme Raporu

Bu dosya; seanslar boyunca tamamlanan kilometre taşlarını, mimari kararları, doğrulama kanıtlarını ve `backlog.md` `Done` bölümünden rotasyona uğrayan eski görev kayıtlarını kalıcı olarak belgeler.

---

## [2026-12-31 15:50] — Eko Oyun v4.4: Chibi İç Kontur, Göz ve Bel Yırtılması Düzeltmesi
- **Durum:** Tamamlandı
- **Kapsam:**
  - `src/eko_oyun/desktop/pixel_arena.js`: Kullanıcı ekran görüntüsünde tespit edilen 5 kusur giderildi — 10 sprite dahili+dış `O: "#23191d"` konturla, temiz 1×2 dikey gözlerle, dar gövde + sarkık 1px eller + bitişik ayaklarla yeniden çizildi; `torsoCut` bel yırtılması kaldırılıp bütün-sprite `bounceY` zıplama/nefes animasyonu eklendi.
  - `chibi_preview.png` saf Python ile render edilip `read_file` ile gözle doğrulandı (`fremen` göz hizası ve `matrix` kol konturu düzeltildi).
  - `tests/test_pixel_arena.py`: `bounceY`, `#23191d` ve `torsoCut not in js` kontrolleri eklendi.
- **Doğrulama:**
  - `pytest -v`: `53 passed in 2.48s`
  - `mypy src tests`: `Success: no issues found in 40 source files`
  - `ruff check src tests`: `All checks passed!`
  - `pyinstaller --noconfirm EkoOyun.spec`: `dist\EkoOyun.exe` (`12,136,921` bayt)

---

## [2026-12-31 15:45] — Eko Oyun v4.3: Chibi Mobil Pixel-Art Karakter Yenilemesi
- **Durum:** Tamamlandı
- **Kapsam:**
  - `src/eko_oyun/desktop/pixel_arena.js`: Kullanıcı referans görselindeki Chibi Mobil / Japon Indie Pixel-Art stiliyle 10 sprite yeniden çizildi (büyük yuvarlak kafa, 1×2 dikey renkli gözler, pembe yanak allığı `P`, kompakt gövde, küçük eller, sıcak koyu kahve-kömür `#1c1518` kontur, yumuşak piksel elips gölge).
  - `tests/test_pixel_arena.py`: Sıkı palet anahtarı ve `#1c1518` kontur doğrulaması eklendi.
- **Doğrulama:**
  - `pytest -v`: `53 passed in 2.52s`
  - `mypy src tests`: `Success: no issues found in 40 source files`
  - `ruff check src tests`: `All checks passed!`
  - `pyinstaller --noconfirm EkoOyun.spec`: `dist\EkoOyun.exe` (`12,137,547` bayt)

---

## [2026-12-31 15:42] — Eko Oyun v4.2: 24×24 HD 16-bit Pixel-Art Karakter Yükseltmesi
- **Durum:** Tamamlandı
- **Kapsam:**
  - `src/eko_oyun/desktop/pixel_arena.js`: 10 karakter sprite'ı (`witcher`, `fremen`, `noble`, `lannister`, `matrix`, `pirate`, `detective`, `assassin`, `evo`, `cyber`) 16×16'dan el yapımı 24×24 HD 16-bit pixel-art'a yükseltildi (3 tonlu gölgelendirme + ikonik detaylar). `drawSprite` içine otomatik 1-piksel koyu kontur (`#050811`), zemin gölgesi, ayakları yerde sabit nefes alma (`torsoCut`) ve canlı parıltı efektleri eklendi. `renderPortraitDataUrl` 96×96 degrade + aura çerçeveli RPG portre üretiyor.
  - `src/eko_oyun/desktop/game_app.js`, `game.css`: 96×96 portreler, 84×84 keskin kart portreleri, `max-height: 320px` düello sahnesi.
  - `tests/test_pixel_arena.py`: `test_all_sprites_are_24x24_hd_pixel_art` eklendi.
- **Doğrulama:**
  - `pytest -v`: `53 passed in 2.38s`
  - `mypy src tests`: `Success: no issues found in 40 source files`
  - `ruff check src tests`: `All checks passed!`
  - `pyinstaller --noconfirm EkoOyun.spec`: `dist\EkoOyun.exe` (`12,135,837` bayt)

---

## [2026-12-31 15:40] — Eko Oyun v4.1: `📺 Eko Dizi` Canlı Sezon İzleyici Modu (Ana Mod)
- **Durum:** Tamamlandı
- **Kapsam:**
  - `src/eko_oyun/desktop/series_service.py`: 4 sezon teması (`classic`, `chaos`, `crisis`, `neuro`), gerçek `ArenaRunner` + `MarketTableEngine` üzerinden 5 bölümlük kürasyon (Açılış Çarpışması, Büyük 4'lü Pazar Krizi, İhanet & Blöf Gecesi, Zirve Finali, Eleme Konseyi), dinamik Türkçe spiker & karakter diyalog scriptleri, spoiler korumalı özet, izleyici tahmin & seri ödülü.
  - `src/eko_oyun/desktop/game_service.py`, `api.py`: `profile.series` kalıcılığı ve 4 `game_series_*` JS-API metodu.
  - `src/eko_oyun/desktop/pixel_arena.js`, `game.css`, `game_app.js`: Ana Menü öne çıkan **`EKO DİZİ`** ana mod kartı, açılış jeneriği (`introJingle`), yanıp sönen `CANLI` göstergesi, gerilim barı, TV kumandası (oynat/duraklat, hız `0.75x–4x`, maraton modu), seyirci tepkileri (`spawnReaction` + `crowdCheer`), Eleme Konseyi kürsüsü.
  - `tests/test_series_mode.py`: 4 yeni test.
- **Doğrulama:**
  - `pytest -v`: `52 passed in 2.56s`
  - `mypy src tests`: `Success: no issues found in 40 source files`
  - `ruff check src tests`: `All checks passed!`
  - `pyinstaller --noconfirm EkoOyun.spec`: `dist\EkoOyun.exe` yenilendi.

---

## [2026-12-31 15:29] — Eko Oyun v4: Tam Ekran 16-bit Pixel-Art Tıkla-Oyna Oyun Modu
- **Durum:** Tamamlandı
- **Kapsam:**
  - `src/eko_oyun/desktop/game_service.py`: `PLAYABLE_HEROES` (8 kahraman), `CAMPAIGN_STAGES` (7 aşama / 7 biyom), `RELIC_CATALOG` (8 relic), `GUILD_CONTRACTS` (3 kontrat), `GameDuelSession`, `HumanMarketSession` (oynanabilir 4 oyunculu ortak emir defterli Pazar Masası), `GameProfileManager` (`saves/profile.json`), `GameService`.
  - `src/eko_oyun/desktop/api.py`, `launcher.py`, `cli.py`: `get_initial_mode()`, 14 `game_*` JS-API metodu, `eko-oyun app --mode game|sim`.
  - `src/eko_oyun/desktop/pixel_arena.js`: 7 16-bit arena biyomu (`tavern`, `harbor`, `london`, `throne`, `dune`, `shadows`, `matrix`), `TitleBackdropStage`, `DuelCanvasStage.setBiome`/`showDialogue`, `MarketCanvasStage.setLiveState`, 16-bit pentatonik Web Audio BGM ve yeni SFX'ler.
  - `src/eko_oyun/desktop/game.css`, `game_app.js`, `ui.html`: tam ekran mobil-tarzı tıkla-oyna oyun UI'ı (Ana Menü, Kahraman Seçimi, Şampiyona Haritası, Roguelike + 3'lü Relic Draft, Lonca & 4'lü Pazar, Hızlı Düello, Kartlı Düello Arenası, Zafer/Yenilgi kartı) + tek tıkla **Oyun Modu ⇄ Simülatör Modu** geçişi.
  - `pyproject.toml`, `EkoOyun.spec`, `.gitignore`: `*.css` paketleme, `game.css`/`game_app.js` PyInstaller datas, `saves/` ignore.
  - `tests/test_game_mode.py`: 6 yeni test.
- **Doğrulama:**
  - `pytest -v`: `48 passed in 2.18s`
  - `mypy src tests`: `Success: no issues found in 38 source files`
  - `ruff check src tests`: `All checks passed!`
  - `pyinstaller --noconfirm EkoOyun.spec`: `dist\EkoOyun.exe` (`12,114,993` bayt)

---

## [2026-12-31 15:20] — Pixel-Art Arena, İkonik Karakter Kadrosu & 8-Bit SFX
- **Durum:** Tamamlandı
- **Kapsam:**
  - `src/eko_oyun/desktop/pixel_arena.js`: 10 el yapımı 16×16 pixel-art sprite, kişiliğe göre eşlenmiş ikonik kadro (`Geralt of Rivia`, `Paul Atreides`, `Littlefinger`, `Tyrion Lannister`, `Neo`, `Jack Sparrow`, `Sherlock Holmes`, `Ezio Auditore`, nesil atladıkça tacı güçlenen `Evrim`/`Siber` savaşçıları), 60 FPS `DuelCanvasStage` (Replay & İnsan vs Bot), `MarketCanvasStage` (4'lü Pazar masası), `renderStudioPreview` ve `PixelSFX` 8-bit Web Audio synth.
  - `src/eko_oyun/desktop/ui.html`: piksel portreler, makro şok atmosferleri (`Veri Patlaması` kod yağmuru, `Enerji Krizi` alarmı, `Tarife Artışı` bariyer), `BLÖF!` balonu, `🔊 Ses` düğmesi, karakter seçici & `? Kurallar & Rehber` portre güncellemesi.
  - `src/eko_oyun/desktop/studio.py`, `api.py`: `avatar_theme` desteği.
  - `pyproject.toml`, `scripts/build_exe.ps1`: `pixel_arena.js` paketlemesi.
- **Doğrulama:**
  - `pytest -v`: `42 passed in 2.16s`
  - `ruff check src tests examples`: `All checks passed!`
  - `mypy src tests`: `Success: no issues found in 36 source files`

---

## [2026-12-31 15:10] — v3 Tam Paket: RL v2, Nöro-Evrim, Blöf, 4'lü Pazar, Bot Stüdyo & `EkoOyun.exe`
- **Durum:** Tamamlandı
- **Kapsam:**
  - **RL v2 & Nöro-Evrim:** `QLearningAgent` kalıcı Q-tablosu ve net-değer ödülü (`1179.3 → 1399.6 Elo`, +220 Elo); `create_initial_neuro_pool` + `evo_mode = genome | neuro | mixed`.
  - **Cheap Talk & Blöf:** `Signal` enum, `bluff_a`/`bluff_b`, `SharkBot` blöf stratejisi ve `BayesianMerchant` blöf cezası.
  - **4'lü Pazar Masası:** `src/eko_oyun/market_table.py` (`MarketTableEngine`) double-auction emir defteri + CLI `eko-oyun market` + masaüstü `4'lü Pazar` sekmesi.
  - **Bot Tasarla Stüdyosu:** `src/eko_oyun/desktop/studio.py` + masaüstü `Bot Tasarla` sekmesi (3 hazır şablon, 11 gen slider, kaydet/arenaya sal/sil).
  - **UI Cilası:** 7 sekmeli masaüstü kokpiti, Replay stok barları & `BLÖF!` rozeti, İnsan vs Bot sinyal seçici, rakip itibar çubuğu, canlı kazanç önizlemesi ve maç sonu karar karnesi.
  - **Taşınabilir `.exe`:** `scripts/build_exe.ps1` + PyInstaller ile `dist/EkoOyun.exe` (`11.5 MB`).
- **Doğrulama:**
  - `pytest -v`: `39 passed in 2.26s`
  - `ruff check src tests examples`: `All checks passed!`
  - `mypy src tests`: `Success: no issues found in 35 source files`
  - `scripts/build_exe.ps1`: `C:\Users\USER\Desktop\oyun\dist\EkoOyun.exe (11.5 MB)`

---

## [2026-12-31 15:03] — `? Kurallar & Rehber` Butonu ve Modalı
- **Durum:** Tamamlandı
- **Kapsam:**
  - `src/eko_oyun/desktop/ui.html`: Üst başlığa tüm sekmelerden erişilebilir `? Kurallar & Rehber` butonu ve çevrimdışı modal (Oyunun Amacı, Kurallar & Ekonomi, 9 Ajanlık "Kim Kimdir?" kartları, İnsan vs Bot ipuçları).
  - `src/eko_oyun/report_html.py`: Aynı `? Kurallar & Rehber` butonu ve modalı dışa aktarılan tek dosyalık HTML raporlara eklendi.
  - `.gitignore`: yerel `*.lnk` kısayolları dışlandı.
  - `tests/test_desktop_api.py`, `tests/test_cli_and_report.py`: modal/buton doğrulama kontrolleri eklendi.

---

## [2026-12-31 14:56] — Faz 1 (Ekonomi & Denge) + Faz 2 (Yeni Ajanlar, Lab & SVG Soyağacı)
- **Durum:** Tamamlandı
- **Kapsam:**
  - **Faz 1:** Sezon içi kamusal itibar (EMA + güvensizlik vergisi), periyodik üretim/uzmanlaşma bonusu (her 5 turda), deterministik makro piyasa şokları (`ENERGY_CRISIS`, `DATA_BOOM`, `TARIFF_SURGE`), `StrategyGenome` 11. gen (`reputation_threshold`).
  - **Faz 2:** `QLearningAgent` (`rl`), `UCBTrader` (`bandit`), `TinyMLPAgent` (`neuro_evolution`, saf Python 6→6→4 MLP), `--agent-dir` özel bot yükleyici (`examples/custom_agents/sample_momentum_bot.py`), çoklu-seed `sweep` & `what-if` (`src/eko_oyun/sweep.py`), inline SVG evrimsel soyağacı (`report_html.py` + `ui.html`), 5 sekmeli masaüstü arayüzü (`Lab & Sweep` sekmesi eklendi).
- **Doğrulama:**
  - `pytest -v`: `29 passed in 1.90s`
  - `ruff check src tests examples`: `All checks passed!`
  - `mypy src tests`: `Success: no issues found in 31 source files`
  - `reports/season5_v2/` (14 ajan, 5 sezon, `seed=42`): İşbirliği `%47.8`, Hacim `558` (v1: `%31.4`, `127`); ilk 5'te 5 farklı aile (`TinyMLP` 1909.9, `SharkBot` 1741.7, `UCBTrader` 1663.0, `Evo-G2-02` 1638.8, `BayesianMerchant` 1602.4 Elo).
  - `reports/sweep_demo/` (6 seed × 4 sezon + What-If): `statistical` `1667.1 ± 41.9 Elo`, `evolutionary` `1604.0 ± 20.9 Elo` (`%50.0` şampiyonluk).

---

## [2026-12-31 14:49] — `pywebview` (WebView2) Masaüstü Uygulaması
- **Durum:** Tamamlandı
- **Kapsam:**
  - `pyproject.toml`: opsiyonel `[app]` (`pywebview>=5.0`), `eko-oyun-app` giriş noktası ve `package-data`.
  - `src/eko_oyun/engine.py`: `step_market_price` ve `resolve_round_step` ortak yardımcıları çıkarıldı.
  - `src/eko_oyun/desktop/`: `api.py` (`DesktopApi`, `HumanMatchSession`), `ui.html` (4 sekmeli çevrimdışı WebView2 arayüzü: Arena & Sezonlar, Meta & Matris, Replay Oynatıcı, İnsan vs Bot), `launcher.py`, `__main__.py`.
  - `src/eko_oyun/cli.py`: `eko-oyun app` alt komutu eklendi.
  - `tests/test_desktop_api.py`: Turnuva/replay/export/path-traversal, İnsan vs Bot ve çevrimdışı HTML testleri.

---

## [2026-12-31 14:39] — `CONST.md` Sabitlerinin İşlenmesi ve GitHub Push
- **Durum:** Tamamlandı
- **Kapsam:**
  - Kullanıcı onayıyla korumalı `CONST.md` dosyası kesinleşen mimari kurallar (Python 3.12 stdlib, tam determinizm, eksik bilgi sınırı, ticaret-önce mutabakat sırası, çevrimdışı HTML) ve sistem sabitleri (IPD `T/R/P/S`, ticaret sınırları, Elo/evrim sabitleri) ile dolduruldu.
  - `main` dalı (`70c5ae3` + bu belge commit'i) `origin` (GitHub: `Cenkckr/eko-oyun`) uzak deposuna pushlandı.

---

## [2026-12-31 14:38] — v1 Çekirdek Arena, Hibrit Evrim ve 5 Sezonluk Demo
- **Durum:** Tamamlandı
- **Kapsam:**
  - `pyproject.toml` ve `.gitignore` (Python cache kuralları) yapılandırıldı; `.venv` içinde `pytest`, `ruff`, `mypy` kuruldu.
  - `src/eko_oyun/`: `config.py`, `models.py`, `validator.py`, `engine.py`, `elo.py`, `meta.py`, `tournament.py`, `report_html.py`, `cli.py`, `__main__.py`.
  - `src/eko_oyun/agents/`: `base.py`, `baselines.py` (`FairTrader`, `SharkBot`, `BayesianMerchant`, `AdaptiveGrim`), `evolutionary.py` (`StrategyGenome`, `GenomeAgent`).
  - `tests/`: `test_engine_and_validator.py`, `test_agents.py`, `test_tournament_and_evolution.py`, `test_cli_and_report.py`.
- **Doğrulama:**
  - `pytest -v`: `13 passed in 0.37s`
  - `ruff check src tests`: `All checks passed!`
  - `mypy src tests`: `Success: no issues found in 19 source files`
  - 5 sezonluk demo (`reports/season5_demo/arena_report.html`, `seed=42`, `round_robin`, 450 maç):
    - Sezon 1 lideri `SharkBot` (`1716.5 Elo`, işbirliği `%55.1`, hacim `172`)
    - Sezon 5 lideri `Evo-G4-02` (`1786.3 Elo`, işbirliği `%31.4`, hacim `127`); ilk 3 sırayı evrimleşen ajanlar aldı (`Evo-G4-02`, `Evo-G4-01`, `Evo-G3-03`).

---

## [2026-12-31 14:28] — Proje Başlangıç Kurulumu
- **Durum:** Tamamlandı
- **Kapsam:**
  - `AGENTS.md` tek kaynak (SSOT) ve `GEMINI.md` / `CLAUDE.md` ince yönlendiricileri kuruldu.
  - `@CONST.md` değişmez kurallar ve sistem sabitleri kütüğü oluşturuldu.
  - `@backlog.md` Anti-Half-Done kalkanı ve `@backlog-log.md` çalışma logu bağlandı.
  - `reports/` dizini merkezi analiz ve rapor arama merkezi olarak tayin edildi.
  - `.env` gizlilik koruması `.gitignore` ile sağlandı.
  - Yerel Git deposu başlatıldı ve ilk sürüm commit'lendi.
