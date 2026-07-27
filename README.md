# Confronto prezzi carte Pokémon

Dashboard locale che cerca una carta Pokémon per nome (in giapponese) e confronta,
tra più negozi giapponesi, vendita e 買取 (acquisto) — carta per carta, sito per sito.

## Avvio

Doppio clic su **"Avvia Confronto Carte.app"**: avvia il server in background (se non è
già acceso) e apre il browser da solo, senza terminale. Per spegnerlo, doppio clic su
**"Ferma Confronto Carte.app"**.

In alternativa, da terminale:

```bash
source venv/bin/activate   # creato con: python3 -m venv venv && pip install -r requirements.txt
python app.py
```

Poi apri http://127.0.0.1:5050 nel browser e cerca una carta (es. `リザードンex`).

## Come sono organizzati i risultati

Ogni scheda è **una carta** (abbinata tra i siti per numero+rarità quando disponibili,
altrimenti per nome), con sotto:

- **Vendita**: una riga per ogni sito che la vende, prezzo compreso, ordinate dal più
  economico — cliccabile, porta dritto all'annuncio su quel sito.
- **Acquisto** (買取): una riga per ogni sito che la compra da te, ordinate dal più alto.

La sezione "Vendita" in alto è ordinata per prezzo di vendita più basso; la sezione
"Acquisto" per prezzo di acquisto più alto. Una carta con entrambi i prezzi compare in
tutte e due le sezioni, con entrambe le liste visibili.

In cima c'è anche un riquadro **"Fonti"** con link diretti alla pagina di ricerca
vendita/acquisto di ogni sito, così puoi controllare anche a mano.

## Metterlo online (accesso da qualunque posto, sempre acceso)

Il progetto include già tutto il necessario per Render.com (piano gratuito):
`render.yaml`, `Procfile` e `gunicorn` in `requirements.txt`. Serve un account
GitHub e uno Render (gratis, login anche con GitHub) — sono passaggi che devi
fare tu a mano, non posso farli al posto tuo:

1. Crea un repo su GitHub e fai il push di questa cartella:
   ```bash
   git remote add origin https://github.com/<tuo-utente>/<nome-repo>.git
   git branch -M main
   git push -u origin main
   ```
2. Su [render.com](https://render.com) → **New > Blueprint**, collega il repo:
   Render legge `render.yaml` da solo e configura tutto (build/start command,
   piano gratuito).
3. Al termine del deploy avrai un URL tipo `https://pokapoka.onrender.com`,
   raggiungibile da qualunque dispositivo, senza bisogno del Mac acceso.

**Nota sul piano gratuito**: il servizio va "in pausa" dopo ~15 minuti senza
richieste; la prima ricerca dopo la pausa impiega 30-50s in più per
"risvegliarlo" (poi torna veloce). È il compromesso del piano a costo zero.

**Nota di sicurezza**: l'URL pubblico non ha una password — chiunque ce l'abbia
può usarlo. Va bene per un link personale/condiviso con poche persone; se ti
serve un accesso più privato, si può aggiungere una password in un secondo
momento.

## Fonti e limiti (importante)

| Sito | Vendita | 買取 (Acquisto) | Note |
|---|---|---|---|
| **Yuyu-tei** | ✅ | ✅ | Pagine pubbliche di ricerca, nessuna protezione anti-bot. |
| **Suruga-ya** | ⚠️ | ⚠️ | Grande rivenditore generalista, sezione carte Pokémon. Funziona da un IP residenziale (es. eseguendo l'app in locale sul Mac), ma **Cloudflare blocca con 403 le richieste dall'IP del datacenter Render** quando l'app gira online. Non risolvibile lato codice senza un proxy a pagamento. |
| **Hareruya2** | ✅ | ✅ | Store Shopify + un catalogo JSON pubblico con vendita e acquisto insieme (`api.corp.hareruyamtg.com`), tenuto in cache 30 min perché pesa ~9MB. |
| **HobbyStation** | ✅ | ✅ | `hobbystation-single.jp`, ricerca dedicata sia per vendita che per acquisto. |
| **CardRush** | ❌ | ✅ | Il negozio di vendita (`cardrush-pokemon.jp`) è dietro una verifica anti-bot Cloudflare attiva e non è leggibile in automatico. I prezzi di acquisto arrivano invece dal loro sito di riferimento pubblico `cardrush.media`, che non ha questa protezione. |
| **Dorasuta** | ❌ | ❌ | L'intero sito (`dorasuta.jp` e `buy.dorasuta.jp`) è dietro una verifica anti-bot Cloudflare, bloccata perfino per `/robots.txt`. Non è leggibile senza aggirare attivamente quella protezione, cosa che questo strumento non fa. La dashboard mostra comunque un link per controllare il prezzo a mano. |

## Limiti del matching tra siti

Ogni sito ha il proprio catalogo indipendente: l'abbinamento per numero+rarità è
best-effort, non un ID univoco di carta condiviso tra i siti. Verifica sempre
numero/set/rarità/condizione sulla pagina del sito prima di comprare o vendere.

## Struttura del progetto

```
app.py                        # backend Flask, endpoint /api/search
scrapers/
  common.py                   # sessione HTTP condivisa (UA da browser)
  yuyutei.py
  surugaya.py
  cardrush.py
  hareruya2.py
  hobbystation.py
  dorasuta.py                  # stub: nessuno scraping, solo link manuale
templates/index.html
static/{style.css,app.js}
start.sh / stop.sh             # usati dalle .app per avviare/fermare il server
"Avvia Confronto Carte.app"    # doppio clic per avviare
"Ferma Confronto Carte.app"    # doppio clic per fermare
```
