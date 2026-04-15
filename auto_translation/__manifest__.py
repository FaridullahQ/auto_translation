{
    # ── Identity ──────────────────────────────────────────────────────────────
    'name':    'Auto Translation',
    'version': '17.0.2.0.0',
    'category': 'Localization',

    # ── Short description (shown on App Store card) ───────────────────────────
    'summary': (
        'Translate Odoo .po localization files automatically using '
        'Hugging Face or DeepL AI — supports 50+ languages.'
    ),

    # ── Long description ──────────────────────────────────────────────────────
    'description': """
Auto Translation for Odoo 17
=============================

Compatible with Odoo 17 Community and Enterprise editions.

Automatically translate Odoo ``.po`` localization files into any supported
language using free or paid AI translation engines.

Engines
-------
* **Hugging Face** — Free, uses ``facebook/mbart-large-50-many-to-many-mmt``
  (50 languages). Requires a free Hugging Face API token.
* **DeepL** — High quality, requires a DeepL API key (free or pro tier).

Features
--------
* Professional dashboard with KPI cards and recent job history
* Upload any Odoo ``.po`` file and translate all strings in one click
* Real-time progress bar during translation
* Dynamic language and country selection from Odoo built-in models
* Auto-generates standard Odoo locale codes (e.g. ``fa_IR``, ``tr_TR``)
* Preserves HTML and XML markup inside translation strings
* Import the translated file directly into Odoo translation system
* Full translation history with search, filters, and group by
* Audit trail with chatter on every translation job
* API keys stored securely in Odoo system parameters

Screenshots
-----------
* Dashboard overview with KPI metrics
* Translation wizard with progress bar
* Translation history with search and filters
* Settings panel for API configuration

Support
-------
Email:   faridullahqaderi54@gmail.com
Phone:   +93 788 707 479
Country: Afghanistan
    """,

    # ── Author / publisher ────────────────────────────────────────────────────
    'author':     'Faridullah Qaderi & Hameed Masjedi',
    'website':    'https://www.linkedin.com/in/faridullah-qaderi-114405330',
    'maintainer': 'FOITECH - Digital Solutions',

    # ── Support contact ───────────────────────────────────────────────────────
    'support': 'faridullahqaderi54@gmail.com',

    # ── Licensing & pricing ───────────────────────────────────────────────────
    'license':  'LGPL-3',
    'price':    0.00,
    'currency': 'EUR',

    # ── Odoo App Store metadata ───────────────────────────────────────────────
    'installable':   True,
    'application':   True,
    'auto_install':  False,

    # ── Dependencies ─────────────────────────────────────────────────────────
    'depends': ['base', 'mail', 'web'],
    'external_dependencies': {
        'python': ['polib', 'requests'],
    },

    # ── Data files ────────────────────────────────────────────────────────────
    'data': [
        'security/ir.model.access.csv',
        'data/ir_config_parameter_data.xml',
        'views/res_config_settings_views.xml',
        'views/dashboard_views.xml',
        'views/translation_wizard_views.xml',
        'views/auto_translation_history_views.xml',
        'views/menu_views.xml',
    ],
    'demo': [],

    # ── Assets ────────────────────────────────────────────────────────────────
    'assets': {
        'web.assets_backend': [
            'auto_translation/static/src/css/translation.css',
            'auto_translation/static/src/js/dashboard.xml',
            'auto_translation/static/src/js/dashboard.js',
            'auto_translation/static/src/js/progress_poll.js',
        ],
    },

    # ── App Store images ──────────────────────────────────────────────────────
    'images': ['static/description/banner.png'],
}
