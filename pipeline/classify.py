"""Classifies headlines into observable-action indicators. Rules by default; optional Claude refinement.
Ideology mentions are descriptive tags only and never affect scores.

Design: a headline is relevant when an *actor/target* term sits near an *action* term (proximity match),
or when it contains an unambiguous phrase. Hazard (floods, disease) and inter-state combat headlines are
filtered out. Rules are crude by nature: measure them with scripts/evaluate.py before changing them."""
import json
import os
import re

from .countries import ISO3, actor_countries, find_countries, nationality_only
from .util import domain, http_post, log, sha

TYPES = ["violence", "press", "courts", "elections", "minorities"]


def P(*p):
    return re.compile("|".join(p), re.I)


def near(a, b, gap=8):
    """Regex: a term from `a` within `gap` words of a term from `b`, in either order."""
    w = r"(?:\W+\w+){0,%d}?\W+" % gap
    return re.compile(r"(?:\b(?:%s)\b%s\b(?:%s)\b)|(?:\b(?:%s)\b%s\b(?:%s)\b)" % (a, w, b, b, w, a), re.I)


NEG = P(r"\b(football|soccer|cricket|rugby|tennis|olympic\w*|box office|album|concert|celebrity|recipe|fashion|premier league)\b",
        # lifestyle and entertainment (1.15.1): "a new pixie cut that broke the internet" is not about connectivity
        r"\b(pixie cut|hair ?cut|hairstyle|makeover|red carpet|swimsuit|bikini|outfit|skincare|horoscope|dating show|reality (?:tv|show)|"
        r"broke the internet|went viral|goes viral)\b")
HAZARD = P(r"\b(rains?|rainfall|monsoon|flood\w*|earthquake\w*|wildfire\w*|hurricane\w*|typhoon\w*|cyclone\w*|storm\w*|drought\w*|outbreak\w*|pandemic|covid\w*|ebola|cholera|landslide\w*|tsunami\w*|heat ?wave|blizzard\w*|volcan\w*|measles|dengue)\b")
CONFLICT = P(r"airstrikes?", r"missiles?", r"shelling", r"drone strikes?", r"\boffensive\b", r"front ?lines?", r"ceasefire", r"artillery", r"troops advance")
CIVIC = P(r"protesters?", r"demonstrators?", r"opposition", r"activists?", r"journalists?", r"dissidents?", r"critics?")

PRESS_S = r"journalists?|reporters?|editors?|writers?|authors?|poets?|novelists?|filmmakers?|film students?|artists?|musicians?|rappers?|academics?|scholars?|theat(?:er|re) directors?|media owners?|publishers?|bloggers?|commentators?|youtubers?|vloggers?|podcasters?|influencers?|correspondents?|newspapers?|newsrooms?|broadcasters?|media outlets?|news (?:sites?|agency|agencies|outlets?|websites?)|tv (?:stations?|channels?)|radio stations?|television stations?|publishers?"
PRESS_A = r"most dangerous|booked|case (?:filed|lodged|registered)|missing|disappear\w*|face\w* (?:prison|jail|charges)|prison|take(?:n)? (?:down|off air)|off air|takedown|arrest\w*|detain\w*|jail\w*|imprison\w*|abduct\w*|expel\w*|deport\w*|charged|sentenc\w*|attack\w*|assault\w*|beaten|harass\w*|threat\w*|silenc\w*|gag\w*|ban\w*|suspend\w*|block\w*|raid\w*|clos(?:e|es|ed|ure)|shut\w*|censor\w*|seiz\w*|revok\w*|stripp\w*|spyware|loses? (?:its |their )?licen[cs]e|licen[cs]e (?:revoked|suspended|withdrawn|stripped)|label\w* (?:a )?foreign agents?"
CT_S = r"judges?|top court|courts?|judiciary|judicial|prosecutors?|constitutional court|supreme court"
CT_A = r"sack\w*|dissolv\w*|dismiss\w*|purg\w*|pack(?:s|ed|ing)?|def(?:y|ies|ied|ying)|ignor\w*|curb\w*|strip\w*|abolish\w*|undermin\w*|captur\w*|fired|impeach\w*|loyalists?|forced (?:in)?to (?:early )?retire\w*|forced out|early retirement"
EL_S = r"elections?|primaries|votes?|voters?|voting|ballots?|referendum|candidates?|electoral|presidential race|poll observers?|polling stations?|tallies|vote counts?|results"
EL_A = r"suspend\w*|remov\w*|struck off|strike off|exclud\w*|called off|scrapp\w*|alter\w*|falsif\w*|doctor\w*|postpon\w*|cancel\w*|delay\w*|rigg\w*|fraud\w*|disqualif\w*|barred|annul\w*|boycott\w*|suppress\w*|manipulat\w*|irregularit\w*|stolen|stole|marred|disputed|tamper\w*|stuff\w*|intimidat\w*|sham|illegitimate"
VI_S = r"protest\w*|demonstrat\w*|crowds?|organi[sz]ers?|activists?|opposition|dissidents?|critics?|candidates?|politicians?|lawmakers?|marchers?|march|student (?:protesters?|activists?|leaders?|demonstrators?|movement)|rally"
VI_A = r"batons?|injured|killed|killing|kills?|gunfire|shot|shoot\w*|fired on|open(?:ed)? fire|beat(?:s|ing|en)?|dead|massacre\w*|tortur\w*|abduct\w*|disappear\w*|attacked|stabb\w*|gunmen|clubb\w*|tear ?gas|live (?:ammunition|rounds)|rubber bullets|crack\w* down|crackdown|plainclothes|assassinat\w*|blast|bomb\w*"
MI_S = r"minorit\w+|ethnic|religious|migrants?|refugees?|immigrants?|asylum[- ]seekers?|muslims?|jews|jewish|christians?|hindus?|sikhs?|buddhists?|lgbt\w*|gay|queer|transgender|roma|rohingya|uyghurs?|kurd\w*|baha'?is?|indigenous|foreigners|churches|church|mosques?|temples?|synagogues?|villages|communities"
MI_A = r"set on fire|torched|arson|driven (?:from|out)|flee\w*|fled|displac\w*|cancel\w*|revok\w*|forcibly relocat\w*|scapegoat\w*|arrest\w*|demolish\w*|barred|attack\w*|target\w*|persecut\w*|expel\w*|deport\w*|ban\w*|discriminat\w*|violence|pogrom|crackdown|raid\w*|forced|detain\w*|massacr\w*|harass\w*|evict\w*|torture\w*|beaten|killed|stripp\w*|riot\w*|razed|burn\w*|vandal\w*|tortured"

