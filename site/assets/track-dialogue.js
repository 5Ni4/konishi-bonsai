(() => {
  const guide = document.querySelector(".track-guide");
  const isVideo = document.body.classList.contains("page-videos");
  const tracks = [...document.querySelectorAll(isVideo ? "a.pick-tile" : ".page-music button.pick-tile")];
  const shelfButtons = document.querySelectorAll("[data-shelf-coming-soon]");
  if (!guide) return;

  const dialogue = guide.querySelector(".track-dialogue");
  const speaker = guide.querySelector(".track-speaker");
  const bonsaiPortrait = guide.querySelector('[data-portrait="bonsai"]');
  const tvPortrait = guide.querySelector('[data-portrait="tv"]');
  const announcement = guide.querySelector(".track-announcement");
  const text = guide.querySelector(".track-dialogue-text");
  const copy = text.querySelector(".track-dialogue-copy");
  const close = guide.querySelector(".track-dialogue-close");
  const colors = [isVideo ? "blue" : "lime", "lilac", "peach"];
  const motions = ["pop", "slide", "rise"];
  const openings = isVideo ? [
    (creator, title) => `あっ、${creator}の動画だ。${title}！`,
    (creator, title) => `お、気になる？　${creator}の${title}だよ。`,
    (creator, title) => `ピッ。${creator}の動画、${title}を見つけたよ。`,
    (creator, title) => `おっ、これね。${title}。${creator}の動画だよ。`,
  ] : [
    (artist, title) => `あ、${artist}の${title}だね。`,
    (artist, title) => `お、気になる？　これは${artist}の${title}。`,
    (artist, title) => `ん、これね。${artist}の${title}だよ。`,
    (artist, title) => `これ、${artist}の${title}っていうんだ。`,
  ];
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  const tapLayout = window.matchMedia("(max-width: 39.99rem), (hover: none)");
  const segmenter = globalThis.Intl?.Segmenter ? new Intl.Segmenter("ja", { granularity: "grapheme" }) : null;
  let previousOpening;
  let previousMotion;
  let currentTrack;
  let currentTrigger;
  let currentAction;
  let hoverTimer;
  let typingFrame = 0;

  const pickNext = (options, previous) => {
    const choices = options.filter(option => option !== previous);
    return choices[Math.floor(Math.random() * choices.length)];
  };

  const finishTyping = () => {
    window.cancelAnimationFrame(typingFrame);
    copy.textContent = text.dataset.message;
    dialogue.classList.remove("is-speaking");
  };

  const typeMessage = message => {
    text.dataset.message = message;
    window.cancelAnimationFrame(typingFrame);
    if (reducedMotion.matches) {
      finishTyping();
      return;
    }

    const symbols = segmenter ? Array.from(segmenter.segment(message), part => part.segment) : Array.from(message);
    const offsets = [0];
    for (const symbol of symbols) offsets.push(offsets.at(-1) + symbol.length);
    const interval = Math.min(27, 1250 / symbols.length);
    const start = performance.now();
    copy.textContent = "";
    dialogue.classList.add("is-speaking");

    const reveal = now => {
      const count = Math.max(0, 1 + Math.floor((now - start - 55) / interval));
      if (count >= symbols.length) {
        finishTyping();
        return;
      }
      copy.textContent = message.slice(0, offsets[count]);
      typingFrame = window.requestAnimationFrame(reveal);
    };
    typingFrame = window.requestAnimationFrame(reveal);
  };

  const showMessage = (message, trigger, action, color, shelfNotice = false) => {
    window.clearTimeout(hoverTimer);
    currentTrigger = trigger;
    currentAction?.setAttribute("aria-expanded", "false");
    currentAction = action;
    currentAction?.setAttribute("aria-expanded", "true");

    const useTv = isVideo && !shelfNotice;
    bonsaiPortrait.hidden = useTv;
    if (tvPortrait) tvPortrait.hidden = !useTv;
    speaker.textContent = shelfNotice ? "盆栽" : (useTv ? "ちびテレビ" : "しゃべる鉢");
    guide.dataset.color = color;
    previousMotion = pickNext(motions, previousMotion);
    dialogue.dataset.motion = previousMotion;
    dialogue.hidden = false;
    dialogue.scrollTop = 0;
    announcement.textContent = message;
    typeMessage(message);
  };

  const speak = (track, index, trigger, action) => {
    window.clearTimeout(hoverTimer);
    currentTrigger = trigger;
    if (currentTrack === track && !dialogue.hidden) return;

    const title = track.querySelector(".pick-title").textContent;
    const artist = track.querySelector(".creator").textContent;
    const note = track.closest(".pick").querySelector(".note")?.textContent.trim();
    const quotedTitle = title.startsWith("「") ? title : `「${title}」`;
    previousOpening = pickNext(openings, previousOpening);
    const introduction = previousOpening(artist, quotedTitle);
    const message = note ? `${introduction}\n${note}` : introduction;

    currentTrack = track;
    showMessage(message, trigger, action, colors[index % colors.length]);
  };

  const dismiss = () => {
    window.clearTimeout(hoverTimer);
    window.cancelAnimationFrame(typingFrame);
    if (dialogue.contains(document.activeElement)) currentTrigger?.focus({ preventScroll: true });
    dialogue.hidden = true;
    dialogue.classList.remove("is-speaking");
    currentAction?.setAttribute("aria-expanded", "false");
    announcement.textContent = "";
  };

  for (const button of shelfButtons) {
    button.addEventListener("click", () => {
      currentTrack = undefined;
      showMessage("まだ準備中だってさ", button, button, "lime", true);
    });
  }

  for (const [index, track] of tracks.entries()) {
    const hoverTarget = isVideo ? track.closest(".pick") : track;
    let action;
    if (isVideo) {
      const title = track.querySelector(".pick-title").textContent;
      action = document.createElement("button");
      action.type = "button";
      action.className = "track-dialogue-trigger";
      const label = document.createElement("span");
      label.textContent = "ひとこと";
      action.append(label);
      action.setAttribute("aria-label", `${title}のひとこと`);
      action.setAttribute("aria-controls", dialogue.id);
      action.setAttribute("aria-expanded", "false");
      action.addEventListener("click", () => speak(track, index, action, action));
      track.after(action);
    } else {
      track.addEventListener("click", () => speak(track, index, track));
    }
    hoverTarget.addEventListener("pointerenter", event => {
      if (isVideo && tapLayout.matches) return;
      if (event.pointerType !== "mouse" && event.pointerType !== "pen") return;
      window.clearTimeout(hoverTimer);
      hoverTimer = window.setTimeout(() => speak(track, index, track, action), 100);
    });
    hoverTarget.addEventListener("pointerleave", () => window.clearTimeout(hoverTimer));
    track.addEventListener("focus", () => {
      if (track.matches(":focus-visible")) speak(track, index, track, action);
    });
  }
  close.addEventListener("click", dismiss);
  text.addEventListener("pointerdown", finishTyping);
  reducedMotion.addEventListener("change", event => {
    if (event.matches && !dialogue.hidden) finishTyping();
  });
  document.addEventListener("keydown", event => {
    if (event.key === "Escape" && !dialogue.hidden) dismiss();
  });
  if (tracks.length) document.body.classList.add("track-guide-ready");
  guide.hidden = false;
})();
