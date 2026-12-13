"""Content + markup for the RecLink main page (RecLink/en|it/index.html).

Kept apart from build_web.py so the page copy can grow without touching the generator.
render(lang, ctx) returns the <main> HTML. ctx supplies shared bits from build_web:
    gh_url, gh_svg, mark, pre_tag, pre, home_sub, meta, pages (doc -> href), icons
"""
import html
import json

E = html.escape

# OSD layouts shown on the page: four templates each, written with the firmware's own %tokens
# (%st state, %et elapsed, %bt battery, %rs resolution, %fp frame rate, %ln lens, %sd/%sg SD space,
#  %md mode, %pr profile, %bd bit depth, %ar aspect, %cr link RSSI, %cm camera model).
OSD_TPL = [
    ["%st %et  %bt", "%rs %fp %ln", "%sd %sg", "%md %pr"],
    ["", "%st %et", "", ""],
    ["%st %et", "SD %sd left", "%sg FREE", "BAT %bt"],
    ["%rs %fp %ln", "%pr %bd %ar", "%cr dBm  %bt", "%st %et"],
]
# values used for the no-JS fallback (the script below runs a live simulation instead)
OSD_STATIC = dict(st="REC", et="0:00", bt="87%", rs="5.3K", fp="60", ln="WIDE", sd="94m", sg="38.4G", md="VIDEO", pr="HLG",
                  bd="10b", ar="16:9", cr="-62")


def expand(tpl):
    import re
    return re.sub(r"%([a-z]{2})", lambda m: OSD_STATIC.get(m.group(1), m.group(0)), tpl)[:16]


def _i(path, extra=""):
    return (f'<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" '
            f'stroke-linecap="round" stroke-linejoin="round"{extra}>{path}</svg>')


I = {
    "rec": _i('<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="3.2" fill="currentColor" stroke="none"/>'),
    "zones": _i('<rect x="3" y="4" width="18" height="6" rx="1.5"/><rect x="3" y="14" width="18" height="6" rx="1.5"/><path d="M8 7h.01M8 17h.01M12 7h.01M12 17h.01"/>'),
    "osd": _i('<rect x="3" y="5" width="18" height="12" rx="2"/><path d="M7 9h6M7 13h10M8 21h8"/>'),
    "tag": _i('<path d="M12 3l2.6 5.6 6.1.7-4.5 4.2 1.2 6L12 16.5 6.6 19.5l1.2-6L3.3 9.3l6.1-.7z"/>'),
    "cams": _i('<rect x="3" y="7" width="12" height="10" rx="2"/><path d="M15 11l6-3v8l-6-3"/>'),
    "clock": _i('<circle cx="12" cy="12" r="8.5"/><path d="M12 7v5l3 2"/>'),
    "gps": _i('<path d="M12 21s-6.5-5.4-6.5-10.5a6.5 6.5 0 0 1 13 0C18.5 15.6 12 21 12 21z"/><circle cx="12" cy="10.5" r="2.3"/>'),
    "wifi": _i('<path d="M3 9a14 14 0 0 1 18 0M6 12.5a9.5 9.5 0 0 1 12 0M9 16a5 5 0 0 1 6 0"/><circle cx="12" cy="19" r=".8" fill="currentColor"/>'),
    "shield": _i('<path d="M12 3l8 3v6c0 4.5-3.2 7.8-8 9-4.8-1.2-8-4.5-8-9V6z"/><path d="M9 12l2.2 2.2L15.5 10"/>'),
    "fail": _i('<path d="M3 12h4l2-6 4 12 2-6h6"/>'),
    "eye": _i('<path d="M2 12s3.6-6.5 10-6.5S22 12 22 12s-3.6 6.5-10 6.5S2 12 2 12z"/><circle cx="12" cy="12" r="2.8"/>'),
    "mem": _i('<rect x="5" y="5" width="14" height="14" rx="2"/><path d="M9 2v3M15 2v3M9 19v3M15 19v3M2 9h3M2 15h3M19 9h3M19 15h3"/>'),
}

# status glyphs for the compatibility matrix
OK = '<span class="cm ok" title="{t}"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3 8.5l3.2 3.2L13 4.8" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg><i>{t}</i></span>'
UN = '<span class="cm un" title="{t}"><svg viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="6" fill="none" stroke="currentColor" stroke-width="1.6" stroke-dasharray="2.4 2"/><path d="M5.4 8.3l1.9 1.9 3.4-3.7" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg><i>{t}</i></span>'
PA = '<span class="cm pa" title="{t}"><svg viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="6" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M8 2a6 6 0 0 0 0 12z" fill="currentColor"/></svg><i>{t}</i></span>'
NO = '<span class="cm no" title="{t}"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M4 8h8" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg><i>{t}</i></span>'