LEX = {
    "violence": {
        "strict": P(r"crimes against humanity", r"unlawful force", r"excessive force",
                    r"assassinat\w*", r"death squad\w*", r"extrajudicial", r"(?:enforced|forced) disappearance\w*", r"political violence",
                    r"paramilitar\w*", r"militia\w*", r"mob (?:attack|violence)\w*", r"lynch\w*",
                    r"security forces (?:open|fired|shot|killed)\w*", r"police (?:open|fired)\w* (?:fire|on)", r"live ammunition", r"tear ?gas", r"rubber bullets",
                    r"(?:bomb|blast|explosion|grenade) (?:at|during|near|hits?) (?:a |an |the )?(?:party |political |election |opposition )?(?:rally|meeting|office|campaign)"),
        "near": [near(VI_S, VI_A),
                 near(r"police|security forces|riot police|troops", r"protesters?|demonstrators?|marchers?|crowds?"),
                 near(r"crackdown", r"dead|killed|deaths"),
                 near(r"protests?|rally|rallies|demonstrations?|marches", r"turn\w* violent|turned deadly|turn\w* deadly")],
    },
    "press": {
        "strict": P(r"press freedom", r"media freedom", r"freedom of the press", r"internet (?:shutdown|blackout|restrictions?)",
                    r"(?:cuts?|cutting|cut) (?:off )?(?:the |all )?(?:internet|mobile data|mobile internet|connectivity|phone lines)(?! (?:subsid\w*|prices?|tax\w*|costs?|bills?|fees?|tariffs?|rates?|spending|budget))",
                    r"internet (?:access |service |connections? )?(?:was |is |were |has been |have been )?cut",
                    r"censorship", r"foreign agents? law", r"media law", r"spyware"),
        "near": [near(PRESS_S, PRESS_A), near(PRESS_S, r"foreign agents?"),
                 near(r"twitter|facebook|telegram|whatsapp|youtube|tiktok|social media|internet|websites?|accounts?", r"block\w*|ban\w*|shut\w*|throttl\w*"),
                 near(r"internet|mobile data|connectivity|mobile networks?", r"cut off|cuts? (?:to|access|internet|mobile)|cutting|shut\w*|restrict\w*|disrupt\w*|blackout"),
                 near(r"documentar\w*|films?|books?|plays?|songs?|novels?|exhibitions?", r"ban\w*|censor\w*|jailed|sentenc\w*|pulled|withdrawn"),
                 near(r"facial recognition|surveillance", r"protest\w*|activists?|journalists?|opposition|dissidents?")],
    },
    "courts": {
        "strict": P(r"political prisoners?", r"prisoners? of conscience", r"arbitrary (?:arrests?|detentions?)", r"subversion charges?",
                    r"restrictions on (?:civil |personal |basic )?(?:freedoms|liberties)", r"repression without borders", r"transnational repression",
                    r"term[- ]limits?", r"\bcoup\b", r"power grab", r"\bjunta\b", r"martial law", r"rule by decree", r"rule without (?:parliament|congress|the legislature)",
                    r"emergency (?:decree|powers|rule)", r"state of emergency", r"curfew", r"dissolv\w* (?:the )?(?:parliament|legislature|national assembly|congress)",
                    r"(?:parliament|congress|legislature|national assembly) (?:was |is |has been )?(?:suspended|dissolved|shut down)",
                    r"suspend\w* (?:the )?(?:parliament|constitution)", r"prorogu\w+", r"judicial independence", r"rule of law",
                    r"democratic backsliding", r"authoritarian (?:drift|turn|creep|slide|rule)", r"seiz\w* power", r"president for life",
                    r"(?:third|fourth) (?:term|mandate)", r"term extension", r"seek\w* (?:a )?(?:another|new) term",
                    r"extend\w* (?:the |his |her |their )?(?:presidential )?(?:term|transition|rule)",
                    # freedom of assembly (1.18.0): bans on protests, marches and gatherings, never a protest that demands a ban
                    r"(?:ban\w*|outlaw\w*|prohibit\w*|forbid\w*|criminali[sz]\w*) (?:all |the |a |an |any |street |public |planned |anti-government |"
                    r"opposition |weekend |further |future )*(?:protests?|demonstrations?|rall(?:y|ies)|marches|gatherings|sit-ins?)",
                    r"(?:protests?|demonstrations?|rall(?:y|ies)|marches|gatherings|sit-ins?) (?:were |was |are |is |have been |has been |to be )?"
                    r"(?:banned|outlawed|prohibited|forbidden|criminali[sz]ed)",
                    r"(?:protest|demonstration|rally|march|assembly) bans?", r"bans? on (?:all |street |public )?(?:protests?|demonstrations?|rallies|marches|gatherings)",
                    r"(?:curb\w*|restrict\w*|limit\w*|crack\w* down on|clamp\w* down on) (?:the )?(?:right to protest|freedom of assembly|right to assemble)"),
        "near": [near(CT_S, CT_A),
                 near(r"military|army|soldiers|officers|troops|generals?", r"takeover|take(?:s|n)? (?:over|power|control)|taken power|overthrow\w*|seiz\w* (?:power|control)|ousted? (?:the )?(?:president|government|prime minister)"),
                 near(r"judges?", r"remov\w*|sack\w*|ousted"),
                 near(r"judges?|justices?|prosecutors?", r"arrest\w*|detain\w*|jail\w*|imprison\w*|threat\w*"),
                 near(r"refus\w*|reject\w*|disregard\w*|def(?:y|ies|ied|ying)|ignor\w*", r"court (?:order|ruling|decision|verdict)|ruling|judges?|supreme court|top court|verdict"),
                 near(r"refus\w*|fail\w* to", r"obey|comply|respect|implement"),
                 near(r"prosecutors?", r"ordered to drop|drop (?:the )?cases?|dropped charges"),
                 near(r"constitution", r"hollow\w*|gutted|rewritten|eroded|undermin\w*"),
                 near(r"activists?|dissidents?|protesters?|critics?|government critics|opponents?|human rights defenders?|rights defenders?|relatives of (?:slain |jailed )?(?:protesters|activists|dissidents)",
                      r"arrest\w*|detain\w*|jail\w*|imprison\w*|sentenc\w*|deport\w*|barred|prosecut\w*|charged")],
    },
    "elections": {
        "strict": P(r"political vendetta", r"politically motivated (?:charges|case|cases|arrests?|prosecutions?|raids?)",
                    r"witch[- ]hunt against (?:the )?opposition", r"voter suppression", r"gerrymander\w*", r"ballot stuffing", r"vote rigging", r"poll rigging", r"election(?:s)? fraud", r"electoral fraud",
                    r"(?:barred|banned|disqualified) from (?:running|standing|contesting)", r"election (?:was |is |has been )?(?:stolen|rigged)"),
        "near": [near(EL_S, EL_A),
                 near(r"opposition (?:leader|candidate|figure)s?|(?:main |jailed |chief )?(?:rival|challenger|opponent)s? (?:of|to) (?:the )?(?:president|prime minister|government)|\w+ rivals?", r"arrest\w*|jail\w*|detain\w*|sentenc\w*|barred|disqualif\w*|prosecut\w*"),
                 near(r"observers?", r"expel\w*|barred|denied|blocked|refused"),
                 near(r"raid\w*", r"opposition (?:leaders?|figures?|party|parties|offices?)|party (?:leaders?|offices?|headquarters)"),
                 near(r"opposition|party|parties|candidates?", r"denied registration|refused registration|deregister\w*|outlaw\w*")],
    },
    "minorities": {
        "strict": P(r"ethnic cleansing", r"genocide", r"pogrom\w*", r"persecut\w+", r"hate crimes?", r"anti-?semit\w+", r"islamophob\w+", r"xenophob\w+",
                    r"anti-?immigrant", r"anti-?muslim", r"anti-?lgbt\w*", r"homophob\w+", r"transphob\w+", r"racist (?:attack|violence|abuse)",
                    r"citizenship (?:stripped|revoked)", r"strips? citizenship", r"mass deportation\w*", r"discriminatory (?:law|bill|policy)",
                    r"immigration crackdown", r"(?:temporary protected status|deportation protection) (?:for|ended|ending|revoked|terminated)",
                    r"(?:end\w*|revok\w*|terminat\w*|strip\w*) (?:temporary protected status|deportation protection)",
                    r"criminali[sz]\w* (?:same-sex|homosexual\w*|gay)",
                    r"(?:ban\w*|outlaw\w*|prohibit\w*|forbid\w*) (?:the |a |an |this year's |budapest |istanbul )?(?:pride|lgbt\w*|lgbtq\w*) (?:march|parade|event|festival|gathering)s?",
                    r"(?:pride|lgbt\w*) (?:march|parade|event|festival)s? (?:were |was |are |is |have been |has been )?(?:banned|outlawed|prohibited|forbidden)", r"same-sex (?:relations|marriage|acts?|relationships?) (?:criminali[sz]ed|outlawed|banned)"),
        "near": [near(MI_S, MI_A),
                 near(r"\bICE\b|immigration (?:agents?|officers?|enforcement)|federal agents|masked (?:armed )?agents", r"raid\w*|arrest\w*|detain\w*|crackdown|deport\w*"),
                 near(r"women|girls", r"banned from|ban on|barred from|(?:school|university|education|work|medical school) bans?|restrict\w*"),
                 near(r"headscarves?|hijabs?|burqas?|niqabs?|religious (?:dress|symbols?)|minarets?", r"ban\w*|bar(?:red|s)?|forbid\w*|restrict\w*")],
    },
}
EMERG = P(r"state of emergency", r"emergency (?:decree|powers|rule|measures)", r"curfew")
PRIORITY = ["press", "elections", "minorities", "courts", "violence"]

