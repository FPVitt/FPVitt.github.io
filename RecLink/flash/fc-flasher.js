// Flashes RecLink onto the Wi-Fi chip built into a flight controller, from the browser.
// The chip has no USB of its own, so the flight controller is used as the cable:
//   1. open the flight controller's serial port, enter the Betaflight CLI and read board_name;
//   2. start `serialpassthrough` to the UART the user soldered the chip to;
//   3. talk to the chip's ROM bootloader through it (esptool-js), without any DTR/RTS reset --
//      those lines do not reach the chip, so the user puts it in download mode by hand.
const ESPTOOL_URL = 'https://unpkg.com/esptool-js@0.7.1/bundle.js';

// Supported flight controllers. `boards` are Betaflight board_name values.
const FCS = {
  speedybeef7v3: {
    name: 'SpeedyBee F7 V3',
    boards: ['SPEEDYBEEF7V3'],
    uarts: ['1', '2', '3', '6'],       // the ones with both TX and RX pads (UART4 only receives)
    chip: 'ESP32-S3',
    photo: 'img/speedybee-f7v3.webp',
    image: v => 'reclink-speedybee-f7v3-' + v + '.bin',
    passthrough: '',
    handshake: true,                   // a running RecLink restarts into download mode when asked
    enter: ['hold BOOT to GND, plug it back in', 'tieni BOOT a GND, ricollegalo'],
    done: ['Done. Disconnect BOOT, unplug the flight controller and plug it back in. Then set up UART{u} (see below).',
           'Fatto. Scollega BOOT, scollega il flight controller e ricollegalo. Poi configura la UART{u} (vedi sotto).'],
  },
  speedybeef405mini: {
    name: 'SpeedyBee F405 Mini',
    boards: ['SPEEDYBEEF405MINI'],
    uarts: ['3'],                      // UART4 is already taken by the ESP itself
    chip: 'ESP32-C3',
    photo: 'img/speedybee-f405mini.webp',
    image: v => 'reclink-speedybee-f405mini-' + v + '.bin',
    passthrough: ' rxtx none',         // ignore DTR, which this board uses for something else
    romOnly: true,                     // this passthrough corrupts the large blocks of the flasher stub
    enter: ['hold BOOT to GND, plug it back in', 'tieni BOOT a GND, ricollegalo'],
    done: ['Done. Disconnect BOOT, unplug the flight controller and plug it back in. The battery LEDs play an animation.',
           'Fatto. Scollega BOOT, scollega il flight controller e ricollegalo. I LED della batteria fanno un’animazione.'],
  },
};

const ENTER = ['hold BOOT to GND, plug it back in', 'tieni BOOT a GND, ricollegalo'];   // the same on every board so far

const $ = id => document.getElementById(id);
const sleep = ms => new Promise(r => setTimeout(r, ms));
const t = (en, it) => (document.documentElement.lang === 'it' ? it : en);
const track = n => { try { window.rlTrack && window.rlTrack(n); } catch (e) { /* analytics is optional */ } };

class FlashError extends Error {
  constructor(code, en, it) { super(en); this.code = code; this.it = it; }
}

// MD5 of the image, to compare with what the chip reports after writing.
function md5(data) {
  const S = [7, 12, 17, 22, 5, 9, 14, 20, 4, 11, 16, 23, 6, 10, 15, 21];
  const K = Array.from({ length: 64 }, (_, i) => Math.floor(Math.abs(Math.sin(i + 1)) * 4294967296) >>> 0);
  const total = (((data.length + 8) >> 6) + 1) * 64;
  const m = new Uint8Array(total);
  m.set(data);
  m[data.length] = 0x80;
  const dv = new DataView(m.buffer);
  dv.setUint32(total - 8, (data.length * 8) >>> 0, true);
  dv.setUint32(total - 4, Math.floor(data.length / 0x20000000), true);
  const h = [0x67452301, 0xefcdab89, 0x98badcfe, 0x10325476];
  for (let o = 0; o < total; o += 64) {
    let [a, b, c, d] = h;
    for (let i = 0; i < 64; i++) {
      let f, g;
      if (i < 16) { f = (b & c) | (~b & d); g = i; }
      else if (i < 32) { f = (d & b) | (~d & c); g = (5 * i + 1) % 16; }
      else if (i < 48) { f = b ^ c ^ d; g = (3 * i + 5) % 16; }
      else { f = c ^ (b | ~d); g = (7 * i) % 16; }
      const x = (f + a + K[i] + dv.getUint32(o + g * 4, true)) >>> 0;
      const s = S[(i >> 4) * 4 + (i % 4)];
      a = d; d = c; c = b;
      b = (b + ((x << s) | (x >>> (32 - s)))) >>> 0;
    }
    [a, b, c, d].forEach((v, i) => { h[i] = (h[i] + v) >>> 0; });
  }
  return h.map(v => [0, 8, 16, 24].map(s => ((v >>> s) & 255).toString(16).padStart(2, '0')).join('')).join('');
}

