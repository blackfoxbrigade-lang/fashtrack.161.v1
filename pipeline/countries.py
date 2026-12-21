"""Country gazetteer: finds countries mentioned in text. ISO3 codes match the map's borders."""
import re

# ISO3|Name|aliases (demonyms, capitals). Short aliases (<=3 chars) match case-sensitively.
RAW = """AFG|Afghanistan|Afghan;Kabul
ALB|Albania|Albanian;Tirana
DZA|Algeria|Algerian;Algiers
AGO|Angola|Angolan;Luanda
ARG|Argentina|Argentine;Argentinian;Buenos Aires
ARM|Armenia|Armenian;Yerevan
AUS|Australia|Australian;Canberra
AUT|Austria|Austrian
AZE|Azerbaijan|Azerbaijani;Baku
BHS|Bahamas|Bahamian
BHR|Bahrain|Bahraini
BGD|Bangladesh|Bangladeshi;Dhaka
BLR|Belarus|Belarusian;Minsk
BEL|Belgium|Belgian
BLZ|Belize
BEN|Benin|Beninese
BTN|Bhutan
BOL|Bolivia|Bolivian;La Paz
BIH|Bosnia and Herzegovina|Bosnia;Bosnian;Sarajevo
BWA|Botswana|Gaborone
BRA|Brazil|Brazilian;Brasilia;Brasília
BRN|Brunei
BGR|Bulgaria|Bulgarian
BFA|Burkina Faso|Burkinabe;Ouagadougou
BDI|Burundi|Burundian
KHM|Cambodia|Cambodian;Phnom Penh
CMR|Cameroon|Cameroonian;Yaounde
CAN|Canada|Canadian;Ottawa
CPV|Cape Verde|Cabo Verde
CAF|Central African Republic
TCD|Chad|Chadian
CHL|Chile|Chilean
CHN|China|Chinese;Beijing;PRC
COL|Colombia|Colombian;Bogota;Bogotá
COM|Comoros
COG|Republic of the Congo|Congo-Brazzaville;Brazzaville
COD|Democratic Republic of the Congo|DR Congo;DRC;Congolese;Kinshasa
CRI|Costa Rica|Costa Rican
CIV|Ivory Coast|Côte d'Ivoire;Cote d'Ivoire;Ivorian;Abidjan
HRV|Croatia|Croatian;Zagreb
CUB|Cuba|Cuban;Havana
CYP|Cyprus|Cypriot;Nicosia
CZE|Czech Republic|Czechia;Czech;Prague
DNK|Denmark|Danish;Copenhagen
DJI|Djibouti
DOM|Dominican Republic
ECU|Ecuador|Ecuadorian;Quito
EGY|Egypt|Egyptian;Cairo
SLV|El Salvador|Salvadoran;San Salvador
GNQ|Equatorial Guinea
ERI|Eritrea|Eritrean;Asmara
EST|Estonia|Estonian;Tallinn
SWZ|Eswatini|Swaziland
ETH|Ethiopia|Ethiopian;Addis Ababa
FJI|Fiji|Fijian
FIN|Finland|Finnish;Helsinki
FRA|France|French;Paris
GAB|Gabon|Gabonese
GMB|Gambia|Gambian
GEO|Georgia|Georgian;Tbilisi
DEU|Germany|German;Berlin
GHA|Ghana|Ghanaian;Accra
GRC|Greece|Greek;Athens
GRL|Greenland
GTM|Guatemala|Guatemalan
GIN|Guinea|Guinean;Conakry
GNB|Guinea-Bissau
GUY|Guyana|Guyanese
HTI|Haiti|Haitian;Port-au-Prince
HND|Honduras|Honduran;Tegucigalpa
HKG|Hong Kong
HUN|Hungary|Hungarian;Budapest
ISL|Iceland|Icelandic;Reykjavik
IND|India|Indian;New Delhi
IDN|Indonesia|Indonesian;Jakarta
IRN|Iran|Iranian;Tehran
IRQ|Iraq|Iraqi;Baghdad
IRL|Ireland|Irish;Dublin
ISR|Israel|Israeli
ITA|Italy|Italian;Rome
JAM|Jamaica|Jamaican
JPN|Japan|Japanese;Tokyo
JOR|Jordan|Jordanian;Amman
KAZ|Kazakhstan|Kazakh;Astana
KEN|Kenya|Kenyan;Nairobi
KOS|Kosovo|Kosovar;Pristina
KWT|Kuwait|Kuwaiti
KGZ|Kyrgyzstan|Kyrgyz;Bishkek
LAO|Laos|Laotian
LVA|Latvia|Latvian;Riga
LBN|Lebanon|Lebanese;Beirut
LSO|Lesotho
LBR|Liberia|Liberian;Monrovia
LBY|Libya|Libyan;Tripoli
LTU|Lithuania|Lithuanian;Vilnius
LUX|Luxembourg
MDG|Madagascar|Malagasy
MWI|Malawi|Malawian;Lilongwe
MYS|Malaysia|Malaysian;Kuala Lumpur
MDV|Maldives|Maldivian
MLI|Mali|Malian;Bamako
MLT|Malta|Maltese
MRT|Mauritania|Mauritanian
MUS|Mauritius
MEX|Mexico|Mexican;Mexico City
MDA|Moldova|Moldovan;Chisinau
MNG|Mongolia|Mongolian;Ulaanbaatar
MNE|Montenegro|Montenegrin
MAR|Morocco|Moroccan;Rabat
MOZ|Mozambique|Mozambican;Maputo
MMR|Myanmar|Burma;Burmese;Naypyidaw
NAM|Namibia|Namibian;Windhoek
NPL|Nepal|Nepali;Nepalese;Kathmandu
NLD|Netherlands|Dutch;Amsterdam;Holland
NZL|New Zealand|Kiwi
NIC|Nicaragua|Nicaraguan;Managua
NER|Niger|Nigerien;Niamey
NGA|Nigeria|Nigerian;Abuja;Lagos
PRK|North Korea|North Korean;Pyongyang
MKD|North Macedonia|Macedonian;Skopje
NOR|Norway|Norwegian;Oslo
OMN|Oman|Omani;Muscat
PAK|Pakistan|Pakistani;Islamabad
PSE|Palestine|Palestinian;Gaza;West Bank;Ramallah
PAN|Panama|Panamanian
PNG|Papua New Guinea
PRY|Paraguay|Paraguayan;Asuncion
PER|Peru|Peruvian;Lima
PHL|Philippines|Philippine;Filipino;Manila
POL|Poland|Polish;Warsaw
PRT|Portugal|Portuguese;Lisbon
QAT|Qatar|Qatari;Doha
ROU|Romania|Romanian;Bucharest
RUS|Russia|Russian;Moscow;Kremlin
RWA|Rwanda|Rwandan;Kigali
SAU|Saudi Arabia|Saudi;Riyadh
SEN|Senegal|Senegalese;Dakar
SRB|Serbia|Serbian;Belgrade
SLE|Sierra Leone
SGP|Singapore|Singaporean
SVK|Slovakia|Slovak;Bratislava
SVN|Slovenia|Slovenian;Ljubljana
SOM|Somalia|Somali;Mogadishu
ZAF|South Africa|South African;Pretoria;Johannesburg
KOR|South Korea|South Korean;Seoul
SSD|South Sudan|South Sudanese;Juba
ESP|Spain|Spanish;Madrid
LKA|Sri Lanka|Sri Lankan;Colombo
SDN|Sudan|Sudanese;Khartoum
SUR|Suriname
SWE|Sweden|Swedish;Stockholm
CHE|Switzerland|Swiss
SYR|Syria|Syrian;Damascus
TWN|Taiwan|Taiwanese;Taipei
TJK|Tajikistan|Tajik;Dushanbe
TZA|Tanzania|Tanzanian;Dodoma
THA|Thailand|Thai;Bangkok
TLS|East Timor|Timor-Leste
TGO|Togo|Togolese;Lome
TTO|Trinidad and Tobago
TUN|Tunisia|Tunisian;Tunis
TUR|Turkey|Türkiye;Turkiye;Turkish;Ankara
TKM|Turkmenistan|Turkmen
UGA|Uganda|Ugandan;Kampala
UKR|Ukraine|Ukrainian;Kyiv;Kiev
ARE|United Arab Emirates|UAE;Emirati;Abu Dhabi;Dubai
GBR|United Kingdom|UK;Britain;British;Scotland;Scottish;Welsh
USA|United States|US;USA;U.S.;America;American;Americans
URY|Uruguay|Uruguayan;Montevideo
UZB|Uzbekistan|Uzbek;Tashkent
VEN|Venezuela|Venezuelan;Caracas
VNM|Vietnam|Vietnamese;Hanoi
YEM|Yemen|Yemeni;Sanaa
ZMB|Zambia|Zambian;Lusaka
ZWE|Zimbabwe|Zimbabwean;Harare
ESH|Western Sahara|Sahrawi"""