SEV3 = P(r"dozens", r"hundreds", r"thousands", r"\bmass\b", r"massacre", r"\bkilled\b", r"\bdead\b", r"death toll",
         r"martial law", r"\bcoup\b", r"genocide", r"cancel\w*", r"ethnic cleansing", r"suspend\w* (?:the )?constitution", r"indefinite\w*")
SEV2 = P(r"arrest\w*", r"detain\w*", r"jail\w*", r"\bban\w*", r"dismiss\w*", r"\bshut\w*", r"disqualif\w*", r"raid\w*",
         r"crackdown", r"purge\w*", r"decree", r"stripped", r"expel\w*", r"block\w*", r"sentenc\w*", r"barred", r"attack\w*", r"beaten")

IDEO = {
    "far-right": P(r"far[- ]right", r"extreme right", r"ultra-?nationalis\w+", r"white supremacis\w+", r"white nationalis\w+"),
    "far-left": P(r"far[- ]left", r"hard[- ]left", r"stalinis\w+", r"maoist\w*"),
    "populism": P(r"populis\w+"),
    "fascism": P(r"fascis\w+"),
    "nazism": P(r"neo-?nazi\w*", r"\bnazi\w*"),
    "christian-nationalism": P(r"christian nationalis\w+", r"christofascis\w+", r"dominionis\w+"),
    "techno-authoritarianism": P(r"techno-?fascis\w+", r"techno-?authoritarian\w*", r"social credit", r"surveillance state", r"digital authoritarian\w*"),
}


