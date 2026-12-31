/* Eko Oyun — Offline Pixel-Art Sprite, Animation & 8-Bit Web Audio Engine */
(function () {
  "use strict";

  // 24x24 Chibi Mobil / Japon Indie Pixel-Art karakter şablonları ('.' saydam)
  // Ortak anatomi: Büyük yuvarlak kafa (satır 2-12), 1x2 dikey renkli göz, pembe allık (P),
  // kompakt gövde (satır 13-19), küçük kol/eller ve kısa ayaklar (satır 20-21).
  const SPRITE_TEMPLATES = {
    witcher: {
      palette: {
        H: "#f8fafc", h: "#cbd5e1", d: "#94a3b8",
        S: "#f7d5ba", s: "#e2b090", P: "#f4a59a",
        E: "#d97706", e: "#fef08a", K: "#b91c1c",
        A: "#273449", a: "#475569", n: "#1e293b",
        M: "#cbd5e1", W: "#f1f5f9", B: "#7c4a2d", G: "#f59e0b",
      },
      rows: [
        "........................",
        "..................W.M...",
        ".......HHHHHHH...W.M....",
        ".....HHHHHHHHHHH..M.....",
        "....HHhhhHHHHhhHHM......",
        "...HHhHhhHhhHhhHHB......",
        "...HHHhhSSSSShhHH.......",
        "...HHhSSSSSSSSShH.......",
        "...HhSSeSSSSEeShH.......",
        "...HhSSEKSSSSEKhH.......",
        "....hSPSSSSSSSPs........",
        ".....sSSSSSSSSs.........",
        "......dBBGGGBd..........",
        ".....AAaaAAAaaAA........",
        "....AAaAAAAAAAaAA.......",
        "...SSAAaAAAAAaAASS......",
        "...SS.nBBBBBBBn.SS......",
        "......nAAaaaAAn.........",
        "......AAa...aAA.........",
        "......BBn...nBB.........",
        "......BB.....BB.........",
        "........................",
        "........................",
        "........................",
      ],
    },
    fremen: {
      palette: {
        C: "#c28e5c", c: "#9a6b3e", d: "#6b4423",
        H: "#4a2c18", h: "#6b4024",
        S: "#efd0b2", s: "#d3a884", P: "#f4a59a",
        E: "#0ea5e9", e: "#bae6fd",
        A: "#263140", a: "#475569", T: "#38bdf8",
        B: "#78492a", G: "#f59e0b",
      },
      rows: [
        "........................",
        ".......CCCCCCC..........",
        ".....CCcccccccCC........",
        "....CCcCCCCCCCcCC.......",
        "...CCcHHhhhhhHHcCC......",
        "...CCcHhHhhhHhHcCC......",
        "...CCcHSSSSSSSHcCC......",
        "...CCcSSSSSSSSScCC......",
        "...CCcSeESSSSeEcCC......",
        "...CCcSEESSSSEEcCC......",
        "....cCSPSSSSSPScc.......",
        ".....cdSSSSSSsdc........",
        "......CCdTTTdCC.........",
        ".....CCCAAAAACCC........",
        "....CCcAAaTaAAcCC.......",
        "...SSCCAAaaaAACCSS......",
        "...SS.cBBBBBBBc.SS......",
        "......cAAaaaAAc.........",
        "......AA.....AA.........",
        "......BB.....BB.........",
        "......BB.....BB.........",
        "........................",
        "........................",
        "........................",
      ],
    },
    noble: {
      palette: {
        H: "#2e242e", h: "#4d3d4d",
        S: "#f7d5ba", s: "#e0ad8d", P: "#f4a59a",
        E: "#1c1518", e: "#64748b",
        C: "#6d28d9", c: "#5b21b6", d: "#3b0764",
        A: "#2e1065", a: "#4c1d95", G: "#facc15",
        R: "#e11d48", B: "#3a2520",
      },
      rows: [
        "........................",
        "........................",
        ".......HHHHHHH..........",
        ".....HHHHHHHHHHH........",
        "....HHhhhHHHHhhHH.......",
        "...HHhHHHHHHHHHhHH......",
        "...HHhHSSSSSSSHhHH......",
        "...HHhSSSSSSSSShHH......",
        "...HhSSEeSSSSEeShH......",
        "...HhSSeESSSSeEShH......",
        "....hSPSSSSSSSPs........",
        ".....sSSSHHHSSs.........",
        "......dCCGGGCCd.........",
        ".....CCcAARAAcCC........",
        "....CCcAAARAAAcCC.......",
        "...SSCCaAAAAAaCCSS......",
        "...SS.dCRRRRRCC.SS......",
        "......cAAaaaAAc.........",
        "......AA.....AA.........",
        "......BB.....BB.........",
        "......BB.....BB.........",
        "........................",
        "........................",
        "........................",
      ],
    },
    lannister: {
      palette: {
        H: "#fde047", h: "#facc15", d: "#ca8a04",
        S: "#f7d5ba", s: "#e0ad8d", P: "#f4a59a",
        E: "#16a34a", e: "#86efac",
        R: "#dc2626", r: "#991b1b", n: "#7f1d1d",
        G: "#f59e0b", g: "#fef08a", B: "#5c3317",
      },
      rows: [
        "........................",
        "........................",
        "........................",
        ".......HHHHHHH..........",
        ".....HHHHHHHHHHH........",
        "....HHhhhHHHhhhHH.......",
        "...HHhdSSSSSSShdHH......",
        "...HHhSSSSSSSSShHH......",
        "...HhSSEeSSSSEeShH......",
        "...HhSSeeSSSSeEShH......",
        "....hSPSSSSSSSPs...g....",
        ".....sSSSSSSSSs...GGG...",
        "......rGGGGGGGr....g....",
        ".....RRrRRRRRrRR...G....",
        "....RRRrRRGRRRrRR..G....",
        "...SSRRrRRRRRRrRRSS.....",
        "...SS.nGGGGGGGn.SS......",
        "......rRR...RRr.........",
        "......BB.....BB.........",
        "......BB.....BB.........",
        "........................",
        "........................",
        "........................",
        "........................",
      ],
    },
    matrix: {
      palette: {
        H: "#1f1d24", h: "#3f3b47",
        S: "#f7d5ba", s: "#e0ad8d", P: "#f4a59a",
        G: "#09090b", g: "#22c55e", e: "#86efac",
        C: "#18181b", c: "#27272a", d: "#0a0a0d",
        T: "#3f3f46", B: "#111114",
      },
      rows: [
        "........................",
        "........................",
        ".......HHHHHHH..........",
        ".....HHHHHHHHHHH........",
        "....HHhhhHHHHhhHH.......",
        "...HHhHHHHHHHHHhHH......",
        "...HHhHSSSSSSSHhHH......",
        "...HhSGGGGGGGGGSsh......",
        "...HhSGeGSSSGgGSsh......",
        "...HhSGGGGGGGGGSsh......",
        "....hSPSSSSSSSPs........",
        ".....sSSSSSSSSs.........",
        "......dCCgggCCd.........",
        ".....CCCcCCCcCCC........",
        "....CCCcCCTCCcCCC.......",
        "...SSCCCcCCCcCCCSS......",
        "...SS.cCCCCCCCc.SS......",
        "......cCC...CCc.........",
        "......CC.....CC.........",
        "......BB.....BB.........",
        "......BB.....BB.........",
        "........................",
        "........................",
        "........................",
      ],
    },
    pirate: {
      palette: {
        H: "#261e1b", h: "#4a3b35",
        R: "#ef4444", r: "#b91c1c",
        S: "#ebc4a4", s: "#c79672", P: "#f4a59a",
        E: "#1c1518", G: "#facc15", g: "#ca8a04",
        W: "#f8fafc", w: "#cbd5e1",
        C: "#7c4a2d", c: "#4e2d18", B: "#2c1e18",
      },
      rows: [
        "........................",
        "......HHHHHHHHH.........",
        "....HHHHhGGGhHHHH.......",
        "...HHhHHHgggHHHhHH......",
        "....RRRRrRRRRrRRRR......",
        "...HHhHSSSSSSSHhHH......",
        "...HHhSSSSSSSSShHH......",
        "...HhSSESSSSSEsShH......",
        "...HhSSESSSSSEsShH......",
        "...HhSPSSSSSSSPshH......",
        "...HH.sSSHHHSs..HH......",
        "....H..sSSSSs...H.......",
        "......cWWWWWWWc.........",
        ".....CCwWWGWWwCC........",
        "....CCCcWWWWWcCCC.......",
        "...SSCC.wWWWw.CCSS......",
        "...SS.cBBBBBBBc.SS......",
        "......cCC...CCc.........",
        "......CC.....CC.........",
        "......BB.....BB.........",
        "......BB.....BB.........",
        "........................",
        "........................",
        "........................",
      ],
    },
    detective: {
      palette: {
        H: "#a16a3a", h: "#c48a52", d: "#754822",
        S: "#f7d5ba", s: "#e0ad8d", P: "#f4a59a",
        E: "#1c1518", C: "#8a7e72", c: "#635a50", n: "#423b34",
        G: "#facc15", L: "#bae6fd", l: "#f0f9ff",
        B: "#5c3317",
      },
      rows: [
        "........................",
        ".......HHHHHHH..........",
        ".....HHhhhhhhhHH........",
        "....HHhHHHHHHHhHH.......",
        "...dddHHHHHHHHHddd......",
        "....H..SSSSSSS..H.......",
        "....H.SSSSSSSSS.H.......",
        "......SSESSSSES....GG...",
        "......SSESSSSES...GLLG..",
        "......SPSSSSSSPs..GlLG..",
        ".......sSSBBSSs....GG...",
        "......nCCCCCCCCn...B....",
        ".....CCCcCCCCcCCC..B....",
        "....CCCcCCGGCCcCCC......",
        "...SSCCcCCCCCCcCCSS.....",
        "...SS.nCCCCCCCCn.SS.....",
        "......cCC...CCc.........",
        "......CC.....CC.........",
        "......nn.....nn.........",
        "......BB.....BB.........",
        "......BB.....BB.........",
        "........................",
        "........................",
        "........................",
      ],
    },
    assassin: {
      palette: {
        W: "#f8fafc", w: "#dce3ec", d: "#94a3b8",
        S: "#efd0b2", s: "#cfa27f", P: "#f4a59a",
        E: "#1c1518", R: "#dc2626", r: "#991b1b",
        M: "#e2e8f0", B: "#3a3238",
      },
      rows: [
        "........................",
        "........WWWWW...........",
        "......WWWWWWWWW.........",
        ".....WWWwwwwwWWW........",
        "....WWWwWWWWWwWWW.......",
        "...WWWwWSSSSSWwWWW......",
        "...WWwdSSSSSSSdwWW......",
        "...WWwdSESSSESdwWW......",
        "...WWwdSESSSESdwWW......",
        "....WwdSPSSSPsdwW.......",
        ".....wddSSSSSddw........",
        "......wWRRRRRWw.........",
        ".....WWWwRWRwWWW........",
        "....WWWwWWWWWwWWW...M...",
        "...SSWW.wWWWw.WWSS.M....",
        "...SS.rRRRRRRRr..SM.....",
        "......rRWWWWWRr.........",
        "......WW.....WW.........",
        "......wW.....Ww.........",
        "......BB.....BB.........",
        "......BB.....BB.........",
        "........................",
        "........................",
        "........................",
      ],
    },
    evo: {
      palette: {
        H: "#e2e8f0", h: "#cbd5e1", d: "#94a3b8",
        S: "#f7d5ba", s: "#e0ad8d", P: "#f4a59a",
        E: "#d97706", e: "#fef08a",
        A: "#64748b", a: "#475569", n: "#334155",
        G: "#facc15", g: "#b45309", B: "#1e293b",
      },
      rows: [
        "........................",
        "......G..G.G..G.........",
        "......GGGGGGGGG.........",
        "......gGGGGGGGg.........",
        ".....HHHHHHHHHHH........",
        "....HHhhhHHHHhhHH.......",
        "...HHhHSSSSSSSHhHH......",
        "...HHhSSSSSSSSShHH......",
        "...HhSSeSSSSEeShH.......",
        "...HhSSeESSSSeEShH......",
        "....hSPSSSSSSSPs........",
        ".....sSSSSSSSSs.........",
        "......nGGGGGGGn.........",
        ".....AAAaAGAaAAA........",
        "....AAaAAGGGAaAAA.......",
        "...SSAAaAAAAAaAASS......",
        "...SS.nGGGGGGGn.SS......",
        "......aAA...AAa.........",
        "......AA.....AA.........",
        "......BB.....BB.........",
        "......BB.....BB.........",
        "........................",
        "........................",
        "........................",
      ],
    },
    cyber: {
      palette: {
        H: "#262335", h: "#47415e",
        V: "#a855f7", v: "#38bdf8", e: "#e0f2fe",
        S: "#f0d4be", s: "#cba48a", P: "#f4a59a",
        E: "#0ea5e9", A: "#1e293b", a: "#334155",
        n: "#0f172a", B: "#111827",
      },
      rows: [
        "........................",
        ".......HHHHHHH..........",
        ".....HHvvvvvvvHH........",
        "....HHVVveVeVVVHH.......",
        "...HHhHVVVVVVVHhHH......",
        "...HHhHSSSSSSSHhHH......",
        "...HHhSSSSSSSSShHH......",
        "...HhSSESSSSSEsShH......",
        "...HhSSeESSSSeEShH......",
        "....hSPSSSSSSSPs........",
        ".....sSSSSSSSSs.........",
        "......nvvvvvvvn.........",
        ".....AAAaAVAaAAA........",
        "....AAaAAVVVAaAAA.......",
        "...SSAAaAAAAAaAASS......",
        "...SS.nvvvvvvvn.SS......",
        "......aAA...AAa.........",
        "......AA.....AA.........",
        "......BB.....BB.........",
        "......BB.....BB.........",
        "........................",
        "........................",
        "........................",
        "........................",
      ],
    },
  };

  // İkonik karakter atamaları (kişilik/strateji eşleşmesi)
  const PERSONAS = {
    fair_trader: { name: "Geralt of Rivia", universe: "The Witcher", sprite: "witcher", color: "#38bdf8" },
    bayesian_merchant: { name: "Paul Atreides", universe: "Dune", sprite: "fremen", color: "#0ea5e9" },
    shark_bot: { name: "Littlefinger", universe: "Game of Thrones", sprite: "noble", color: "#ef4444" },
    adaptive_grim: { name: "Tyrion Lannister", universe: "Game of Thrones", sprite: "lannister", color: "#f59e0b" },
    tiny_mlp: { name: "Neo", universe: "The Matrix", sprite: "matrix", color: "#22c55e" },
    ucb_trader: { name: "Jack Sparrow", universe: "Karayip Korsanları", sprite: "pirate", color: "#ec4899" },
    q_learner: { name: "Sherlock Holmes", universe: "Sherlock Holmes", sprite: "detective", color: "#06b6d4" },
    custom_momentum_bot: { name: "Ezio Auditore", universe: "Assassin's Creed", sprite: "assassin", color: "#14b8a6" },
  };

  const EVO_GEN_COLORS = ["#92400e", "#06b6d4", "#10b981", "#8b5cf6", "#f59e0b", "#facc15"];

  const AVATAR_META = {
    witcher: { label: "Geralt (Witcher)", color: "#38bdf8" },
    fremen: { label: "Paul Atreides (Dune)", color: "#0ea5e9" },
    matrix: { label: "Neo (Matrix)", color: "#22c55e" },
    pirate: { label: "Jack Sparrow (Korsan)", color: "#ec4899" },
    detective: { label: "Sherlock (Dedektif)", color: "#06b6d4" },
    assassin: { label: "Ezio (Suikastçı)", color: "#14b8a6" },
    noble: { label: "Littlefinger (Entrikacı)", color: "#ef4444" },
    lannister: { label: "Tyrion (Stratejist)", color: "#f59e0b" },
  };

  function resolvePersona(agentId, fallbackName, family, generation, avatarTheme) {
    const id = String(agentId || "");
    if (avatarTheme && SPRITE_TEMPLATES[avatarTheme]) {
      return {
        name: fallbackName || id,
        universe: "Özel Bot",
        sprite: avatarTheme,
        color: (AVATAR_META[avatarTheme] || {}).color || "#14b8a6",
        accentOverride: null,
        showCrown: false,
      };
    }
    if (PERSONAS[id]) {
      return Object.assign({ accentOverride: null, showCrown: false }, PERSONAS[id]);
    }
    if (id.startsWith("evo_g") || family === "evolutionary") {
      const g = Math.max(1, Number(generation) || 1);
      const col = EVO_GEN_COLORS[Math.min(EVO_GEN_COLORS.length - 1, g - 1)];
      return {
        name: fallbackName || `Evrim G${g}`,
        universe: `Evrim Nesil G${g}`,
        sprite: "evo",
        color: col,
        accentOverride: col,
        showCrown: g >= 4,
      };
    }
    if (id.startsWith("neuro_g") || family === "neuro_evolution") {
      const g = Math.max(1, Number(generation) || 1);
      const col = EVO_GEN_COLORS[Math.min(EVO_GEN_COLORS.length - 1, g - 1)];
      return {
        name: fallbackName || `Siber-Ajan G${g}`,
        universe: `Nöro Nesil G${g}`,
        sprite: "cyber",
        color: col,
        accentOverride: col,
        showCrown: g >= 4,
      };
    }
    return {
      name: fallbackName || id,
      universe: "Arena",
      sprite: "witcher",
      color: "#94a3b8",
      accentOverride: null,
      showCrown: false,
    };
  }

  function drawSprite(ctx, spriteKey, x, y, scale, flipX, frame, opts) {
    const tpl = SPRITE_TEMPLATES[spriteKey] || SPRITE_TEMPLATES.witcher;
    const rows = tpl.rows;
    const h = rows.length;
    const w = rows[0].length;
    const s = scale || 2;
    const flashRed = opts && opts.flashRed;
    const accent = opts && opts.accentOverride;
    const useOutline = !opts || opts.outline !== false;
    const useShadow = !opts || opts.shadow !== false;
    const tick = (opts && opts.tick) || 0;
    const torsoCut = Math.floor(h * 0.72);
    const breathShift = frame % 2 === 1 ? -1 : 0;

    ctx.save();
    ctx.translate(Math.round(x), Math.round(y));

    // Zemin gölgesi (ayakların altında yumuşak piksel elips)
    if (useShadow) {
      const shW = Math.round(w * 0.54 * s);
      const shX = Math.round((w * s - shW) / 2);
      const shY = Math.round((h - 3.2) * s);
      ctx.fillStyle = "rgba(15, 23, 42, 0.42)";
      ctx.fillRect(shX + s, shY - s * 0.5, shW - s * 2, s * 2);
      ctx.fillRect(shX, shY, shW, s);
    }

    if (flipX) {
      ctx.translate(w * s, 0);
      ctx.scale(-1, 1);
    }

    // 1) Otomatik 1-piksel sıcak koyu kahve-kömür kontur (Chibi mobil netliği)
    if (useOutline) {
      ctx.fillStyle = flashRed ? "#7f1d1d" : "#1c1518";
      for (let r = 0; r < h; r++) {
        const dy = r < torsoCut ? breathShift : 0;
        const row = rows[r];
        for (let c = 0; c < w; c++) {
          if (row[c] === ".") continue;
          const px = c * s;
          const py = r * s + dy;
          if (r === 0 || rows[r - 1][c] === ".") ctx.fillRect(px, py - s, s, s);
          if (r === h - 1 || rows[r + 1][c] === ".") ctx.fillRect(px, py + s, s, s);
          if (c === 0 || row[c - 1] === ".") ctx.fillRect(px - s, py, s, s);
          if (c === w - 1 || row[c + 1] === ".") ctx.fillRect(px + s, py, s, s);
        }
      }
    }

    // 2) Karakter gövdesi (ayaklar yerde sabit, üst gövde nefes alır)
    for (let r = 0; r < h; r++) {
      const dy = r < torsoCut ? breathShift : 0;
      const row = rows[r];
      for (let c = 0; c < w; c++) {
        const ch = row[c];
        if (ch === ".") continue;
        let color = tpl.palette[ch] || "#ffffff";
        if (flashRed) {
          color = "#ef4444";
        } else if (accent && (ch === "G" || ch === "v")) {
          color = accent;
        }
        ctx.fillStyle = color;
        ctx.fillRect(c * s, r * s + dy, s, s);
      }
    }

    // 3) Canlı piksel parıltı efektleri
    if (!flashRed && tick > 0) {
      const glint = tick % 48;
      if (spriteKey === "detective") {
        const smY = (8 - ((tick >> 3) % 7)) * s;
        ctx.fillStyle = "rgba(226, 232, 240, 0.55)";
        ctx.fillRect(14 * s, smY, s, s);
      } else if (spriteKey === "matrix" && glint < 10) {
        ctx.fillStyle = "#86efac";
        ctx.fillRect(Math.floor(8 + glint * 0.4) * s, (6 + breathShift) * s, s, s);
      } else if (spriteKey === "fremen" && glint < 14) {
        ctx.fillStyle = "#e0f2fe";
        ctx.fillRect(9 * s, (5 + breathShift) * s, s, s);
        ctx.fillRect(12 * s, (5 + breathShift) * s, s, s);
      } else if ((spriteKey === "witcher" || spriteKey === "assassin") && glint < 8) {
        ctx.fillStyle = "#ffffff";
        const gx = spriteKey === "witcher" ? 19 : 20;
        const gy = spriteKey === "witcher" ? 1 : 13;
        ctx.fillRect(gx * s, (gy + breathShift) * s, s, s);
      }
    }
    ctx.restore();
  }

  const portraitCache = {};
  function renderPortraitDataUrl(persona, size) {
    const sz = size || 96;
    const key = `hd24|${persona.sprite}|${persona.accentOverride || ""}|${persona.color || ""}|${sz}`;
    if (portraitCache[key]) return portraitCache[key];
    const c = document.createElement("canvas");
    c.width = sz;
    c.height = sz;
    const ctx = c.getContext("2d");
    ctx.imageSmoothingEnabled = false;

    // 3 basamaklı piksel degrade + karakter aura halesi
    ctx.fillStyle = "#060b18";
    ctx.fillRect(0, 0, sz, sz);
    ctx.fillStyle = "#0c1428";
    ctx.fillRect(0, Math.floor(sz * 0.35), sz, Math.ceil(sz * 0.35));
    ctx.fillStyle = "#111c34";
    ctx.fillRect(0, Math.floor(sz * 0.7), sz, Math.ceil(sz * 0.3));
    ctx.fillStyle = persona.color || "#38bdf8";
    ctx.globalAlpha = 0.16;
    const halo = Math.floor(sz * 0.14);
    ctx.fillRect(halo, halo, sz - halo * 2, sz - halo * 2);
    ctx.globalAlpha = 1;

    const sprScale = Math.max(1, Math.floor(sz / 24));
    const ox = Math.floor((sz - 24 * sprScale) / 2);
    const oy = Math.floor((sz - 24 * sprScale) / 2);
    drawSprite(ctx, persona.sprite, ox, oy, sprScale, false, 0, {
      accentOverride: persona.accentOverride,
      outline: true,
      shadow: false,
    });

    // İnce iç köşe parıltısı
    ctx.strokeStyle = persona.color || "#38bdf8";
    ctx.globalAlpha = 0.45;
    ctx.lineWidth = 2;
    ctx.strokeRect(1, 1, sz - 2, sz - 2);
    ctx.globalAlpha = 1;

    const url = c.toDataURL("image/png");
    portraitCache[key] = url;
    return url;
  }

  function drawItemIcon(ctx, type, x, y, s) {
    ctx.save();
    ctx.translate(Math.round(x), Math.round(y));
    if (type === "coin") {
      ctx.fillStyle = "#f59e0b";
      ctx.fillRect(s, 0, s * 2, s * 4);
      ctx.fillRect(0, s, s * 4, s * 2);
      ctx.fillStyle = "#fef08a";
      ctx.fillRect(s, s, s, s);
    } else if (type === "energy") {
      ctx.fillStyle = "#38bdf8";
      ctx.fillRect(0, 0, s * 4, s * 4);
      ctx.fillStyle = "#e0f2fe";
      ctx.fillRect(s, s, s * 2, s * 2);
    } else {
      ctx.fillStyle = "#10b981";
      ctx.fillRect(0, 0, s * 4, s * 4);
      ctx.fillStyle = "#d1fae5";
      ctx.fillRect(s, 0, s, s * 4);
      ctx.fillRect(0, s * 2, s * 4, s);
    }
    ctx.restore();
  }

  // 8-bit Web Audio Synth + 16-bit Chiptune BGM (sıfır harici ses dosyası)
  class PixelSFX {
    constructor() {
      this.enabled = true;
      this.bgmEnabled = true;
      this.ctx = null;
      this._bgmTimer = null;
      this._bgmStep = 0;
    }
    _ensureCtx(force) {
      if (!force && !this.enabled) return null;
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return null;
      if (!this.ctx) {
        try {
          this.ctx = new AC();
        } catch (_e) {
          return null;
        }
      }
      if (this.ctx.state === "suspended") {
        this.ctx.resume().catch(() => {});
      }
      return this.ctx;
    }
    _tone(freq, dur, type, startOffset, vol, force) {
      const ctx = this._ensureCtx(force);
      if (!ctx) return;
      const now = ctx.currentTime + (startOffset || 0);
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = type || "square";
      osc.frequency.setValueAtTime(freq, now);
      gain.gain.setValueAtTime(vol || 0.05, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + dur);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start(now);
      osc.stop(now + dur);
    }
    startBgm() {
      if (!this.bgmEnabled || this._bgmTimer) return;
      const melody = [392, 440, 523, 440, 587, 523, 440, 330, 392, 523, 659, 523, 587, 440, 392, 330];
      const bass = [196, 0, 196, 0, 220, 0, 165, 0, 196, 0, 262, 0, 220, 0, 196, 0];
      this._bgmTimer = setInterval(() => {
        if (!this.bgmEnabled) return;
        const i = this._bgmStep % melody.length;
        this._bgmStep += 1;
        this._tone(melody[i], 0.19, "triangle", 0, 0.018, true);
        if (bass[i] > 0) this._tone(bass[i], 0.24, "square", 0, 0.008, true);
      }, 280);
    }
    stopBgm() {
      if (this._bgmTimer) {
        clearInterval(this._bgmTimer);
        this._bgmTimer = null;
      }
    }
    toggleBgm() {
      this.bgmEnabled = !this.bgmEnabled;
      if (this.bgmEnabled) this.startBgm();
      else this.stopBgm();
      return this.bgmEnabled;
    }
    tap() { this._tone(480, 0.04, "square", 0, 0.025); }
    cardSelect() { this._tone(620, 0.05, "triangle", 0, 0.035); }
    coinGain() {
      this._tone(988, 0.06, "square", 0, 0.03);
      this._tone(1319, 0.11, "square", 0.05, 0.03);
    }
    relicPickup() {
      this._tone(523, 0.07, "triangle", 0, 0.05);
      this._tone(659, 0.07, "triangle", 0.07, 0.05);
      this._tone(784, 0.07, "triangle", 0.14, 0.05);
      this._tone(1047, 0.2, "triangle", 0.21, 0.055);
    }
    victory() {
      [523, 659, 784, 1047].forEach((f, idx) => this._tone(f, 0.16, "triangle", idx * 0.09, 0.055));
    }
    defeat() {
      [330, 294, 247, 196].forEach((f, idx) => this._tone(f, 0.2, "sawtooth", idx * 0.11, 0.04));
    }
    crowdCheer() {
      this._tone(440, 0.06, "triangle", 0, 0.035);
      this._tone(554, 0.06, "triangle", 0.05, 0.035);
      this._tone(659, 0.12, "triangle", 0.1, 0.04);
    }
    introJingle() {
      [392, 523, 659, 784].forEach((f, idx) => this._tone(f, 0.18, "triangle", idx * 0.12, 0.045));
    }
    playCoop() {
      this._tone(523, 0.07, "triangle", 0, 0.05);
      this._tone(659, 0.1, "triangle", 0.06, 0.05);
    }
    playTrade() {
      this._tone(880, 0.06, "square", 0, 0.035);
      this._tone(1175, 0.09, "square", 0.05, 0.035);
    }
    playDefect() {
      this._tone(220, 0.12, "sawtooth", 0, 0.05);
      this._tone(155, 0.16, "sawtooth", 0.08, 0.045);
    }
    playWar() {
      this._tone(140, 0.14, "sawtooth", 0, 0.06);
      this._tone(110, 0.2, "square", 0.08, 0.05);
    }
    playBluff() {
      this._tone(600, 0.06, "square", 0, 0.04);
      this._tone(420, 0.08, "square", 0.06, 0.04);
      this._tone(680, 0.07, "square", 0.12, 0.035);
    }
    playProduction() {
      this._tone(523, 0.07, "triangle", 0, 0.05);
      this._tone(659, 0.07, "triangle", 0.07, 0.05);
      this._tone(784, 0.07, "triangle", 0.14, 0.05);
      this._tone(1047, 0.16, "triangle", 0.21, 0.06);
    }
  }

  const sfx = new PixelSFX();

  // 7 farklı 16-bit arena biyomu
  const BIOMES = {
    tavern: { top: "#150e1c", bot: "#241926", tileA: "#3b2920", tileB: "#2d1f18", table: "#78350f", label: "Han" },
    harbor: { top: "#071b30", bot: "#0f2942", tileA: "#3f2e21", tileB: "#332419", table: "#6b4226", label: "Liman" },
    london: { top: "#101724", bot: "#182130", tileA: "#27303f", tileB: "#1f2733", table: "#475569", label: "Sisli Sokak" },
    throne: { top: "#220c14", bot: "#1a1118", tileA: "#33222a", tileB: "#261820", table: "#7f1d1d", label: "Taht Salonu" },
    dune: { top: "#3b1f0f", bot: "#6e3d1d", tileA: "#a1622a", tileB: "#8c5323", table: "#5c3416", label: "Arrakis Çölü" },
    shadows: { top: "#140a24", bot: "#1a122e", tileA: "#241a3d", tileB: "#1c1330", table: "#3b0764", label: "Gölgeler" },
    matrix: { top: "#02140c", bot: "#041c12", tileA: "#0a2e1f", tileB: "#072116", table: "#14532d", label: "Zion Çekirdeği" },
  };

  function drawBiomeBackground(ctx, W, H, biomeKey, marketEvent, tick, rainCols) {
    const b = BIOMES[biomeKey] || BIOMES.tavern;
    let bgTop = b.top;
    let bgBot = b.bot;
    if (marketEvent === "energy_crisis") {
      bgTop = tick % 40 < 20 ? "#2a0b12" : "#1a070c";
    } else if (marketEvent === "data_boom") {
      bgTop = "#031a12";
    } else if (marketEvent === "tariff_surge") {
      bgTop = "#1f1606";
    }
    ctx.fillStyle = bgTop;
    ctx.fillRect(0, 0, W, 74);
    ctx.fillStyle = bgBot;
    ctx.fillRect(0, 74, W, H - 74);

    if (biomeKey === "matrix" || marketEvent === "data_boom") {
      ctx.fillStyle = "rgba(34, 197, 94, 0.36)";
      for (const col of rainCols) {
        col.y = (col.y + col.sp) % 74;
        ctx.fillRect(col.x, col.y, 2, 7);
        ctx.fillRect(col.x, (col.y - 10 + 74) % 74, 2, 4);
      }
    } else if (biomeKey === "dune") {
      // İkiz ay ve kumullar
      ctx.fillStyle = "#fde68a";
      ctx.fillRect(236, 12, 12, 12);
      ctx.fillStyle = "#fed7aa";
      ctx.fillRect(258, 22, 6, 6);
      ctx.fillStyle = "#9a5824";
      ctx.fillRect(0, 56, 120, 20);
      ctx.fillRect(190, 58, 130, 18);
      ctx.fillStyle = "#7c4218";
      ctx.fillRect(85, 62, 145, 14);
    } else if (biomeKey === "harbor") {
      // Dalgalar ve ay
      ctx.fillStyle = "#e0f2fe";
      ctx.fillRect(262, 10, 10, 10);
      ctx.fillStyle = "#0369a1";
      ctx.fillRect(0, 58, W, 18);
      ctx.fillStyle = "#38bdf8";
      const wave = Math.sin(tick * 0.06) * 4;
      for (let wx = 0; wx < W; wx += 26) {
        ctx.fillRect(Math.round(wx + wave), 63, 10, 2);
      }
    } else if (biomeKey === "throne") {
      // Kızıl bayraklar
      for (const bx of [40, 106, 210, 276]) {
        ctx.fillStyle = "#991b1b";
        ctx.fillRect(bx, 10, 10, 42);
        ctx.fillStyle = "#f59e0b";
        ctx.fillRect(bx + 3, 18, 4, 10);
        ctx.fillRect(bx, 52, 4, 4);
        ctx.fillRect(bx + 6, 52, 4, 4);
      }
    } else if (biomeKey === "london") {
      // Sis ve sokak lambaları
      ctx.fillStyle = "rgba(148, 163, 184, 0.14)";
      const fogX = (tick * 0.25) % 80;
      ctx.fillRect(-40 + fogX, 50, 120, 14);
      ctx.fillRect(140 - fogX * 0.5, 44, 140, 14);
      for (const lx of [34, 282]) {
        ctx.fillStyle = "#334155";
        ctx.fillRect(lx, 30, 3, 46);
        ctx.fillStyle = "rgba(253, 224, 71, 0.22)";
        ctx.fillRect(lx - 8, 22, 19, 18);
        ctx.fillStyle = "#fde047";
        ctx.fillRect(lx - 1, 26, 5, 6);
      }
    } else if (biomeKey === "shadows") {
      // Mor sütunlar ve süzülen ışıklar
      for (const px of [28, 92, 224, 288]) {
        ctx.fillStyle = "#2e1065";
        ctx.fillRect(px, 6, 8, 70);
      }
      ctx.fillStyle = "rgba(192, 132, 252, 0.45)";
      for (let i = 0; i < 8; i++) {
        const fx = (i * 39 + 18) % W;
        const fy = 18 + Math.round(Math.sin(tick * 0.04 + i) * 10);
        ctx.fillRect(fx, fy, 2, 2);
      }
    } else {
      // Yıldızlar (Han / varsayılan)
      ctx.fillStyle = "rgba(226, 232, 240, 0.35)";
      for (let i = 0; i < 16; i++) {
        const sx = (i * 47 + 13) % W;
        const sy = (i * 19 + 5) % 44;
        if ((tick + i * 7) % 90 > 6) ctx.fillRect(sx, sy, 1, 1);
      }
    }

    // Zemin karoları
    for (let tx = 0; tx < W; tx += 16) {
      ctx.fillStyle = (tx / 16) % 2 === 0 ? b.tileA : b.tileB;
      ctx.fillRect(tx, 76, 16, 18);
      ctx.fillStyle = "#090f1d";
      ctx.fillRect(tx, 94, 16, Math.max(16, H - 94));
    }

    // Orta ticaret masası
    ctx.fillStyle = b.table;
    ctx.fillRect(136, 68, 48, 8);
    ctx.fillStyle = "#1c1917";
    ctx.fillRect(140, 76, 6, 10);
    ctx.fillRect(174, 76, 6, 10);
    ctx.fillStyle = "#f59e0b";
    ctx.fillRect(156, 65, 8, 3);

    // Meşaleler
    const fCol = tick % 16 < 8 ? "#f59e0b" : "#fde047";
    ctx.fillStyle = "#451a03";
    ctx.fillRect(18, 56, 3, 20);
    ctx.fillRect(299, 56, 3, 20);
    ctx.fillStyle = fCol;
    ctx.fillRect(17, 50, 5, 6);
    ctx.fillRect(298, 50, 5, 6);
  }

  // Canlı 1v1 Pixel-Art Düello Sahnesi (Replay + İnsan vs Bot + Oyun Modu)
  class DuelCanvasStage {
    constructor(canvasEl) {
      this.canvas = canvasEl;
      this.ctx = canvasEl ? canvasEl.getContext("2d") : null;
      this.W = 320;
      this.H = 110;
      this.scale = 2;
      this.biome = "tavern";
      this.left = resolvePersona("fair_trader", "Geralt");
      this.right = resolvePersona("bayesian_merchant", "Paul Atreides");
      this.nwLeft = 300;
      this.nwRight = 300;
      this.marketEvent = "none";
      this.roundNum = 0;
      this.animTimer = 0;
      this.leftOffset = 0;
      this.rightOffset = 0;
      this.flashLeft = 0;
      this.flashRight = 0;
      this.warBarrier = 0;
      this.particles = [];
      this.floatingTexts = [];
      this.flyingItems = [];
      this.bubbles = [];
      this.dialogue = null;
      this.rainCols = Array.from({ length: 18 }, (_, i) => ({
        x: i * 18 + 4,
        y: (i * 23) % 100,
        sp: 0.7 + (i % 4) * 0.25,
      }));
      this.tick = 0;
      if (this.ctx) this._loop();
    }

    setBiome(biomeKey) {
      if (BIOMES[biomeKey]) this.biome = biomeKey;
    }

    showDialogue(side, text, duration) {
      if (!text) return;
      this.dialogue = {
        side: side === "left" ? "left" : "right",
        text: String(text).slice(0, 84),
        life: duration || 220,
      };
    }

    spawnReaction(emoji) {
      const rx = 50 + Math.random() * 220;
      const ry = 76 + Math.random() * 14;
      this.floatingTexts.push({ x: rx, y: ry, text: emoji, color: "#fde047", life: 70 });
      this._spawnBurst(rx, ry, "#facc15", 5);
    }

    setFighters(leftPersona, rightPersona, nwLeft, nwRight, marketEvent) {
      this.left = leftPersona;
      this.right = rightPersona;
      if (typeof nwLeft === "number") this.nwLeft = nwLeft;
      if (typeof nwRight === "number") this.nwRight = nwRight;
      this.marketEvent = marketEvent || "none";
    }

    _spawnBurst(x, y, color, count) {
      for (let i = 0; i < count; i++) {
        const ang = (Math.PI * 2 * i) / count + Math.random() * 0.4;
        const spd = 0.6 + Math.random() * 1.6;
        this.particles.push({
          x, y,
          vx: Math.cos(ang) * spd,
          vy: Math.sin(ang) * spd - 0.8,
          color,
          life: 26 + Math.floor(Math.random() * 16),
        });
      }
    }

    triggerRoundAnimation(record, leftPersona, rightPersona, playSound) {
      this.setFighters(leftPersona, rightPersona, record.net_worth_a, record.net_worth_b, record.market_event);
      this.roundNum = record.round_num;
      this.animTimer = 45;
      const sa = record.action_a.stance;
      const sb = record.action_b.stance;

      if (sa === "COOPERATE" && sb === "COOPERATE") {
        this.leftOffset = 14;
        this.rightOffset = -14;
        this._spawnBurst(160, 56, "#10b981", 12);
        this.floatingTexts.push({ x: 160, y: 36, text: "İŞBİRLİĞİ +8", color: "#6ee7b7", life: 55 });
        if (playSound) sfx.playCoop();
      } else if (sa === "DEFECT" && sb === "DEFECT") {
        this.warBarrier = 48;
        this._spawnBurst(160, 58, "#ef4444", 16);
        this.floatingTexts.push({ x: 160, y: 32, text: "SAVAŞ BLOKU!", color: "#fca5a5", life: 60 });
        if (playSound) sfx.playWar();
      } else if (sa === "DEFECT") {
        this.leftOffset = 22;
        this.flashRight = 24;
        this._spawnBurst(236, 56, "#ef4444", 12);
        this.floatingTexts.push({ x: 160, y: 34, text: "İHANET +15!", color: "#fca5a5", life: 58 });
        this.flyingItems.push({ fromX: 230, fromY: 56, toX: 82, toY: 56, t: 0, type: "coin" });
        if (playSound) sfx.playDefect();
      } else {
        this.rightOffset = -22;
        this.flashLeft = 24;
        this._spawnBurst(84, 56, "#ef4444", 12);
        this.floatingTexts.push({ x: 160, y: 34, text: "İHANET +15!", color: "#fca5a5", life: 58 });
        this.flyingItems.push({ fromX: 90, fromY: 56, toX: 236, toY: 56, t: 0, type: "coin" });
        if (playSound) sfx.playDefect();
      }

      if (record.trade_executed) {
        const type = record.round_resource === "energy" ? "energy" : "data";
        this.flyingItems.push({ fromX: 84, fromY: 60, toX: 236, toY: 60, t: 0, type });
        this.flyingItems.push({ fromX: 236, fromY: 46, toX: 84, toY: 46, t: 0, type: "coin" });
        this.floatingTexts.push({
          x: 160, y: 74,
          text: `TAKAS ${record.trade_qty}@${record.clearing_price.toFixed(1)}`,
          color: "#fde68a", life: 60,
        });
        if (playSound) sfx.playTrade();
      }

      if (record.bluff_a) {
        this.bubbles.push({ x: 80, y: 26, text: "! BLÖF !", life: 65 });
        if (playSound) sfx.playBluff();
      }
      if (record.bluff_b) {
        this.bubbles.push({ x: 240, y: 26, text: "! BLÖF !", life: 65 });
        if (playSound) sfx.playBluff();
      }
      if (record.production_bonus_a > 0) {
        this._spawnBurst(76, 52, "#f59e0b", 10);
        this.floatingTexts.push({ x: 76, y: 20, text: `+${record.production_bonus_a.toFixed(0)} ÜRETİM`, color: "#fde047", life: 60 });
        if (playSound) sfx.playProduction();
      }
      if (record.production_bonus_b > 0) {
        this._spawnBurst(244, 52, "#f59e0b", 10);
        this.floatingTexts.push({ x: 244, y: 20, text: `+${record.production_bonus_b.toFixed(0)} ÜRETİM`, color: "#fde047", life: 60 });
        if (playSound) sfx.playProduction();
      }
    }

    setLiveState(state) {
      if (!state || !state.players) return;
      const leader = [...state.players].sort((a, b) => (b.trades_filled || 0) - (a.trades_filled || 0))[0];
      this.players = state.players.slice(0, 4).map((p, idx) => ({
        agent_id: p.agent_id,
        persona: resolvePersona(p.agent_id, p.name, p.family, 0, p.is_human ? state.human_theme : ""),
        nw: p.is_human ? (state.human ? state.human.net_worth : 300) : (typeof p.net_worth === "number" ? p.net_worth : null),
        rep: p.reputation,
        isLeader: leader && leader.agent_id === p.agent_id && (p.trades_filled || 0) > 0,
        seat: this.seats[idx],
      }));
      this.flyingItems = [];
      const last = state.last_round;
      if (last && Array.isArray(last.fills)) {
        last.fills.slice(0, 5).forEach((f) => {
          const b = this.players.find((x) => x.agent_id === f.buyer_id);
          const s = this.players.find((x) => x.agent_id === f.seller_id);
          if (b && s) {
            this.flyingItems.push({
              fromX: s.seat.x + 16, fromY: s.seat.y + 16,
              toX: b.seat.x + 16, toY: b.seat.y + 16,
              t: 0, type: last.round_resource === "energy" ? "energy" : "data",
            });
          }
        });
      }
    }

    _loop() {
      this.tick += 1;
      const ctx = this.ctx;
      if (!ctx) return;
      ctx.save();
      ctx.imageSmoothingEnabled = false;
      ctx.scale(this.scale, this.scale);

      // Arka plan atmosferi (biyom + makro şok duyarlı)
      drawBiomeBackground(ctx, this.W, this.H, this.biome, this.marketEvent, this.tick, this.rainCols);

      // Ofset & sönümleme
      this.leftOffset *= 0.9;
      this.rightOffset *= 0.9;
      if (this.flashLeft > 0) this.flashLeft -= 1;
      if (this.flashRight > 0) this.flashRight -= 1;

      // Karakter sprite'ları (24x24 HD @ 2x -> 48x48 + otomatik kontur & gölge)
      const frame = Math.floor(this.tick / 20) % 2;
      drawSprite(ctx, this.left.sprite, 50 + this.leftOffset, 30, 2, false, frame, {
        flashRed: this.flashLeft % 6 >= 3,
        accentOverride: this.left.accentOverride,
        tick: this.tick,
      });
      drawSprite(ctx, this.right.sprite, 222 + this.rightOffset, 30, 2, true, (frame + 1) % 2, {
        flashRed: this.flashRight % 6 >= 3,
        accentOverride: this.right.accentOverride,
        tick: this.tick,
      });

      // Savaş bariyeri (D/D)
      if (this.warBarrier > 0) {
        this.warBarrier -= 1;
        ctx.fillStyle = this.tick % 6 < 3 ? "#ef4444" : "#fca5a5";
        ctx.fillRect(158, 22, 4, 54);
      }

      // Uçan eşyalar / altınlar
      this.flyingItems = this.flyingItems.filter((it) => {
        it.t += 0.045;
        if (it.t >= 1) return false;
        const x = it.fromX + (it.toX - it.fromX) * it.t;
        const arc = Math.sin(it.t * Math.PI) * 18;
        const y = it.fromY + (it.toY - it.fromY) * it.t - arc;
        drawItemIcon(ctx, it.type, x, y, 2);
        return true;
      });

      // Parçacıklar
      this.particles = this.particles.filter((p) => {
        p.x += p.vx;
        p.y += p.vy;
        p.vy += 0.06;
        p.life -= 1;
        if (p.life <= 0) return false;
        ctx.fillStyle = p.color;
        ctx.fillRect(Math.round(p.x), Math.round(p.y), 2, 2);
        return true;
      });

      // İsim plakaları ve Net Değer barları
      ctx.font = "bold 7px monospace";
      ctx.textAlign = "left";
      ctx.fillStyle = "#e2e8f0";
      ctx.fillText(this.left.name.slice(0, 18), 8, 92);
      ctx.fillStyle = "#1e293b";
      ctx.fillRect(8, 96, 100, 5);
      ctx.fillStyle = this.left.color;
      ctx.fillRect(8, 96, Math.min(100, Math.max(4, (this.nwLeft / 500) * 100)), 5);
      ctx.fillStyle = "#94a3b8";
      ctx.fillText(`Net:${this.nwLeft.toFixed(0)}`, 8, 107);

      ctx.textAlign = "right";
      ctx.fillStyle = "#e2e8f0";
      ctx.fillText(this.right.name.slice(0, 18), 312, 92);
      ctx.fillStyle = "#1e293b";
      ctx.fillRect(212, 96, 100, 5);
      const rw = Math.min(100, Math.max(4, (this.nwRight / 500) * 100));
      ctx.fillStyle = this.right.color;
      ctx.fillRect(312 - rw, 96, rw, 5);
      ctx.fillStyle = "#94a3b8";
      ctx.fillText(`Net:${this.nwRight.toFixed(0)}`, 312, 107);

      // Blöf konuşma balonları
      this.bubbles = this.bubbles.filter((b) => {
        b.life -= 1;
        if (b.life <= 0) return false;
        ctx.fillStyle = "#ef4444";
        ctx.fillRect(b.x - 22, b.y - 10, 44, 12);
        ctx.fillStyle = "#fff";
        ctx.textAlign = "center";
        ctx.font = "bold 6px monospace";
        ctx.fillText(b.text, b.x, b.y - 2);
        return true;
      });

      // Yüzen metinler
      ctx.textAlign = "center";
      ctx.font = "bold 7px monospace";
      this.floatingTexts = this.floatingTexts.filter((ft) => {
        ft.y -= 0.25;
        ft.life -= 1;
        if (ft.life <= 0) return false;
        ctx.fillStyle = "#020617";
        ctx.fillText(ft.text, ft.x + 1, ft.y + 1);
        ctx.fillStyle = ft.color;
        ctx.fillText(ft.text, ft.x, ft.y);
        return true;
      });

      // Diyalog balonu (RPG tarzı)
      if (this.dialogue && this.dialogue.life > 0) {
        this.dialogue.life -= 1;
        const bx = this.dialogue.side === "left" ? 12 : 168;
        const bw = 140;
        const by = 14;
        ctx.fillStyle = "rgba(2, 6, 23, 0.92)";
        ctx.fillRect(bx, by, bw, 24);
        ctx.strokeStyle = this.dialogue.side === "left" ? this.left.color : this.right.color;
        ctx.lineWidth = 1;
        ctx.strokeRect(bx + 0.5, by + 0.5, bw - 1, 23);
        ctx.fillStyle = "#f8fafc";
        ctx.textAlign = "left";
        ctx.font = "bold 5.6px monospace";
        const t = this.dialogue.text;
        const mid = 36;
        if (t.length <= mid) {
          ctx.fillText(t, bx + 5, by + 14);
        } else {
          const sp = t.lastIndexOf(" ", mid);
          const cut = sp > 12 ? sp : mid;
          ctx.fillText(t.slice(0, cut), bx + 5, by + 10);
          ctx.fillText(t.slice(cut).trim().slice(0, mid), bx + 5, by + 19);
        }
      }

      if (this.marketEvent !== "none") {
        const EV = { energy_crisis: "⚡ ENERJİ KRİZİ", data_boom: "◈ VERİ PATLAMASI", tariff_surge: "⚖ TARİFE ARTIŞI" };
        ctx.textAlign = "center";
        ctx.font = "bold 7px monospace";
        ctx.fillStyle = "#fde68a";
        ctx.fillText(EV[this.marketEvent] || this.marketEvent, 160, 10);
      }

      ctx.restore();
      requestAnimationFrame(() => this._loop());
    }
  }

  // Ana Menü Hareketli 16-bit Gece Pazar Meydanı
  class TitleBackdropStage {
    constructor(canvasEl) {
      this.canvas = canvasEl;
      this.ctx = canvasEl ? canvasEl.getContext("2d") : null;
      this.W = 320;
      this.H = 140;
      this.tick = 0;
      this.alive = true;
      this.actors = [
        { sprite: "witcher", x: 38, dir: 1, sp: 0.14, y: 84 },
        { sprite: "fremen", x: 96, dir: -1, sp: 0.12, y: 86 },
        { sprite: "pirate", x: 162, dir: 1, sp: 0.18, y: 82 },
        { sprite: "detective", x: 222, dir: -1, sp: 0.11, y: 86 },
        { sprite: "matrix", x: 274, dir: -1, sp: 0.15, y: 83 },
      ];
      if (this.ctx) this._loop();
    }
    destroy() { this.alive = false; }
    _loop() {
      if (!this.alive || !this.canvas || !this.canvas.isConnected) return;
      this.tick += 1;
      const ctx = this.ctx;
      ctx.save();
      ctx.imageSmoothingEnabled = false;
      ctx.scale(this.canvas.width / this.W, this.canvas.height / this.H);

      ctx.fillStyle = "#040814";
      ctx.fillRect(0, 0, this.W, this.H);
      // Yıldızlar
      for (let i = 0; i < 36; i++) {
        const sx = (i * 53 + 7) % this.W;
        const sy = (i * 23 + 4) % 62;
        ctx.fillStyle = (this.tick + i * 9) % 70 < 10 ? "#fde68a" : "rgba(226,232,240,0.45)";
        ctx.fillRect(sx, sy, 1, 1);
      }
      // Uzak pazar siluetleri
      ctx.fillStyle = "#0b1428";
      ctx.fillRect(0, 62, 60, 42);
      ctx.fillRect(58, 52, 54, 52);
      ctx.fillRect(116, 46, 88, 58);
      ctx.fillRect(208, 56, 52, 48);
      ctx.fillRect(262, 60, 58, 44);
      // Sıcak pencere ışıkları
      ctx.fillStyle = "rgba(245, 158, 11, 0.55)";
      for (const [wx, wy] of [[18, 74], [38, 74], [74, 66], [90, 66], [134, 60], [156, 60], [178, 60], [224, 68], [282, 72]]) {
        ctx.fillRect(wx, wy, 6, 8);
      }
      // Zemin karoları
      for (let tx = 0; tx < this.W; tx += 16) {
        ctx.fillStyle = (tx / 16) % 2 === 0 ? "#162033" : "#111929";
        ctx.fillRect(tx, 102, 16, 38);
      }
      // Süzülen kaynak kristalleri
      const fy = Math.round(Math.sin(this.tick * 0.05) * 3);
      drawItemIcon(ctx, "coin", 76, 32 + fy, 2);
      drawItemIcon(ctx, "energy", 156, 22 - fy, 2);
      drawItemIcon(ctx, "data", 236, 30 + fy, 2);

      // Dolaşan ikonik karakterler
      const frame = Math.floor(this.tick / 18) % 2;
      for (const a of this.actors) {
        a.x += a.dir * a.sp;
        if (a.x < 12) a.dir = 1;
        if (a.x > 292) a.dir = -1;
        drawSprite(ctx, a.sprite, a.x, a.y, 1.5, a.dir < 0, frame, {});
      }
      ctx.restore();
      requestAnimationFrame(() => this._loop());
    }
  }

  // 4'lü Pazar Masası Canlı Sahnesi
  class MarketCanvasStage {
    constructor(canvasEl) {
      this.canvas = canvasEl;
      this.ctx = canvasEl ? canvasEl.getContext("2d") : null;
      this.W = 320;
      this.H = 135;
      this.scale = 2;
      this.seats = [
        { x: 50, y: 18, flip: false },
        { x: 238, y: 18, flip: true },
        { x: 50, y: 78, flip: false },
        { x: 238, y: 78, flip: true },
      ];
      this.players = [];
      this.flyingItems = [];
      this.tick = 0;
      if (this.ctx) this._loop();
    }

    setReplay(replay) {
      if (!replay) return;
      const last = replay.rounds[replay.rounds.length - 1] || {};
      const nws = last.net_worths || {};
      const leaderId = (replay.standings && replay.standings[0]) ? replay.standings[0].agent_id : "";
      this.players = replay.agent_ids.slice(0, 4).map((aid, idx) => ({
        agent_id: aid,
        persona: resolvePersona(aid, replay.agent_names[aid], replay.agent_families[aid], 0, ""),
        nw: nws[aid] || 300,
        isLeader: aid === leaderId,
        seat: this.seats[idx],
      }));
      this.flyingItems = [];
      const fills = (last.fills || []).slice(0, 5);
      fills.forEach((f) => {
        const b = this.players.find((p) => p.agent_id === f.buyer_id);
        const s = this.players.find((p) => p.agent_id === f.seller_id);
        if (b && s) {
          this.flyingItems.push({
            fromX: s.seat.x + 16, fromY: s.seat.y + 16,
            toX: b.seat.x + 16, toY: b.seat.y + 16,
            t: 0, type: last.round_resource === "energy" ? "energy" : "data",
          });
        }
      });
    }

    setLiveState(state) {
      if (!state || !state.players) return;
      const leader = [...state.players].sort((a, b) => (b.trades_filled || 0) - (a.trades_filled || 0))[0];
      this.players = state.players.slice(0, 4).map((p, idx) => ({
        agent_id: p.agent_id,
        persona: resolvePersona(p.agent_id, p.name, p.family, 0, p.is_human ? state.human_theme : ""),
        nw: p.is_human ? (state.human ? state.human.net_worth : 300) : (typeof p.net_worth === "number" ? p.net_worth : null),
        rep: p.reputation,
        isLeader: leader && leader.agent_id === p.agent_id && (p.trades_filled || 0) > 0,
        seat: this.seats[idx],
      }));
      this.flyingItems = [];
      const last = state.last_round;
      if (last && Array.isArray(last.fills)) {
        last.fills.slice(0, 5).forEach((f) => {
          const b = this.players.find((x) => x.agent_id === f.buyer_id);
          const s = this.players.find((x) => x.agent_id === f.seller_id);
          if (b && s) {
            this.flyingItems.push({
              fromX: s.seat.x + 16, fromY: s.seat.y + 16,
              toX: b.seat.x + 16, toY: b.seat.y + 16,
              t: 0, type: last.round_resource === "energy" ? "energy" : "data",
            });
          }
        });
      }
    }

    _loop() {
      this.tick += 1;
      const ctx = this.ctx;
      if (!ctx) return;
      ctx.save();
      ctx.imageSmoothingEnabled = false;
      ctx.scale(this.scale, this.scale);

      ctx.fillStyle = "#081021";
      ctx.fillRect(0, 0, this.W, this.H);

      // Büyük ortak pazar masası
      ctx.fillStyle = "#451a03";
      ctx.fillRect(102, 46, 116, 46);
      ctx.fillStyle = "#78350f";
      ctx.fillRect(106, 50, 108, 38);
      ctx.fillStyle = "#92400e";
      ctx.fillRect(114, 56, 92, 26);
      ctx.textAlign = "center";
      ctx.font = "bold 7px monospace";
      ctx.fillStyle = "#fde68a";
      ctx.fillText("ORTAK EMİR DEFTERİ", 160, 71);

      const frame = Math.floor(this.tick / 22) % 2;
      this.players.forEach((p, idx) => {
        const s = p.seat;
        drawSprite(ctx, p.persona.sprite, s.x - 4, s.y - 10, 1.5, s.flip, (frame + idx) % 2, {
          accentOverride: p.persona.accentOverride,
          tick: this.tick,
        });
        if (p.isLeader) {
          ctx.fillStyle = "#facc15";
          ctx.fillRect(s.x + 10, s.y - 6, 12, 4);
          ctx.fillRect(s.x + 10, s.y - 9, 2, 3);
          ctx.fillRect(s.x + 15, s.y - 10, 2, 4);
          ctx.fillRect(s.x + 20, s.y - 9, 2, 3);
        }
        ctx.font = "bold 6px monospace";
        ctx.fillStyle = "#e2e8f0";
        ctx.fillText(p.persona.name.slice(0, 14), s.x + 16, s.y + 38);
        ctx.fillStyle = p.persona.color;
        ctx.fillText(p.nw !== null ? `Net:${p.nw.toFixed(0)}` : `Güven:%${Math.round((p.rep || 0.65) * 100)}`, s.x + 16, s.y + 46);
      });

      this.flyingItems.forEach((it) => {
        it.t = (it.t + 0.015) % 1;
        const x = it.fromX + (it.toX - it.fromX) * it.t;
        const y = it.fromY + (it.toY - it.fromY) * it.t - Math.sin(it.t * Math.PI) * 14;
        drawItemIcon(ctx, it.type, x, y, 2);
      });

      ctx.restore();
      requestAnimationFrame(() => this._loop());
    }
  }

  function renderStudioPreview(canvasEl, themeKey, genes) {
    if (!canvasEl) return;
    const ctx = canvasEl.getContext("2d");
    ctx.save();
    ctx.imageSmoothingEnabled = false;
    const W = canvasEl.width;
    const H = canvasEl.height;
    ctx.fillStyle = "#0b1120";
    ctx.fillRect(0, 0, W, H);

    const coop = Number((genes || {}).init_coop_prob ?? 0.5);
    const greed = Number((genes || {}).greed_defect_rate ?? 0.2);
    const aura = coop >= 0.7 && greed <= 0.2 ? "#10b981" : (greed >= 0.45 ? "#ef4444" : "#f59e0b");
    ctx.fillStyle = aura;
    ctx.globalAlpha = 0.22;
    ctx.fillRect(10, 10, W - 20, H - 20);
    ctx.globalAlpha = 1;
    ctx.strokeStyle = aura;
    ctx.lineWidth = 3;
    ctx.strokeRect(4, 4, W - 8, H - 8);

    const scale = Math.max(2, Math.floor((Math.min(W, H) - 16) / 24));
    const ox = Math.floor((W - 24 * scale) / 2);
    const oy = Math.floor((H - 24 * scale) / 2);
    drawSprite(ctx, themeKey || "witcher", ox, oy, scale, false, 0, { outline: true, shadow: true });
    ctx.restore();
  }

  window.PixelArena = {
    PERSONAS,
    AVATAR_META,
    SPRITE_TEMPLATES,
    BIOMES,
    resolvePersona,
    renderPortraitDataUrl,
    DuelCanvasStage,
    MarketCanvasStage,
    TitleBackdropStage,
    renderStudioPreview,
    sfx,
  };
})();