NAMES = {}      # iso3 -> display name
_TERMS = {}     # term -> iso3
for _line in RAW.splitlines():
    _p = _line.split("|")
    NAMES[_p[0]] = _p[1]
    for _t in [_p[1]] + (_p[2].split(";") if len(_p) > 2 else []):
        _TERMS[_t] = _p[0]

ISO3 = set(NAMES)
# Display names only (1.15.1): small states, territories and historical states that appear in the expert baseline or
# in bloc and registration records. Not added to headline matching, so classification is unchanged.
DISPLAY_ONLY = {
    "ABW": "Aruba", "AIA": "Anguilla", "ALA": "Åland Islands", "AND": "Andorra", "ASM": "American Samoa",
    "ATF": "French Southern Territories", "ATG": "Antigua and Barbuda", "BES": "Caribbean Netherlands", "BLM": "Saint Barthélemy",
    "BMU": "Bermuda", "BRB": "Barbados", "BVT": "Bouvet Island", "CCK": "Cocos (Keeling) Islands", "COK": "Cook Islands",
    "CSK": "Czechoslovakia (former)", "CUW": "Curaçao", "CXR": "Christmas Island", "CYM": "Cayman Islands", "DMA": "Dominica",
    "FLK": "Falkland Islands", "FRO": "Faroe Islands", "FSM": "Micronesia", "GGY": "Guernsey", "GIB": "Gibraltar",
    "GLP": "Guadeloupe", "GRD": "Grenada", "GUF": "French Guiana", "GUM": "Guam", "HMD": "Heard Island and McDonald Islands",
    "IMN": "Isle of Man", "IOT": "British Indian Ocean Territory", "JEY": "Jersey", "KIR": "Kiribati", "KNA": "Saint Kitts and Nevis",
    "LCA": "Saint Lucia", "LIE": "Liechtenstein", "MAC": "Macao", "MAF": "Saint Martin (French part)", "MCO": "Monaco",
    "MHL": "Marshall Islands", "MNP": "Northern Mariana Islands", "MSR": "Montserrat", "MTQ": "Martinique", "MYT": "Mayotte",
    "NCL": "New Caledonia", "NFK": "Norfolk Island", "NIU": "Niue", "NRU": "Nauru", "PCN": "Pitcairn Islands", "PLW": "Palau",
    "PRI": "Puerto Rico", "PYF": "French Polynesia", "REU": "Réunion", "SCG": "Serbia and Montenegro (former)",
    "SGS": "South Georgia and the South Sandwich Islands", "SHN": "Saint Helena", "SJM": "Svalbard and Jan Mayen",
    "SLB": "Solomon Islands", "SMR": "San Marino", "SPM": "Saint Pierre and Miquelon", "STP": "São Tomé and Príncipe",
    "SUN": "Soviet Union (former)", "SXM": "Sint Maarten", "SYC": "Seychelles", "TCA": "Turks and Caicos Islands",
    "TKL": "Tokelau", "TON": "Tonga", "TUV": "Tuvalu", "UMI": "United States Minor Outlying Islands", "VAT": "Vatican City (Holy See)",
    "VCT": "Saint Vincent and the Grenadines", "VGB": "British Virgin Islands", "VIR": "United States Virgin Islands",
    "VUT": "Vanuatu", "WLF": "Wallis and Futuna", "WSM": "Samoa", "YUG": "Yugoslavia (former)", "DDR": "East Germany (former)",
}
for _k, _v in DISPLAY_ONLY.items():
    NAMES.setdefault(_k, _v)
