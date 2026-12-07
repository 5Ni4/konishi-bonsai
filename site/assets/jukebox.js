const jukebox = document.querySelector(".jukebox");
const tracks = [...document.querySelectorAll("a.pick-tile")];

if (jukebox && tracks.length) {
  const cover = jukebox.querySelector("img");
  const title = jukebox.querySelector("h2");
  const artist = jukebox.querySelector("p");
  const destination = jukebox.querySelector("a");
  let selectedButton;

  const select = (button, url) => {
    selectedButton?.setAttribute("aria-pressed", "false");
    button.setAttribute("aria-pressed", "true");
    selectedButton = button;

    const thumbnail = button.querySelector(".pick-thumb");
    cover.hidden = !thumbnail;
    if (thumbnail) cover.src = thumbnail.src;
    else cover.removeAttribute("src");

    title.textContent = button.querySelector(".pick-title").textContent;
    artist.textContent = button.querySelector(".creator").textContent;
    destination.href = url;
    destination.textContent = button.querySelector(".pick-service").textContent === "Spotify"
      ? "Spotifyで聴く ↗"
      : "YouTubeで見る ↗";
  };

  const buttons = tracks.map((track) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = track.className;
    button.setAttribute("aria-pressed", "false");
    button.append(...track.childNodes);
    const url = track.href;
    button.addEventListener("click", () => select(button, url));
    track.replaceWith(button);
    return button;
  });

  select(buttons.at(-1), tracks.at(-1).href);
  jukebox.hidden = false;
}
