/* Export local de cinq PNG 1080 × 1920, sans bibliothèque ni appel réseau. */
(() => {
  'use strict';
  const trigger = document.querySelector('[data-export-tiktok]');
  const dialog = document.querySelector('#tiktok-export');
  if (!trigger || !dialog || !window.HTMLDialogElement || !HTMLCanvasElement.prototype.toBlob) return;
  const status = dialog.querySelector('[role="status"]');
  const preview = dialog.querySelector('[data-export-preview]');
  const image = dialog.querySelector('img');
  const caption = dialog.querySelector('figcaption');
  const single = dialog.querySelector('[data-download-slide]');
  const zip = dialog.querySelector('[data-download-zip]');
  const share = dialog.querySelector('[data-share-slides]');
  const title = document.querySelector('.story-header h1').textContent.trim();
  const rubric = document.querySelector('[data-rubrique]').textContent.trim();
  const number = String(trigger.dataset.ficheId).padStart(3, '0');
  const brief = document.querySelector('.story .lead').textContent.trim();
  const points = [...document.querySelectorAll('.points li')].map(li => ({
    label: li.querySelector('h3').textContent.trim(), text: li.querySelector('p').textContent.trim()
  }));
  const retain = document.querySelector('.takeaway p').textContent.trim();
  const sources = [...document.querySelectorAll('.sources a')].map(a => a.querySelector('span').textContent.trim());
  const slides = [{label: 'La couverture', text: brief}, ...points.map(p => ({label: p.label, text: p.text})), {label: 'À retenir', text: retain}];
  let files = [], urls = [], zipUrl = '', index = 0, generating = false;
  const palette = {paper: '#f4f2eb', ink: '#172e2b', green: '#075b50', lime: '#dce9ad', line: '#c8cec2'};

  function text(ctx, value, x, y, size, color, family = 'Arial', weight = '400') {
    ctx.font = `${weight} ${size}px ${family}`;
    ctx.fillStyle = color;
    ctx.fillText(value, x, y);
  }
  function rect(ctx, color, x, y, width, height) {
    ctx.fillStyle = color; ctx.fillRect(x, y, width, height);
  }
  function rule(ctx, color, x, y, width) { rect(ctx, color, x, y, width, 2); }
  function monogram(ctx, x, y, size, color) {
    ctx.save(); ctx.translate(x, y); ctx.scale(size / 64, size / 64); ctx.fillStyle = color;
    ctx.fill(new Path2D('M11 12h9v31h15v9H11zM36 12h18v9H45v7h8v8h-8v7h9v9H36z'));
    ctx.restore();
  }
  function wrap(ctx, value, width) {
    const lines = []; let line = '';
    for (const word of value.split(/\s+/)) {
      const candidate = line ? `${line} ${word}` : word;
      if (ctx.measureText(candidate).width <= width) { line = candidate; continue; }
      if (line) lines.push(line);
      line = '';
      for (const char of word) {
        if (line && ctx.measureText(line + char).width > width) { lines.push(line); line = ''; }
        line += char;
      }
    }
    if (line) lines.push(line);
    return lines;
  }
  function paragraph(ctx, value, box, size, color, family = 'Georgia', leading = 1.35) {
    for (let fontSize = size; fontSize >= 32; fontSize--) {
      ctx.font = `400 ${fontSize}px ${family}`;
      const lines = wrap(ctx, value, box.w), step = fontSize * leading;
      if (lines.length * step > box.h) continue;
      ctx.fillStyle = color;
      lines.forEach((line, n) => ctx.fillText(line, box.x, box.y + n * step));
      return;
    }
    throw new Error('Un texte est trop long pour rester lisible dans cinq slides.');
  }
  function draw(position) {
    const canvas = document.createElement('canvas'); canvas.width = 1080; canvas.height = 1920;
    const ctx = canvas.getContext('2d');
    if (!ctx) throw new Error('Le navigateur ne permet pas de créer les images.');
    ctx.textBaseline = 'top';
    const dark = position === 0 || position === 4;
    const bg = dark ? palette.green : palette.paper;
    const ink = dark ? palette.paper : palette.ink;
    const accent = dark ? palette.lime : palette.green;
    rect(ctx, bg, 0, 0, 1080, 1920);
    // Marges réservées aux commandes TikTok : 180 px à droite et 300 px en bas.
    rect(ctx, accent, 90, 190, 96, 96); monogram(ctx, 96, 196, 84, bg);
    text(ctx, 'L’Essentiel', 210, 196, 43, ink, 'Arial', '700');
    text(ctx, 'LE JOURNAL QUOTIDIEN', 212, 251, 18, ink);
    rule(ctx, dark ? '#80aaa0' : palette.line, 90, 325, 810);
    text(ctx, rubric.toLocaleUpperCase('fr-FR'), 90, 355, 22, accent, 'Arial', '700');
    text(ctx, `${String(position + 1).padStart(2, '0')} / 05`, 774, 355, 23, accent);
    if (position === 0) {
      paragraph(ctx, title, {x: 90, y: 440, w: 810, h: 480}, 86, ink, 'Georgia', 1.12);
      rule(ctx, accent, 90, 968, 100);
      paragraph(ctx, brief, {x: 90, y: 1020, w: 810, h: 445}, 43, ink);
    } else if (position < 4) {
      paragraph(ctx, slides[position].label + '.', {x: 90, y: 560, w: 810, h: 170}, 82, ink, 'Georgia', 1.1);
      rule(ctx, palette.green, 90, 765, 100);
      paragraph(ctx, slides[position].text, {x: 90, y: 820, w: 810, h: 670}, 53, ink);
    } else {
      text(ctx, 'À retenir.', 86, 440, 91, ink, 'Georgia');
      rule(ctx, accent, 90, 585, 100);
      paragraph(ctx, retain, {x: 90, y: 640, w: 810, h: 490}, 68, ink, 'Georgia', 1.25);
      text(ctx, 'POUR ALLER PLUS LOIN', 90, 1200, 22, accent, 'Arial', '700');
      sources.forEach((source, n) => text(ctx, source, 90, 1255 + n * 49, 30, ink));
    }
    return canvas;
  }
  function png(canvas) {
    return new Promise((resolve, reject) => canvas.toBlob(blob => {
      canvas.width = 0; canvas.height = 0;
      blob ? resolve(blob) : reject(new Error('Le navigateur n’a pas pu exporter le PNG.'));
    }, 'image/png'));
  }
  // ZIP sans compression supplémentaire : les PNG sont déjà compressés.
  function crc32(bytes) {
    let crc = 0xffffffff;
    for (const byte of bytes) {
      crc ^= byte;
      for (let bit = 0; bit < 8; bit++) crc = (crc >>> 1) ^ (crc & 1 ? 0xedb88320 : 0);
    }
    return (crc ^ 0xffffffff) >>> 0;
  }
  async function createZip(items) {
    const local = [], directory = []; let offset = 0, directorySize = 0;
    for (const file of items) {
      const name = new TextEncoder().encode(file.name);
      const data = new Uint8Array(await file.arrayBuffer());
      const header = new DataView(new ArrayBuffer(30));
      header.setUint32(0, 0x04034b50, true); header.setUint16(4, 20, true); header.setUint16(12, 0x21, true);
      header.setUint32(14, crc32(data), true); header.setUint32(18, data.length, true);
      header.setUint32(22, data.length, true); header.setUint16(26, name.length, true);
      const entry = new DataView(new ArrayBuffer(46));
      entry.setUint32(0, 0x02014b50, true); entry.setUint16(4, 20, true);
      new Uint8Array(entry.buffer, 6, 26).set(new Uint8Array(header.buffer, 4, 26));
      entry.setUint32(42, offset, true);
      local.push(header.buffer, name, data); directory.push(entry.buffer, name);
      offset += header.byteLength + name.length + data.length;
      directorySize += entry.byteLength + name.length;
    }
    const end = new DataView(new ArrayBuffer(22));
    end.setUint32(0, 0x06054b50, true); end.setUint16(8, items.length, true); end.setUint16(10, items.length, true);
    end.setUint32(12, directorySize, true); end.setUint32(16, offset, true);
    return new Blob([...local, ...directory, end.buffer], {type: 'application/zip'});
  }
  function show(next) {
    index = (next + files.length) % files.length;
    image.src = urls[index]; image.alt = `${slides[index].label} : ${index === 0 ? title + '. ' : ''}${slides[index].text}${index === 4 ? '. Sources : ' + sources.join(', ') : ''}`;
    caption.textContent = `Slide ${index + 1} sur 5 — ${slides[index].label}`;
    single.href = urls[index]; single.download = files[index].name;
    single.textContent = `Télécharger la slide ${index + 1}`;
  }
  trigger.addEventListener('click', async () => {
    dialog.showModal();
    if (files.length || generating) return;
    generating = true; status.textContent = 'Préparation des cinq images…';
    try {
      const generated = [];
      for (let n = 0; n < 5; n++) {
        const blob = await png(draw(n));
        generated.push(new File([blob], `lessentiel-${number}-0${n + 1}.png`, {type: 'image/png'}));
        status.textContent = `Préparation : ${n + 1} image${n ? 's' : ''} sur 5.`;
      }
      const archive = await createZip(generated);
      files = generated; urls = files.map(file => URL.createObjectURL(file));
      zipUrl = URL.createObjectURL(archive); zip.href = zipUrl; zip.download = `lessentiel-${number}-tiktok-5-slides.zip`;
      share.hidden = !navigator.canShare?.({files});
      show(0); preview.hidden = false; status.textContent = 'Les cinq slides sont prêtes.';
    } catch (error) {
      status.textContent = error.message || 'L’export a échoué. Fermez puis réessayez.';
    } finally { generating = false; }
  });
  dialog.querySelector('[data-close-export]').addEventListener('click', () => dialog.close());
  dialog.addEventListener('close', () => trigger.focus());
  dialog.querySelector('[data-previous-slide]').addEventListener('click', () => show(index - 1));
  dialog.querySelector('[data-next-slide]').addEventListener('click', () => show(index + 1));
  share.addEventListener('click', async () => {
    try { await navigator.share({files}); }
    catch (error) { if (error.name !== 'AbortError') status.textContent = 'Le partage a échoué. Téléchargez les images avec les liens ci-dessus.'; }
  });
  window.addEventListener('pagehide', event => {
    if (event.persisted) return;
    urls.forEach(url => URL.revokeObjectURL(url)); if (zipUrl) URL.revokeObjectURL(zipUrl);
  });
  trigger.hidden = false;
})();
