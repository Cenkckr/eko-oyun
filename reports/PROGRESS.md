# PROGRESS.md — Oturum ve İlerleme Raporu

Bu dosya; seanslar boyunca tamamlanan kilometre taşlarını, mimari kararları, doğrulama kanıtlarını ve `backlog.md` `Done` bölümünden rotasyona uğrayan eski görev kayıtlarını kalıcı olarak belgeler.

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
