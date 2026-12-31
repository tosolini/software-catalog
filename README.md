# software-catalog

Catalogo dei software pubblicati sulla pagina <https://www.tosolini.info/software/>.

- **`manual.json`** — l'unico file da modificare a mano: nome, tagline, stato, categoria, featured, icone, screenshot, link e badge curati.
- **`catalog.json`** — generato automaticamente dalla GitHub Action (`.github/workflows/catalog.yml`) ogni giorno e a ogni modifica di `manual.json`. È questo file che la pagina WordPress legge (via `raw.githubusercontent.com`).
- **`scripts/build_catalog.py`** — lo script che unisce i campi manuali con i dati GitHub (description, topics, linguaggio, licenza, homepage, ultima release, data ultimo push).

## Modificare una scheda

Modifica la voce in `manual.json` e fai commit (anche dall'interfaccia web di GitHub). In pochi secondi la Action rigenera `catalog.json`; la pagina WordPress lo mostra entro 6 ore (cache) o subito forzando un refresh.

Campi manuali principali:

| Campo | Descrizione |
|---|---|
| `repo` | nome del repository GitHub sotto `tosolini/` (obbligatorio) |
| `name`, `tagline` | titolo e descrizione breve in italiano |
| `status` | chiave di `statuses` (`available`, `dev`, `dismissed`) |
| `category` | chiave di `categories` |
| `featured` | `true` per la card grande con banner scuro e screenshot |
| `order` | ordinamento (più basso = prima) |
| `icon`, `accent` | emoji e colore accento della card |
| `screenshot` | URL immagine per le card featured (può essere `null`) |
| `highlights` | elenco puntato mostrato nelle card featured |
| `badges` | pill aggiuntive (tipo di deploy, tecnologia, ecc.) |
| `license_override` | forza la licenza se GitHub non la espone (altrimenti `default_license`) |
| `link_override` | forza il link primario (altrimenti homepage del repo → URL GitHub) |
| `hide` | `true` per nascondere la voce |

Campi automatici da GitHub: `language`, `license` (SPDX), `topics`, `homepage`, `repo_url`, `version`, `release_url`, `stars`, `pushed_at`, `updated_at`.

## Software dismessi

Il blocco `retired` di `manual.json` (`title`, `note`, `items`) viene copiato in `catalog.json` e mostrato dal sito come lista senza link in fondo alla pagina (sempre visibile, fuori dai filtri).

## Licenza di default

Se un repository non dichiara una licenza (o GitHub restituisce `NOASSERTION`) il catalogo usa `default_license` (`MIT`).

## Sviluppo locale

```bash
GH_TOKEN=$(gh auth token) python3 scripts/build_catalog.py
```
