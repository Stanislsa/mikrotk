/** Insère du texte non fiable en texte, ou clone un nœud fourni explicitement. */
export function setContent(element, value) {
  if (!element) return;
  if (typeof Node !== 'undefined' && value instanceof Node) {
    element.replaceChildren(value.cloneNode(true));
  } else {
    element.textContent = value == null ? '' : String(value);
  }
}

export function safeHref(value, fallback = '#') {
  if (typeof value !== 'string') return fallback;
  if (value.startsWith('/') && !value.startsWith('//') && !value.includes('\\')) {
    try {
      if (new URL(value, 'http://localhost').origin === 'http://localhost') return value;
    } catch { return fallback; }
  }
  if (/^#[A-Za-z0-9/_-]*$/.test(value)) return value;
  return fallback;
}
