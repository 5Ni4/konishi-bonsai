(() => {
  const panel = document.querySelector(".now-playing[data-listenbrainz-user]");
  if (!panel) return;

  const mast = panel.closest(".mast");
  const setScrollPadding = () => {
    document.documentElement.style.setProperty("--mast-offset", `${mast.getBoundingClientRect().height}px`);
  };
  setScrollPadding();
  new ResizeObserver(setScrollPadding).observe(mast);

  const user = encodeURIComponent(panel.dataset.listenbrainzUser);
  if (!user) return;

  const trackInfo = panel.querySelector(".now-playing-track");
  const url = `https://api.listenbrainz.org/1/user/${user}/playing-now`;
  const title = panel.querySelector(".now-playing-title");
  const artist = panel.querySelector(".now-playing-artist");
  const pollInterval = 20000;
  let timer;
  let request;

  const hide = () => {
    trackInfo.hidden = true;
    title.textContent = "";
    artist.textContent = "";
  };

  const refresh = async () => {
    if (document.hidden) return;

    const activeRequest = new AbortController();
    request = activeRequest;
    const timeout = window.setTimeout(() => activeRequest.abort(), 5000);
    try {
      const response = await fetch(url, {
        credentials: "omit",
        cache: "no-store",
        signal: activeRequest.signal,
      });
      if (!response.ok) {
        if (request === activeRequest) hide();
        return;
      }

      const { payload } = await response.json();
      if (request !== activeRequest) return;

      const track = payload?.listens?.[0]?.track_metadata;
      if (payload?.playing_now !== true ||
          typeof track?.track_name !== "string" || !track.track_name.trim() ||
          typeof track?.artist_name !== "string" || !track.artist_name.trim()) {
        hide();
        return;
      }

      title.textContent = track.track_name;
      artist.textContent = track.artist_name;
      trackInfo.hidden = false;
    } catch {
      if (request === activeRequest) hide();
    } finally {
      window.clearTimeout(timeout);
      if (request === activeRequest && !document.hidden) {
        timer = window.setTimeout(refresh, pollInterval);
      }
    }
  };

  document.addEventListener("visibilitychange", () => {
    window.clearTimeout(timer);
    request?.abort();
    request = null;
    if (document.hidden) hide();
    else refresh();
  });

  refresh();
})();
