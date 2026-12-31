/* Eko Oyun v4 — Tam Ekran 16-bit Pixel-Art Tıkla-Oyna Oyun Modu */
(function () {
  "use strict";

  const PA = window.PixelArena;
  const gState = {
    overview: null,
    screen: "home",
    backdropStage: null,
    duelStage: null,
    marketStage: null,
    activeDuel: null,
    activeMarket: null,
    quickOppId: "fair_trader",
    quickBiome: "tavern",
    quickRounds: 12,
    marketOpps: ["fair_trader", "shark_bot", "bayesian_merchant"],
    lastExpedition: null,
    // Eko Dizi (Canlı Sezon İzleyici Modu)
    seriesSeason: null,
    seriesTheme: "classic",
    seriesIncludeCustom: true,
    seriesEp: null,
    seriesRoundIdx: 0,
    seriesPlaying: true,
    seriesSpeedMs: 1300,
    seriesMarathon: true,
    seriesSplash: false,
    seriesCompletedInfo: null,
    seriesTimer: null,
    seriesNextTimer: null,
    seriesSplashTimer: null,
    // Tıkla-oyna deste seçimleri
    stance: "COOPERATE",
    side: "BUY",
    qty: 1,
    price: 10.0,
    signal: "none",
    toastTimer: null,
  };

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function clear(node) {
    while (node && node.firstChild) node.removeChild(node.firstChild);
  }

  function toast(msg) {
    const old = document.getElementById("gmToast");
    if (old) old.remove();
    const t = el("div", "gm-toast", msg);
    t.id = "gmToast";
    document.body.appendChild(t);
    clearTimeout(gState.toastTimer);
    gState.toastTimer = setTimeout(() => t.remove(), 2600);
  }

  function portraitFor(id, name, family, generation, theme) {
    const p = PA.resolvePersona(id, name, family, generation, theme);
    return { persona: p, url: PA.renderPortraitDataUrl(p, 96) };
  }

  function ensureBgmOnce() {
    if (PA && PA.sfx && PA.sfx.bgmEnabled) PA.sfx.startBgm();
  }

  function root() {
    return document.getElementById("gameModeRoot");
  }

  function renderHud() {
    const ov = gState.overview;
    const p = ov ? ov.profile : { nickname: "Tüccar", hero_theme: "witcher", guild_gold: 150, trophies: 0 };
    const hud = el("div", "gm-hud");

    const left = el("div", "gm-hud-left");
    const logo = el("span", "gm-logo", "⚔️ EKO OYUN");
    logo.addEventListener("click", () => {
      ensureBgmOnce();
      PA.sfx.tap();
      goScreen("home");
    });
    left.appendChild(logo);

    const profPill = el("div", "gm-pill");
    const av = el("img", "gm-avatar-sm");
    av.src = portraitFor(p.hero_theme, p.nickname, "custom", 0, p.hero_theme).url;
    av.alt = p.nickname;
    profPill.appendChild(av);
    profPill.appendChild(el("span", "", p.nickname));
    profPill.style.cursor = "pointer";
    profPill.title = "Kahraman değiştir";
    profPill.addEventListener("click", () => {
      ensureBgmOnce();
      PA.sfx.tap();
      goScreen("heroes");
    });
    left.appendChild(profPill);
    left.appendChild(el("div", "gm-pill gold", `🪙 ${p.guild_gold}`));
    left.appendChild(el("div", "gm-pill trophy", `🏆 ${p.trophies}/7`));

    const right = el("div", "gm-hud-right");
    const btnBgm = el("button", "gm-btn", PA.sfx.bgmEnabled ? "🎵 Müzik" : "🔇 Müzik");
    btnBgm.addEventListener("click", () => {
      const on = PA.sfx.toggleBgm();
      btnBgm.textContent = on ? "🎵 Müzik" : "🔇 Müzik";
    });
    right.appendChild(btnBgm);

    const btnSfx = el("button", "gm-btn", PA.sfx.enabled ? "🔊 SFX" : "🔈 SFX");
    btnSfx.addEventListener("click", () => {
      PA.sfx.enabled = !PA.sfx.enabled;
      btnSfx.textContent = PA.sfx.enabled ? "🔊 SFX" : "🔈 SFX";
    });
    right.appendChild(btnSfx);

    const btnRules = el("button", "gm-btn", "? Rehber");
    btnRules.addEventListener("click", () => {
      const m = document.getElementById("rulesModal");
      if (m) m.classList.add("open");
    });
    right.appendChild(btnRules);

    const btnSim = el("button", "gm-btn primary", "📊 Simülatör Modu");
    btnSim.id = "btnSwitchToSim";
    btnSim.addEventListener("click", () => {
      PA.sfx.tap();
      if (window.EkoAppMode) window.EkoAppMode.setMode("sim");
    });
    right.appendChild(btnSim);

    hud.appendChild(left);
    hud.appendChild(right);
    return hud;
  }

  function destroyStages() {
    if (gState.backdropStage) {
      gState.backdropStage.destroy();
      gState.backdropStage = null;
    }
    if (gState.seriesTimer) {
      clearInterval(gState.seriesTimer);
      gState.seriesTimer = null;
    }
    if (gState.seriesNextTimer) {
      clearInterval(gState.seriesNextTimer);
      gState.seriesNextTimer = null;
    }
    if (gState.seriesSplashTimer) {
      clearTimeout(gState.seriesSplashTimer);
      gState.seriesSplashTimer = null;
    }
    gState.duelStage = null;
    gState.marketStage = null;
  }

  function goScreen(name) {
    gState.screen = name;
    render();
  }

  function render() {
    const r = root();
    if (!r) return;
    destroyStages();
    clear(r);
    r.appendChild(renderHud());

    const body = el("div", "gm-body");
    if (gState.screen === "home") renderHome(body);
    else if (gState.screen === "series") renderSeriesHub(body);
    else if (gState.screen === "series_watch") renderSeriesWatch(body);
    else if (gState.screen === "heroes") renderHeroes(body);
    else if (gState.screen === "campaign") renderCampaign(body);
    else if (gState.screen === "roguelike") renderRoguelike(body);
    else if (gState.screen === "guild") renderGuild(body);
    else if (gState.screen === "quick") renderQuickSelect(body);
    else if (gState.screen === "duel") renderDuel(body);
    else if (gState.screen === "market_play") renderMarketPlay(body);
    r.appendChild(body);
  }

  function renderHome(body) {
    const bg = el("canvas", "gm-backdrop-canvas");
    bg.width = 640;
    bg.height = 280;
    body.appendChild(bg);
    gState.backdropStage = new PA.TitleBackdropStage(bg);

    const wrap = el("div", "gm-screen");
    const banner = el("div", "gm-hero-banner");
    banner.appendChild(el("h1", "gm-title-big", "EKO OYUN ARENA"));
    banner.appendChild(el("p", "gm-subtitle", "16-bit Strateji, Kaynak Ticareti & Blöf Düellosu"));
    wrap.appendChild(banner);

    const ov = gState.overview;
    const p = ov ? ov.profile : { trophies: 0, roguelike: { best_floor: 0 }, guild_level: 1, series: { current_season: 1, episodes_watched: 0 } };
    const sInfo = p.series || { current_season: 1, episodes_watched: 0, streak: 0 };

    // 1 numaralı öne çıkan ana mod: EKO DİZİ (İzleyici Modu)
    const featured = el("button", "gm-featured-series");
    featured.type = "button";
    const fLeft = el("div", "");
    const fBadge = el("span", "gm-mc-tag");
    fBadge.appendChild(el("span", "gm-live-dot"));
    fBadge.appendChild(document.createTextNode(`ANA MOD · SEZON ${sInfo.current_season} · İZLEYİCİ MODU`));
    fLeft.appendChild(fBadge);
    fLeft.appendChild(el("h2", "", "📺 EKO DİZİ — Canlı Sezon"));
    fLeft.appendChild(el("p", "", "Arkana yaslan ve izle! Geralt, Paul, Littlefinger, Neo ve özel botların 5 bölümlük sezonunu canlı spiker, diyaloglar ve eleme konseyiyle izle."));
    featured.appendChild(fLeft);
    const fRight = el("div", "gm-btn lg gold", "▶ SEZONU İZLE");
    featured.appendChild(fRight);
    featured.addEventListener("click", async () => {
      ensureBgmOnce();
      PA.sfx.introJingle();
      if (!gState.seriesSeason) {
        await loadOrStartSeries(0, gState.seriesTheme);
      }
      goScreen("series");
    });
    wrap.appendChild(featured);

    const grid = el("div", "gm-mode-grid");
    const cards = [
      {
        cls: "c-gold", icon: "🏆", title: "Şampiyona Kariyeri",
        tag: `Kupa ${p.trophies}/7`,
        desc: "7 ikonik rakibi ve 7 farklı arenayı yen, yıldızları ve kupayı topla!",
        action: () => goScreen("campaign"),
      },
      {
        cls: "c-red", icon: "🔥", title: "Sonsuz Koşu",
        tag: `Rekor Kat ${p.roguelike.best_floor || 0}`,
        desc: "3 kalp, her zaferde 3 Relic arasından seç, elit boss'lara meydan oku!",
        action: () => goScreen("roguelike"),
      },
      {
        cls: "c-green", icon: "🏰", title: "Lonca & 4'lü Pazar",
        tag: `Lonca Lv.${p.guild_level}`,
        desc: "4 oyunculu ortak pazara otur, özel botlarını loncaya kat ve sefere çık!",
        action: () => goScreen("guild"),
      },
      {
        cls: "c-blue", icon: "⚔️", title: "Hızlı Düello",
        tag: "Anında Oyna",
        desc: "İstediğin ikonik rakip veya kendi botunla seçtiğin biyomda kapış!",
        action: () => goScreen("quick"),
      },
    ];

    for (const c of cards) {
      const btn = el("button", `gm-mode-card ${c.cls}`);
      btn.type = "button";
      btn.appendChild(el("div", "gm-mc-icon", c.icon));
      btn.appendChild(el("h3", "", c.title));
      btn.appendChild(el("p", "", c.desc));
      btn.appendChild(el("span", "gm-mc-tag", c.tag));
      btn.addEventListener("click", () => {
        ensureBgmOnce();
        PA.sfx.cardSelect();
        c.action();
      });
      grid.appendChild(btn);
    }
    wrap.appendChild(grid);

    const footer = el("div", "gm-home-footer");
    const btnHero = el("button", "gm-btn lg", "👤 Kahraman Seç");
    btnHero.addEventListener("click", () => { ensureBgmOnce(); PA.sfx.tap(); goScreen("heroes"); });
    footer.appendChild(btnHero);

    const btnStudio = el("button", "gm-btn lg purple", "🛠️ Bot Tasarla");
    btnStudio.addEventListener("click", () => {
      ensureBgmOnce();
      PA.sfx.tap();
      if (window.EkoAppMode) window.EkoAppMode.setMode("sim", "studio");
    });
    footer.appendChild(btnStudio);

    const btnSimFoot = el("button", "gm-btn lg", "📊 Analiz / Metin Modu");
    btnSimFoot.addEventListener("click", () => {
      ensureBgmOnce();
      PA.sfx.tap();
      if (window.EkoAppMode) window.EkoAppMode.setMode("sim", "arena");
    });
    footer.appendChild(btnSimFoot);

    wrap.appendChild(footer);
    body.appendChild(wrap);
  }

  function renderHeroes(body) {
    const ov = gState.overview;
    const p = ov.profile;
    const wrap = el("div", "gm-screen");
    const panel = el("div", "gm-panel");
    const head = el("div", "gm-panel-head");
    head.appendChild(el("h2", "", "👤 Kahramanını Seç"));
    const back = el("button", "gm-btn", "⬅ Ana Menü");
    back.addEventListener("click", () => { PA.sfx.tap(); goScreen("home"); });
    head.appendChild(back);
    panel.appendChild(head);

    const nameRow = el("div", "gm-deck-row");
    nameRow.style.marginBottom = "12px";
    nameRow.appendChild(el("span", "gm-deck-label", "Oyuncu Adı"));
    const inp = el("input", "gm-text-input");
    inp.value = p.nickname;
    inp.maxLength = 24;
    nameRow.appendChild(inp);
    const saveName = el("button", "gm-btn green", "Kaydet");
    saveName.addEventListener("click", async () => {
      const res = await window.pywebview.api.game_update_profile(inp.value, p.hero_theme);
      if (res.ok) {
        gState.overview = res;
        PA.sfx.coinGain();
        toast("Profil kaydedildi!");
        render();
      }
    });
    nameRow.appendChild(saveName);
    panel.appendChild(nameRow);

    const grid = el("div", "gm-card-grid");
    for (const h of ov.heroes) {
      const c = el("div", `gm-card ${p.hero_theme === h.id ? "selected" : ""}`);
      const img = el("img", "gm-portrait-lg");
      img.src = portraitFor(h.id, h.name, "custom", 0, h.id).url;
      img.alt = h.name;
      c.appendChild(img);
      c.appendChild(el("strong", "", h.name));
      c.appendChild(el("span", "gm-muted", `${h.title} · ${h.universe}`));
      c.appendChild(el("div", "gm-muted", `"${h.quote}"`));
      const pick = el("button", `gm-btn ${p.hero_theme === h.id ? "gold" : "primary"}`, p.hero_theme === h.id ? "✓ Seçili" : "Seç");
      pick.addEventListener("click", async () => {
        const res = await window.pywebview.api.game_update_profile(inp.value, h.id);
        if (res.ok) {
          gState.overview = res;
          PA.sfx.cardSelect();
          toast(`${h.name} seçildi!`);
          render();
        }
      });
      c.appendChild(pick);
      grid.appendChild(c);
    }
    panel.appendChild(grid);
    wrap.appendChild(panel);
    body.appendChild(wrap);
  }

  function renderCampaign(body) {
    const ov = gState.overview;
    const wrap = el("div", "gm-screen");
    const panel = el("div", "gm-panel");
    const head = el("div", "gm-panel-head");
    head.appendChild(el("h2", "", "🏆 Şampiyona Haritası"));
    const back = el("button", "gm-btn", "⬅ Ana Menü");
    back.addEventListener("click", () => { PA.sfx.tap(); goScreen("home"); });
    head.appendChild(back);
    panel.appendChild(head);

    const grid = el("div", "gm-card-grid");
    for (const s of ov.campaign) {
      const cls = `gm-card ${s.unlocked ? "" : "locked"} ${s.is_boss ? "boss" : ""}`;
      const c = el("div", cls);
      const img = el("img", "gm-portrait-lg");
      img.src = portraitFor(s.opponent_id, s.opponent_name, "rule_based", 0, s.opponent_theme).url;
      img.alt = s.opponent_name;
      c.appendChild(img);
      c.appendChild(el("strong", "", `${s.order}. ${s.title}`));
      c.appendChild(el("span", "gm-muted", `${s.opponent_name} · ${s.rounds} tur · 🪙${s.reward_gold}`));
      const bLabel = (PA.BIOMES[s.biome] || {}).label || s.biome;
      c.appendChild(el("span", "gm-chip", `Arena: ${bLabel}`));
      c.appendChild(el("div", "gm-stars", "★".repeat(s.stars) + "☆".repeat(3 - s.stars)));
      const btn = el(
        "button",
        `gm-btn ${s.is_boss ? "red" : "gold"}`,
        s.unlocked ? (s.stars > 0 ? "Tekrar Oyna" : "⚔️ SAVAŞ!") : "🔒 Kilitli",
      );
      btn.disabled = !s.unlocked;
      btn.addEventListener("click", async () => {
        ensureBgmOnce();
        PA.sfx.cardSelect();
        const res = await window.pywebview.api.game_start_campaign(s.id);
        if (!res.ok) { toast(res.error || "Başlatılamadı"); return; }
        initDuelSelection(res.state);
        goScreen("duel");
      });
      c.appendChild(btn);
      grid.appendChild(c);
    }
    panel.appendChild(grid);
    wrap.appendChild(panel);
    body.appendChild(wrap);
  }

  function renderRoguelike(body) {
    const ov = gState.overview;
    const rg = ov.profile.roguelike;
    const run = rg.active_run;
    const wrap = el("div", "gm-screen");
    const panel = el("div", "gm-panel");
    const head = el("div", "gm-panel-head");
    head.appendChild(el("h2", "", "🔥 Sonsuz Roguelike Koşusu"));
    const back = el("button", "gm-btn", "⬅ Ana Menü");
    back.addEventListener("click", () => { PA.sfx.tap(); goScreen("home"); });
    head.appendChild(back);
    panel.appendChild(head);

    panel.appendChild(el("p", "gm-muted", `Rekor Kat: ${rg.best_floor} · Rekor Skor: ${rg.best_score}`));

    if (!run) {
      const startBtn = el("button", "gm-btn lg red", "🔥 Yeni Koşu Başlat");
      startBtn.addEventListener("click", async () => {
        ensureBgmOnce();
        PA.sfx.cardSelect();
        const seed = Math.floor(Math.random() * 9000) + 100;
        const res = await window.pywebview.api.game_roguelike_start(seed);
        if (res.ok) {
          gState.overview = res.overview;
          render();
        }
      });
      panel.appendChild(startBtn);
    } else {
      const stats = el("div", "gm-stats-row");
      stats.appendChild(statTile("KAT", String(run.floor)));
      stats.appendChild(statTile("CAN", "❤️".repeat(run.hearts) + "🖤".repeat(Math.max(0, run.max_hearts - run.hearts))));
      stats.appendChild(statTile("SKOR", String(run.score)));
      stats.appendChild(statTile("RELIC", String((run.relics || []).length)));
      panel.appendChild(stats);

      if ((run.relics || []).length) {
        const rb = el("div", "gm-relic-bar");
        rb.style.marginBottom = "12px";
        for (const rid of run.relics) {
          const meta = ov.relics.find((x) => x.id === rid);
          if (meta) rb.appendChild(el("span", "gm-relic-badge", `${meta.icon} ${meta.name}`));
        }
        panel.appendChild(rb);
      }

      if (run.awaiting_relic && (run.pending_relic_choices || []).length) {
        panel.appendChild(el("h3", "", "🎁 Bir Relic Seç:"));
        const grid = el("div", "gm-card-grid");
        for (const rc of run.pending_relic_choices) {
          const c = el("div", "gm-card selected");
          c.appendChild(el("div", "", `${rc.icon} ${rc.name}`));
          c.appendChild(el("div", "gm-muted", rc.desc));
          const btn = el("button", "gm-btn green", "Bunu Al!");
          btn.addEventListener("click", async () => {
            const res = await window.pywebview.api.game_roguelike_pick_relic(rc.id);
            if (res.ok) {
              PA.sfx.relicPickup();
              gState.overview = res.overview;
              toast(`${rc.icon} ${rc.name} alındı!`);
              render();
            }
          });
          c.appendChild(btn);
          grid.appendChild(c);
        }
        panel.appendChild(grid);
      } else {
        const row = el("div", "gm-deck-row");
        const fight = el("button", "gm-btn lg red", `⚔️ Kat ${run.floor} Savaşına Gir!`);
        fight.addEventListener("click", async () => {
          ensureBgmOnce();
          const res = await window.pywebview.api.game_roguelike_battle();
          if (!res.ok) { toast(res.error || "Başlatılamadı"); return; }
          initDuelSelection(res.state);
          goScreen("duel");
        });
        row.appendChild(fight);

        const restart = el("button", "gm-btn", "↺ Yeni Koşu");
        restart.addEventListener("click", async () => {
          const res = await window.pywebview.api.game_roguelike_start(Math.floor(Math.random() * 9000) + 100);
          if (res.ok) { gState.overview = res.overview; render(); }
        });
        row.appendChild(restart);
        panel.appendChild(row);
      }
    }

    wrap.appendChild(panel);
    body.appendChild(wrap);
  }

  function renderGuild(body) {
    const ov = gState.overview;
    const p = ov.profile;
    const wrap = el("div", "gm-screen");

    const top = el("div", "gm-panel");
    const head = el("div", "gm-panel-head");
    head.appendChild(el("h2", "", `🏰 Lonca Merkezi (Lv.${p.guild_level} · Gün ${p.guild.day})`));
    const back = el("button", "gm-btn", "⬅ Ana Menü");
    back.addEventListener("click", () => { PA.sfx.tap(); goScreen("home"); });
    head.appendChild(back);
    top.appendChild(head);

    const actions = el("div", "gm-deck-row");
    const btnMarket = el("button", "gm-btn lg green", "🎪 4'lü Pazar Masasına Otur");
    btnMarket.addEventListener("click", async () => {
      ensureBgmOnce();
      PA.sfx.cardSelect();
      const res = await window.pywebview.api.game_market_start(gState.marketOpps, 12, Math.floor(Math.random() * 9000) + 10);
      if (!res.ok) { toast(res.error || "Başlatılamadı"); return; }
      initMarketSelection(res.state);
      goScreen("market_play");
    });
    actions.appendChild(btnMarket);

    const btnExp = el("button", "gm-btn lg gold", `🧭 Lonca Seferi (×${p.guild_multiplier})`);
    btnExp.addEventListener("click", async () => {
      ensureBgmOnce();
      const res = await window.pywebview.api.game_guild_expedition(Math.floor(Math.random() * 9000) + 1);
      if (!res.ok) { toast(res.error || "Hata"); return; }
      PA.sfx.coinGain();
      gState.overview = res.overview;
      gState.lastExpedition = res.expedition;
      toast(`Sefer tamamlandı: +${res.expedition.earned_gold} altın!`);
      render();
    });
    actions.appendChild(btnExp);

    if (p.guild_upgrade_cost > 0) {
      const btnUp = el("button", "gm-btn lg primary", `⬆ Yükselt (${p.guild_upgrade_cost}🪙)`);
      btnUp.addEventListener("click", async () => {
        const res = await window.pywebview.api.game_guild_upgrade();
        if (!res.ok) { toast(res.error || "Yetersiz altın"); return; }
        PA.sfx.relicPickup();
        gState.overview = res.overview;
        toast(`Lonca Lv.${res.overview.profile.guild_level} oldu!`);
        render();
      });
      actions.appendChild(btnUp);
    }
    top.appendChild(actions);

    if (gState.lastExpedition) {
      const e = gState.lastExpedition;
      top.appendChild(el("div", "gm-chip good", `Son Sefer (Gün ${e.day}): +${e.earned_gold}🪙 · Lider: ${e.top_trader} · Hacim: ${e.total_volume}`));
    }
    wrap.appendChild(top);

    // Günlük Kontratlar
    const cPanel = el("div", "gm-panel");
    cPanel.appendChild(el("h3", "", "📜 Lonca Kontratları"));
    const cGrid = el("div", "gm-card-grid");
    for (const c of ov.contracts) {
      const card = el("div", `gm-card ${c.completed && !c.claimed ? "selected" : ""}`);
      card.appendChild(el("strong", "", `${c.icon} ${c.title}`));
      card.appendChild(el("span", "gm-muted", c.desc));
      card.appendChild(el("span", "gm-chip gold", `Ödül: 🪙${c.reward_gold} · İlerleme: ${Math.min(c.progress, c.target)}/${c.target}`));
      const b = el("button", `gm-btn ${c.completed && !c.claimed ? "gold" : ""}`, c.claimed ? "✓ Alındı" : (c.completed ? "Ödülü Al!" : "Devam Ediyor"));
      b.disabled = !c.completed || c.claimed;
      b.addEventListener("click", async () => {
        const res = await window.pywebview.api.game_claim_contract(c.id);
        if (!res.ok) { toast(res.error || "Hata"); return; }
        PA.sfx.coinGain();
        gState.overview = res.overview;
        toast(`+${res.reward_gold} altın alındı!`);
        render();
      });
      card.appendChild(b);
      cGrid.appendChild(card);
    }
    cPanel.appendChild(cGrid);
    wrap.appendChild(cPanel);

    // Lonca Tüccar Kadrosu
    const rPanel = el("div", "gm-panel");
    rPanel.appendChild(el("h3", "", "🧑‍🤝‍🧑 Lonca Tüccarları (Özel Botların Ücretsiz!)"));
    const rGrid = el("div", "gm-card-grid");
    for (const m of ov.guild_roster) {
      const card = el("div", `gm-card ${m.is_member ? "selected" : ""}`);
      const img = el("img", "gm-portrait-lg");
      img.src = portraitFor(m.agent_id, m.name, m.family, 0, m.avatar_theme).url;
      img.alt = m.name;
      card.appendChild(img);
      card.appendChild(el("strong", "", m.name));
      card.appendChild(el("span", "gm-muted", m.is_free_custom ? "Özel Bot (Ücretsiz)" : m.family));
      const b = el(
        "button",
        `gm-btn ${m.is_member ? "green" : "primary"}`,
        m.is_member ? "✓ Loncada" : `İşe Al (${m.recruit_cost}🪙)`,
      );
      b.disabled = m.is_member;
      b.addEventListener("click", async () => {
        const res = await window.pywebview.api.game_guild_recruit(m.agent_id);
        if (!res.ok) { toast(res.error || "Hata"); return; }
        PA.sfx.coinGain();
        gState.overview = res.overview;
        toast(`${m.name} loncana katıldı!`);
        render();
      });
      card.appendChild(b);
      rGrid.appendChild(card);
    }
    rPanel.appendChild(rGrid);
    wrap.appendChild(rPanel);
    body.appendChild(wrap);
  }

  function renderQuickSelect(body) {
    const ov = gState.overview;
    const wrap = el("div", "gm-screen");
    const panel = el("div", "gm-panel");
    const head = el("div", "gm-panel-head");
    head.appendChild(el("h2", "", "⚔️ Hızlı Düello Kur"));
    const back = el("button", "gm-btn", "⬅ Ana Menü");
    back.addEventListener("click", () => { PA.sfx.tap(); goScreen("home"); });
    head.appendChild(back);
    panel.appendChild(head);

    const optRow = el("div", "gm-deck-row");
    optRow.style.marginBottom = "10px";
    optRow.appendChild(el("span", "gm-deck-label", "Arena"));
    for (const [bKey, bVal] of Object.entries(PA.BIOMES)) {
      const b = el("button", `gm-btn ${gState.quickBiome === bKey ? "selected primary" : ""}`, bVal.label);
      b.addEventListener("click", () => { PA.sfx.tap(); gState.quickBiome = bKey; render(); });
      optRow.appendChild(b);
    }
    panel.appendChild(optRow);

    const rRow = el("div", "gm-deck-row");
    rRow.style.marginBottom = "12px";
    rRow.appendChild(el("span", "gm-deck-label", "Tur"));
    for (const rn of [8, 12, 20]) {
      const b = el("button", `gm-btn ${gState.quickRounds === rn ? "selected gold" : ""}`, `${rn} Tur`);
      b.addEventListener("click", () => { PA.sfx.tap(); gState.quickRounds = rn; render(); });
      rRow.appendChild(b);
    }
    const go = el("button", "gm-btn lg red", "⚔️ DÜELLOYU BAŞLAT!");
    go.addEventListener("click", async () => {
      ensureBgmOnce();
      PA.sfx.cardSelect();
      const res = await window.pywebview.api.game_start_quick_duel(
        gState.quickOppId, gState.quickRounds, gState.quickBiome, Math.floor(Math.random() * 9000) + 10,
      );
      if (!res.ok) { toast(res.error || "Hata"); return; }
      initDuelSelection(res.state);
      goScreen("duel");
    });
    rRow.appendChild(go);
    panel.appendChild(rRow);

    const grid = el("div", "gm-card-grid");
    for (const opp of ov.guild_roster) {
      const c = el("div", `gm-card ${gState.quickOppId === opp.agent_id ? "selected" : ""}`);
      const img = el("img", "gm-portrait-lg");
      img.src = portraitFor(opp.agent_id, opp.name, opp.family, 0, opp.avatar_theme).url;
      img.alt = opp.name;
      c.appendChild(img);
      c.appendChild(el("strong", "", opp.name));
      c.appendChild(el("span", "gm-muted", opp.family));
      c.style.cursor = "pointer";
      c.addEventListener("click", () => { PA.sfx.tap(); gState.quickOppId = opp.agent_id; render(); });
      grid.appendChild(c);
    }
    panel.appendChild(grid);
    wrap.appendChild(panel);
    body.appendChild(wrap);
  }

  function statTile(lbl, val) {
    const t = el("div", "gm-stat-tile");
    t.appendChild(el("span", "lbl", lbl));
    t.appendChild(el("span", "val", val));
    return t;
  }

  function initDuelSelection(state) {
    gState.activeDuel = state;
    gState.stance = "COOPERATE";
    gState.side = "HOLD";
    gState.qty = 1;
    gState.price = Number(state.market_price || 10.0);
    gState.signal = "none";
  }

  function initMarketSelection(state) {
    gState.activeMarket = state;
    gState.stance = "COOPERATE";
    gState.side = "HOLD";
    gState.qty = 1;
    gState.price = Number(state.market_price || 10.0);
    gState.signal = "none";
  }

  function buildTapDeck(state, onSubmit, isMarket) {
    const deck = el("div", "gm-deck");
    const resName = state.round_resource === "energy" ? "⚡ ENERJİ" : "◈ VERİ";

    // Tutum
    const row1 = el("div", "gm-deck-row");
    row1.appendChild(el("span", "gm-deck-label", "Tutum"));
    const btnC = el("button", `gm-btn green ${gState.stance === "COOPERATE" ? "selected" : ""}`, "🛡️ İşbirliği (C)");
    btnC.addEventListener("click", () => { PA.sfx.tap(); gState.stance = "COOPERATE"; render(); });
    const btnD = el("button", `gm-btn red ${gState.stance === "DEFECT" ? "selected" : ""}`, "🗡️ İhanet (D)");
    btnD.addEventListener("click", () => { PA.sfx.tap(); gState.stance = "DEFECT"; render(); });
    row1.appendChild(btnC);
    row1.appendChild(btnD);
    deck.appendChild(row1);

    // Ticaret
    const row2 = el("div", "gm-deck-row");
    row2.appendChild(el("span", "gm-deck-label", `Ticaret`));
    for (const [k, label, cls] of [["BUY", `🟢 AL (${resName})`, "green"], ["SELL", `🟠 SAT (${resName})`, "gold"], ["HOLD", "⚪ PAS", ""]]) {
      const b = el("button", `gm-btn ${cls} ${gState.side === k ? "selected" : ""}`, label);
      b.addEventListener("click", () => { PA.sfx.tap(); gState.side = k; render(); });
      row2.appendChild(b);
    }
    if (gState.side !== "HOLD") {
      for (const q of [1, 2, 3]) {
        const qb = el("button", `gm-btn ${gState.qty === q ? "selected primary" : ""}`, `${q}x`);
        qb.addEventListener("click", () => { PA.sfx.tap(); gState.qty = q; render(); });
        row2.appendChild(qb);
      }
    }
    deck.appendChild(row2);

    // Akıllı Fiyat
    if (gState.side !== "HOLD") {
      const rowP = el("div", "gm-deck-row");
      rowP.appendChild(el("span", "gm-deck-label", `Fiyat ${gState.price.toFixed(1)}`));
      const lo = state.limits.min_price;
      const hi = state.limits.max_price;
      for (const sp of state.smart_prices || []) {
        const pb = el("button", `gm-btn ${Math.abs(gState.price - sp.price) < 0.05 ? "selected gold" : ""}`, `${sp.label} (${sp.price})`);
        pb.addEventListener("click", () => { PA.sfx.tap(); gState.price = Number(sp.price); render(); });
        rowP.appendChild(pb);
      }
      const minus = el("button", "gm-btn", "-0.5");
      minus.addEventListener("click", () => { PA.sfx.tap(); gState.price = Math.max(lo, Number((gState.price - 0.5).toFixed(1))); render(); });
      const plus = el("button", "gm-btn", "+0.5");
      plus.addEventListener("click", () => { PA.sfx.tap(); gState.price = Math.min(hi, Number((gState.price + 0.5).toFixed(1))); render(); });
      rowP.appendChild(minus);
      rowP.appendChild(plus);
      deck.appendChild(rowP);
    }

    // Sinyal / Blöf
    const rowS = el("div", "gm-deck-row");
    rowS.appendChild(el("span", "gm-deck-label", "Sinyal"));
    for (const [sk, sl] of [["none", "🤐 Sessiz"], ["peace", "🕊️ Barış"], ["aggressive", "🔥 Sert"], ["seek_energy", "⚡ Enerji"], ["seek_data", "◈ Veri"]]) {
      const sb = el("button", `gm-btn ${gState.signal === sk ? "selected purple" : ""}`, sl);
      sb.addEventListener("click", () => { PA.sfx.tap(); gState.signal = sk; render(); });
      rowS.appendChild(sb);
    }
    deck.appendChild(rowS);

    // Oyna çubuğu
    const playBar = el("div", "gm-play-bar");
    const ownV = state.round_resource === "energy" ? state.human.v_energy : state.human.v_data;
    const est = gState.side === "BUY"
      ? `Değerin ${ownV} · Alış ${gState.price.toFixed(1)} → fark ${(ownV - gState.price >= 0 ? "+" : "")}${(ownV - gState.price).toFixed(1)}/birim`
      : gState.side === "SELL"
        ? `Değerin ${ownV} · Satış ${gState.price.toFixed(1)} → fark ${(gState.price - ownV >= 0 ? "+" : "")}${(gState.price - ownV).toFixed(1)}/birim`
        : (isMarket ? "Sadece IPD ödemesi alınır; emir defterine yazılmaz." : "Sadece IPD ödemesi oynanır; takas yapılmaz.");
    playBar.appendChild(el("div", "gm-preview", est));

    const submit = el("button", "gm-btn lg gold", state.finished ? "Maç Bitti" : "⚔️ HAMLEYİ OYNA!");
    submit.disabled = Boolean(state.finished);
    submit.addEventListener("click", onSubmit);
    playBar.appendChild(submit);
    deck.appendChild(playBar);
    return deck;
  }

  function renderDuel(body) {
    const st = gState.activeDuel;
    if (!st) { goScreen("home"); return; }
    const wrap = el("div", "gm-screen");

    const top = el("div", "gm-duel-top");
    const back = el("button", "gm-btn", "⬅ Çık");
    back.addEventListener("click", () => {
      PA.sfx.tap();
      goScreen(st.mode === "campaign" ? "campaign" : (st.mode === "roguelike" ? "roguelike" : "home"));
    });
    top.appendChild(back);
    const resIcon = st.round_resource === "energy" ? "⚡ ENERJİ" : "◈ VERİ";
    top.appendChild(el("div", "gm-pill", `Tur ${st.round_num}/${st.total_rounds}`));
    top.appendChild(el("div", "gm-pill gold", `${resIcon} · Piyasa ${st.market_price.toFixed(1)}`));
    if (st.market_event !== "none") {
      top.appendChild(el("div", "gm-chip warn", `⚡ ${st.market_event.toUpperCase()}`));
    }
    if (st.bluff_warning) {
      top.appendChild(el("div", "gm-chip bad", "🔮 Şüpheli Rakip!"));
    }
    top.appendChild(el("div", "gm-pill", `Güven %${Math.round((st.opponent.reputation || 0.65) * 100)}`));
    wrap.appendChild(top);

    if ((st.active_relics || []).length) {
      const rb = el("div", "gm-relic-bar");
      rb.style.marginBottom = "6px";
      for (const rc of st.active_relics) rb.appendChild(el("span", "gm-relic-badge", `${rc.icon} ${rc.name}`));
      wrap.appendChild(rb);
    }

    const canvas = el("canvas", "gm-duel-canvas");
    canvas.width = 640;
    canvas.height = 220;
    wrap.appendChild(canvas);
    gState.duelStage = new PA.DuelCanvasStage(canvas);
    gState.duelStage.setBiome(st.biome || "tavern");

    const hTheme = gState.overview ? gState.overview.profile.hero_theme : "witcher";
    const hName = gState.overview ? gState.overview.profile.nickname : "Sen";
    const hPersona = PA.resolvePersona("human", hName, "custom", 0, hTheme);
    const bPersona = PA.resolvePersona(st.opponent.agent_id, st.opponent.name, st.opponent.family, st.opponent.generation, "");
    if (st.records && st.records.length > 0) {
      gState.duelStage.triggerRoundAnimation(st.records[st.records.length - 1], hPersona, bPersona, false);
    } else {
      gState.duelStage.setFighters(hPersona, bPersona, st.human.net_worth, 300, st.market_event);
    }
    if (st.opp_dialogue) gState.duelStage.showDialogue("right", st.opp_dialogue, 300);

    const stats = el("div", "gm-stats-row");
    stats.appendChild(statTile("🪙 ALTIN", st.human.gold.toFixed(1)));
    stats.appendChild(statTile(`⚡ ENERJİ (v=${st.human.v_energy})`, String(st.human.energy)));
    stats.appendChild(statTile(`◈ VERİ (v=${st.human.v_data})`, String(st.human.data)));
    stats.appendChild(statTile("💎 NET DEĞER", `${st.human.net_worth.toFixed(1)} (${st.human.net_gain >= 0 ? "+" : ""}${st.human.net_gain.toFixed(1)})`));
    wrap.appendChild(stats);

    if ((st.relic_triggers || []).length) {
      const chips = el("div", "gm-chips");
      for (const msg of st.relic_triggers) chips.appendChild(el("span", "gm-chip good", msg));
      wrap.appendChild(chips);
    }

    wrap.appendChild(buildTapDeck(st, async () => {
      ensureBgmOnce();
      const res = await window.pywebview.api.game_submit_duel_turn(
        gState.stance, gState.side, gState.qty, gState.price, gState.signal,
      );
      if (!res.ok) { toast((res.errors || ["Geçersiz hamle"]).join(" ")); return; }
      gState.activeDuel = res.state;
      gState.price = Number(res.state.market_price || gState.price);
      if (res.overview) gState.overview = res.overview;
      // Anlık ses + efekt
      const rec = res.last_round;
      if (rec) {
        if (rec.action_a.stance === "COOPERATE" && rec.action_b.stance === "COOPERATE") PA.sfx.playCoop();
        else if (rec.action_a.stance === "DEFECT" && rec.action_b.stance === "DEFECT") PA.sfx.playWar();
        else PA.sfx.playDefect();
        if (rec.trade_executed) PA.sfx.playTrade();
      }
      if (res.game_summary) {
        if (res.game_summary.won || res.game_summary.draw) PA.sfx.victory();
        else PA.sfx.defeat();
      }
      render();
      if (res.game_summary) showDuelResultOverlay(res.state, res.game_summary);
    }, false));

    // Son 3 tur özeti
    if (st.records && st.records.length) {
      const chips = el("div", "gm-chips");
      for (const r of st.records.slice(-3).reverse()) {
        const cls = r.gold_delta_a >= 0 ? "good" : "bad";
        const t = r.trade_executed ? ` · Takas ${r.trade_qty}@${r.clearing_price.toFixed(1)}` : (r.trade_blocked_by_war ? " · BLOK" : "");
        chips.appendChild(el("span", `gm-chip ${cls}`, `T${r.round_num}: ${r.action_a.stance[0]}/${r.action_b.stance[0]} (${r.gold_delta_a >= 0 ? "+" : ""}${r.gold_delta_a.toFixed(1)})${t}`));
      }
      wrap.appendChild(chips);
    }

    body.appendChild(wrap);
  }

  function showDuelResultOverlay(state, summary) {
    const ov = el("div", "gm-overlay");
    const card = el("div", `gm-result-card ${summary.won || summary.draw ? "" : "loss"}`);
    const title = summary.won ? "🏆 ZAFER!" : (summary.draw ? "🤝 BERABERE!" : "💀 YENİLGİ");
    card.appendChild(el("h2", "", title));
    if (summary.stars > 0) card.appendChild(el("div", "gm-stars", "★".repeat(summary.stars) + "☆".repeat(3 - summary.stars)));
    const r = state.result;
    card.appendChild(el("p", "", `Sen: ${r.human_net_gain >= 0 ? "+" : ""}${r.human_net_gain.toFixed(1)} vs ${state.opponent.name}: ${r.bot_net_gain >= 0 ? "+" : ""}${r.bot_net_gain.toFixed(1)}`));
    card.appendChild(el("p", "gm-muted", `Rakip Gizli Değerlemesi: Enerji=${r.opp_valuations.energy}, Veri=${r.opp_valuations.data}`));
    if (summary.end_line) card.appendChild(el("p", "", `"${summary.end_line}"`));
    if (summary.reward_gold) card.appendChild(el("div", "gm-pill gold", `+${summary.reward_gold} Lonca Altını`));

    const btns = el("div", "gm-home-footer");
    const btnMain = el("button", "gm-btn lg gold", state.mode === "roguelike" ? (summary.run_over ? "Koşuyu Gör" : (summary.won || summary.draw ? "🎁 Relic Seç" : "Devam")) : (state.mode === "campaign" ? "🗺️ Haritaya Dön" : "Ana Menü"));
    btnMain.addEventListener("click", () => {
      ov.remove();
      goScreen(state.mode === "campaign" ? "campaign" : (state.mode === "roguelike" ? "roguelike" : "home"));
    });
    btns.appendChild(btnMain);
    card.appendChild(btns);
    ov.appendChild(card);
    document.body.appendChild(ov);
  }

  function renderMarketPlay(body) {
    const st = gState.activeMarket;
    if (!st) { goScreen("guild"); return; }
    const wrap = el("div", "gm-screen");

    const top = el("div", "gm-duel-top");
    const back = el("button", "gm-btn", "⬅ Lonca");
    back.addEventListener("click", () => { PA.sfx.tap(); goScreen("guild"); });
    top.appendChild(back);
    top.appendChild(el("div", "gm-pill", `4'lü Pazar · Tur ${st.round_num}/${st.total_rounds}`));
    const resIcon = st.round_resource === "energy" ? "⚡ ENERJİ" : "◈ VERİ";
    top.appendChild(el("div", "gm-pill gold", `${resIcon} · Piyasa ${st.market_price.toFixed(1)}`));
    wrap.appendChild(top);

    const canvas = el("canvas", "gm-duel-canvas");
    canvas.width = 640;
    canvas.height = 270;
    wrap.appendChild(canvas);
    gState.marketStage = new PA.MarketCanvasStage(canvas);
    st.human_theme = gState.overview ? gState.overview.profile.hero_theme : "witcher";
    gState.marketStage.setLiveState(st);

    const stats = el("div", "gm-stats-row");
    stats.appendChild(statTile("🪙 ALTIN", st.human.gold.toFixed(1)));
    stats.appendChild(statTile(`⚡ ENERJİ (v=${st.human.v_energy})`, String(st.human.energy)));
    stats.appendChild(statTile(`◈ VERİ (v=${st.human.v_data})`, String(st.human.data)));
    stats.appendChild(statTile("💎 NET DEĞER", `${st.human.net_worth.toFixed(1)} (${st.human.net_gain >= 0 ? "+" : ""}${st.human.net_gain.toFixed(1)})`));
    wrap.appendChild(stats);

    wrap.appendChild(buildTapDeck(st, async () => {
      ensureBgmOnce();
      const res = await window.pywebview.api.game_market_turn(
        gState.stance, gState.side, gState.qty, gState.price, gState.signal,
      );
      if (!res.ok) { toast((res.errors || ["Geçersiz hamle"]).join(" ")); return; }
      gState.activeMarket = res.state;
      gState.price = Number(res.state.market_price || gState.price);
      if (res.overview) gState.overview = res.overview;
      if (res.last_round && (res.last_round.fills || []).length) PA.sfx.playTrade();
      else PA.sfx.tap();
      render();
      if (res.game_summary) {
        if (res.game_summary.rank <= 2) PA.sfx.victory();
        else PA.sfx.defeat();
        showMarketResultOverlay(res.state, res.game_summary);
      }
    }, true));

    if (st.last_round && (st.last_round.fills || []).length) {
      const chips = el("div", "gm-chips");
      for (const f of st.last_round.fills) {
        chips.appendChild(el("span", "gm-chip good", `Eşleşti: ${f.buyer_id} ← ${f.seller_id} (${f.quantity}@${f.clearing_price.toFixed(1)})`));
      }
      wrap.appendChild(chips);
    }

    body.appendChild(wrap);
  }

  function showMarketResultOverlay(state, summary) {
    const ov = el("div", "gm-overlay");
    const card = el("div", `gm-result-card ${summary.rank <= 2 ? "" : "loss"}`);
    card.appendChild(el("h2", "", `🎪 Pazar Sonucu: #${summary.rank}`));
    for (const row of state.result.standings) {
      card.appendChild(el("p", "", `#${row.rank} ${row.name} — Net ${row.net_gain >= 0 ? "+" : ""}${row.net_gain.toFixed(1)} (E=${row.v_energy}, D=${row.v_data})`));
    }
    card.appendChild(el("div", "gm-pill gold", `+${summary.reward_gold} Lonca Altını`));
    const btn = el("button", "gm-btn lg gold", "🏰 Loncaya Dön");
    btn.style.marginTop = "12px";
    btn.addEventListener("click", () => { ov.remove(); goScreen("guild"); });
    card.appendChild(btn);
    ov.appendChild(card);
    document.body.appendChild(ov);
  }

  async function loadOrStartSeries(seasonNum, theme) {
    if (!window.pywebview || !window.pywebview.api) return;
    toast("🎬 Sezon bölümleri çekiliyor...");
    const seed = Math.floor(Math.random() * 8000) + 100;
    const res = await window.pywebview.api.game_series_start_season(
      seasonNum || 0,
      theme || gState.seriesTheme,
      seed,
      gState.seriesIncludeCustom,
    );
    if (!res.ok) {
      toast(res.error || "Sezon oluşturulamadı.");
      return;
    }
    gState.seriesSeason = res;
    if (res.overview) gState.overview = res.overview;
    gState.seriesTheme = res.theme;
  }

  async function openSeriesEpisode(epIndex, autoMarathon) {
    if (!window.pywebview || !window.pywebview.api) return;
    const res = await window.pywebview.api.game_series_get_episode(epIndex);
    if (!res.ok) {
      toast(res.error || "Bölüm açılamadı.");
      return;
    }
    gState.seriesEp = res.episode;
    gState.seriesRoundIdx = 0;
    gState.seriesPlaying = true;
    gState.seriesSplash = true;
    gState.seriesCompletedInfo = null;
    if (typeof autoMarathon === "boolean") gState.seriesMarathon = autoMarathon;
    PA.sfx.introJingle();
    goScreen("series_watch");
  }

  function renderSeriesHub(body) {
    const ov = gState.overview;
    const themes = (ov && ov.series_themes) || [
      { id: "classic", label: "Klasik Entrika", icon: "🎭" },
      { id: "chaos", label: "Kaos ve İhanet", icon: "🗡️" },
      { id: "crisis", label: "Büyük Piyasa Krizi", icon: "⚡" },
      { id: "neuro", label: "Makine Çağı", icon: "🤖" },
    ];
    const sProf = (ov && ov.profile && ov.profile.series) || { episodes_watched: 0, predictions_right: 0, predictions_total: 0, streak: 0 };
    const season = gState.seriesSeason;

    const wrap = el("div", "gm-screen");
    const panel = el("div", "gm-panel");
    const head = el("div", "gm-panel-head");
    head.appendChild(el("h2", "", season ? `📺 Eko Dizi — Sezon ${season.season_num}: ${season.theme_label}` : "📺 Eko Dizi"));
    const back = el("button", "gm-btn", "⬅ Ana Menü");
    back.addEventListener("click", () => { PA.sfx.tap(); goScreen("home"); });
    head.appendChild(back);
    panel.appendChild(head);

    const stats = el("div", "gm-stats-row");
    stats.appendChild(statTile("İZLENEN BÖLÜM", String(sProf.episodes_watched || 0)));
    stats.appendChild(statTile("TAHMİN BAŞARISI", `${sProf.predictions_right || 0}/${sProf.predictions_total || 0}`));
    stats.appendChild(statTile("TAHMİN SERİSİ", `🔥 ${sProf.streak || 0}`));
    panel.appendChild(stats);

    const tRow = el("div", "gm-deck-row");
    tRow.style.marginBottom = "10px";
    tRow.appendChild(el("span", "gm-deck-label", "Sezon Teması"));
    for (const t of themes) {
      const b = el("button", `gm-btn ${gState.seriesTheme === t.id ? "selected purple" : ""}`, `${t.icon} ${t.label}`);
      b.addEventListener("click", () => { PA.sfx.tap(); gState.seriesTheme = t.id; render(); });
      tRow.appendChild(b);
    }
    panel.appendChild(tRow);

    const actRow = el("div", "gm-deck-row");
    actRow.style.marginBottom = "14px";
    if (season && season.episodes && season.episodes.length) {
      const marathon = el("button", "gm-btn lg gold", "▶ SEZONU BAŞTAN İZLE (MARATON)");
      marathon.addEventListener("click", () => openSeriesEpisode(0, true));
      actRow.appendChild(marathon);
    }
    const newBtn = el("button", "gm-btn lg purple", season ? `🎬 Yeni Sezon Çek (#${season.season_num + 1})` : "🎬 Sezon 1'i Çek");
    newBtn.addEventListener("click", async () => {
      ensureBgmOnce();
      PA.sfx.cardSelect();
      await loadOrStartSeries(season ? season.season_num + 1 : 1, gState.seriesTheme);
      render();
    });
    actRow.appendChild(newBtn);

    const customToggle = el("button", `gm-btn ${gState.seriesIncludeCustom ? "selected green" : ""}`, gState.seriesIncludeCustom ? "✓ Özel Botlar Dahil" : "Özel Botlar Hariç");
    customToggle.addEventListener("click", () => {
      PA.sfx.tap();
      gState.seriesIncludeCustom = !gState.seriesIncludeCustom;
      render();
    });
    actRow.appendChild(customToggle);
    panel.appendChild(actRow);

    if (season && season.episodes) {
      const grid = el("div", "gm-card-grid");
      for (const ep of season.episodes) {
        const card = el("div", `gm-card ${ep.type === "council" ? "boss" : (ep.watched ? "selected" : "")}`);
        card.appendChild(el("span", "gm-chip", `BÖLÜM ${ep.number} · ${(PA.BIOMES[ep.biome] || {}).label || ep.biome}`));
        card.appendChild(el("strong", "", ep.title));
        const portraits = el("div", "gm-deck-row");
        for (const c of (ep.contenders || []).slice(0, 4)) {
          const im = el("img", "gm-avatar-sm");
          im.src = portraitFor(c.agent_id, c.name, c.family, 0, "").url;
          im.title = c.name;
          portraits.appendChild(im);
        }
        card.appendChild(portraits);
        card.appendChild(el("span", "gm-muted", ep.teaser));
        const btn = el("button", `gm-btn ${ep.watched ? "green" : "gold"}`, ep.watched ? "✓ Tekrar İzle" : "▶ İZLE");
        btn.addEventListener("click", () => openSeriesEpisode(ep.index, gState.seriesMarathon));
        card.appendChild(btn);
        grid.appendChild(card);
      }
      panel.appendChild(grid);
    }

    wrap.appendChild(panel);
    body.appendChild(wrap);
  }

  function renderSeriesWatch(body) {
    const ep = gState.seriesEp;
    if (!ep) { goScreen("series"); return; }

    const wrap = el("div", "gm-screen");
    const top = el("div", "gm-duel-top");
    const back = el("button", "gm-btn", "⬅ Sezon");
    back.addEventListener("click", () => { PA.sfx.tap(); goScreen("series"); });
    top.appendChild(back);

    const livePill = el("div", "gm-pill");
    livePill.appendChild(el("span", "gm-live-dot"));
    livePill.appendChild(document.createTextNode(`S${ep.season_num} · B${ep.number}: ${ep.title}`));
    top.appendChild(livePill);

    const dramaWrap = el("div", "gm-drama-wrap");
    dramaWrap.appendChild(el("span", "", "GERİLİM"));
    const dBar = el("div", "gm-drama-bar");
    const dFill = el("div", "gm-drama-fill");
    dFill.id = "seriesDramaFill";
    dFill.style.width = "20%";
    dBar.appendChild(dFill);
    dramaWrap.appendChild(dBar);
    top.appendChild(dramaWrap);
    wrap.appendChild(top);

    // ELEME KONSEYİ (Bölüm 5)
    if (ep.type === "council") {
      const panel = el("div", "gm-panel");
      panel.appendChild(el("h2", "", `👑 Sezon ${ep.season_num} Finali & Eleme Konseyi`));
      panel.appendChild(el("p", "gm-muted", "Şampiyon taç giydi; sezonun en düşük puanlı ajanları elendi ve yeni nesil doğdu."));
      const standings = ep.standings || [];
      if (standings.length) {
        const tbl = el("table", "gm-council-table");
        const thead = el("thead", "");
        const hr = el("tr", "");
        for (const h of ["#", "Ajan", "Aile", "Elo", "İşb.%", "Rol"]) hr.appendChild(el("th", "", h));
        thead.appendChild(hr);
        tbl.appendChild(thead);
        const tb = el("tbody", "");
        standings.forEach((row, i) => {
          const tr = el("tr", "");
          tr.appendChild(el("td", "", i === 0 ? "👑 1" : String(i + 1)));
          const tdN = el("td", "");
          const im = el("img", "gm-avatar-sm");
          im.src = portraitFor(row.agent_id, row.name, row.family, row.generation || 0, "").url;
          im.style.verticalAlign = "middle";
          im.style.marginRight = "6px";
          tdN.appendChild(im);
          tdN.appendChild(document.createTextNode(row.name));
          tr.appendChild(tdN);
          tr.appendChild(el("td", "", row.family));
          tr.appendChild(el("td", "", Number(row.elo || 1500).toFixed(1)));
          tr.appendChild(el("td", "", `%${((row.coop_rate || 0) * 100).toFixed(0)}`));
          tr.appendChild(el("td", "", row.is_anchor ? "Sabit" : "Evrim"));
          tb.appendChild(tr);
        });
        tbl.appendChild(tb);
        panel.appendChild(tbl);
      }

      const cGrid = el("div", "gm-council-grid");
      const eCard = el("div", "gm-card boss");
      eCard.appendChild(el("strong", "", "❌ Elenenler"));
      eCard.appendChild(el("div", "gm-muted", (ep.eliminated || []).length ? ep.eliminated.join(", ") : "Eleme olmadı."));
      cGrid.appendChild(eCard);

      const sCard = el("div", "gm-card selected");
      sCard.appendChild(el("strong", "", "🧬 Yeni Doğan Nesil"));
      sCard.appendChild(el("div", "gm-muted", (ep.spawned || []).length ? ep.spawned.join(", ") : "Yeni nesil yok."));
      cGrid.appendChild(sCard);
      panel.appendChild(cGrid);

      const foot = el("div", "gm-home-footer");
      const nextSeasonBtn = el("button", "gm-btn lg gold", `🎬 Sezon ${ep.season_num + 1}'i Çek & İzle!`);
      nextSeasonBtn.addEventListener("click", async () => {
        await loadOrStartSeries(ep.season_num + 1, gState.seriesTheme);
        goScreen("series");
      });
      foot.appendChild(nextSeasonBtn);
      panel.appendChild(foot);
      wrap.appendChild(panel);
      body.appendChild(wrap);

      if (!gState.seriesCompletedInfo) {
        window.pywebview.api.game_series_complete_episode(ep.index).then((res) => {
          if (res.ok) {
            gState.seriesCompletedInfo = res;
            if (res.overview) gState.overview = res.overview;
            if (gState.seriesSeason && gState.seriesSeason.episodes[ep.index]) {
              gState.seriesSeason.episodes[ep.index].watched = true;
            }
          }
        });
      }
      return;
    }

    // DÜELLO VEYA 4'LÜ PAZAR TV YAYINI
    const rounds = (ep.replay && ep.replay.rounds) || [];
    const totalR = rounds.length;
    const tvFrame = el("div", "gm-tv-frame");
    const canvas = el("canvas", "gm-duel-canvas");
    canvas.width = 640;
    canvas.height = ep.type === "market" ? 270 : 220;
    canvas.style.border = "none";
    tvFrame.appendChild(canvas);

    if (gState.seriesSplash) {
      const splash = el("div", "gm-ep-splash");
      splash.appendChild(el("span", "gm-chip", `SEZON ${ep.season_num} · BÖLÜM ${ep.number}`));
      splash.appendChild(el("h2", "", ep.title));
      splash.appendChild(el("p", "gm-muted", ep.teaser));
      splash.appendChild(el("span", "gm-chip warn", "Tıkla veya bekle — yayın başlıyor..."));
      splash.addEventListener("click", () => {
        gState.seriesSplash = false;
        if (gState.seriesSplashTimer) { clearTimeout(gState.seriesSplashTimer); gState.seriesSplashTimer = null; }
        splash.remove();
        startSeriesPlayback();
      });
      tvFrame.appendChild(splash);
      gState.seriesSplashTimer = setTimeout(() => {
        gState.seriesSplash = false;
        if (splash.isConnected) splash.remove();
        startSeriesPlayback();
      }, 1700);
    }
    wrap.appendChild(tvFrame);

    // Sahneyi hazırla
    let pLeft = null;
    let pRight = null;
    if (ep.type === "duel") {
      gState.duelStage = new PA.DuelCanvasStage(canvas);
      gState.duelStage.setBiome(ep.biome || "tavern");
      pLeft = PA.resolvePersona(ep.replay.agent_a_id, ep.replay.agent_a_name, ep.replay.agent_a_family, 0, "");
      pRight = PA.resolvePersona(ep.replay.agent_b_id, ep.replay.agent_b_name, ep.replay.agent_b_family, 0, "");
      gState.duelStage.setFighters(pLeft, pRight, 300, 300, "none");
    } else {
      gState.marketStage = new PA.MarketCanvasStage(canvas);
      gState.marketStage.setReplay(ep.replay);
    }

    // Spiker alt yazı kutusu
    const narratorBox = el("div", "gm-narrator-box");
    narratorBox.id = "seriesNarratorBox";
    narratorBox.appendChild(el("span", "gm-chip", "🎙️ SPİKER"));
    const narText = el("span", "", ep.teaser);
    narText.id = "seriesNarratorText";
    narratorBox.appendChild(narText);
    wrap.appendChild(narratorBox);

    // Opsiyonel Kazanan Tahmini
    const predRow = el("div", "gm-deck-row");
    predRow.style.marginTop = "8px";
    predRow.appendChild(el("span", "gm-deck-label", "Tahmin (+50🪙)"));
    for (const c of ep.contenders || []) {
      const pb = el("button", `gm-btn ${ep.prediction === c.agent_id ? "selected gold" : ""}`, c.name);
      pb.addEventListener("click", async () => {
        const res = await window.pywebview.api.game_series_predict(ep.index, c.agent_id);
        if (res.ok) {
          ep.prediction = c.agent_id;
          PA.sfx.cardSelect();
          toast(`Tahminin: ${c.name}!`);
          pb.parentElement.querySelectorAll("button").forEach((x) => x.classList.remove("selected", "gold"));
          pb.classList.add("selected", "gold");
        }
      });
      predRow.appendChild(pb);
    }
    wrap.appendChild(predRow);

    // TV Kumandası + Seyirci Tepkileri
    const ctrl = el("div", "gm-tv-controls");
    const cLeft = el("div", "gm-deck-row");
    const btnPlay = el("button", "gm-btn gold", gState.seriesPlaying ? "⏸ Duraklat" : "▶ Oynat");
    btnPlay.id = "btnSeriesPlay";
    btnPlay.addEventListener("click", () => {
      gState.seriesPlaying = !gState.seriesPlaying;
      btnPlay.textContent = gState.seriesPlaying ? "⏸ Duraklat" : "▶ Oynat";
      if (gState.seriesPlaying) startSeriesPlayback();
      else if (gState.seriesTimer) { clearInterval(gState.seriesTimer); gState.seriesTimer = null; }
    });
    cLeft.appendChild(btnPlay);

    const btnStep = el("button", "gm-btn", "⏭ +1 Tur");
    btnStep.addEventListener("click", () => advanceSeriesRound());
    cLeft.appendChild(btnStep);

    for (const [lbl, ms] of [["0.75x", 1800], ["1x", 1300], ["2x", 650], ["4x", 320]]) {
      const sb = el("button", `gm-btn ${gState.seriesSpeedMs === ms ? "selected primary" : ""}`, lbl);
      sb.addEventListener("click", () => {
        gState.seriesSpeedMs = ms;
        cLeft.querySelectorAll(".speed-b").forEach((x) => x.classList.remove("selected", "primary"));
        sb.classList.add("selected", "primary");
        if (gState.seriesPlaying) {
          if (gState.seriesTimer) { clearInterval(gState.seriesTimer); gState.seriesTimer = null; }
          startSeriesPlayback();
        }
      });
      sb.classList.add("speed-b");
      cLeft.appendChild(sb);
    }

    const marBtn = el("button", `gm-btn ${gState.seriesMarathon ? "selected green" : ""}`, gState.seriesMarathon ? "🔁 Maraton: Açık" : "Maraton: Kapalı");
    marBtn.addEventListener("click", () => {
      gState.seriesMarathon = !gState.seriesMarathon;
      marBtn.textContent = gState.seriesMarathon ? "🔁 Maraton: Açık" : "Maraton: Kapalı";
      marBtn.classList.toggle("selected", gState.seriesMarathon);
      marBtn.classList.toggle("green", gState.seriesMarathon);
    });
    cLeft.appendChild(marBtn);
    ctrl.appendChild(cLeft);

    const cRight = el("div", "gm-deck-row");
    for (const em of ["👏", "😱", "🔥", "💀"]) {
      const rb = el("button", "gm-btn", em);
      rb.addEventListener("click", () => {
        PA.sfx.crowdCheer();
        if (gState.duelStage && gState.duelStage.spawnReaction) gState.duelStage.spawnReaction(em);
        else toast(`${em} Seyirci coştu!`);
      });
      cRight.appendChild(rb);
    }
    if (ep.index + 1 < ep.total_episodes) {
      const nextEpBtn = el("button", "gm-btn primary", "Sonraki Bölüm ➡");
      nextEpBtn.addEventListener("click", () => openSeriesEpisode(ep.index + 1, gState.seriesMarathon));
      cRight.appendChild(nextEpBtn);
    }
    ctrl.appendChild(cRight);
    wrap.appendChild(ctrl);

    const epStatus = el("div", "gm-chips");
    epStatus.id = "seriesEpStatus";
    wrap.appendChild(epStatus);

    function advanceSeriesRound() {
      if (!gState.seriesEp || gState.screen !== "series_watch") return;
      if (gState.seriesRoundIdx >= totalR) {
        finishSeriesEpisode();
        return;
      }
      const rec = rounds[gState.seriesRoundIdx];
      const sc = (ep.script || [])[gState.seriesRoundIdx] || {};
      gState.seriesRoundIdx += 1;

      const nt = document.getElementById("seriesNarratorText");
      if (nt) nt.textContent = `[Tur ${gState.seriesRoundIdx}/${totalR}] ${sc.narrator || ""}`;
      const df = document.getElementById("seriesDramaFill");
      if (df) df.style.width = `${sc.drama || 25}%`;

      if (ep.type === "duel" && gState.duelStage) {
        gState.duelStage.triggerRoundAnimation(rec, pLeft, pRight, true);
        if (sc.speaker_line) gState.duelStage.showDialogue(sc.speaker_side || "right", sc.speaker_line, 110);
      } else if (ep.type === "market" && gState.marketStage) {
        const subReplay = Object.assign({}, ep.replay, { rounds: rounds.slice(0, gState.seriesRoundIdx) });
        gState.marketStage.setReplay(subReplay);
        if (rec.fills && rec.fills.length) PA.sfx.playTrade();
        else PA.sfx.tap();
      }
      if (gState.seriesRoundIdx >= totalR) finishSeriesEpisode();
    }

    function startSeriesPlayback() {
      if (gState.seriesTimer || !gState.seriesPlaying) return;
      if (gState.seriesRoundIdx >= totalR) return;
      gState.seriesTimer = setInterval(advanceSeriesRound, gState.seriesSpeedMs);
    }

    async function finishSeriesEpisode() {
      if (gState.seriesTimer) { clearInterval(gState.seriesTimer); gState.seriesTimer = null; }
      if (gState.seriesCompletedInfo) return;
      const res = await window.pywebview.api.game_series_complete_episode(ep.index);
      if (!res.ok) return;
      gState.seriesCompletedInfo = res;
      if (res.overview) gState.overview = res.overview;
      if (gState.seriesSeason && gState.seriesSeason.episodes[ep.index]) {
        gState.seriesSeason.episodes[ep.index].watched = true;
      }
      PA.sfx.victory();
      const box = document.getElementById("seriesEpStatus");
      if (box) {
        clear(box);
        const wCont = (ep.contenders || []).find((c) => c.agent_id === res.winner_id);
        box.appendChild(el("span", "gm-chip good", `🏆 Bölüm Kazananı: ${wCont ? wCont.name : (res.winner_id || "Berabere")}`));
        if (res.prediction_result === "hit") {
          box.appendChild(el("span", "gm-chip warn", `🎯 Tahmin Doğru! +${res.reward_gold}🪙`));
        } else if (res.prediction_result === "miss") {
          box.appendChild(el("span", "gm-chip bad", "Tahmin tutmadı."));
        }
      }
      if (gState.seriesMarathon && ep.index + 1 < ep.total_episodes) {
        let left = 4;
        const cdChip = el("span", "gm-chip", `⏭ ${left} sn sonra sonraki bölüm...`);
        if (box) box.appendChild(cdChip);
        gState.seriesNextTimer = setInterval(() => {
          left -= 1;
          if (left <= 0) {
            clearInterval(gState.seriesNextTimer);
            gState.seriesNextTimer = null;
            openSeriesEpisode(ep.index + 1, true);
          } else {
            cdChip.textContent = `⏭ ${left} sn sonra sonraki bölüm...`;
          }
        }, 1000);
      }
    }

    body.appendChild(wrap);
    if (!gState.seriesSplash && gState.seriesPlaying) startSeriesPlayback();
  }

  async function initGame() {
    if (!window.pywebview || !window.pywebview.api) return;
    const res = await window.pywebview.api.game_get_overview();
    if (res && res.ok) gState.overview = res;
    render();
  }

  window.GameApp = { init: initGame, refresh: initGame, goScreen };
})();