// Text conversation with the Betaflight CLI.
class Cli {
  constructor(port) {
    this.port = port;
    this.text = '';
    this.reader = port.readable.getReader();
    this.done = this.pump();
  }
  async pump() {
    const dec = new TextDecoder();
    try {
      for (;;) {
        const { value, done } = await this.reader.read();
        if (done) break;
        this.text += dec.decode(value, { stream: true });
      }
    } catch (e) { /* port closed or unplugged: waitFor() times out */ }
    finally { this.reader.releaseLock(); }
  }
  async send(s) {
    const w = this.port.writable.getWriter();
    try { await w.write(new TextEncoder().encode(s)); } finally { w.releaseLock(); }
  }
  async waitFor(re, ms) {
    const end = Date.now() + ms;
    for (;;) {
      const m = this.text.match(re);
      if (m || Date.now() > end) return m;
      await sleep(40);
    }
  }
  async close() {
    try { await this.reader.cancel(); } catch (e) { /* already closed */ }
    await this.done;
  }
}

function showPhoto(key) {
  const fc = FCS[key] || Object.values(FCS)[0];
  $('fc-photo').src = fc.photo;
  $('fc-photo').alt = fc.name;
}

// Reads the flight controller's board name and checks it against the user's choice ('auto' = take whatever is
// found), gets the matching firmware, and leaves the flight controller in passthrough. Every check runs before
// anything is written; a refusal leaves the CLI with `exit`, which restarts the flight controller unchanged.
async function startPassthrough(port, wanted, uart, version, ui) {
  const cli = new Cli(port);
  let inCli = false;
  try {
    ui.step(t('Talking to the flight controller…', 'Comunicazione con il flight controller…'));
    await cli.send('#');             // enters the CLI (Betaflight waits 100 ms before acting on it)
    await sleep(500);
    await cli.send('\r\n');          // ends the line if the CLI was already open
    await sleep(300);
    cli.text = '';
    await cli.send('board_name\r\n');
    const m = await cli.waitFor(/board_name[ \t]+([A-Za-z0-9_-]+)\s*\n/, 3000);
    if (!m) {
      if (wanted === 'auto') {
        throw new FlashError('no-cli',
          'The flight controller didn’t answer, so it couldn’t be detected. Close Betaflight, unplug the flight controller, ' + ENTER[0] + ' and try again.',
          'Il flight controller non risponde, quindi non è stato possibile rilevarlo. Chiudi Betaflight, scollega il flight controller, ' + ENTER[1] + ' e riprova.');
      }
      // Passthrough may still be active from an earlier attempt: try the chip directly. The chip type is
      // still checked before writing.
      ui.log('No CLI answer; assuming passthrough is already active.');
      return { key: wanted, uart, image: await fetchImage(wanted, version) };
    }
    inCli = true;
    const board = m[1].toUpperCase();
    ui.log('Flight controller: ' + board);
    const key = Object.keys(FCS).find(k => FCS[k].boards.includes(board));
    if (!key) {
      throw new FlashError('unsupported',
        'This flight controller reports “' + board + '”, which is not a supported board. Nothing was flashed.',
        'Questo flight controller si identifica come “' + board + '”, che non è una scheda supportata. Non è stato caricato nulla.');
    }
    const fc = FCS[key];
    if (wanted !== 'auto' && key !== wanted) {
      throw new FlashError('mismatch',
        'You chose ' + FCS[wanted].name + ', but the connected flight controller is a ' + fc.name + '. Nothing was flashed. Choose ' + fc.name + ' or Auto-detect, check its wiring and try again.',
        'Hai scelto ' + FCS[wanted].name + ', ma il flight controller collegato è una ' + fc.name + '. Non è stato caricato nulla. Scegli ' + fc.name + ' o il rilevamento automatico, controlla i collegamenti e riprova.');
    }
    showPhoto(key);
    ui.detected(key);
    const port_uart = fc.uarts.length === 1 ? fc.uarts[0] : uart;
    if (!fc.uarts.includes(port_uart)) {
      throw new FlashError('no-uart',
        'Found a ' + fc.name + '. Choose the UART you soldered the wires to, then press the button again.',
        'Trovata una ' + fc.name + '. Scegli la UART su cui hai saldato i fili, poi premi di nuovo il pulsante.');
    }
    const image = await fetchImage(key, version);
    ui.step(t('Found ' + fc.name + '. Starting passthrough on UART' + port_uart + '…',
      'Trovato ' + fc.name + '. Avvio del passthrough sulla UART' + port_uart + '…'));
    cli.text = '';
    await cli.send('serialpassthrough uart' + port_uart + ' 115200' + fc.passthrough + '\r\n');
    if (!await cli.waitFor(/Forwarding/, 3000)) {
      ui.log(cli.text.trim());
      throw new FlashError('passthrough',
        'Passthrough didn’t start on UART' + port_uart + '. Unplug the flight controller and try again.',
        'Il passthrough sulla UART' + port_uart + ' non si è avviato. Scollega il flight controller e riprova.');
    }
    inCli = false;
    return { key, uart: port_uart, image };
  } finally {
    if (inCli) { try { await cli.send('exit\r\n'); } catch (e) { /* unplugged */ } }
    await cli.close();
  }
}

