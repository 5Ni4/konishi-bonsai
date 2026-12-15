(() => {
  const dialog = document.querySelector('#live-dialog');
  if (!dialog) return;
  const title = dialog.querySelector('#live-dialog-title');
  const location = dialog.querySelector('#live-dialog-location');
  const date = dialog.querySelector('#live-dialog-date');
  const note = dialog.querySelector('#live-dialog-note');
  let opener;

  document.querySelectorAll('.live-card').forEach((card) => {
    card.addEventListener('click', () => {
      const live = JSON.parse(card.dataset.live);
      opener = card;
      title.textContent = live.title || live.artist;
      location.textContent = `${live.title ? `${live.artist} · ` : ''}${live.venue} · ${live.detail}`;
      for (const [element, value] of [[date, live.date], [note, live.note]]) {
        element.textContent = value || '';
        element.hidden = !value;
      }
      dialog.showModal();
    });
  });
  dialog.addEventListener('click', (event) => {
    if (event.target !== dialog) return;
    const rect = dialog.getBoundingClientRect();
    if (event.clientX < rect.left || event.clientX > rect.right ||
        event.clientY < rect.top || event.clientY > rect.bottom) dialog.close();
  });
  dialog.addEventListener('close', () => opener?.focus());
})();
