const jukebox = document.querySelector(".jukebox");
const tracks = [...document.querySelectorAll("a.pick-tile")];

if (jukebox && tracks.length) {
  const coverPanel = jukebox.querySelector(".jukebox-cover");
  const cover = coverPanel.querySelector("img");
  const selection = jukebox.querySelector(".selection");
  const topic = selection.querySelector(".jukebox-topic");
  const title = selection.querySelector("h2");
  const artist = selection.querySelector(".jukebox-artist");
  const note = selection.querySelector(".jukebox-note");
  const destination = jukebox.querySelector(".jukebox-actions a");
  const controls = jukebox.querySelector(".jukebox-controls");
  const rotation = controls.querySelector(".jukebox-rotation");
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  const slideInterval = 7000;
  let selected;
  let slideIndex = 0;
  let rotating = false;
  let hovering = false;
  let timer;
  let transitions = [];

  const cards = tracks.map(track => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = track.className;
    button.setAttribute("aria-pressed", "false");
    button.append(...track.childNodes);
    const card = {
      button,
      url: track.href,
      note: track.closest(".pick")?.querySelector(".note")?.textContent.trim() ?? "",
    };
    button.addEventListener("click", () => {
      setRotation(false);
      show(card, { announce: true, animate: true });
    });
    track.replaceWith(button);
    return card;
  });
  const cardsByUrl = new Map(cards.map(card => [card.url, card]));
  const slides = JSON.parse(jukebox.querySelector(".jukebox-featured").textContent)
    .map(({ url, label }) => ({ card: cardsByUrl.get(url), label }))
    .filter(slide => slide.card);

  function show(card, { announce = false, animate = false } = {}) {
    selection.setAttribute("aria-live", announce ? "polite" : "off");
    if (selected === card) return;

    selected?.button.setAttribute("aria-pressed", "false");
    card.button.setAttribute("aria-pressed", "true");
    selected = card;

    const activeSlide = slides.findIndex(slide => slide.card === card);
    if (activeSlide >= 0) slideIndex = activeSlide;
    topic.hidden = activeSlide < 0;
    topic.textContent = activeSlide >= 0 ? slides[activeSlide].label : "";

    const thumbnail = card.button.querySelector(".pick-thumb");
    cover.hidden = !thumbnail;
    if (thumbnail) cover.src = thumbnail.src;
    else cover.removeAttribute("src");
    title.textContent = card.button.querySelector(".pick-title").textContent;
    artist.textContent = card.button.querySelector(".creator").textContent;
    note.hidden = !card.note;
    note.textContent = card.note;
    destination.href = card.url;
    destination.textContent = card.button.querySelector(".pick-service").textContent === "Spotify"
      ? "Spotifyで聴く ↗" : "YouTubeで見る ↗";

    for (const transition of transitions) transition.cancel();
    if (animate && !reducedMotion.matches) {
      transitions = [coverPanel, selection].map(panel => panel.animate(
        [{ opacity: .35, transform: "translateX(9px)" }, { opacity: 1, transform: "translateX(0)" }],
        { duration: 240, easing: "steps(5, end)" }
      ));
    }
  }

  function advance(direction, announce) {
    slideIndex = (slideIndex + direction + slides.length) % slides.length;
    show(slides[slideIndex].card, { announce, animate: true });
  }

  function schedule() {
    window.clearTimeout(timer);
    if (!rotating || hovering || document.hidden) return;
    timer = window.setTimeout(() => {
      advance(1, false);
      schedule();
    }, slideInterval);
  }

  function setRotation(enabled) {
    rotating = enabled && slides.length > 1;
    rotation.textContent = rotating ? "一時停止" : "自動で再開";
    schedule();
  }

  show(slides[0]?.card ?? cards.at(-1));
  jukebox.hidden = false;
  if (slides.length > 1) {
    controls.hidden = false;
    controls.querySelector(".jukebox-previous").addEventListener("click", () => {
      setRotation(false);
      advance(-1, true);
    });
    controls.querySelector(".jukebox-next").addEventListener("click", () => {
      setRotation(false);
      advance(1, true);
    });
    rotation.addEventListener("click", () => setRotation(!rotating));
    jukebox.addEventListener("pointerenter", event => {
      if (event.pointerType === "touch") return;
      hovering = true;
      schedule();
    });
    jukebox.addEventListener("pointerleave", () => {
      hovering = false;
      schedule();
    });
    jukebox.addEventListener("focusin", event => {
      if (event.target.matches(":focus-visible")) setRotation(false);
    });
    document.addEventListener("visibilitychange", schedule);
    reducedMotion.addEventListener("change", event => {
      if (event.matches) setRotation(false);
    });
    setRotation(!reducedMotion.matches);
  }
}
