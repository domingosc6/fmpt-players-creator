// Run in a national-football-teams player page (English) in the user's own
// browser: the site's bot check refuses scripts. Keeps "key: value" lines, one
// "cap: year;team;caps;goals" line per row of the caps-per-year table, and one
// "club: season;club;nation;level;matches;goals" line per row of the clubs
// table (newest first, as the page shows it), on the page as window.__nft.
// Saved as cache/nft_player_<id>.txt for sources/nft.py. Written for the site
// as redesigned in late 2026 (Astro, JSON-LD, table.clubs-table).
window.__nft = (() => {
  const txt = (e) => (e ? e.innerText.replace(/\s+/g, " ").trim() : "");
  let person = {};
  for (const s of document.querySelectorAll('script[type="application/ld+json"]')) {
    try {
      const j = JSON.parse(s.textContent);
      for (const x of j["@graph"] || [j]) if (x["@type"] === "Person") person = x;
    } catch (e) {}
  }
  const time = document.querySelector(".hero-facts time[datetime]");
  const place = (person.birthPlace && person.birthPlace.name) || "";
  const caps = [...document.querySelectorAll("table.career tbody tr")].map((tr) => {
    const c = [...tr.cells].map(txt);
    return /^\d{4}$/.test(c[0]) ? "cap: " + [c[0], c[1], c[2], c[5]].join(";") : null;
  }).filter(Boolean);
  const clubs = [...document.querySelectorAll("table.clubs-table tr.season")].map((tr) => {
    const season = txt(tr.querySelector(".season-col"));
    const cc = tr.querySelector(".club-col");
    const a = cc && cc.querySelector("a");
    const club = a ? txt(a) : txt(cc);
    const img = tr.querySelector("img.flag");
    const src = img ? img.getAttribute("src") || "" : "";
    const nation = (src.split("/flag/")[1] || "").replace(/_\d+-[0-9a-f]+\.\w+.*$/, "").replace(/_/g, " ");
    const nums = [...tr.querySelectorAll("td.num")].map(txt);
    return "club: " + [season, club, nation, txt(tr.querySelector(".level-col")),
                       nums[nums.length - 2] || "", nums[nums.length - 1] || ""].join(";");
  }).filter((l) => /^club: \d{4}/.test(l));
  return ["url: " + location.pathname, "name: " + (person.name || txt(document.querySelector("h1"))),
          "full: " + (person.alternateName || ""),
          "dob: " + ((time && time.getAttribute("datetime")) || person.birthDate || ""),
          "birthplace: " + place, "position: " + ((document.querySelector(".hero-role") || {}).textContent || "").trim(),
          "height: " + (person.height ? (person.height.value || person.height) : "")]
    .concat(caps, clubs).join("\n");
})();
window.__nft.split("\n").length
