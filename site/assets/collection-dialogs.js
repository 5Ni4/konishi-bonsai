(() => {
  for (const opener of document.querySelectorAll('[data-dialog-trigger]')) {
    const dialog = document.getElementById(opener.getAttribute('aria-controls'));
    if (!dialog) continue;

    opener.addEventListener('click', () => dialog.showModal());
    dialog.addEventListener('click', (event) => {
      if (event.target !== dialog) return;
      const bounds = dialog.getBoundingClientRect();
      const outside = event.clientX < bounds.left || event.clientX > bounds.right ||
        event.clientY < bounds.top || event.clientY > bounds.bottom;
      if (outside) dialog.close();
    });
    dialog.addEventListener('close', () => opener.focus());
  }
})();
