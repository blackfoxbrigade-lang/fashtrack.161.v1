# Non-English stories

**Status: collecting and classifying French, Spanish, Portuguese, German, Arabic, Russian, Turkish, Persian and Chinese; scoring is gated per language.**

* **Sources:** 17 feeds verified by the automated probe on 19 Dec 2026 (Le Monde, RFI Afrique, Radio-Canada, Jeune
  Afrique, France 24 Afrique, BBC Mundo, El País América, Confidencial, La Silla Vacía, BBC News Brasil, Agência
  Pública, Folha, DW Deutsch, tagesschau, BBC Arabic, France 24 Arabic, DW Arabic), plus 14 added the same day: Meduza, BBC Russian, DW Russian, Mediazona, Novaya Gazeta Europe, BBC Türkçe, DW Türkçe, Medyascope, Bianet, BBC Persian, DW Persian, BBC Chinese, DW Chinese and RFI Chinese. Each feed records its language.
* **Countries:** names in each language from the Debian iso-codes translations (via pycountry, LGPL data) plus common
  short forms (`config/country_names_i18n.json`), matched without accents and case (Russian names by stem, so inflected forms such as "в Белоруссии" match; Chinese names without word boundaries); else the outlet's home country.
* **Classification:** English rules never run on other languages. A headline that names a country and uses political
  vocabulary in its language (a prefilter only) goes to a multilingual zero-shot model
  (`MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7`, MIT, CPU) with its own time budget (150 s, 250
  headlines per run) and threshold (0.97). Because the English filters for ordinary crime, accidents and wars between states do not apply
  to other languages, the multilingual model also scores a veto statement ("ordinary crime, corruption, an accident,
  sport, business, or fighting between countries") and a story is dropped when the veto is at least as likely as the
  best political category. Added after the first live run kept stories such as a US murder sentence and drone strikes
  on ships; stories kept before the veto are judged again. Kept stories show their language and "machine-classified" on the news page.
* **Scoring gate (automated, no human labels):** a language's stories change scores only once, over 30 days, at least
  40 kept stories exist and at least 50 % of them have an English-language story on the same country and indicator
  within 3 days (`pipeline/languages.py`, published in `data/languages.json`). This is a proxy for precision: false
  positives rarely have an English counterpart. It favours events English media also covers and is used only to
  decide when to start scoring a language. Enabling a language changes the methodology fingerprint, so trends never
  compare scores made with and without it.
* **Not done:** accuracy per language is not measured; there is no machine translation (headlines stay in their
  original language); interface text is English only.