async function fetchImage(key, version) {
  try {
    const r = await fetch(FCS[key].image(version));
    if (!r.ok) throw new Error('HTTP ' + r.status);
    const image = new Uint8Array(await r.arrayBuffer());
    if (image[0] !== 0xe9) throw new Error('not a firmware image');
    return image;
  } catch (e) {
    throw new FlashError('download',
      'Couldn’t download the version ' + version + ' firmware for the ' + FCS[key].name + '. Check your internet connection, or pick a newer version.',
      'Impossibile scaricare il firmware ' + version + ' per ' + FCS[key].name + '. Controlla la connessione, o scegli una versione più recente.');
  }
}

// Asks a running RecLink, over this serial link, to restart into the ROM download mode: two text lines, the
// second carrying a code the chip sent back after the first. Only sent when RecLink is seen running.
async function enterDownload(port, ui) {
  const cli = new Cli(port);
  try {
    ui.step(t('Checking what the Wi-Fi chip is running…', 'Controllo di cosa esegue il chip Wi-Fi…'));
    // RecLink running = its MSP requests ("$X<") reach us through the passthrough. A chip already in the
    // ROM download mode prints its banner once and then stays silent: nothing is sent to it then.
    const seen = await cli.waitFor(/\$X<|waiting for download/, 1800);
    if (!seen || seen[0] !== '$X<') {
      ui.log(seen ? 'The chip is already in download mode.' : 'No RecLink traffic: leaving the chip as it is.');
      return false;
    }
    ui.step(t('Asking the chip to enter download mode…', 'Richiesta al chip di entrare in modalità download…'));
    cli.text = '';
    await cli.send('RLDL?\n');
    const m = await cli.waitFor(/RLDL:([0-9a-f]{8})/, 1500);
    if (!m) { ui.log('RecLink did not answer the request.'); return false; }
    await cli.send('RLDL!' + m[1] + '\n');
    if (!await cli.waitFor(/RLDL:GO/, 1500)) { ui.log('The chip gave no go-ahead.'); return false; }
    ui.log('The chip is restarting into download mode.');
    await sleep(1200);                          // the ROM needs a moment to start listening
    return true;
  } finally {
    await cli.close();
  }
}

async function writeChip(port, esptool, fc, uart, image, ui) {
  const { ESPLoader, Transport } = esptool;
  const transport = new Transport(port, false);
  // The port is already open and must stay open: closing it would disturb the passthrough.
  transport.connect = async function (baud) { this.baudrate = baud; };
  transport.disconnect = async function () {
    try { if (this.device.readable && this.device.readable.locked && this.reader) await this.reader.cancel(); } catch (e) { /* closing */ }
    await Promise.race([this.waitForUnlock(50), sleep(1000)]);
  };
  try {
    ui.step(t('Looking for the Wi-Fi chip…', 'Ricerca del chip Wi-Fi…'));
    const loader = new ESPLoader({
      transport, baudrate: 115200, romBaudrate: 115200,
      terminal: { clean() {}, writeLine: s => ui.log(s), write: s => ui.log(s) },
    });
    if (fc.romOnly) useRomLoader(loader);
    try {
      await loader.main('no_reset');
    } catch (e) {
      ui.log(String(e && e.message || e));
      throw new FlashError('no-chip',
        'The Wi-Fi chip didn’t answer. Check that you soldered to UART' + uart + '. Unplug the flight controller, ' + fc.enter[0] + ' and try again. If it still fails, swap the two UART' + uart + ' wires.',
        'Il chip Wi-Fi non risponde. Controlla di aver saldato sulla UART' + uart + '. Scollega il flight controller, ' + fc.enter[1] + ' e riprova. Se non funziona ancora, inverti i due fili della UART' + uart + '.');
    }
    if (loader.chip.CHIP_NAME !== fc.chip) {
      throw new FlashError('wrong-chip',
        'Found an ' + loader.chip.CHIP_NAME + ', expected an ' + fc.chip + '. Nothing was flashed.',
        'Trovato un ' + loader.chip.CHIP_NAME + ', atteso un ' + fc.chip + '. Non è stato caricato nulla.');
    }
    ui.writing = true;
    ui.step(t('Writing the firmware. This takes a few minutes; don’t unplug anything.',
      'Scrittura del firmware. Servono alcuni minuti; non scollegare nulla.'));
    await loader.writeFlash({
      fileArray: [{ data: image, address: 0 }],
      flashMode: 'keep', flashFreq: 'keep', flashSize: 'keep',
      eraseAll: false, compress: !fc.romOnly,
      calculateMD5Hash: md5,
      reportProgress: (i, done, total) => ui.progress(done / total),
    });
  } finally {
    await transport.disconnect();
  }
}

