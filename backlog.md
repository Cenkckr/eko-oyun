# backlog.md — Yarım Kalan İş Kalkanı (Anti-Half-Done Shield)

> [!IMPORTANT] **Anti-Half-Done & Hafif Pano Kuralı**
> - Ne zaman bir görev oturum sonuna kadar yetişmez, engellenir veya yarıda bırakılırsa; nerede kalındığını, nelerin tamamlandığını ve bir sonraki somut kabul kriterini buraya yazmak ZORUNLUDUR.
> - `✅ Tamamlanan Görevler Arşivi (Done)` bölümünde **yalnızca son 8 görev** (her biri 1–2 satır) tutulur; daha eski ve detaylı kayıtlar `reports/PROGRESS.md` dosyasına taşınır (hedef tavan: `<= 150 satır / 15 KB`).

---

## 🚀 Aktif / Yürütülen Görev (In Progress)
*(Şu an üzerinde çalışılan tek odak görevi)*

- **Aktif Görev:** Yok (v1 çekirdek arena, 4 başlangıç + 6 evrimsel ajan ve 5 sezonluk demo tamamlandı).
- **Sonraki Odak:** Kullanıcı geri bildirimine göre `CONST.md` sabitlerinin doldurulması, ticaret yoğunluğu/denge ayarı veya yeni strateji aileleri (Q-learning/UCB) eklenmesi.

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

- [ ] 1. `CONST.md` içine kesinleşen mimari sabitlerin ve oyun kurallarının işlenmesi (kullanıcı onayıyla)
- [ ] 2. Yeni ajan aileleri eklenmesi (ör. tabular Q-learning veya çoklu-kol bandit/UCB stratejisi)
- [ ] 3. Sezonlar arası meta dengeleme ve çoklu-seed toplu kıyaslama (`sweep`) komutu

---

## ✅ Tamamlanan Görevler Arşivi (Done)
*(Yalnızca son 8 görev — detaylar ve eskiler `reports/PROGRESS.md` içinde)*

- [x] **[2026-12-31 14:38] v1 Çekirdek Arena, 4+6 Hibrit Evrim ve 5 Sezonluk Demo:** Deterministik IPD+ticaret motoru (`src/eko_oyun/`), 4 sabit anchor + 6 evrimleşen genomlu ajan, Round-Robin/İsviçre Elo turnuva yöneticisi, HTML rapor, CLI, 13 pytest testi ve `reports/season5_demo/` çıktıları tamamlandı.
- [x] **[2026-12-31 14:28] Proje başlangıç kurulumu:** `AGENTS.md` (SSOT), `GEMINI.md`/`CLAUDE.md` yönlendiricileri, `CONST.md`, `notes.md`, `backlog.md`, `backlog-log.md`, `reports/` ve yerel Git deposu oluşturuldu.
