# Sessioni USA: premarket · regular · after-hours

Web app per analizzare, titolo per titolo, tre candele al giorno (premarket 4:00–9:30, regular 9:30–16:00,
after-hours 16:00–20:00, ora di New York) con volumi, e per filtrare i titoli con forti perdite giornaliere.

- `docs/index.html`: la web app (pagina statica, servita da GitHub Pages)
- `docs/data/sessions.csv`: dati (aggiornati dai workflow)
- `tickers.txt`: elenco ticker, uno per riga
- `scripts/yf_sessions.py`: scarica da Yahoo Finance (gratis, circa 60 giorni di storico)
- `scripts/alpaca_sessions.py`: scarica da Alpaca (gratis, storico lungo, feed SIP con volumi del mercato completo)
- `scripts/merge_csv.py`: unisce i dati nuovi allo storico (Alpaca ha la precedenza su Yahoo)

## Attivazione (una tantum)

1. **Settings → Pages**: Source = *Deploy from a branch*, branch `main`, cartella `/docs`.
   Su un account gratuito Pages richiede un repository pubblico.
2. **Settings → Actions → General → Workflow permissions**: *Read and write permissions*.
3. **Actions → "Aggiorna dati (Yahoo)" → Run workflow**: crea `docs/data/sessions.csv`.
   Poi gira da solo ogni sera (mar–sab, 01:30 UTC).
4. L'app è su `https://<utente>.github.io/<repo>/`.

## Storico lungo con Alpaca (opzionale)

1. Crea un account Alpaca gratuito (basta il paper) e genera le chiavi API.
2. **Settings → Secrets and variables → Actions**: aggiungi `APCA_API_KEY_ID` e `APCA_API_SECRET_KEY`.
3. **Actions → "Storico lungo (Alpaca)" → Run workflow**, scegliendo le date.

## In locale

```
pip install -r requirements.txt
python scripts/yf_sessions.py AAPL,TSLA /tmp/y.csv && python scripts/merge_csv.py docs/data/sessions.csv /tmp/y.csv
python -m http.server -d docs 8000   # poi apri http://localhost:8000
```
Oppure apri `docs/index.html` e carica un CSV con il pulsante *Carica CSV*.

## Note

- Yahoo non è un'API ufficiale: può cambiare o limitare le richieste, soprattutto dagli IP dei server GitHub.
  I volumi di premarket/after-hours di Yahoo possono essere incompleti.
- Con Alpaca gratuito i dati SIP sono disponibili solo se più vecchi di 15 minuti.
- Il filtro perdite offre sei misure (chiusura/chiusura, apertura→chiusura, gap premarket, after-hours, giornata intera, minimo giornaliero).
