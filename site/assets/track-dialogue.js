(() => {
  const guide = document.querySelector(".track-guide");
  const tracks = [...document.querySelectorAll("button.pick-tile")];
  if (!guide || !tracks.length) return;

  const dialogue = guide.querySelector(".track-dialogue");
  const announcement = guide.querySelector(".track-announcement");
  const text = guide.querySelector(".track-dialogue-text");
  const close = guide.querySelector(".track-dialogue-close");
  const colors = ["lime", "lilac", "peach"];
  const motions = ["pop", "slide", "rise"];
  const openings = [
    (artist, title) => `あ、${artist}の${title}だね。`,
    (artist, title) => `お、気になる？　これは${artist}の${title}。`,
    (artist, title) => `ん、これね。${artist}の${title}だよ。`,
    (artist, title) => `これ、${artist}の${title}っていうんだ。`,
  ];
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  const segmenter = globalThis.Intl?.Segmenter ? new Intl.Segmenter("ja", { granularity: "grapheme" }) : null;
  let previousOpening;
  let previousMotion;
  let currentTrack;
  let hoverTimer;
  let typedLetters = [];

  const pickNext = (options, previous) => {
    const choices = options.filter(option => option !== previous);
    return choices[Math.floor(Math.random() * choices.length)];
  };

  const finishTyping = () => {
    for (const letter of typedLetters) letter.style.animation = "none";
    dialogue.classList.remove("is-speaking");
  };

  const speak = (track, index) => {
    if (currentTrack === track && !dialogue.hidden) return;

    const title = track.querySelector(".pick-title").textContent;
    const artist = track.querySelector(".creator").textContent;
    const note = track.closest(".pick").querySelector(".note")?.textContent.trim();
    const quotedTitle = title.startsWith("「") ? title : `「${title}」`;
    previousOpening = pickNext(openings, previousOpening);
    const introduction = previousOpening(artist, quotedTitle);
    const message = note ? `${introduction}\n${note}` : introduction;

    currentTrack = track;
    guide.dataset.color = colors[index % colors.length];
    previousMotion = pickNext(motions, previousMotion);
    dialogue.dataset.motion = previousMotion;
    dialogue.hidden = false;
    dialogue.scrollTop = 0;
    announcement.textContent = message;

    if (reducedMotion.matches) {
      text.textContent = message;
      typedLetters = [];
      dialogue.classList.remove("is-speaking");
      return;
    }

    const symbols = segmenter ? Array.from(segmenter.segment(message), part => part.segment) : Array.from(message);
    const interval = Math.min(27, 1250 / symbols.length);
    typedLetters = [];
    text.replaceChildren(...symbols.map((symbol, position) => {
      if (symbol === "\n") return document.createElement("br");
      const letter = document.createElement("span");
      letter.style.animationDelay = `${55 + position * interval}ms`;
      letter.textContent = symbol;
      typedLetters.push(letter);
      return letter;
    }));
    dialogue.classList.add("is-speaking");
  };

  const dismiss = () => {
    window.clearTimeout(hoverTimer);
    if (dialogue.contains(document.activeElement)) currentTrack?.focus({ preventScroll: true });
    dialogue.hidden = true;
    dialogue.classList.remove("is-speaking");
    announcement.textContent = "";
  };

  for (const [index, track] of tracks.entries()) {
    track.addEventListener("pointerenter", event => {
      if (event.pointerType !== "mouse" && event.pointerType !== "pen") return;
      window.clearTimeout(hoverTimer);
      hoverTimer = window.setTimeout(() => speak(track, index), 100);
    });
    track.addEventListener("pointerleave", () => window.clearTimeout(hoverTimer));
    track.addEventListener("focus", () => {
      if (track.matches(":focus-visible")) speak(track, index);
    });
    track.addEventListener("click", () => speak(track, index));
  }
  close.addEventListener("click", dismiss);
  text.addEventListener("pointerdown", finishTyping);
  text.addEventListener("animationend", event => {
    if (event.target === typedLetters.at(-1)) dialogue.classList.remove("is-speaking");
  });
  document.addEventListener("keydown", event => {
    if (event.key === "Escape" && !dialogue.hidden) dismiss();
  });
  document.body.classList.add("track-guide-ready");
  guide.hidden = false;
})();