WEAK = P(r"journalists?", r"reporters?", r"opposition", r"protest\w*", r"activists?", r"dissidents?", r"judges?", r"election\w*", r"voters?",
         r"ballot", r"candidates?", r"minorit\w+", r"migrants?", r"refugees?", r"lawyers?", r"critics?", r"rights groups?", r"human rights",
         r"constitution\w*", r"detain\w*", r"arrest\w*", r"crackdown", r"junta", r"regime", r"\bban(?:s|ned)?\b")


def ideology_mentions(text):
    return [k for k, rx in IDEO.items() if rx.search(text)]


# A defendant asking a court to dismiss charges, or a case being dismissed, is ordinary criminal procedure.
CRIM = P(r"(?:motion|bid|request|move\w*|asks?|asked|seeks?|sought)\s+(?:\w+\s+){0,3}?(?:to\s+)?dismiss\w*\s+(?:\w+\s+){0,2}?(?:charges?|case|indictment|lawsuit|suit|complaint|appeal|petition)",
         r"(?:charges?|case|indictment|lawsuit|suit|complaint|appeal|petition)\s+(?:was |were |is |are |has been |have been )?dismissed",
         # a court or judge dismissing a case or challenge is ordinary judicial work, not an attack on the courts
         r"(?:courts?|judges?|tribunal)\s+(?:\w+\s+){0,2}?(?:dismiss\w*|throws? out|rejects?)\s+(?:\w+\s+){0,3}?(?:case|charges?|suit|lawsuit|appeal|petition|complaint|challenge)")


JUNTA = P(r"\bjuntas?\b", r"military (?:government|regime|rulers?)")


def rule_type(title):
    scores, strict_hits = {}, {}
    for t, d in LEX.items():
        tt = CRIM.sub(" ", title) if t == "courts" else title
        sh = len(d["strict"].findall(tt))
        n = 2 * sh + sum(1 for rx in d["near"] if rx.search(tt))
        if n:
            scores[t], strict_hits[t] = n, sh
    if HAZARD.search(title):
        # natural disasters and disease: only unambiguous phrases (or press-freedom items) survive
        for t in list(scores):
            if t == "courts":  # an emergency declared after a flood is not a political emergency
                strict_hits[t] = len(LEX["courts"]["strict"].findall(EMERG.sub("", title)))
            if t != "press" and not strict_hits[t] and not (t == "courts" and near(r"judges?|courts?|prosecutors?|supreme court", CT_A).search(title)):
                scores.pop(t)
    if CONFLICT.search(title) and not CIVIC.search(title):
        scores.pop("violence", None)  # inter-state or insurgent combat is out of scope
        # "the junta shells a region" is combat; a junta mentioned in a war report is not, by itself, a rule-of-law event
        if "courts" in scores and not LEX["courts"]["strict"].findall(JUNTA.sub(" ", CRIM.sub(" ", title))) \
                and not any(rx.search(JUNTA.sub(" ", CRIM.sub(" ", title))) for rx in LEX["courts"]["near"]):
            scores.pop("courts")
    if not scores:
        return None
    return max(PRIORITY, key=lambda t: (scores.get(t, 0), -PRIORITY.index(t)))


def severity(title):
    return 3 if SEV3.search(title) else 2 if SEV2.search(title) else 1


