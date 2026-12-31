from pathlib import Path

p = Path("bandai_app/index.html")
s = p.read_text(encoding="utf-8")

helper = """    function cardImgSrc(card) {
      const raw = card?.img || card?.image || "";
      if (!raw) return "logo.png";
      if (raw.startsWith("http") || raw.startsWith("games/")) return raw;
      return "games/" + state.game + "/" + raw.replace(/^\\/+/, "");
    }
    function onCardImgError(imgEl, card) {
      if (!imgEl || imgEl.dataset.fallbackDone) {
        if (imgEl) imgEl.style.opacity = "0.35";
        return;
      }
      imgEl.dataset.fallbackDone = "1";
      const cur = imgEl.getAttribute("src") || "";
      const m = cur.match(/^(.*\\/)([^/]+)$/);
      if (!m) return;
      const dir = m[1], file = m[2];
      const lower = file.toLowerCase();
      if (file !== lower) {
        imgEl.src = dir + lower;
        return;
      }
      const code = String(card?.code || "").trim();
      if (code) imgEl.src = "games/" + state.game + "/cards/" + code + ".webp";
    }"""

anchor = "    const $ = id => document.getElementById(id);"
if anchor not in s:
    raise SystemExit("Ancre introuvable dans index.html")

if "function cardImgSrc(" not in s:
    s = s.replace(anchor, anchor + "\n" + helper, 1)

s = s.replace(
    '<img src="${card.img}" loading="lazy" alt="${card.code}" />',
    '<img src="${cardImgSrc(card)}" loading="lazy" alt="${card.code}" onerror="onCardImgError(this, {code:\'${card.code}\'})" />',
)
s = s.replace(
    '$("detailImg").src = card.img;',
    '$("detailImg").src = cardImgSrc(card); $("detailImg").onerror = () => onCardImgError($("detailImg"), card);',
)
s = s.replace(
    '<img class="proxy-thumb" src="${card.img}" alt="${card.code}" />',
    '<img class="proxy-thumb" src="${cardImgSrc(card)}" alt="${card.code}" onerror="onCardImgError(this, {code:\'${card.code}\'})" />',
)
s = s.replace(
    "imgsToPrint.push({ src: card.img, label: card.code });",
    "imgsToPrint.push({ src: cardImgSrc(card), label: card.code });",
)
s = s.replace(
    'const img = card?.img || "logo.png";',
    "const img = cardImgSrc(card);",
)

p.write_text(s, encoding="utf-8")
print("PATCH OK")
