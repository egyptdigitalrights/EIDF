(() => {
  const root = document.documentElement;
  document.querySelector("#theme")?.addEventListener("click", () => {
    root.dataset.theme = root.dataset.theme === "light" ? "dark" : "light";
    try { localStorage.setItem("theme", root.dataset.theme); } catch {}
  });

  // Hero artwork: a new piece every three minutes.
  const hero = document.querySelector(".hero-art");
  if (hero) {
    const arts = JSON.parse(hero.dataset.arts);
    const show = () => {
      const art = arts[Math.floor(Date.now() / 180000) % arts.length];
      if (hero.getAttribute("src") === art.src) return;
      hero.width = art.w;
      hero.height = art.h;
      hero.alt = art.alt;
      hero.src = art.src;
    };
    show();
    setInterval(show, 15000);
  }

  const input = document.querySelector("#q");
  if (!input) return;
  // Ignore Arabic diacritics and letter variants, and Latin accents.
  const normalize = (text) => text.normalize("NFKD").toLowerCase()
    .replace(/[\u0300-\u036f\u064b-\u065f\u0670\u0640]/g, "")
    .replace(/ى/g, "ي").replace(/ة/g, "ه")
    .replace(/[٠-٩]/g, (digit) => digit.charCodeAt(0) - 1632);
  const cards = [...document.querySelectorAll(".research-card")];
  const status = document.querySelector("#search-status");
  let index;
  const load = () => index ||= Promise.all(input.dataset.indexes.split(" ").map((url) =>
    fetch(url).then((response) => { if (!response.ok) throw new Error(url); return response.json(); })
  )).then((lists) => new Map(lists.flat().map((item) => [item.u, normalize(item.t)])));
  const update = async () => {
    const words = normalize(input.value).split(/\s+/).filter(Boolean);
    let texts = new Map();
    if (words.length) {
      try { texts = await load(); } catch { index = undefined; }
    }
    let visible = 0;
    for (const card of cards) {
      const text = texts.get(card.dataset.url) ?? normalize(card.textContent);
      card.hidden = !words.every((word) => text.includes(word));
      visible += !card.hidden;
    }
    document.querySelector("#empty-state").hidden = visible > 0;
    status.textContent = words.length ? `${visible} ${input.dataset.results}` : "";
  };
  input.addEventListener("input", update);
  input.value = new URLSearchParams(location.search).get("q") ?? "";
  if (input.value) update();
})();