_US_HINT = re.compile(r"Atlanta|Savannah|Peach State|Fulton County|Republican|Democrat|Senate|Trump|Biden|U\.S\.|\bUS\b|[Gg]overnor|Kemp|Raffensperger|state legislature|General Assembly")


def _rx(terms, flags=0):
    if not terms:
        return None
    terms = sorted(terms, key=len, reverse=True)
    return re.compile(r"(?<![\w])(?:" + "|".join(re.escape(t) for t in terms) + r")(?![\w])", flags)


_short = [t for t in _TERMS if len(t) <= 3 or t in ("U.S.",)]
_long = [t for t in _TERMS if t not in _short]
_RX_CS = _rx(_short)
_RX_CI = _rx(_long, re.I)
_LOWER = {t.lower(): c for t, c in _TERMS.items()}


def find_countries(text):
    """Return ISO3 codes mentioned in text, ordered by first appearance."""
    hits = []
    for rx, cs in ((_RX_CI, False), (_RX_CS, True)):
        if rx is None:
            continue
        for m in rx.finditer(text):
            s = m.group(0)
            code = _TERMS.get(s) if cs else _LOWER.get(s.lower())
            if code == "GEO" and s.lower() == "georgia" and _US_HINT.search(text):
                code = "USA"          # the US state, not the country
            hits.append((m.start(), code))
    hits.sort()
    out = []
    for _, c in hits:
        if c and c not in out:
            out.append(c)
    return out


