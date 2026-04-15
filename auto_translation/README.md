# Auto Translation for Odoo 17

**Version:** 17.0.2.0.0
**License:** LGPL-3
**Author:** Faridullah Qaderi & Hameed Masjedi
**Maintainer:** FOITECH - Digital Solutions
**Support:** faridullahqaderi54@gmail.com | +93 788 707 479

---

## Overview

Auto Translation is a free Odoo 17 module that automatically translates Odoo `.po` localization files using AI translation engines — Hugging Face (free) or DeepL. No manual string-by-string translation needed. Upload a `.po` file, select the target language, click Translate, and download or import the result directly into Odoo.

Compatible with both **Odoo 17 Community** and **Odoo 17 Enterprise**.

---

## Features

- **Dashboard** — KPI overview of all translation jobs, success rate, top language, recent activity
- **One-click translation** — Upload any Odoo `.po` file and translate all strings automatically
- **Real-time progress bar** — Live percentage and string count updates while translation runs
- **Dual AI engine support** — Hugging Face (free, 50 languages) or DeepL (high quality)
- **Dynamic language & country selection** — Driven by Odoo's own `res.lang` and `res.country` models
- **Auto locale code generation** — Computes standard Odoo codes like `fa_IR`, `tr_TR`, `ps_AF`
- **Tag-safe translation** — HTML and XML markup inside strings is preserved exactly
- **Direct Odoo import** — Import the translated `.po` file straight into Odoo's translation system
- **Translation history** — Full audit trail with search, filters, group-by, and chatter
- **View History from wizard** — Jump to the history list directly after a translation completes
- **Secure API key storage** — Keys stored in `ir.config_parameter`, never in source code
- **No impact on other modules** — Zero overrides of Odoo core functionality

---

## Supported Languages

### Hugging Face (mBART-50)

| Language | Code | Language | Code |
|---|---|---|---|
| Arabic | ar | Japanese | ja |
| Chinese (Simplified) | zh | Korean | ko |
| Dutch | nl | Persian / Dari | fa |
| French | fr | Polish | pl |
| German | de | Portuguese | pt |
| Hindi | hi | Russian | ru |
| Italian | it | Spanish | es |
| | | Turkish | tr |
| | | Ukrainian | uk |

> Pashto (`ps`) falls back to Persian (`fa_IR`) as the closest supported language in mBART-50.

### DeepL

Supports Arabic, Bulgarian, Czech, Danish, Dutch, Estonian, Finnish, French, German, Greek, Hungarian, Indonesian, Italian, Japanese, Korean, Latvian, Lithuanian, Norwegian, Polish, Portuguese, Romanian, Russian, Slovak, Slovenian, Spanish, Swedish, Turkish, Ukrainian, and more.

---

## Requirements

### Odoo
- Odoo 17.0 (Community or Enterprise)
- Python 3.10+

### Python packages
```bash
pip install polib requests
```

