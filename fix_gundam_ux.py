import json
import re
from pathlib import Path

INDEX_PATH = Path("bandai_app/index.html")
GUNDAM_DIR = Path("bandai_app/games/gundam")
CARDS_JSON = GUNDAM_DIR / "cards.json"
SOURCE_JSON = GUNDAM_DIR / "source_cards.json"

SET_NAMES = {
    "ST01": "Heroic Beginnings",
    "ST02": "Wings of Advance",
    "ST03": "Zeon's Rush",
    "ST04": "Seed Strike",
    "ST05": "Starter Deck 05",
    "ST06": "Starter Deck 06",
    "ST07": "Starter Deck 07",
    "ST08": "Starter Deck 08",
    "ST09": "Starter Deck 09",
    "ST10": "Starter Deck 10",
    "ST11": "Starter Deck 11",
    "ST12": "Starter Deck 12",
    "ST13": "Starter Deck 13",
    "ST14": "Starter Deck 14",
    "ST15": "Starter Deck 15",
    "GD01": "Newtype Rising",
    "GD02": "Steel Requiem",
    "GD03": "Booster 03",
    "GD04": "Booster 04",
    "GD05": "Booster 05",
    "GD06": "Booster 06",
    "PROMO": "Promotions",
}


def patch_index():
    s = INDEX_PATH.read_text(encoding="utf-8")

    old_game = '      game: "fw",'
    new_game = """      game: (() => {
        const q = new URLSearchParams(location.search).get("game");
        const saved = localStorage.getItem("bandai_selected_game");
        const valid = ["fw", "op", "gundam", "digimon", "naruto"];
        return valid.includes(q) ? q : (valid.includes(saved) ? saved : "fw");
      })(),"""
    if old_game in s:
        s = s.replace(old_game, new_game, 1)

    helper_anchor = "    const $ = id => document.getElementById(id);"
    helper_block = """    const SEARCH_PLACEHOLDERS = {
      fw: "Nom ou code (ex: FB12-001, Vegeta)...",
      op: "Nom ou code (ex: OP09-001, Luffy)...",
      gundam: "Nom ou code (ex: GD02-001, Wing Gundam)...",
      digimon: "Nom ou code (ex: BT19-001, Agumon)...",
      naruto: "Nom ou code (ex: N-001, Naruto)..."
    };
    const GAME_SET_LABELS = {
      gundam: {
        ST01: "Heroic Beginnings", ST02: "Wings of Advance", ST03: "Zeon's Rush", ST04: "Seed Strike",
        ST05: "Starter Deck 05", ST06: "Starter Deck 06", ST07: "Starter Deck 07", ST08: "Starter Deck 08",
        ST09: "Starter Deck 09", ST10: "Starter Deck 10", ST11: "Starter Deck 11", ST12: "Starter Deck 12",
        ST13: "Starter Deck 13", ST14: "Starter Deck 14", ST15: "Starter Deck 15",
        GD01: "Newtype Rising", GD02: "Steel Requiem", GD03: "Booster 03", GD04: "Booster 04",
        GD05: "Booster 05", GD06: "Booster 06", PROMO: "Promotions"
      }
    };
    function getSetDisplayName(gameCode, setObj) {
      if (!setObj) return "";
      const map = GAME_SET_LABELS[gameCode] || {};
      if (map[setObj.code] && (!setObj.name || setObj.name === setObj.code)) return map[setObj.code];
      return setObj.name || setObj.code;
    }
    function persistGameSelection(gameCode) {
      try { localStorage.setItem("bandai_selected_game", gameCode); } catch (_) {}
      try {
        const url = new URL(location.href);
        url.searchParams.set("game", gameCode);
        history.replaceState(null, "", url.toString());
      } catch (_) {}
    }"""
    if "SEARCH_PLACEHOLDERS" not in s and helper_anchor in s:
        s = s.replace(helper_anchor, helper_anchor + "\n" + helper_block, 1)

    old_load = "    async function loadGame(gameCode) {\n      state.game = gameCode;"
    new_load = """    async function loadGame(gameCode) {
      state.game = gameCode;
      if ($("gameSelect")) $("gameSelect").value = gameCode;
      if ($("searchInput")) $("searchInput").placeholder = SEARCH_PLACEHOLDERS[gameCode] || "Nom ou code...";
      persistGameSelection(gameCode);"""
    if old_load in s:
        s = s.replace(old_load, new_load, 1)

    s = s.replace(
        '$("setTriggerTitle").textContent = `${setObj.name} (${setObj.code})`;',
        '$("setTriggerTitle").textContent = `${getSetDisplayName(state.game, setObj)} (${setObj.code})`;',
    )
    s = s.replace(
        "[...state.catalog.sets].reverse().forEach(s => {",
        "[...state.catalog.sets].reverse().forEach(s => { s = { ...s, name: getSetDisplayName(state.game, s) };",
    )

    INDEX_PATH.write_text(s, encoding="utf-8")
    print("index.html mis à jour.")


def patch_gundam_sets():
    if not CARDS_JSON.exists():
        print("cards.json introuvable, ignoré.")
        return
    data = json.loads(CARDS_JSON.read_text(encoding="utf-8"))
    cards = data.get("cards", []) if isinstance(data, dict) else []
    sets_by_code = {s.get("code"): dict(s) for s in (data.get("sets") or []) if s.get("code")}

    for code, name in SET_NAMES.items():
        if code not in sets_by_code:
            sets_by_code[code] = {"code": code, "name": name}
        elif sets_by_code[code].get("name") in ("", None, code):
            sets_by_code[code]["name"] = name

    # Détecte les séries présentes dans cards.json ou source_cards.json (ex. GD03-GD06, ST05-ST15, PR/PROMO)
    sources = list(cards)
    if SOURCE_JSON.exists():
        try:
            sources.extend(json.loads(SOURCE_JSON.read_text(encoding="utf-8")))
        except Exception:
            pass

    for c in sources:
        code = str(c.get("code") or "").upper()
        series = str(c.get("series") or "").upper()
        if re.match(r"^(GD0[1-6]|ST(0[1-9]|1[0-5]))-", code):
            sc = code[:4]
            sets_by_code.setdefault(sc, {"code": sc, "name": SET_NAMES.get(sc, sc)})
        elif code.startswith(("PR-", "PROMO")) or series == "PROMO":
            sets_by_code.setdefault("PROMO", {"code": "PROMO", "name": "Promotions"})
        if series and series != "MISC":
            sets_by_code.setdefault(series, {"code": series, "name": SET_NAMES.get(series, series)})

    ordered_codes = [
        *[f"ST{i:02d}" for i in range(1, 16)],
        *[f"GD{i:02d}" for i in range(1, 7)],
        "PROMO",
    ]
    ordered_sets = [sets_by_code[c] for c in ordered_codes if c in sets_by_code]
    for c in sorted(sets_by_code.keys()):
        if c not in ordered_codes:
            ordered_sets.append(sets_by_code[c])

    data["sets"] = ordered_sets
    CARDS_JSON.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"cards.json mis à jour ({len(ordered_sets)} extensions).")


if __name__ == "__main__":
    patch_index()
    patch_gundam_sets()