// What `esptool.py --no-stub` does: keep the chip's ROM loader and write 1 KB blocks. esptool-js has no
// option for it, so three things are set here: the SPI flash is attached by hand, the block size is
// the ROM's, and the ROM's checksum (32 text characters, not 16 bytes) is read back as text.
function useRomLoader(loader) {
  loader.runStub = async function () {
    await this.checkCommand('configure SPI flash pins', this.ESP_SPI_ATTACH, new Uint8Array(8));
    this.FLASH_WRITE_SIZE = 0x400;
    return this.chip;
  };
  const md5sum = loader.flashMd5sum.bind(loader);
  loader.flashMd5sum = async (addr, size) => {
    const hex = await md5sum(addr, size);
    return hex.length === 64 ? String.fromCharCode(...hex.match(/../g).map(b => parseInt(b, 16))) : hex;
  };
}

async function run(ui, wanted, uart, version) {
  const port = await navigator.serial.requestPort();   // must be first: needs the click
  ui.step(t('Loading the flashing tool…', 'Caricamento dello strumento di flash…'));
  let esptool;
  try {
    esptool = await import(ESPTOOL_URL);        // before the flight controller is touched
  } catch (e) {
    ui.log(String(e && e.message || e));
    throw new FlashError('download',
      'Couldn’t download the flashing tool. Check your internet connection and try again.',
      'Impossibile scaricare lo strumento di flash. Controlla la connessione e riprova.');
  }
  try {
    await port.open({ baudRate: 115200 });
  } catch (e) {
    ui.log(String(e && e.message || e));
    throw new FlashError('port-busy',
      'Couldn’t open that port. Close Betaflight and any other program using it, then try again.',
      'Impossibile aprire la porta. Chiudi Betaflight e gli altri programmi che la usano, poi riprova.');
  }
  try {
    const found = await startPassthrough(port, wanted, uart, version, ui);
    const fc = FCS[found.key];
    if (fc.handshake) await enterDownload(port, ui);
    await writeChip(port, esptool, fc, found.uart, found.image, ui);
    return found;
  } finally {
    try { await port.close(); } catch (e) { /* unplugged */ }
  }
}