### API credentials (at least one required)
- **Hugging Face token** — free at [huggingface.co/settings/tokens](https://huggingface.co/settings/tokens)
  - Enable the **"Make calls to Inference Providers"** permission when creating the token
  - Free accounts have monthly credit limits; consider HuggingFace PRO for heavy usage
- **DeepL API key** — free tier at [deepl.com/pro-api](https://www.deepl.com/pro-api)
  - Free tier: 500,000 characters/month — recommended for reliable production use

---

## Installation

### 1. Install Python dependencies
```bash
pip install polib requests
```

### 2. Copy the module
```bash
cp -r auto_translation /path/to/your/odoo/custom_addons/
```

### 3. Restart Odoo
```bash
# Linux / Mac
./odoo-bin --addons-path=custom_addons -d your_database -u auto_translation

# Windows
python odoo-bin --addons-path=custom_addons -d your_database -u auto_translation
```

### 4. Install from the Apps menu
1. Go to **Apps** → search for `Auto Translation`
2. Click **Install**

---

## Configuration

### Step 1 — Open Settings
Go to **Settings** → scroll to the **Auto Translation** section (or search "Auto Translation" in the settings search bar).

### Step 2 — Enter your API credentials

**Hugging Face:**
- Paste your token in the **API Token** field
- Get a free token at [huggingface.co/settings/tokens](https://huggingface.co/settings/tokens)
- Enable `Make calls to Inference Providers` when creating it

**DeepL:**
- Paste your API key in the **API Key** field
- Check **Free Account** if you are on the DeepL free tier
- Uncheck it if you have a DeepL Pro account

**Default Engine:**
- Select which engine is pre-selected when the wizard opens
- Can be changed per translation job

### Step 3 — Save
Click **Save** in the Settings page. Your credentials are encrypted and stored securely.

---

## Usage

### Translating a .po file

1. **Export the .po file from Odoo**
   - Go to **Settings → Translations → Export Translation**
   - Select your module, choose the source language (English), and download the `.po` file

2. **Open the Translation Wizard**
   - Go to **Auto Translation → Translate .po File**
   - The wizard opens as a dialog

3. **Fill in the wizard**
   - **Source .po File** — Upload the `.po` file you exported
   - **Target Language** — Select the language to translate into (e.g. Turkish)
   - **Target Country** — Select the country variant (e.g. Turkey → `tr_TR`)
   - **Translation Engine** — Choose Hugging Face or DeepL
   - **Overwrite Existing Translations** — Keep checked to translate all entries

4. **Click Translate**
   - The real-time progress bar shows live percentage and string count
   - Translation runs in the background; the bar updates every ~800ms

5. **After completion**
   - **Download Translated File** — Download the `.po` file to your computer
   - **Import into Odoo** — Automatically loads translations into Odoo's translation system
   - **View Translation History** — Opens the audit history list
   - **Translate Another File** — Resets the wizard for a new job

### Importing manually (alternative)
If **Import into Odoo** doesn't work for your setup:
1. Download the translated `.po` file
2. Go to **Settings → Translations → Import Translation**
3. Select the language and upload the file

---

## Dashboard

Click **Auto Translation** in the top menu to open the dashboard.

| Card | Description |
|---|---|
| Total Jobs | All translation jobs ever run |
| Completed | Jobs that finished successfully |
| With Errors | Jobs where some strings failed |
| Strings Translated | Total strings translated across all jobs |
| Top Language | Most frequently translated language |
| Engine Used | Most frequently used translation engine |

The **Success Rate** bar shows the ratio of completed to total jobs.

The **Recent Jobs** table shows the last 5 translation jobs. Click any row to open that job's detail form.

---

## Translation History

Go to **Auto Translation → Translation History** to see all past jobs.

### Search
- Search by job name, language, country, or locale code

### Filters
| Filter | Description |
|---|---|
| Completed | Jobs with state = done |
| With Errors | Jobs with state = error |
| In Progress | Jobs currently running |
| Hugging Face | Jobs that used Hugging Face |
| DeepL | Jobs that used DeepL |
| Today | Jobs created today |
| This Week | Jobs from the last 7 days |

### Group By
- Language, Country, Engine, Status, Date (month)

Each history record stores:
- Source and translated `.po` files (downloadable)
- Progress percentage, total/translated/skipped string counts
- Full error log for failed strings
- Chatter with activity tracking

---

## Architecture

```
auto_translation/
├── __manifest__.py                    Module metadata
├── __init__.py
│
├── models/
│   ├── ai_connector.py               HuggingFace + DeepL API client
│   │                                  Retry logic, tag-safe translation
│   ├── translation_history.py        Persistent audit model (mail.thread)
│   ├── res_config_settings.py        Settings panel extension
│   └── dashboard.py                  Dashboard KPI aggregation
│
├── wizards/
│   └── translation_wizard.py         Main TransientModel wizard
│                                      Real-time progress via DB savepoints
│
├── controllers/
│   └── main.py                       GET /auto_translation/progress/<id>
│                                      Uses independent cursor for live reads
│
├── views/
│   ├── dashboard_views.xml           Client action for OWL dashboard
│   ├── translation_wizard_views.xml  Wizard form with progress bar
│   ├── auto_translation_history_views.xml  List + form + search views
│   ├── res_config_settings_views.xml Settings panel (app/block/setting)
│   └── menu_views.xml                Menu structure
│
├── static/
│   └── src/
│       ├── css/translation.css       Dashboard + progress bar styles
│       └── js/
│           ├── dashboard.js          OWL component (KPI cards, recent table)
│           ├── dashboard.xml         OWL template
│           └── progress_poll.js      Real-time progress poller
│
├── security/
│   └── ir.model.access.csv
│
└── data/
    └── ir_config_parameter_data.xml  Default parameter seeds (noupdate=1)
```

---

## Real-time Progress — Technical Notes

Odoo RPC is synchronous — the HTTP response only returns after the translation method completes. To provide live progress:

1. **Wizard** writes progress every N entries using a PostgreSQL `SAVEPOINT`, flushing data to the DB write buffer mid-transaction
2. **Controller** opens a **separate cursor** (`registry.cursor()`) independent of the wizard's transaction, so it can read the savepointed data immediately
3. **Frontend JS** (`progress_poll.js`) patches `FormController._callButtonAction`, starts polling `/auto_translation/progress/<id>` every 800ms when Translate is clicked, and updates a custom progress bar in the DOM

This gives true real-time feedback without requiring background job queues or Celery.

---

## Troubleshooting

### HTTP 402 — Credits depleted
Your HuggingFace free monthly credits are exhausted.
- **Option A:** Wait for the monthly reset
- **Option B:** Switch to DeepL (500,000 chars/month free)
- **Option C:** Upgrade to HuggingFace PRO ($9/month)

### HTTP 403 — Insufficient permissions
Your HuggingFace token does not have inference provider access.
- Delete the token and create a new one at [huggingface.co/settings/tokens](https://huggingface.co/settings/tokens)
- Enable **"Make calls to Inference Providers"** during creation

### HTTP 400 — Model not supported
The selected model is not supported by the `hf-inference` provider.
- This module uses `facebook/mbart-large-50-many-to-many-mmt` which is confirmed supported
- Ensure the URL in `ai_connector.py` is `https://router.huggingface.co/hf-inference/models`

### My token gets reset after module upgrade
This was a known issue in early versions. The `ir_config_parameter_data.xml` uses `noupdate="1"` for token records, so upgrades no longer overwrite saved tokens. If you still experience this, re-enter the token in Settings.

### Import into Odoo fails
1. Ensure the target language is activated: **Settings → Translations → Languages**
2. If the language is active but import still fails, use manual import:
   **Settings → Translations → Import Translation**

### .po file not parsing
Ensure the file is a valid Gettext `.po` file (not `.pot` or `.mo`). The file must be UTF-8 encoded.

---

## Changelog

### 17.0.2.0.0 (April 2026)
- Added professional dashboard with KPI cards and recent jobs table
- Added real-time progress bar with DB savepoint + HTTP polling architecture
- Added search view with 7 filters and 5 group-by options on history
- Added "View Translation History" button in wizard footer after completion
- Dashboard set as default view when clicking the app menu icon
- Version bumped, `web` added to dependencies

### 17.0.1.0.0 (April 2026)
- Initial release
- Hugging Face (mBART-50) and DeepL engine support
- Translation wizard with locale code auto-generation
- Translation history with chatter
- Direct Odoo import via `odoo.tools.translate.trans_load`
- Secure API key storage via `ir.config_parameter` with `noupdate="1"`
- Settings panel using Odoo 17 `app/block/setting` structure

---

## Support

| Channel | Details |
|---|---|
| Email | faridullahqaderi54@gmail.com |
| Phone | +93 788 707 479 |
| LinkedIn | [Faridullah Qaderi](https://www.linkedin.com/in/faridullah-qaderi-114405330) |
| Company | FOITECH - Digital Solutions |
| Country | Afghanistan |

---

## License

This module is released under the **GNU Lesser General Public License v3** (LGPL-3).
You are free to use, modify, and distribute it. Modified versions must also be released under LGPL-3.

See [https://www.gnu.org/licenses/lgpl-3.0.html](https://www.gnu.org/licenses/lgpl-3.0.html) for the full license text.