CRIME = P(r"stabb\w*", r"robber\w*", r"burglar\w*", r"theft", r"stolen (?:car|truck|vehicle)", r"shoplift\w*", r"homicide", r"murder\w*",
          r"drugs?", r"narcotics?", r"cocaine", r"fentanyl", r"smuggl\w*", r"traffick\w*", r"scam\w*", r"fraud", r"brib\w*", r"embezzl\w*",
          r"sexual(?:ly)? (?:abus|assault)\w*", r"rape", r"child abuse", r"crash", r"collision", r"gang", r"illegal gambling", r"dui",
          r"contraband", r"poach\w*", r"cyber ?crime", r"hack(?:ers?|ing)")
# words that make a crime story political after all
POLITICAL = P(r"journalists?", r"reporters?", r"activists?", r"dissidents?", r"opposition", r"protesters?", r"critics?", r"politic\w*",
              r"government critics?", r"regime", r"crackdown on (?:dissent|critics|opposition|media)", r"political prisoners?",
              r"hate crimes?", r"racis\w*", r"far[- ]right", r"neo-?nazi\w*", r"extremis\w*", r"election\w*", r"candidates?")


# organisations whose names contain a country name but are based elsewhere ("Palestine Action" is a British group)
ORG_NAMES = re.compile(r"\b(?:Palestine Action|Palestine Solidarity Campaign|Hong Kong Watch|Free Tibet|Israel Democracy Institute|"
                       r"Ukraine Solidarity Campaign|Iran International|Radio Free Asia|Voice of America)\b")


def resolve_countries(rt, gaz):
    rt = ORG_NAMES.sub(" ", rt)
    masked = rt
    if gaz and hasattr(gaz, "spans"):
        for s0, e0 in gaz.spans(rt):
            masked = masked[:s0] + " " * (e0 - s0) + masked[e0:]
    codes = find_countries(masked)
    places = gaz.infer(rt) if gaz else []
    # only nationalities named ("Somali refugees") and an acting government identified by its institutions: the story
    # is about that government's action, not the country the affected people come from
    if codes and all(nationality_only(rt, c) for c in codes) and not [p for p in places if p not in codes]:
        act = [c for c in actor_countries(rt) if c not in codes]
        if act:
            return act
    if len(codes) + len(places) > 1:
        nat = [c for c in codes if nationality_only(rt, c)]
        rest = [c for c in codes if c not in nat] + [c for c in places if c not in codes]
        if rest:
            return list(dict.fromkeys(rest))
    return codes or places


# Broad political vocabulary: with the AI pass on, headlines matching this (but no rule) become candidates for the model.
CAND = P(r"arrest\w*", r"detain\w*", r"detention", r"jail\w*", r"prison\w*", r"sentenc\w*", r"prosecut\w*", r"charged", r"crackdown",
         r"protest\w*", r"opposition", r"elect\w*", r"vote\w*", r"voting", r"ballot\w*", r"campaign\w*", r"far[- ]right", r"nazi\w*", r"fascis\w*",
         r"nationalis\w*", r"bans?", r"banned", r"censor\w*", r"journalists?", r"media", r"press", r"activists?", r"dissidents?", r"coup",
         r"militias?", r"deport\w*", r"persecut\w*", r"tortur\w*", r"authoritarian\w*", r"junta", r"regime", r"supreme court", r"high court",
         r"constitution\w*", r"judges?", r"justices?", r"impeach\w*", r"minorit\w*", r"refugees?", r"migrants?", r"asylum", r"citizenship",
         r"lgbt\w*", r"gay", r"transgender", r"mosques?", r"church\w*", r"temples?", r"muslims?", r"christians?", r"jews|jewish", r"hindus?",
         r"tribal", r"indigenous", r"ethnic", r"surveillance", r"spyware", r"internet", r"social media", r"deregist\w*", r"ngos?", r"rights",
         r"political prisoners?", r"hate", r"extremis\w*", r"martial law", r"emergency rule", r"decree", r"killed", r"abduct\w*", r"missing")


