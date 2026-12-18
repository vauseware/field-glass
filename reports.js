export const categories = [
  'Historical accuracy', 'Story continuity', 'Map or unit movement', 'Sound or music',
  'Narration or captions', 'Playback glitch', 'Other',
];

export function setupReports(snapshot) {
  const dialog = document.querySelector('#report'), form = dialog.querySelector('form');
  const status = dialog.querySelector('[role=status]'), send = form.querySelector('[type=submit]');
  const close = dialog.querySelector('[type=button]');
  for (const category of categories) form.elements.category.add(new Option(category, category));
  let context;
  for (const button of document.querySelectorAll('[data-report]')) {
    button.onclick = () => {
      context = snapshot();
      dialog.querySelector('p').textContent = context.location;
      form.reset();
      form.hidden = false;
      status.textContent = '';
      close.textContent = 'Cancel';
      dialog.showModal();
    };
  }
  dialog.onkeydown = e => e.stopPropagation();
  dialog.oncancel = e => { if (send.disabled) e.preventDefault(); };
  close.onclick = () => dialog.close();
  form.onsubmit = async e => {
    e.preventDefault();
    if (send.disabled) return;
    const fields = Object.fromEntries(new FormData(form));
    if (!fields.message.trim()) {
      status.textContent = 'Describe the problem before sending.';
      form.elements.message.focus();
      return;
    }
    send.disabled = close.disabled = true;
    form.querySelector('fieldset').disabled = true;
    status.textContent = 'Sending…';
    try {
      const response = await fetch('/api/report', {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, signal: AbortSignal.timeout(15000),
        body: JSON.stringify({ ...fields, ...context, device: `${navigator.userAgent} · ${innerWidth} × ${innerHeight}` }),
      });
      if (response.status === 429) {
        status.textContent = 'Too many reports. Try again in a minute.';
      } else {
        if (response.status !== 204) throw new Error();
        form.hidden = true;
        status.textContent = 'Thank you. Your report was sent.';
        close.textContent = 'Done';
      }
    } catch {
      status.textContent = 'Could not confirm delivery. Your text is still here. Please try again.';
    } finally {
      send.disabled = close.disabled = form.querySelector('fieldset').disabled = false;
      if (form.hidden) close.focus();
    }
  };
}
