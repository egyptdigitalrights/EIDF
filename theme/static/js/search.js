(() => {
  const input = document.querySelector("#q");
  if (!input) return;

  const cards = [...document.querySelectorAll(".research-card")];
  const empty = document.querySelector("#empty-state");
  const status = document.querySelector("#search-status");
  const update = () => {
    const query = input.value.trim().toLocaleLowerCase();
    let visible = 0;
    for (const card of cards) {
      const match = card.dataset.search.includes(query);
      card.hidden = !match;
      visible += Number(match);
    }
    if (empty) empty.hidden = visible > 0;
    if (status) status.textContent = `${visible} / ${cards.length}`;
  };

  input.addEventListener("input", update);
  update();
})();