C = {
    "en": dict(
        cta_fw="Install the firmware", cta_qs="Quick start",
        stats=[("12", "camera models supported"), ("26", "custom OSD tokens"), ("6", "selectable camera presets, from one switch"), ("8", "drones identified at once, via Remote ID"), ("0.68 g", "custom board weight")],
        act_h="How it works", act_s="Record on arm, read the camera on your OSD, and set it all up from your phone.",
        acts=[("rec", "Arm to record", "Recording starts the moment you arm, or from a radio switch, or both. Every command is checked against what the camera actually reports."),
              ("osd", "Status in your goggles", "Recording state, timers, battery, SD space and settings drawn on your Betaflight OSD, on four lines you design."),
              ("wifi", "Configure from your phone", "The board opens its own Wi-Fi while you are disarmed. No app, no cloud, no account. It switches off the instant you arm.")],
        osd_h="Your OSD, your layout", osd_cap="A simulated camera feeds it, with the same tokens you place in the configurator. You choose what goes on each of the four 16-character lines.",
        osd_sets=[("Full status", OSD_TPL[0]), ("Minimal", OSD_TPL[1]), ("Card and battery", OSD_TPL[2]), ("Camera settings", OSD_TPL[3])],
        feat_h="Everything it does", feat_s="One small board, ten jobs.",
        feats=[("rec", "Record that follows the drone", "Start and stop on arm, on a radio switch, arm OR switch, or arm AND switch. Each command is confirmed by the camera before RecLink moves on."),
               ("zones", "Switch zones", "A 2–6 position switch changes camera settings in flight. On a GoPro each zone either loads one of the camera's presets or sets resolution, frame rate, lens, HyperSmooth and Protune values; on a DJI each zone picks a mode."),
               ("osd", "26 OSD tokens", "State, elapsed and remaining time, battery, SD space in minutes or GB, resolution, frame rate, lens, colour profile, Protune settings, the GoPro preset name, link strength and the camera model."),
               ("tag", "Highlight tags", "Mark the best moment from a momentary switch: a HiLight tag on a GoPro. A DJI has no highlight tag."),
               ("cams", "Up to 4 cameras", "Pair any mix of GoPro and DJI. At power-up RecLink joins whichever paired camera has the strongest signal."),
               ("cams", "Settings for each camera", "Cam control, OSD, Remote ID and Clock settings are saved per camera, with a name you choose, and follow whichever camera connects."),
               ("clock", "Camera clock sync", "Sets the camera clock from the flight controller's GPS time, so your footage is timestamped correctly."),
               ("gps", "GPS position to DJI", "Optionally sends the drone's position and time to a DJI camera for its own telemetry overlay."),
               ("eye", "Analog and digital OSD", "Digital mode limits the output to the glyphs the DJI goggle OSD can draw, so nothing turns into a question mark."),
               ("wifi", "Web configurator and OTA", "Pair, build zones, edit the OSD and update the firmware from a captive web page. Wi-Fi is on only while disarmed.")],
        cam_h="Compatible cameras", cam_s="Two brands over Bluetooth LE. Here is what is verified and what is not.",
        cams=[("GoPro", "HERO 9 / 10 / 11 / 12 / 13", "Open GoPro BLE", "sup", "Supported",
               "Record, OSD telemetry and settings-based zones are verified on a HERO11 Black and a HERO12 Black, preset zones on the HERO12. Other models of the same generation use the same API."),
              ("GoPro", "Mission 1 / Mission 1 Pro", "Open GoPro BLE", "unv", "Unverified",
               "Expected to work, but it may need setting ids this firmware does not use yet. Not tested."),
              ("DJI", "Osmo Action 4 / 5 Pro / 6, Osmo 360", "DUML over BLE", "sup", "Supported",
               "Record, mode switch and status are implemented from DJI's open-source demo. Bench-tested on one Osmo Action 6 only; the other models are untested."),
              ("DJI", "Osmo Nano", "DUML over BLE", "exp", "Experimental",
               "Has its own driver, built from open-source protocol work. It has never been tried on a Nano, so expect problems. No clock sync and no GPS push."),
              ],
        cam_note="HERO8 and older have no Open GoPro Bluetooth API and are not supported.",
        mx_h="What each camera can do",
        mx_cols=("Feature", "GoPro", "DJI"),
        mx_rows=[("Connect and auto-reconnect", OK, OK, "", ""),
                 ("OSD telemetry (record, battery, SD, timers)", OK, OK, "", ""),
                 ("Resolution, frame rate and mode readout", OK, OK, "", ""),
                 ("Start / stop recording", OK, OK, "", ""),
                 ("Zones: camera settings", OK, NO, "", "Not available"),
                 ("Zones: camera mode", NO, OK, "Not available", ""),
                 ("Highlight tag", UN, NO, "", "Not available"),
                 ("Clock sync from FC GPS", UN, PA, "", "Blind: no read-back"),
                 ("Drone GPS position to camera", NO, UN, "Not available", "")],
        mx_leg=[("ok", "Supported, bench-tested"), ("un", "Implemented, not confirmed on hardware"), ("pa", "Works with limits"), ("no", "Not available")],
        safe_h="Built to stay out of the way", safe_s="RecLink is a passenger. If it fails, the worst that happens is stale OSD text.",
        safes=[("shield", "Passenger, not pilot", "It only reads from the flight controller and writes OSD text. Arming, RC, PIDs and navigation are out of reach, and the code refuses those commands on its own."),
               ("fail", "Fail open, fail quiet", "Any fault leaves the drone fully flyable. After a fault the board reboots in about 300 ms and the camera reconnects by itself."),
               ("wifi", "Wi-Fi only on the ground", "The access point is down within 100 ms of arming. In flight only Bluetooth is active."),
               ("mem", "Never waits on the camera", "Every camera command is fire-and-forget and confirmed afterwards, and nothing in the flight path allocates memory.")],
        pt_h="The configurator", pt_s="Join the RECLINK Wi-Fi while disarmed and any page opens it. The main tabs:",
        pts=[("Status", "A Ready / Not ready verdict, the aircraft and the camera at a glance, camera telemetry and MSP diagnostics."),
             ("Cam control", "Record mode, arm and switch triggers with one-touch AUX detection, the zone builder."),
             ("OSD", "Pick analog or digital, drag tokens onto four lines, preview them live."),
             ("Remote ID", "Switch the receiver on, set the warning distances, see the drones heard and test the reception."),
             ("Binding", "Pair, list and forget cameras, with a guided pairing flow for GoPro and DJI."),
             ("Network", "Wi-Fi credentials, MSP baud rate, TX/RX swap and radio power."),
             ("System", "LED brightness, firmware update over Wi-Fi, factory reset, the log.")],
        go_h="From the box to recording", go_s="About fifteen minutes. The quick start walks through each step with pictures.",
        gos=[("Wire it", "Connect the board to a free UART on your flight controller. On a SpeedyBee F7 V3, solder three wires instead."),
             ("Flash it", "Install the firmware from your browser over USB."),
             ("Pair the camera", "Open the configurator and pair your GoPro or DJI."),
             ("Set your switches", "Pick when to record, build your zones, lay out the OSD.")],
        brd_h="Runs on the board you have", brd_s="The same firmware runs on three kinds of board, and on the SpeedyBee F7 V3 and F405 Mini flight controllers themselves. You do not need the custom RecLink board to use RecLink.",
        brds=[("ESP32-C3", "RecLink board", "dev", "In development", "0.68 g and built to be light. Made for cinewhoops, small like a receiver, with four pads and nothing else."),
              ("ESP32-C3", "ESP32-C3 SuperMini", "sup", "Supported", "A tiny, cheap and easy to find dev board. Flash it from your browser over USB."),
              ("ESP32-S3", "ESP32-S3-Zero", "sup", "Supported", "The Waveshare ESP32-S3-Zero. Flash it from your browser over USB. Its RGB LED shows the status in colour."),
              ("ESP32-S3", "SpeedyBee F7 V3", "exp", "Experimental", "No extra board: RecLink runs on the ESP32 already inside this flight controller, after a three-wire solder mod."),
              ("ESP32-C3", "SpeedyBee F405 Mini", "exp", "Experimental", "No extra board: RecLink runs on the ESP32 already inside this flight controller and already wired to it. Only the first flash needs three wires.")],
        brd_cta="Open the installer",
        rid_h="Remote ID: see other drones", rid_tag="New in 0.3.0", soon_tag="New in 0.3.0", soon_text="Remote ID · ⚠︎ Receive only",
        rid_s="The same tiny, lightweight board now also listens for the Remote ID of other drones in the air and warns you on your OSD, next to the camera control it already does. It is off until you switch it on.",
        rid=[("eye", "Receive", "See other drones in the air around you, and get warnings when it matters the most."),
             ("osd", "A warning in your goggles", "One short line gives the distance and the direction of the drone, and blinks faster as it gets closer."),
             ("gps", "Uses your flight controller's GPS", "The position comes from the GPS you already have onboard, so no extra GPS module is needed.")],
        rid_cta="Read the Remote ID chapter",
        rid_warn_t="Receive only", rid_warn="This does not transmit Remote ID and won't make you compliant with regulations.",
        rid_note="Pre-release: off by default and not yet proven in flight. It is an aid, not collision avoidance.",
        need_h="What you need", need_s="Four things.",
        needs=[("An ESP32 board", "The RecLink board (in development), an ESP32-C3 SuperMini, a Waveshare ESP32-S3-Zero, or the one built into a SpeedyBee F7 V3 or F405 Mini."),
               ("Betaflight 2025.12 or newer", "MSP API 1.47 or later, for custom OSD messages."),
               ("A supported camera", "GoPro HERO 9 or newer, or a DJI Osmo."),
               ("A free UART", "One spare serial port on the flight controller.")],
        more_h="Keep exploring",
        end_h="Ready to try it?", end_s="Flash the pre-release, or read the guide first.",
    ),
    "it": dict(
        cta_fw="Installa il firmware", cta_qs="Guida rapida",
        stats=[("12", "modelli di camera supportati"), ("26", "token OSD personalizzabili"), ("6", "preset camera selezionabili, da un interruttore"), ("8", "droni identificati insieme, via Remote ID"), ("0,68 g", "peso della scheda personalizzata")],
        act_h="Come funziona", act_s="Registra all'arm, leggi la camera nell'OSD e configura tutto dal telefono.",
        acts=[("rec", "Arma e registra", "La registrazione parte quando armi, da un interruttore della radio, o con entrambi. Ogni comando viene verificato su ciò che la camera riporta davvero."),
              ("osd", "Lo stato nei goggles", "Stato di registrazione, tempi, batteria, spazio SD e impostazioni sull'OSD di Betaflight, su quattro righe che disegni tu."),
              ("wifi", "Configura dal telefono", "La scheda apre un suo Wi-Fi finché sei disarmato. Nessuna app, nessun cloud, nessun account. Si spegne appena armi.")],
        osd_h="Il tuo OSD, a modo tuo", osd_cap="Lo alimenta una camera simulata, con gli stessi token che usi nel configuratore. Scegli tu cosa mettere su ognuna delle quattro righe da 16 caratteri.",
        osd_sets=[("Stato completo", OSD_TPL[0]), ("Minimale", OSD_TPL[1]), ("Scheda SD e batteria", OSD_TPL[2]), ("Impostazioni camera", OSD_TPL[3])],
        feat_h="Tutto quello che fa", feat_s="Una piccola scheda, dieci compiti.",
        feats=[("rec", "Registra insieme al drone", "Avvio e stop all'arm, da un interruttore, arm OPPURE interruttore, o arm E interruttore. Ogni comando è confermato dalla camera prima di andare avanti."),
               ("zones", "Zone dell'interruttore", "Un interruttore a 2–6 posizioni cambia le impostazioni della camera in volo. Su GoPro ogni zona carica uno dei preset della camera oppure imposta risoluzione, frame rate, lente, HyperSmooth e Protune; su DJI ogni zona sceglie una modalità."),
               ("osd", "26 token OSD", "Stato, tempo trascorso e rimanente, batteria, spazio SD in minuti o GB, risoluzione, frame rate, lente, profilo colore, impostazioni Protune, nome del preset GoPro, segnale e modello della camera."),
               ("tag", "Tag di highlight", "Segna il momento migliore con un interruttore a impulso: un tag HiLight su GoPro. Una DJI non ha il tag di highlight."),
               ("cams", "Fino a 4 camere", "Abbina qualsiasi mix di GoPro e DJI. All'accensione RecLink si collega a quella abbinata con il segnale più forte."),
               ("cams", "Impostazioni per ogni camera", "Le impostazioni di Cam control, OSD, Remote ID e Clock sono salvate per camera, con un nome a tua scelta, e seguono la camera che si collega."),
               ("clock", "Sincronizzazione orologio", "Imposta l'orologio della camera dall'ora GPS del flight controller, così i filmati hanno la data giusta."),
               ("gps", "Posizione GPS alla DJI", "In opzione invia posizione e ora del drone a una camera DJI per il suo overlay di telemetria."),
               ("eye", "OSD analogico e digitale", "La modalità digitale limita l'output ai glifi che l'OSD dei goggles DJI sa disegnare, così niente diventa un punto interrogativo."),
               ("wifi", "Configuratore web e OTA", "Abbina, crea le zone, modifica l'OSD e aggiorna il firmware da una pagina web. Il Wi-Fi è attivo solo da disarmati.")],
        cam_h="Camere compatibili", cam_s="Due marchi via Bluetooth LE. Ecco cosa è verificato e cosa no.",
        cams=[("GoPro", "HERO 9 / 10 / 11 / 12 / 13", "Open GoPro BLE", "sup", "Supportata",
               "Registrazione, telemetria OSD e zone basate sulle impostazioni sono verificate su una HERO11 Black e una HERO12 Black, le zone a preset sulla HERO12. Gli altri modelli della stessa generazione usano la stessa API."),
              ("GoPro", "Mission 1 / Mission 1 Pro", "Open GoPro BLE", "unv", "Non verificata",
               "Dovrebbe funzionare, ma potrebbe richiedere id di impostazione che questo firmware non usa ancora. Non provata."),
              ("DJI", "Osmo Action 4 / 5 Pro / 6, Osmo 360", "DUML via BLE", "sup", "Supportata",
               "Registrazione, cambio modalità e stato sono implementati dalla demo open source di DJI. Provata a banco solo su una Osmo Action 6; gli altri modelli non sono provati."),
              ("DJI", "Osmo Nano", "DUML via BLE", "exp", "Sperimentale",
               "Ha un driver tutto suo, costruito a partire da lavori open source sul protocollo. Non è mai stato provato su una Nano, quindi aspettati problemi. Niente sincronizzazione dell'orologio e niente invio del GPS."),
              ],
        cam_note="HERO8 e precedenti non hanno l'API Bluetooth Open GoPro e non sono supportate.",
        mx_h="Cosa sa fare ogni camera",
        mx_cols=("Funzione", "GoPro", "DJI"),
        mx_rows=[("Connessione e riconnessione automatica", OK, OK, "", ""),
                 ("Telemetria OSD (rec, batteria, SD, tempi)", OK, OK, "", ""),
                 ("Lettura di risoluzione, frame rate e modalità", OK, OK, "", ""),
                 ("Avvio / stop registrazione", OK, OK, "", ""),
                 ("Zone: impostazioni della camera", OK, NO, "", "Non disponibile"),
                 ("Zone: modalità della camera", NO, OK, "Non disponibile", ""),
                 ("Tag di highlight", UN, NO, "", "Non disponibile"),
                 ("Sincronizzazione orologio dal GPS", UN, PA, "", "Alla cieca: senza verifica"),
                 ("Posizione GPS del drone alla camera", NO, UN, "Non disponibile", "")],
        mx_leg=[("ok", "Supportato, provato a banco"), ("un", "Implementato, non confermato su hardware"), ("pa", "Funziona con limiti"), ("no", "Non disponibile")],
        safe_h="Fatto per non dare fastidio", safe_s="RecLink è un passeggero. Se si guasta, il peggio che succede è un testo OSD non aggiornato.",
        safes=[("shield", "Passeggero, non pilota", "Legge solo dal flight controller e scrive testo OSD. Arming, RC, PID e navigazione sono fuori portata, e il codice rifiuta quei comandi da solo."),
               ("fail", "Se si rompe, si spegne in silenzio", "Qualsiasi guasto lascia il drone perfettamente pilotabile. Dopo un guasto la scheda si riavvia in circa 300 ms e la camera si ricollega da sola."),
               ("wifi", "Wi-Fi solo a terra", "Il punto di accesso si spegne entro 100 ms dall'arm. In volo è attivo solo il Bluetooth."),
               ("mem", "Non aspetta mai la camera", "Ogni comando alla camera parte e viene confermato dopo, e nulla nel percorso di volo alloca memoria.")],
        pt_h="Il configuratore", pt_s="Collegati al Wi-Fi RECLINK da disarmato e qualsiasi pagina lo apre. Le schede principali:",
        pts=[("Stato", "Un verdetto Ready / Not ready, drone e camera a colpo d'occhio, telemetria della camera e diagnostica MSP."),
             ("Controllo cam", "Modalità di registrazione, trigger arm e interruttore con rilevamento AUX in un tocco, il costruttore di zone."),
             ("OSD", "Scegli analogico o digitale, trascina i token sulle quattro righe, anteprima dal vivo."),
             ("Remote ID", "Attiva il ricevitore, imposta le distanze degli avvisi, vedi i droni sentiti e prova la ricezione."),
             ("Abbinamento", "Abbina, elenca e dimentica le camere, con una procedura di abbinamento guidata per GoPro e DJI."),
             ("Rete", "Credenziali Wi-Fi, baud rate MSP, scambio TX/RX e potenza radio."),
             ("Sistema", "Luminosità LED, aggiornamento firmware via Wi-Fi, ripristino di fabbrica, il log.")],
        go_h="Dalla scatola alla registrazione", go_s="Circa quindici minuti. La guida rapida descrive ogni passaggio con le immagini.",
        gos=[("Cablala", "Collega la scheda a una UART libera del flight controller."),
             ("Caricala", "Installa il firmware dal browser via USB."),
             ("Abbina la camera", "Apri il configuratore e abbina la GoPro o la DJI."),
             ("Imposta gli interruttori", "Scegli quando registrare, crea le zone, disegna l'OSD.")],
        brd_h="Funziona sulla scheda che hai", brd_s="Lo stesso firmware funziona su tre tipi di scheda, e anche sui flight controller SpeedyBee F7 V3 e F405 Mini. Non ti serve la scheda RecLink personalizzata per usare RecLink.",
        brds=[("ESP32-C3", "Scheda RecLink", "dev", "In sviluppo", "0,68 g e costruita per essere leggera. Pensata per i cinewhoop, piccola come un ricevitore, con quattro pad e nient'altro."),
              ("ESP32-C3", "ESP32-C3 SuperMini", "sup", "Supportata", "Una scheda di sviluppo minuscola, economica e facile da trovare. Caricala dal browser via USB."),
              ("ESP32-S3", "ESP32-S3-Zero", "sup", "Supportata", "La Waveshare ESP32-S3-Zero. Caricala dal browser via USB. Il suo LED RGB mostra lo stato a colori."),
              ("ESP32-S3", "SpeedyBee F7 V3", "exp", "Sperimentale", "Senza schede aggiuntive: RecLink gira sull'ESP32 che è già dentro questo flight controller, dopo una modifica a tre fili."),
              ("ESP32-C3", "SpeedyBee F405 Mini", "exp", "Sperimentale", "Senza schede aggiuntive: RecLink gira sull'ESP32 che è già dentro questo flight controller, e già collegato. Solo il primo flash richiede tre fili.")],
        brd_cta="Apri l'installer",
        rid_h="Remote ID: vedere gli altri droni", rid_tag="Novità 0.3.0", soon_tag="Novità 0.3.0", soon_text="Remote ID · ⚠︎ Solo ricezione",
        rid_s="La stessa scheda minuscola e leggera ora ascolta anche il Remote ID degli altri droni in volo e ti avvisa nell'OSD, oltre al controllo della camera che già fa. Resta spento finché non lo attivi.",
        rid=[("eye", "Ricevi", "Vedi gli altri droni in volo intorno a te e ricevi avvisi quando conta di più."),
             ("osd", "Un avviso nei tuoi occhiali", "Una breve riga indica distanza e direzione del drone e lampeggia più in fretta man mano che si avvicina."),
             ("gps", "Usa il GPS del flight controller", "La posizione arriva dal GPS che hai già a bordo, quindi non serve un modulo GPS in più.")],
        rid_cta="Leggi il capitolo sul Remote ID",
        rid_warn_t="Solo ricezione", rid_warn="Non trasmette il Remote ID e non ti rende conforme alle normative.",
        rid_note="Pre-release: spento per impostazione predefinita e non ancora provato in volo. È un aiuto, non un sistema anticollisione.",
        need_h="Cosa ti serve", need_s="Quattro cose.",
        needs=[("Una scheda ESP32", "La scheda RecLink (in sviluppo), una ESP32-C3 SuperMini, una Waveshare ESP32-S3-Zero, oppure quella integrata in una SpeedyBee F7 V3 o F405 Mini."),
               ("Betaflight 2025.12 o successivo", "MSP API 1.47 o superiore, per i messaggi OSD personalizzati."),
               ("Una camera supportata", "GoPro HERO 9 o successiva, oppure una DJI Osmo."),
               ("Una UART libera", "Una porta seriale libera sul flight controller.")],
        more_h="Continua a esplorare",
        end_h="Pronto a provarlo?", end_s="Carica la pre-release, oppure leggi prima la guida.",
    ),
}