def classify(item, allow_weak=False, gaz=None, candidates=False):
    """Return an event dict or None if the item is irrelevant or has no identifiable country.
    candidates=True (AI pass on): politically worded headlines no rule matched come back typed 'candidate'
    for the model to judge, and a GDELT article's own location can supply the country."""
    title = item["title"]
    if item.get("lang", "en") != "en":
        return classify_foreign(item, gaz, candidates)
    if not str(item.get("url", "")).startswith(("http://", "https://")):
        return None
    rt = strip_site_suffix(title)      # judge the headline, not the publisher name appended to it
    if NEG.search(rt):
        return None
    codes = resolve_countries(rt, gaz)
    cfrom = ("headline" if set(codes) & set(find_countries(ORG_NAMES.sub(" ", rt))) else "headline_place") if codes else None
    if not codes:
        act = actor_countries(rt)       # no country named, but the acting government is ("Milei decrees...", "Kremlin bans...")
        if act:
            codes, cfrom = act, "actor"
    if not codes and item.get("geo", {}).get("iso3"):
        codes, cfrom = [item["geo"]["iso3"]], "outlet"     # local outlet, headline names no country: the outlet's own country
    if not codes and gaz and item.get("loc"):
        c = gaz.country_at(item["loc"][0], item["loc"][1])
        codes, cfrom = ([c], "article_location") if c else ([], None)
    if not codes or len(codes) > 3:
        return None
    if CRIME.search(rt) and not POLITICAL.search(rt):
        return None      # ordinary crime news: stabbings, robberies, smuggling...
    pre = item.get("pre") or {}
    typ = pre.get("type") or rule_type(rt)
    ideo = ideology_mentions(rt)
    weak = False
    cand = False
    if not typ and not ideo:
        if candidates and (CAND.search(rt) or item.get("themes")) and not HAZARD.search(rt):
            cand = True      # no rule matched: the local AI model decides
        elif not (allow_weak and WEAK.search(rt) and not HAZARD.search(rt)):
            return None
        else:
            weak = True      # no rule matched: hold for the LLM second pass, discard if it never runs
    return {
        "id": item.get("id") or sha(item["url"]), "ts": item["ts"], "iso3": codes[:2],
        "type": "candidate" if cand else "unreviewed" if weak else (typ or "context"), "rule": typ or ("context" if ideo else None), "sev": pre.get("sev") or severity(rt), "title": title,
        "url": item["url"], "source": item["source"], "domains": [domain(item["url"]) or item["source"]],
        "ideo": ideo, "publish": item.get("publish", True), "origin": item.get("origin", ""), "cfrom": cfrom,
        "n_override": 3 if item.get("origin") == "acled" else 0,
        **({"loc": item["loc"]} if item.get("loc") else {}),
        **({"geo": item["geo"]} if item.get("geo") else {}),
        **({"themes": item["themes"]} if item.get("themes") else {}),
    }


ORG_TERMS = "League|Front|Party|Guard|Brigades?|Movement|Militia|Army|Alliance|Corps|Group|Network|Council|Forces|Union|Legion|Command|Battalion|Volunteers|Association|Committee|Coalition"
ORG_WORDS = re.compile(r"\b(?:%s)\b" % ORG_TERMS)


def llm_refine(events, cfg, review_queue):
    """Optional: ask Claude to correct type/severity/country. Costs money; off by default.
    Suggested ORGANISATIONS go to a human review queue and are never published automatically.
    Individuals are never suggested: people are added only by human curators."""
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key or not cfg.get("enabled"):
        return 0
    model = os.environ.get("WWAM_LLM_MODEL", "claude-haiku-5-5")
    # Headlines are untrusted input. The model's reply is only ever parsed into validated enums, ISO codes and
    # org names that pass a regex, so an injected instruction in a headline cannot change anything else.
    pool = [e for e in events if e["origin"] != "acled"]
    todo = sorted(pool, key=lambda e: e["type"] == "unreviewed")[: cfg.get("max_per_run", 150)]
    done, step = 0, cfg.get("batch", 10)
    for i in range(0, len(todo), step):
        chunk = todo[i:i + step]
        lines = "\n".join(f"{j}. {e['title']}" for j, e in enumerate(chunk))
        prompt = (
            "You help a democracy-monitoring research project. For each numbered news headline, return a JSON array "
            "with one object per headline: {\"i\":int,\"relevant\":bool,\"type\":one of "
            "[\"violence\",\"press\",\"courts\",\"elections\",\"minorities\",\"context\"],\"severity\":1-3,"
            "\"iso3\":[ISO3 codes of the country or countries where the events happen],\"orgs\":[names of organised groups, parties or agencies only; never individual people]}. "
            "Classify only observable actions by governments, groups or individuals, never ideology labels. "
            "relevant=false for routine crime, sport, entertainment, natural disasters or inter-state combat. Output JSON only.\n\n" + lines)
        try:
            raw = http_post("https://api.anthropic.com/v1/messages",
                            {"model": model, "max_tokens": 1500, "messages": [{"role": "user", "content": prompt}]},
                            headers={"x-api-key": key, "anthropic-version": "2023-06-01"})
            text = json.loads(raw)["content"][0]["text"].strip()
            text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.M).strip()
            for r in json.loads(text):
                e = chunk[int(r["i"])]
                e["llm"] = True
                if not r.get("relevant", True):
                    e["type"] = "drop"
                    continue
                if r.get("type") in TYPES + ["context"]:
                    e["type"] = r["type"]
                if r.get("severity") in (1, 2, 3):
                    e["sev"] = r["severity"]
                codes = [c for c in r.get("iso3", []) if c in ISO3]
                if codes:
                    e["iso3"] = codes[:2]
                for o in r.get("orgs", [])[:3]:
                    if isinstance(o, str) and ORG_WORDS.search(o):
                        review_queue.append({"name": o[:80], "event_id": e["id"], "url": e["url"], "origin": "llm"})
                done += 1
        except Exception as ex:
            log("llm batch failed:", ex)
    return done


def recheck(events):
    """Re-apply the current rules to stored, rule-classified events so rule fixes take effect retroactively.
    Events typed by ACLED or by the LLM pass are left alone. Returns (changed, dropped)."""
    changed = dropped = 0
    for e in events:
        if e.get("llm") or e.get("nli") is not None or e.get("origin") == "acled" or e["type"] in ("drop", "unreviewed", "candidate"):
            continue
        t = strip_site_suffix(e["title"])
        new = rule_type(t) or ("context" if ideology_mentions(t) else None)
        if new is None:
            e["type"] = "drop"; dropped += 1
        elif new != e["type"]:
            e["type"] = new; changed += 1
    return changed, dropped


