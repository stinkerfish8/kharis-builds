# Come funzionano le ricevute di Kharis Builds

Il sistema crea i PDF in automatico a partire dai file JSON delle ricevute usando **WeasyPrint** e **GitHub Actions**.

## Cosa attiva il workflow

- **Trigger (`.github/workflows/kb-receipt.yml`):** si attiva su `push` nel ramo `main` se viene modificato o aggiunto un `.json` in `ledger/receipts/`. Non guarda lo `status` prima di avviarsi.
- **Filtro PDF (`scripts/kb-receipt.py`):** genera il PDF solo quando lo `status` è **`closed`** o **`cancelled`** (ignora `draft`).

## File coinvolti

- `ledger/receipts/YYYY-MM-DD_KB-XXXX.json` — Dati della ricevuta (es. `2026-12-21_KB-0001.json`).
- `ledger/pdf/YYYY-MM-DD_KB-XXXX.pdf` — PDF generato e committato in automatico.
- `templates/kb-receipt.html` e `templates/kb-receipt.css` — Layout e colori (`#99CC99`, `#999999`, `#333333`, `#FFFFFF`).
- `assets/logos/kb-logo.png` — Logo inserito nell'intestazione.
- `scripts/kb-receipt.py` — Legge il JSON, applica il filtro sullo stato e scrive il PDF.

## Uso in pratica

1. Salva o modifica la ricevuta in `ledger/receipts/`.
2. Imposta `status` su `draft` per le bozze, oppure su `closed` / `cancelled` quando vuoi il PDF.
3. Fai `push` su `main`: l'azione controlla il `git diff` e salva il PDF in `ledger/pdf/` se lo stato è ammesso.
4. Se `internal_job` è `true`, il totale viene forzato a `0`.

> **Nota su `internal_job`:** quando imposti `"internal_job": true` nel JSON, la ricevuta resta valida per tracciare materiali, tempi e manodopera a livello storico, ma il totale finale viene forzato a `0` (nessun addebito al cliente).