BADGE_CLS = {"bench": "good", "unv": "warn", "exp": "warn", "sup": "good", "dev": "warn"}


WARN = "\u26a0\ufe0e"


def render(lang, ctx, cards_html):
    c = C[lang]
    p = ctx["pages"]
    meta = "".join(f"<span>{E(m)}</span>" for m in ctx["meta"])
    esc = E

    # The hero picture rotates (pure CSS crossfade) between the boards RecLink runs on.
    caps = (("RecLink board" if lang == "en" else "Scheda RecLink"), "ESP32-C3 SuperMini", "ESP32-S3-Zero", "SpeedyBee F7 V3", "SpeedyBee F405 Mini")
    files = ("board-iso.webp", "hero-supermini.webp", "hero-s3zero.webp", "hero-f7v3.webp", "hero-f405mini.webp")
    hero_imgs = "".join(
        f'<figure class="hs" style="--i:{i}"><img src="../assets/board/{f}" alt="{esc(cap)}" width="640" height="640" '
        f'loading="{"eager" if i == 0 else "lazy"}" decoding="async"><figcaption>{esc(cap)}</figcaption></figure>'
        for i, (f, cap) in enumerate(zip(files, caps)))

    hero = (f'<div class="hero rl-hero"><div class="rl-hero-txt"><a class="soon-pill" href="#remote-id"><b>{c["soon_tag"]}</b><span>{c["soon_text"]}</span><i aria-hidden="true">→</i></a><h1 class="logo-h1">{ctx["mark"]}RecLink</h1>'
            f'<p class="sub">{ctx["home_sub"]}</p><div class="meta">{meta}</div>'
            f'<p class="cta-row"><a class="btn lg" href="../flash/">{ctx["icons"]["fw"]}{c["cta_fw"]}</a>'
            f'<a class="btn lg alt" href="{p["qs"]}">{ctx["icons"]["qs"]}{c["cta_qs"]}</a>'
            f'<a class="btn lg alt" href="{ctx["gh_url"]}" target="_blank" rel="noopener">{ctx["gh_svg"]}{ctx["gh"]}</a></p></div>'
            f'<div class="rl-hero-img"><p class="hero-label">{"Supported boards" if lang == "en" else "Schede supportate"}</p>'
            f'<div class="hero-stack">{hero_imgs}</div></div></div>')

    callout = f'<div class="callout danger"><span class="tag">{ctx["pre_tag"]}</span><p>{ctx["pre"]}</p></div>'

    stats = "".join(f'<li><b>{esc(n)}</b><span>{esc(l)}</span></li>' for n, l in c["stats"])
    stats = f'<ul class="rl-stats">{stats}</ul>'

    acts = "".join(f'<article class="act"><span class="ico">{I[k]}</span><h3>{esc(t)}</h3><p>{esc(d)}</p></article>' for k, t, d in c["acts"])
    sets = c["osd_sets"]
    osd_lines = "".join(f"<span>{esc(expand(l))}</span>" for l in sets[0][1])
    sets_json = esc(json.dumps([s[1] for s in sets], ensure_ascii=False))
    dots = "".join(f'<button type="button" class="osd-dot{" on" if i == 0 else ""}" aria-label="{esc(s[0])}" data-i="{i}"></button>' for i, s in enumerate(sets))
    labels_json = esc(json.dumps([s[0] for s in sets], ensure_ascii=False))
    show = (f'<section class="rl-sec" id="action"><h2 class="sec">{c["act_h"]}</h2><p class="sec-s">{c["act_s"]}</p>'
            f'<div class="acts">{acts}</div>'
            f'<div class="osd-demo"><div class="osd-cap"><h3>{c["osd_h"]}</h3><p>{c["osd_cap"]}</p></div>'
            f'<div class="osd-wrap"><div class="osd-screen" role="img" aria-label="{esc(c["osd_cap"])}" data-sets="{sets_json}" data-labels="{labels_json}"><div class="osd-lines">{osd_lines}</div><i class="osd-prog" aria-hidden="true"></i></div>'
            f'<div class="osd-bar"><span class="osd-label">{esc(sets[0][0])}</span><span class="osd-dots">{dots}</span></div></div></div></section>')

    feats = "".join(f'<article class="feat"><span class="ico">{I[k]}</span><div><h3>{esc(t)}</h3><p>{esc(d)}</p></div></article>' for k, t, d in c["feats"])
    feat = f'<section class="rl-sec" id="features"><h2 class="sec">{c["feat_h"]}</h2><p class="sec-s">{c["feat_s"]}</p><div class="feats">{feats}</div></section>'

    cams = "".join(
        f'<article class="cam"><div class="cam-top"><span class="brand-t">{esc(b)}</span><span class="badge {BADGE_CLS[k]}">{esc(bt)}</span></div>'
        f'<h3>{esc(m)}</h3><p class="proto">{esc(pr)}</p><p>{esc(d)}</p></article>'
        for b, m, pr, k, bt, d in c["cams"])
    rows = ""
    for name, g, d, gt, dt in c["mx_rows"]:
        rows += (f'<tr><th scope="row">{esc(name)}</th><td>{g.format(t=esc(gt or ""))}</td><td>{d.format(t=esc(dt or ""))}</td></tr>')
    # the glyph markup carries a visible caption only when there is one (partial / unavailable notes)
    legend = "".join(f'<li>{ {"ok": OK, "un": UN, "pa": PA, "no": NO}[k].format(t="")}<span>{esc(t)}</span></li>' for k, t in c["mx_leg"])
    cam = (f'<section class="rl-sec" id="cameras"><h2 class="sec">{c["cam_h"]}</h2><p class="sec-s">{c["cam_s"]}</p>'
           f'<div class="cams">{cams}</div><p class="fine">{c["cam_note"]}</p>'
           f'<h3 class="mx-h">{c["mx_h"]}</h3><div class="mx-wrap"><table class="mx"><thead><tr><th>{c["mx_cols"][0]}</th><th>{c["mx_cols"][1]}</th><th>{c["mx_cols"][2]}</th></tr></thead><tbody>{rows}</tbody></table></div>'
           f'<ul class="mx-leg">{legend}</ul></section>')

    brd_imgs = ("board-iso.webp", "hero-supermini.webp", "hero-s3zero.webp", "hero-f7v3.webp", "hero-f405mini.webp")      # same order as c["brds"]
    brds = "".join(
        f'<article class="cam"><div class="cam-img"><img src="../assets/board/{img}" alt="{esc(n)}" width="640" height="640" loading="lazy" decoding="async"></div>'
        f'<div class="cam-top"><span class="brand-t">{esc(chip)}</span><span class="badge {BADGE_CLS[k]}">{esc(bt)}</span></div>'
        f'<h3>{esc(n)}</h3><p>{esc(d)}</p></article>'
        for (chip, n, k, bt, d), img in zip(c["brds"], brd_imgs))
    brd = (f'<section class="rl-sec" id="boards"><h2 class="sec">{c["brd_h"]}</h2><p class="sec-s">{c["brd_s"]}</p>'
           f'<div class="cams brds">{brds}</div><p class="cta-row"><a class="btn" href="../flash/">{ctx["icons"]["fw"]}{c["brd_cta"]}</a></p></section>')

    rids = "".join(f'<article class="feat"><span class="ico">{I[k]}</span><div><h3>{esc(t)}</h3><p>{esc(d)}</p></div></article>' for k, t, d in c["rid"])
    rid = (f'<section class="rl-sec" id="remote-id"><h2 class="sec">{c["rid_h"]} <span class="badge warn">{c["rid_tag"]}</span></h2><p class="sec-s">{c["rid_s"]}</p>'
           f'<div class="feats">{rids}</div><div class="callout warn"><span class="tag">{WARN}\u00a0{c["rid_warn_t"]}</span><p>{c["rid_warn"]}</p></div><p class="cta-row"><a class="btn" href="{p["guide"]}#ch15">{c["rid_cta"]}</a></p><p class="fine">{c["rid_note"]}</p></section>')

    safes = "".join(f'<article class="safe"><span class="ico">{I[k]}</span><h3>{esc(t)}</h3><p>{esc(d)}</p></article>' for k, t, d in c["safes"])
    safe = f'<section class="rl-sec" id="safety"><h2 class="sec">{c["safe_h"]}</h2><p class="sec-s">{c["safe_s"]}</p><div class="safes">{safes}</div></section>'

    pts = "".join(f'<li><b>{esc(t)}</b><span>{esc(d)}</span></li>' for t, d in c["pts"])
    portal = f'<section class="rl-sec" id="portal"><h2 class="sec">{c["pt_h"]}</h2><p class="sec-s">{c["pt_s"]}</p><ul class="tabs-list">{pts}</ul></section>'

    gos = "".join(f'<li><div><h3>{esc(t)}</h3><p>{esc(d)}</p></div></li>' for t, d in c["gos"])
    go = (f'<section class="rl-sec" id="start"><h2 class="sec">{c["go_h"]}</h2><p class="sec-s">{c["go_s"]}</p>'
          f'<ol class="go">{gos}</ol></section>')

    needs = "".join(f'<article class="need"><h3>{esc(t)}</h3><p>{esc(d)}</p></article>' for t, d in c["needs"])
    need = f'<section class="rl-sec" id="need"><h2 class="sec">{c["need_h"]}</h2><p class="sec-s">{c["need_s"]}</p><div class="needs">{needs}</div></section>'

    more = f'<section class="rl-sec" id="more"><h2 class="sec">{c["more_h"]}</h2><div class="cards">{cards_html}</div></section>'

    end = (f'<section class="rl-end"><h2>{c["end_h"]}</h2><p>{c["end_s"]}</p><p class="cta-row center">'
           f'<a class="btn lg" href="../flash/">{ctx["icons"]["fw"]}{c["cta_fw"]}</a>'
           f'<a class="btn lg alt" href="{ctx["gh_url"]}" target="_blank" rel="noopener">{ctx["gh_svg"]}{ctx["gh"]}</a></p></section>')

    return hero + callout + stats + show + feat + cam + brd + rid + safe + portal + go + need + more + end + OSD_JS