# "Chinese immigrant killed in New York" is about New York, not China. A country term directly followed by a
# person noun describes someone's nationality; such a country yields to any other place named in the headline.
_PERSON = re.compile(r"\s*(?:-?Americans?|immigrants?|nationals?|citizens?|man|woman|men|women|boy|girl|students?|workers?|tourists?|"
                     r"engineers?|businessm[ae]n|journalists?|reporters?|lawyers?|writers?|nurses?|doctors?|teen(?:ager)?s?|couple|family|families|migrants?|expats?|"
                     r"descent|origin|-born|-origin|refugees?|asylum[- ]seekers?|diaspora|communit(?:y|ies)|prisoners?|detainees?|deportees?|"
                     r"pilgrims?|fishermen|seafarers?|sailors?|hostages?|captives?|evacuees?|returnees?|exiles?|dissidents? abroad)\b", re.I)

# Institutions that name the acting government without naming its country ("Rubio orders deportation of Somali
# refugees" is a US action). Used only to decide between a nationality and the actor: never adds a country alone.
ACTORS = [(re.compile(p), c) for p, c in [
    (r"\b(?:White House|State Department|Department of Homeland Security|DHS|ICE|Pentagon|US Congress|Capitol Hill|"
     r"FBI|Justice Department)\b", "USA"),
    (r"\b(?:Home Office|Downing Street|Whitehall|Westminster)\b", "GBR"),
    (r"\b(?:Kremlin|State Duma|Rosgvardia|FSB)\b", "RUS"),
    (r"\b(?:Knesset|IDF|Shin Bet)\b", "ISR"),
    (r"\b(?:Bundestag|Bundesrat|Verfassungsschutz)\b", "DEU"),
    (r"\b(?:[ÉE]lys[ée]e|Assembl[ée]e nationale)\b", "FRA"),
    (r"\b(?:Lok Sabha|Rajya Sabha)\b", "IND"),
    (r"\b(?:Ottawa|RCMP|House of Commons of Canada)\b", "CAN"),
]]


# office-holders' names (pipeline/leaders.py, from Wikidata, refreshed daily); institutions above never change hands
_LEADERS = []


def set_leaders(people):
    """Use these office-holders (leaders.refresh()["people"]) for attribution from now on; returns how many matchable."""
    from .leaders import patterns
    _LEADERS[:] = patterns(people, lambda s: bool(find_countries(s)))
    return len(_LEADERS)


def actor_countries(text):
    """Governments identified as acting in a headline by their institutions or their current office-holders."""
    from .leaders import MASK
    named = MASK.sub(" ", text) if _LEADERS else text
    return list(dict.fromkeys([c for rx, c in ACTORS if rx.search(text)] + [c for rx, c in _LEADERS if rx.search(named)]))


def nationality_only(text, code):
    """True if every mention of `code` in text is a nationality adjective for a person."""
    seen = False
    for rx, cs in ((_RX_CI, False), (_RX_CS, True)):
        if rx is None:
            continue
        for m in rx.finditer(text):
            c = _TERMS.get(m.group(0)) if cs else _LOWER.get(m.group(0).lower())
            if c != code:
                continue
            seen = True
            if not _PERSON.match(text, m.end()):
                return False
    return seen
