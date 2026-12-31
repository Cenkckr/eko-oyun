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
    return { persona: p, url: PA.renderPortraitDataUrl(p, 64) };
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
    const p = ov ? ov.profile : { trophies: 0, roguelike: { best_floor: 0 }, guild_level: 1 };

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

  async function initGame() {
    if (!window.pywebview || !window.pywebview.api) return;
    const res = await window.pywebview.api.game_get_overview();
    if (res && res.ok) gState.overview = res;
    render();
  }

  window.GameApp = { init: initGame, refresh: initGame, goScreen };
})();