# Live OSD preview: a simulated camera (connects, arms, records) feeds the same %tokens the firmware uses,
# and the page rotates through the example layouts. Reduced-motion users get a static first layout.
OSD_JS = r"""<script>
(function(){
  var s=document.querySelector('.osd-screen'); if(!s) return;
  var T=JSON.parse(s.getAttribute('data-sets')), labels=JSON.parse(s.getAttribute('data-labels'));
  var lines=s.querySelectorAll('.osd-lines span'), lab=document.querySelector('.osd-label'), dots=document.querySelectorAll('.osd-dot'), prog=s.querySelector('.osd-prog');
  var reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;
  var layout=0, sim=0, tick=null, rot=null, anim=false, raf=0, GL='#%/+=*0123456789ABCDEF';
  // simulated camera, already recording from the first frame (only camera values are shown)
  function values(t){
    var el=t;
    var m=function(n){return Math.floor(n/60)+':'+('0'+(n%60)).slice(-2);};
    var rem=Math.max(0,5640-el), rm=Math.ceil(rem/60);
    var v={st:'REC', et:m(el), bt:(87-Math.floor(el/54))+'%',
      rs:'5.3K', fp:'60', ln:'WIDE', md:'VIDEO', pr:'HLG', bd:'10b', ar:'16:9'};
    v.rt=rm>=100?Math.floor(rm/60)+'h':rm+'m'; v.sd=v.rt;
    v.sg=(38.4-0.1*Math.floor(el/7)).toFixed(1)+'G';
    v.cr=String(-62+Math.round(3*Math.sin(t/3)+2*Math.sin(t/1.7)));
    return v;
  }
  function expand(tp,v){ return tp.replace(/%([a-z]{2})/g,function(x,k){ return k in v?v[k]:(/^(st|et|bt|rs|fp|ln|md|pr|bd|ar|rt|sd|sg|cr)$/.test(k)?'':x); }).replace(/\s+$/,'').slice(0,16); }
  function paint(){
    if(anim) return;
    var v=values(sim), tp=T[layout];
    for(var k=0;k<lines.length;k++) lines[k].textContent=expand(tp[k]||'',v);
  }
  function restartProg(){ if(!prog) return; prog.style.animation='none'; void prog.offsetWidth; prog.style.animation=''; }
  function mark(n){
    for(var d=0;d<dots.length;d++) dots[d].classList.toggle('on',d===n);
    lab.style.opacity=0; setTimeout(function(){ lab.textContent=labels[n]; lab.style.opacity=1; },180);
  }
  function show(n){ layout=n; anim=false; paint(); lab.textContent=labels[n]; for(var d=0;d<dots.length;d++) dots[d].classList.toggle('on',d===n); restartProg(); }
  // layout change: every column "decodes" from random glyphs into its final character, left to right, line by line
  function go(n){
    clearInterval(raf); mark(n); restartProg();
    var v=values(sim), tp=T[n], tgt=[], rev=[], dur=0, k, i;
    for(k=0;k<lines.length;k++){
      tgt.push(expand(tp[k]||'',v)); rev.push([]);
      for(i=0;i<16;i++){ rev[k][i]=k*70+i*20+Math.random()*90; if(rev[k][i]>dur) dur=rev[k][i]; }
    }
    dur+=80; layout=n; anim=true; s.classList.remove('blip'); void s.offsetWidth; s.classList.add('blip');
    var t0=Date.now();
    function frame(){
      var e=Date.now()-t0;
      if(e>=dur){ clearInterval(raf); anim=false; paint(); return; }
      for(k=0;k<lines.length;k++){
        var out='';
        for(i=0;i<16;i++){
          if(e>=rev[k][i]){ var ch=tgt[k].charAt(i); out+=(ch===' '||!ch)?' ':ch; }
          else out+='<i>'+GL.charAt(Math.floor(Math.random()*GL.length))+'</i>';
        }
        lines[k].innerHTML=out;
      }
    }
    frame(); raf=setInterval(frame,40);
  }
  function start(){
    stop(); if(reduce) return;
    restartProg();
    tick=setInterval(function(){ sim=(sim+1)%600; paint(); },1000);
    rot=setInterval(function(){ go((layout+1)%T.length); },7000);
  }
  function stop(){ if(tick){clearInterval(tick);tick=null;} if(rot){clearInterval(rot);rot=null;} clearInterval(raf); if(anim){ anim=false; paint(); } }
  for(var d=0;d<dots.length;d++) dots[d].addEventListener('click',function(){ start(); go(+this.getAttribute('data-i')); });
  document.addEventListener('visibilitychange',function(){ document.hidden?stop():start(); });
  if(reduce){ sim=40; }
  show(0); start();
})();
</script>"""