def recheck_countries(events):
    """Retroactive country fix (1.15.1): a stored event whose countries all come from nationalities in its headline
    ("Somali refugees") is moved to the government named as acting ("Rubio", "ICE"). Nothing else is re-placed.
    Returns the number of events changed."""
    n = 0
    for e in events:
        if e.get("cfrom") not in ("headline", None) or e.get("origin") == "acled":
            continue
        t = strip_site_suffix(e["title"])
        if not e["iso3"] or not all(nationality_only(t, c) for c in e["iso3"]):
            continue
        act = [c for c in actor_countries(t) if c not in e["iso3"]]
        if act:
            e["iso3"], e["cfrom"], e["places"] = act, "actor", []
            n += 1
    return n


SITE_SEP = re.compile(r"\s+(?:\||::|–|—|-)\s+")


def strip_site_suffix(title):
    """'Headline – Publisher Name' -> 'Headline'. Only a short trailing segment after a long headline is removed."""
    parts = SITE_SEP.split(title)
    while len(parts) > 1 and len(parts[-1]) <= 60 and len(" ".join(parts[:-1])) >= 30:
        parts = parts[:-1]
    return _join(title, len(parts))


def _join(title, keep):
    out, rest = [], title
    for _ in range(keep - 1):
        m = SITE_SEP.search(rest)
        out.append(rest[: m.start()]); out.append(m.group(0)); rest = rest[m.end():]
    m = SITE_SEP.search(rest)
    out.append(rest[: m.start()] if m else rest)
    return "".join(out).strip()


# ---------- non-English headlines: multilingual country names + a political-vocabulary prefilter; the model decides ----------
import json as _json  # noqa: E402
import os as _os  # noqa: E402
import unicodedata as _ud  # noqa: E402

_fold = lambda s: "".join(c for c in _ud.normalize("NFKD", s) if not _ud.combining(c)).lower()
try:
    with open(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), "config", "country_names_i18n.json"), encoding="utf-8") as _f:
        _I18N = _json.load(_f)["names"]
except (OSError, ValueError, KeyError):
    _I18N = {}
# Chinese has no spaces between words, so its names match anywhere; other languages need word boundaries
_I18N_RX = {lang: (re.compile(("" if lang == "zh" else r"(?<!\w)") + "(?:" + "|".join(re.escape(_fold(n)) for n in sorted(m, key=len, reverse=True)) + ")"
                              + ("" if lang == "zh" else r"(?!\w)")), {_fold(n): c for n, c in m.items()})
            for lang, m in _I18N.items() if m}
VOCAB = {  # stems that make a headline worth the model's time (prefilter only; never a verdict)
    "fr": r"arret|interpel|detenu|detention|prison|condamn|journalist|press|medias?|manifest|protest|opposant|opposition|election|scrutin|vote|tribunal|justice|juge|cour |police|repression|censur|coup d|junte|droits|minorit|migrant|refugi|expuls|militant|activist|dissident|torture|disparu|enlev|interdit",
    "es": r"arrest|detenid|detencion|carcel|prision|condena|periodist|prensa|medios|protesta|manifestant|opositor|oposicion|eleccion|elector|voto|tribunal|justicia|juez|corte|policia|represion|censur|golpe|junta|derechos|minori|migrant|refugiad|deport|activist|disident|tortura|desaparecid|secuestr|prohib",
    "pt": r"pres[oa]s?|prisao|detid|detencao|condena|jornalist|imprensa|midia|protesto|manifestant|oposicao|opositor|eleica|eleitor|voto|tribunal|justica|juiz|policia|repressao|censura|golpe|direitos|minori|migrant|refugiad|deport|ativist|dissident|tortura|desaparecid|sequestr|proib",
    "de": r"festgenommen|festnahme|verhaftet|haft|gefangnis|verurteil|journalist|presse|medien|protest|demonstr|opposition|wahl|abstimmung|gericht|justiz|richter|polizei|repression|zensur|putsch|junta|rechte|minderheit|migrant|fluchtling|abschieb|aktivist|dissident|folter|verschwund|entfuhr|verbot",
    "ar": r"اعتقال|معتقل|احتجاز|سجن|حكم|صحفي|صحافة|إعلام|احتجاج|تظاهر|متظاهر|معارض|انتخاب|اقتراع|محكمة|قضاء|قاض|شرطة|قمع|رقابة|انقلاب|حقوق|أقلي|مهاجر|لاجئ|ترحيل|ناشط|تعذيب|اختفاء|اختطاف|حظر",
    "ru": r"задерж|арест|обыск|приговор|суд|срок|тюрьм|колони|журналист|сми|протест|митинг|пикет|оппозиц|выбор|голосован|полиц|силовик|фсб|репресс|цензур|иноагент|нежелательн|экстремист|правозащит|меньшинств|мигрант|депорт|активист|пытк|переворот|запрет",
    "tr": r"gozalti|tutukla|gozaltina|hapis|cezaevi|mahkum|mahkeme|yargi|hakim|gazeteci|basin|medya|protesto|eylem|gosteri|muhalefet|secim|oy |polis|baski|sansur|kayyum|darbe|hak|azinlik|gocmen|multeci|sinir disi|aktivist|iskence|yasak",
    "fa": r"بازداشت|دستگیر|زندان|حکم|اعدام|دادگاه|قاضی|روزنامه‌نگار|روزنامه نگار|خبرنگار|رسانه|اعتراض|معترض|تظاهرات|مخالف|انتخابات|رأی|پلیس|سرکوب|سانسور|حقوق|اقلیت|مهاجر|پناهجو|اخراج|فعال|شکنجه|کودتا|ممنوع",
    "zh": r"逮捕|拘留|拘押|判刑|入狱|监狱|法院|审判|法官|记者|媒体|新闻自由|抗议|示威|游行|反对派|选举|投票|警察|镇压|审查|封锁|政变|军政府|人权|维权|少数民族|难民|驱逐|活动人士|酷刑|失踪|禁止",
}
_VOCAB_RX = {k: re.compile(v if k in ("ar", "fa", "zh") else _fold(v)) for k, v in VOCAB.items()}   # patterns folded like the text (й -> и)
# ordinary crime, corruption and fighting between states, per language (the English CRIME and CONFLICT filters);
# such headlines are skipped unless they also name a clearly political subject
NEG_I18N = {"ru": r"убий|мошеннич|растрат|хищени|взятк|коррупц|наркот|дрон|беспилотник|ракет|судн|обстрел",
       "fr": r"meurtre|assassinat|fraude|escroquer|corruption|detournement|drogue|drone|missile|navire|bombard",
       "es": r"asesinato|homicidio|fraude|estafa|corrupcion|malversacion|droga|narco|dron|misil|buque|bombarde",
       "pt": r"assassinato|homicidio|fraude|golpe financeiro|corrupcao|desvio|droga|trafico|drone|missil|navio|incendio|bombeiro",
       "de": r"mord|totschlag|betrug|korruption|veruntreu|drogen|drohne|rakete|schiff|beschuss",
       "tr": r"cinayet|oldurme|dolandiricilik|yolsuzluk|rusvet|uyusturucu|insansiz hava|fuze|gemi|bombard"}
