# Fortune per Home Assistant

[![Validate](https://github.com/jensstark/ha-fortune/actions/workflows/validate.yml/badge.svg)](https://github.com/jensstark/ha-fortune/actions/workflows/validate.yml)
[![Tests](https://github.com/jensstark/ha-fortune/actions/workflows/tests.yml/badge.svg)](https://github.com/jensstark/ha-fortune/actions/workflows/tests.yml)

*[English](README.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · Italiano · [Español](README.es.md)*

Il classico programma Unix **fortune(6)** come integrazione per Home
Assistant, con i database inglesi completi di
[fortune-mod](https://github.com/shlomif/fortune-mod).

- 45 database con 16.299 citazioni (art, computers, startrek, pratchett,
  rules-of-acquisition, zippy …)
- 26 database offensivi con 6.392 citazioni in `off/`, codificati in ROT13
  come nell'originale e usati solo con `-a` o `-o`
- tutte le opzioni della pagina di manuale: `-a -c -e -f -i -l -m -n -s -w` e
  `[n%] file/cartella/all`, più `-o` di fortune-mod
- i tuoi database nel classico formato strfile
- interfaccia in inglese, francese, italiano, tedesco e spagnolo, secondo la
  lingua del tuo Home Assistant

Le citazioni stesse sono in inglese, come in fortune-mod; i tuoi database
possono essere in qualsiasi lingua.

## Cosa crea l'integrazione

| Dispositivo | Entità | Contenuto |
|---|---|---|
| ogni **profilo** | `sensor.<profilo>_fortune` | la citazione attuale (stato: una riga, al massimo 255 caratteri, tagliata alla fine di una parola con `…`) |
| | attributi | `text` (completo), `truncated` (lo stato è stato accorciato), `file`, `length`, `offensive`, `wait_seconds`, `formatted` (con il nome del file se `-c` è attivo) |
| | `button.<profilo>_…` | estrae subito una nuova citazione |
| | `select.<profilo>_…` | *Standard*, *Tutti gli elenchi (-a)* o *Solo offensive (-o)* per il profilo (configurazione) |
| | `sensor.<profilo>_…` | file della citazione attuale (disattivato per impostazione predefinita) |
| **Database Fortune** | 3 sensori | numero di database, di citazioni e di citazioni offensive (diagnostica) |

Gli ID delle entità dipendono dalla lingua di Home Assistant al momento della
configurazione; in inglese il sensore è ad esempio `sensor.fortune_fortune`.

Un **profilo** è una riga di comando fortune salvata, ad esempio «Star Trek,
solo citazioni brevi, ogni ora». Puoi crearne quanti vuoi; ognuno diventa un
dispositivo.

## Installazione

Richiede Home Assistant 2026.3 o successivo.

### Marketplace (consigliato)

Con un clic:

[![Apri Fortune nel Marketplace del tuo Home Assistant](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=jensstark&repository=ha-fortune&category=integration)

Il pulsante apre Fortune nel Marketplace del tuo Home Assistant (tramite
my.home-assistant.io; il tuo indirizzo resta nel browser). Scegli
**Scarica**, poi riavvia Home Assistant. Senza il pulsante:

1. **Impostazioni → Marketplace → ⋮ → Aggiungi da link**, inserisci
   `https://github.com/jensstark/ha-fortune`, tipo *Integrazione*.
   (Quando il repository sarà nel catalogo predefinito, basterà cercare
   *Fortune*.)
2. Installa *Fortune* e riavvia Home Assistant.

### Manualmente

1. Copia `custom_components/fortune` in `/config/custom_components/fortune`
   (File editor, Samba, SSH …).
2. Riavvia Home Assistant.

### Configurazione

[![Configura Fortune nel tuo Home Assistant](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=fortune)

1. Oppure: **Impostazioni → Dispositivi e servizi → Aggiungi integrazione →
   Fortune**.
2. Conferma la cartella per i tuoi database. Fortune crea un primo profilo,
   «Fortune», che estrae ogni ora da tutti i database innocui.

| Parametro | Significato |
|---|---|
| Cartella per i tuoi database | relativa a `/config` o assoluta, predefinita `fortune`. Creata se manca, insieme a `off/` al suo interno. Modificabile in seguito con **Riconfigura**. |

## Profili

**Fortune → Aggiungi profilo fortune**; modificane uno con l'ingranaggio.

| Campo | fortune | Significato |
|---|---|---|
| Nome | | nome del profilo e del suo dispositivo |
| Database | `file …` | selezione multipla dei database innocui con il numero di citazioni, compresi i tuoi; ponderati per dimensione (in parti uguali con `-e`) |
| Database offensivi | `off/file …` | selezione multipla dei database offensivi in `off/`; insieme all'elenco sopra e usati indipendentemente da *Elenchi* |
| Selezione rapida | | *Seleziona tutti gli innocui*, *tutti gli offensivi*, *Seleziona tutto* o *Non selezionare nulla*; dopo la conferma il modulo ricompare con gli elenchi riempiti, pronti da modificare |
| Imposta percentuali | `[n%] file …` | apre una seconda pagina con un campo percentuale per ogni database selezionato; i campi vuoti si dividono il resto. La pagina ha anche *Altre fonti* per cartelle o `all`, come sulla riga di comando. Senza percentuali i database selezionati sono ponderati per dimensione; se entrambi gli elenchi sono vuoti, si usano tutti i database standard. |
| Elenchi | `-a` / `-o` | menu a tendina: *Standard* (solo innocue), *Tutti gli elenchi* (`-a`: innocue e offensive; un nome semplice come `art` usa `art` e `off/art` insieme) o *Solo offensive* (`-o`: solo `off/`) |
| File di uguale dimensione | `-e` | ogni file ha la stessa probabilità invece di essere ponderato per numero di citazioni |
| Lunghezza | `-s` / `-l` | solo brevi, solo lunghe o qualsiasi |
| Limite breve/lunga | `-n` | predefinito 160 caratteri |
| Al massimo 255 caratteri | `-s -n 255` | solo citazioni che stanno interamente nello stato del sensore, così niente viene tagliato; un limite più piccolo sopra resta valido; non con *solo lunghe* |
| Nessuna ripetizione | | le ultime N citazioni (predefinito 20) non vengono estratte di nuovo; 0 = disattivato. Tenute in memoria, quindi dimenticate al riavvio; con pochissime citazioni adatte una ripetizione resta possibile |
| Mostra il file di origine | `-c` | `formatted` inizia con `(file)` e `%` |
| Intervallo di estrazione | | minuti; 0 = solo tramite il pulsante, `homeassistant.update_entity` o un'azione |
| Ora di estrazione giornaliera | | facoltativo: estrai anche ogni giorno a quest'ora, ad es. una citazione del giorno alle 07:00; con intervallo 0 solo allora |

La scelta degli elenchi esiste anche come menu a tendina sul dispositivo del
profilo. Modificarla salva il profilo ed estrae subito una nuova citazione. Può essere attiva una sola tra
`-a` e `-o`.

Le percentuali seguono la pagina di manuale: le fonti senza percentuale si
dividono il resto in base alla dimensione (in parti uguali con `-e`). Un totale
oltre il 100 %, un totale sotto il 100 % senza fonte per il resto, oppure
100 % più fonti senza percentuale vengono rifiutati.

### Scheda del profilo

Più comoda della finestra di dialogo: aggiungi la scheda **Fortune profile** a
una dashboard (modifica dashboard → aggiungi scheda → *Fortune profile*, oppure
in YAML):

```yaml
type: custom:fortune-profile-card
profile: Star Trek   # facoltativo: solo questo profilo (nome o id)
```

In alto gestisce i profili: cambiare con i chip, *+ Nuovo profilo*, rinominare nel campo *Nome*, *Copia* ed *Elimina profilo* (due clic). Sotto mostra ogni database come casella di spunta, in due gruppi (innocui e offensivi)
con i pulsanti *Tutti* e *Nessuno* e il numero di citazioni, e accanto a ciascuno
un campo percentuale. Sotto: liste, lunghezza, niente ripetizioni, intervallo,
orario giornaliero, fonti libere e le opzioni. Ogni modifica viene verificata
con un'estrazione di prova e salvata subito (*Salvato* in alto a destra);
un'impostazione non valida appare in rosso e non viene salvata. La scheda fa
parte dell'integrazione e si carica da sola; dopo un aggiornamento ricarica una
volta il browser. Solo gli amministratori possono usarla. La finestra delle
impostazioni continua a funzionare; entrambe modificano lo stesso profilo.

## Azioni

Tutte le azioni restituiscono il risultato come risposta
(`response_variable`). `config_entry_id` si può omettere; esiste una sola
configurazione Fortune.

| Azione | equivalente | Risposta |
|---|---|---|
| `fortune.get` | `fortune [-a] [-o] [-c] [-e] [-s\|-l] [-n] [-w] [fonti]` | `text`, `file`, `length`, `offensive`, `wait_seconds`, `formatted`. Con `wait: true` l'azione attende `wait_seconds` (lunghezza/20, almeno 6 s) prima di rispondere. |
| `fortune.search` | `fortune -m modello [-i]` | `total`, `returned`, `truncated`, `matches` (file e testo), `database` (un file fortune valido) |
| `fortune.list_files` | `fortune -f` | `files` (nome, percentuale, citazioni, profondità, tipo) e `text` |
| `fortune.strfile` | `strfile [-x] file` | crea l'indice `.dat` di uno dei tuoi database |

`fortune.search` accetta espressioni regolari di base come `grep`. Cerca tra
le citazioni selezionate dalle altre opzioni, quindi valgono `-s`, `-l`, `-a`
e `-o`.

## I tuoi database

Un database è un semplice file di testo con accanto un indice `.dat`,
esattamente come in `/usr/share/games/fortunes` su Linux. I tuoi database
stanno nella cartella scelta durante la configurazione (predefinita `fortune`,
cioè `/config/fortune/`); quelli offensivi vanno nella sottocartella `off/`.
L'integrazione crea entrambe le cartelle.

### 1. Scrivere o procurarsi il file di testo

- Testo semplice in **UTF-8**, una citazione dopo l'altra, separate da righe
  che contengono solo `%`. Il nome del file, senza estensione, è il nome del
  database:

  ```
  Il modo migliore per prevedere il futuro è inventarlo.
  		-- Alan Kay
  %
  Ciao!
  ```

- Ritorni a capo e rientri restano esattamente come scritti. I fine riga di
  Windows (CRLF) non sono un problema.
- Funzionano anche database esistenti: copiali da un computer Linux
  (`/usr/share/games/fortunes/`, ad esempio dal pacchetto Debian
  `fortunes-it`) o dai sorgenti di fortune-mod.

### 2. Copiarlo in Home Assistant

| Modo | Destinazione |
|---|---|
| App Samba share | `\\homeassistant\config\fortune\` (Windows) o `smb://homeassistant/config/fortune/` |
| App File editor o Studio Code Server | `/config/fortune/` (carica il file) |
| SSH / app Terminal | `/config/fortune/` (`scp mie-citazioni root@homeassistant:/config/fortune/`) |

I database offensivi vanno invece in `off/`.

### 3. Creare l'indice

Esegui l'azione `fortune.strfile` una volta per file, ad esempio in
**Strumenti per sviluppatori → Azioni** in modalità YAML:

```yaml
action: fortune.strfile
data:
  file: mie-citazioni
```

Per un file in `off/` indica `file: off/mie-citazioni`; aggiungi
`rotated: true` se il testo è codificato in ROT13. L'azione risponde con il
numero di citazioni e carica subito il database.

Se hai copiato un database **insieme al suo file `.dat`** da Linux senza
modificare il testo, puoi saltare questo passaggio: ricarica invece
l'integrazione (**Impostazioni → Dispositivi e servizi → Fortune → ⋮ →
Ricarica**).

### 4. Usarlo

Il database è disponibile come fonte `mie-citazioni`, compare nell'elenco dei
database dei profili e fa parte di «tutti i database». I tuoi file hanno la
precedenza su quelli forniti con lo stesso nome. `fortune.list_files` elenca
tutti i database con il numero di citazioni.

Come dice la pagina di manuale: **elimina il file `.dat` e il database viene
ignorato**, il testo resta. **Esegui di nuovo `fortune.strfile` dopo ogni
modifica a un file di testo**; un indice superato taglia le citazioni nei punti
sbagliati.

## Blueprint: una citazione come notifica

[![Importa il blueprint nel tuo Home Assistant](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fjensstark%2Fha-fortune%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Ffortune%2Ffortune_notification.yaml)

Il blueprint invia una citazione come notifica – per impostazione predefinita
ogni mattina alle 07:00, oppure con qualsiasi attivatore, ad esempio quando
qualcuno torna a casa. Nell'azione di notifica `{{ fortune }}` è il testo e
`{{ fortune_file }}` il suo database. Il blueprint stesso è in inglese.

## Mostrare la citazione completa

Le schede entità e i riquadri mostrano lo stato del sensore: una riga, al
massimo 255 caratteri. Per vedere una citazione completa e formattata come la
stampa `fortune`, metti l'attributo `text` in una scheda Markdown come blocco
di codice:

````yaml
title: Fortune
path: fortune
cards:
  - type: markdown
    title: Fortune
    content: |
      ```text
      {{ state_attr('sensor.fortune_fortune', 'text') }}
      ```
  - type: button
    entity: button.fortune_draw_new_fortune
    show_state: false
    tap_action:
      action: perform-action
      perform_action: button.press
      target:
        entity_id: button.fortune_draw_new_fortune
    hold_action:
      action: none
  - type: tile
    entity: select.fortune_lists
    features:
      - type: select-options
````

Sostituisci gli ID delle entità con quelli del tuo profilo (Impostazioni →
Dispositivi e servizi → Fortune). Le schede prendono il nome dalle entità e
seguono quindi la lingua di Home Assistant.

## Limitazioni note

- Lo stato di un sensore contiene al massimo 255 caratteri (limite di Home
  Assistant). Le citazioni più lunghe finiscono con `…` nello stato; il testo
  completo è nell'attributo `text`. Mostralo con la scheda Markdown qui sopra,
  oppure attiva *Al massimo 255 caratteri*.
- Vengono forniti solo database inglesi; i tuoi possono essere in qualsiasi
  lingua.
- Le lunghezze si contano in byte, compreso l'a capo finale, come in fortune.c.

## Risoluzione dei problemi

- **Riparazione «Il profilo fortune … non funziona»**: una fonte del profilo
  non esiste più o il limite di lunghezza esclude tutto. Riconfigura il
  profilo.
- **Il tuo file non compare**: esegui `fortune.strfile` e verifica che il file
  sia nella cartella configurata.
- **L'integrazione non si avvia**: scarica la diagnostica (integrazione → ⋮ →
  Scarica diagnostica).

## Rimozione

1. **Impostazioni → Dispositivi e servizi → Fortune → ⋮ → Elimina**.
2. Rimuovi l'integrazione nel Marketplace (o la cartella
   `/config/custom_components/fortune`) e riavvia Home Assistant.
3. Facoltativamente elimina la cartella dei tuoi database (`/config/fortune`).

## Licenze

Codice sotto [licenza MIT](LICENSE) (vedi anche [NOTICE](NOTICE)). I database
provengono da fortune-mod (licenza BSD). Come nell'originale, i database
offensivi contengono battute razziste, sessiste e in altro modo offensive.