const root = $('p-fc');
const button = $('fc-go');
if (root && button) {
  const stepEl = $('fc-step'), bar = $('fc-bar'), logEl = $('fc-log'), box = $('fc-status');
  const pop = $('fc-pop');
  const popup = (title, message, ok) => {
    pop.classList.toggle('ok', !!ok);
    $('fc-pop-t').textContent = title;
    $('fc-pop-m').textContent = message;
    if (pop.open) pop.close();
    pop.showModal();
  };
  const ui = {
    writing: false,
    step(s) { stepEl.textContent = s; stepEl.className = ''; this.log('· ' + s); },
    log(s) { if (!s) return; logEl.textContent += s + '\n'; logEl.scrollTop = logEl.scrollHeight; },
    progress(f) { bar.hidden = false; bar.value = f; },
    detected(key) { root.dispatchEvent(new CustomEvent('rl-fc-detected', { detail: key })); },
  };
  // Every failure ends here: said in the status line and in a popup.
  const fail = (message) => {
    box.hidden = false;
    stepEl.textContent = message;
    stepEl.className = 'bad';
    popup(ui.writing ? t('Flashing didn’t finish', 'Flash non completato') : t('Nothing was flashed', 'Non è stato caricato nulla'), message);
  };
  if (!('serial' in navigator)) {
    button.disabled = true;
    $('fc-nosupport').hidden = false;
  }
  // The choice sets the card's picture and, where only one UART can be used, the UART.
  const oneUart = () => (FCS[$('fc-sel').value] || {}).uarts?.length === 1;
  const chosen = () => {
    const fc = FCS[$('fc-sel').value], sel = $('fc-uart');
    showPhoto($('fc-sel').value);
    let saved = '';
    try { saved = localStorage.getItem('rl-fc-uart') || ''; } catch (e) { /* private mode */ }
    sel.value = oneUart() ? fc.uarts[0] : (!fc || fc.uarts.includes(saved) ? saved : '');
    sel.disabled = oneUart();
  };
  const auto = $('fc-sel').options[0];          // <option> can't hold the page's two-language spans
  const label = () => { auto.textContent = t('Auto-detect', 'Rileva automaticamente'); };
  new MutationObserver(label).observe(document.documentElement, { attributes: true, attributeFilter: ['lang'] });
  label();
  $('fc-sel').addEventListener('change', chosen);
  chosen();                                     // the browser may restore the last choice
  let busy = false;
  window.addEventListener('beforeunload', e => { if (busy) { e.preventDefault(); e.returnValue = ''; } });
  button.addEventListener('click', async () => {
    if (busy) return;
    const uart = $('fc-uart').value;
    const wanted = $('fc-sel').value;
    ui.writing = false;
    logEl.textContent = '';
    bar.hidden = true;
    // With a named board the UART is checked before anything touches the port; with Auto-detect, after.
    if (FCS[wanted] && !FCS[wanted].uarts.includes(uart)) {
      fail(t('First choose the UART you soldered the wires to.', 'Scegli prima la UART su cui hai saldato i fili.'));
      $('fc-uart').dataset.focus = '1';
      return;
    }
    busy = true;
    button.disabled = true;
    box.hidden = false;
    stepEl.textContent = t('Pick the flight controller’s port…', 'Scegli la porta del flight controller…');
    stepEl.className = '';
    track('flash/fc/start/' + wanted + '/uart' + (uart || 'none'));
    try {
      $('fc-uart').disabled = true;
      $('fc-sel').disabled = true;
      const found = await run(ui, wanted, uart, root.dataset.version);
      ui.progress(1);
      ui.step(t(FCS[found.key].done[0], FCS[found.key].done[1]).replace('{u}', found.uart));
      stepEl.className = 'ok';
      popup(t('Flashed. Now disconnect BOOT', 'Caricato. Ora scollega BOOT'),
        t('Disconnect the wire between BOOT and GND, then unplug the flight controller and plug it back in. While BOOT is still on GND, RecLink never starts.',
          'Scollega il filo tra BOOT e GND, poi scollega il flight controller e ricollegalo. Finché BOOT resta a GND, RecLink non parte.'), true);
      track('flash/fc/done');
    } catch (e) {
      if (e && e.name === 'NotFoundError') {    // the port picker was closed without a port
        stepEl.textContent = t('No port was picked, nothing was flashed. If the flight controller isn’t listed, try another USB cable or port.',
          'Nessuna porta scelta, non è stato caricato nulla. Se il flight controller non è in elenco, prova un altro cavo o un’altra porta USB.');
        stepEl.className = 'bad';
      } else {
        const known = e instanceof FlashError;
        if (!known) ui.log(String(e && e.stack || e));
        fail(known ? t(e.message, e.it)
          : ui.writing ? t('Writing the firmware failed, so it is incomplete. Unplug the flight controller, ' + ENTER[0] + ' and flash it again. The Log has the details.',
            'La scrittura del firmware non è riuscita, quindi è incompleto. Scollega il flight controller, ' + ENTER[1] + ' e caricalo di nuovo. I dettagli sono nel Log.')
          : t('Something went wrong. Unplug the flight controller, ' + ENTER[0] + ' and try again. The Log has the details.',
            'Qualcosa è andato storto. Scollega il flight controller, ' + ENTER[1] + ' e riprova. I dettagli sono nel Log.'));
        track('flash/fc/error/' + (known ? e.code : 'other'));
      }
    } finally {
      busy = false;
      button.disabled = false;
      $('fc-sel').disabled = false;
      $('fc-uart').disabled = oneUart();
    }
  });
  pop.addEventListener('close', () => { if ($('fc-uart').dataset.focus) { delete $('fc-uart').dataset.focus; $('fc-uart').focus(); } });
}

export { md5, enterDownload };