POLNEG_I18N = {"ru": r"журналист|оппозиц|активист|иноагент|нежелательн|экстремист|протест|госизмен|правозащит|политзаключ|фбк|навальн",
          "fr": r"journalist|opposant|opposition|militant|activist|manifest|dissident|politique",
          "es": r"periodist|opositor|oposicion|activist|protesta|disident|politic",
          "pt": r"jornalist|opositor|oposicao|ativist|protesto|dissident|politic",
          "de": r"journalist|opposition|aktivist|protest|dissident|politisch",
          "tr": r"gazeteci|muhalefet|aktivist|protesto|siyasi|kayyum"}
_NEG_RX = {k: re.compile(_fold(v)) for k, v in NEG_I18N.items()}
_POLNEG_RX = {k: re.compile(_fold(v)) for k, v in POLNEG_I18N.items()}


# Russian inflects names by case ("в Белоруссии", "России"): match each name's stem plus a short ending
_STEMS = {lang: [(re.compile(r"(?<!\w)" + re.escape(_fold(n[:-1] if len(n) > 5 else n)) + r"\w{0,3}(?!\w)"), c) for n, c in _I18N.get(lang, {}).items()]
          for lang in ("ru",)}


def countries_i18n(title, lang):
    if lang in _STEMS:
        t, hits = _fold(title), []
        for rx, c in _STEMS[lang]:
            m = rx.search(t)
            if m and c not in [h[1] for h in hits]:
                hits.append((m.start(), c))
        return [c for _, c in sorted(hits)]
    rx = _I18N_RX.get(lang)
    if not rx:
        return []
    t, out = _fold(title), []
    for m in rx[0].finditer(t):
        c = rx[1].get(m.group(0))
        if c and c not in out:
            out.append(c)
    return out


def classify_foreign(item, gaz=None, candidates=False):
    """Non-English headline: a candidate for the multilingual model if it names a country (or comes from a local outlet)
    and uses political vocabulary. English rules never run on it. Returns None or a 'candidate' event."""
    title, lang = item["title"], item.get("lang")
    if not candidates or not str(item.get("url", "")).startswith(("http://", "https://")):
        return None
    if not _VOCAB_RX.get(lang) or not _VOCAB_RX[lang].search(title if lang in ("ar", "fa", "zh") else _fold(title)):
        return None
    ft = title if lang in ("ar", "fa", "zh") else _fold(title)
    if lang in _NEG_RX and _NEG_RX[lang].search(ft) and not _POLNEG_RX[lang].search(ft):
        return None
    codes = countries_i18n(title, lang)
    cfrom = "headline" if codes else None
    if not codes and item.get("geo", {}).get("iso3"):
        codes, cfrom = [item["geo"]["iso3"]], "outlet"
    if not codes or len(codes) > 3:
        return None
    return {"id": item.get("id") or sha(item["url"]), "ts": item["ts"], "iso3": codes[:2], "type": "candidate", "rule": None, "sev": 1, "title": title,
            "url": item["url"], "source": item["source"], "domains": [domain(item["url"]) or item["source"]], "ideo": [], "publish": item.get("publish", True),
            "origin": item.get("origin", ""), "cfrom": cfrom, "lang": lang, "n_override": 0, **({"geo": item["geo"]} if item.get("geo") else {})}
