"""Expanded indicators and democratic-recovery signals: descriptive tags only, never part of any score.

Each tag has written inclusion criteria (the patterns below, documented in docs/INDICATORS.md). A story can carry
several tags; tags describe it, they never multiply its weight. Recovery signals are counted separately from
deterioration and never cancel it out; announcements are kept apart from implemented changes."""
import re


def P(*parts):
    return re.compile(r"\b(?:" + "|".join(parts) + r")\b", re.I)


TAGS = {
    "surveillance": ("Surveillance and digital repression",
                     P(r"spyware", r"pegasus", r"surveil\w*", r"facial recognition", r"wiretap\w*", r"phone[- ]tapping",
                       r"internet (?:shutdown|blackout|cut)", r"(?:blocks?|blocked|bans?|banned) (?:access to )?(?:x|twitter|facebook|whatsapp|telegram|tiktok|youtube|vpns?|signal|instagram)",
                       r"social media (?:ban|block\w*|shutdown)", r"vpn ban", r"data retention law")),
    "assembly": ("Freedom of assembly",
                 P(r"protests? (?:banned|ban)", r"bans? (?:\S+ ){0,2}?(?:march|parade|rally|protest|vigil)s?", r"bans? (?:on )?(?:protests?|rally|rallies|marches|demonstrations?|gatherings?)", r"(?:rally|march|demonstration) (?:banned|blocked|prohibited)",
                   r"(?:disperse[sd]?|dispersing) (?:protesters|demonstrators|crowds?)", r"tear ?gas", r"water cannon", r"kettl\w*", r"protest permits? (?:denied|refused)")),
    "labour": ("Labour and union rights",
               P(r"trade unions?", r"union (?:leaders?|activists?|organi[sz]ers?)", r"union[- ]busting", r"strikes? (?:banned|ban|outlawed|declared illegal)",
                 r"(?:bans?|outlaws?) strikes?", r"striking workers (?:arrested|detained|fired)")),
    "emergency_powers": ("Emergency powers",
                         P(r"state of emergency", r"martial law", r"emergency (?:decree|powers|rule|law)", r"rule by decree", r"suspend\w* (?:the )?constitution",
                           r"notwithstanding clause", r"emergencies act", r"curfew")),
    "academic": ("Academic freedom",
                 P(r"academic freedom", r"universit(?:y|ies)", r"professors?", r"academics?", r"scholars?", r"students? (?:expelled|arrested|detained|suspended)", r"campus")),
    "civil_society": ("Civil society restrictions",
                      P(r"ngos?", r"non-?governmental organi[sz]ations?", r"civil society", r"foreign agents?(?: law| bill| register)?", r"undesirable organi[sz]ations?",
                        r"charit(?:y|ies) (?:banned|closed|deregistered)", r"(?:banned|dissolved|deregistered|outlawed) (?:the )?(?:group|association|organi[sz]ation|ngo)")),
    "judicial_independence": ("Judicial independence",
                              P(r"judges? (?:dismissed|removed|fired|sacked|purged|suspended|impeached)", r"court[- ]packing", r"judicial (?:reform|overhaul|independence|purge)",
                                r"(?:attack|assault)s? on (?:the )?(?:judiciary|courts)", r"defy\w* (?:the )?(?:supreme |high )?court", r"ignor\w* (?:a |the )?court ruling")),
    "information_control": ("Censorship and information control",
                            P(r"censor\w*", r"(?:blocks?|blocked) (?:news )?websites?", r"media law", r"fake news law", r"foreign media (?:ban|banned)",
                              r"(?:broadcaster|newspaper|tv station|radio station|outlet) (?:shut|closed|banned|suspended|taken off air)", r"press accreditation (?:revoked|withdrawn)")),
    "security_forces": ("Politicised police and military",
                        P(r"coup", r"junta", r"troops (?:deployed|sent) (?:against|to) (?:protesters|cities|the streets)", r"military (?:takeover|deployed against)",
                          r"army (?:seizes|takes) (?:power|control)", r"police raid\w* (?:the )?(?:opposition|party|newspaper|ngo|offices)")),
    "institutional_capture": ("Institutional capture and oversight",
                              P(r"state capture", r"institutional capture", r"(?:ombudsman|auditor[- ]general|electoral commission(?:er)?|anti-?corruption (?:agency|chief|body)|inspector general) (?:fired|dismissed|removed|abolished|sacked)",
                                r"term limits? (?:scrapped|abolished|extended|removed)", r"(?:extends?|extended) (?:his|her|their|presidential) (?:term|rule)")),
}

# Institution watch (experimental, descriptive): a headline names an action against a specific institution
# (dismissal, purge, suspension, abolition, takeover, raid, court packing, stripping of powers). The action and the
# institution must sit next to each other ("X fires the central bank governor", "electoral tribunal raided"), so
# ordinary news about an institution does not count. Normal constitutional steps are not listed (dissolving a
# parliament ahead of an election is not; suspending or storming one is). Never scored; a match is a report of an
# action, not a finding that the action was improper.
INSTITUTIONS = {
    "judiciary": ("Courts and judges", r"judges?|judiciary|judicial council|supreme judicial council|supreme court|constitutional court|high court|chief justice|top court|justices"),
    "electoral_body": ("Electoral bodies", r"elections? (?:commission(?:ers?)?|board|council|authority|tribunal|body|chief)|electoral (?:commission(?:ers?)?|council|board|authority|tribunal|body)"),
    "prosecution": ("Prosecutors", r"(?:chief |public |special |top )?prosecutors?(?: general)?|attorneys? general|prosecutor's office"),
    "oversight_body": ("Auditors, ombudspersons and anti-corruption bodies",
                       r"auditors?[- ]general|ombuds(?:man|person|men)|anti-?corruption (?:agency|commission|bureau|body|chief|office|watchdog)|inspectors? general|ethics (?:watchdog|office|commission(?:er)?)"),
    "central_bank": ("Central bank", r"central bank(?: governor| chief| head)?|(?:fed|federal reserve) (?:chair|governor)s?"),
    "public_media": ("Public broadcaster and media regulator", r"public broadcaster|state broadcaster|media regulator|broadcasting (?:authority|council|regulator)"),
    "statistics": ("Statistics office", r"statistics (?:office|agency|bureau|chief)|chief statistician|(?:bls|labou?r statistics) (?:chief|head|commissioner)"),
    "civil_service": ("Civil service", r"civil serv(?:ants?|ice)|public servants?|federal (?:workers|employees)|government (?:workers|employees)"),
    "legislature": ("Legislature", r"parliament|legislature|national assembly"),
}
_AUX = r"(?:(?:is|are|was|were|has been|have been|being|to be|will be|set to be)\s+)?"
_PASSIVE = (r"(?:fired|dismissed|sacked|removed|ousted|purged|suspended|abolished|dissolved|replaced|packed|defunded|raided|stripped of (?:\w+ )?powers?"
            r"|placed under (?:\w+ )?control|taken over|shut down|disbanded|forced out|forced to resign)(?!\s+from (?:the |a )?(?:case|trial|hearing|panel|bench))")
_ACTIVE = (r"(?:fires?|firing|dismiss(?:es)?|dismissing|sacks?|sacking|removes?|removing|ousts?|ousting|purges?|purging|suspends?|suspending"
           r"|abolish(?:es)?|abolishing|dissolves?|dissolving|replaces?|replacing|packs?|packing|defunds?|defunding|raids?|raiding|disbands?|disbanding"
           r"|shuts? down|takes? over|taking over|strips?|stripping)")
_ROLE = r"(?:\s+(?:chief|head|chair\w*|president|members?|governor|director|commissioners?|judges?))?"   # "election commission chief sacked"
_GAP = r"(?:[\w'’.-]+\s+){0,3}?"                       # up to three words, never across a colon or a quote mark
_INST_RX = {}
for _k, (_, _t) in INSTITUTIONS.items():
    if _k == "legislature":                              # only suspension, closure or storming; dissolution before elections is normal
        _INST_RX[_k] = re.compile(r"\b(?:(?:suspend\w*|shut\w* down|storm\w*|clos\w*)\s+(?:the\s+)?(?:" + _t + r")|(?:" + _t + r")\s+" + _AUX
                                  + r"(?:suspended|shut down|stormed|closed))\b", re.I)
    else:
        _INST_RX[_k] = re.compile(r"\b(?:(?:" + _t + r")" + _ROLE + r"\s+" + _AUX + _PASSIVE + r"|" + _ACTIVE + r"\s+" + _GAP + r"(?:the\s+)?(?:" + _t + r"))\b", re.I)


def institutions(title):
    """Institutions a headline reports an action against (see INSTITUTIONS); [] for most headlines."""
    return [k for k, rx in _INST_RX.items() if rx.search(title or "")]


RECOVERY = P(r"(?:releas\w*|free[sd]?|freeing|pardon\w*|acquit\w*) (?:\S+ ){0,4}?(?:journalists?|reporters?|activists?|dissidents?|political prisoners?|prisoners of conscience|opposition (?:leaders?|figures?|politicians?)|critics?|protesters?|bloggers?)",
             r"political prisoners? (?:released|freed)", r"(?:journalists?|activists?|dissidents?|opposition leaders?|protesters?|critics?|bloggers?) (?:released|freed|acquitted|pardoned)",
             r"conviction (?:overturned|quashed)", r"(?:ban|law|decree|restrictions?|curfew|state of emergency|martial law|emergency) (?:lifted|repealed|scrapped|struck down|overturned|ended|revoked)",
             r"(?:lifts?|repeals?|scraps?|revokes?|ends?) (?:the )?(?:ban|state of emergency|martial law|curfew|foreign agents? law|emergency)",
             r"(?:court|judges?|tribunal) (?:strikes?|struck) down (?:\S+ ){0,4}?(?:law|ban|decree|order|bill|restrictions?)",
             r"(?:court|judges?|tribunal) (?:blocks?|overturns?|annuls?|suspends?) (?:\S+ ){0,4}?(?:law|ban|decree|order|bill)",
             r"internet (?:restored|access restored)", r"restores? (?:\S+ ){0,2}?internet", r"restores? (?:\S+ ){0,2}?(?:media|press|union|civil) (?:freedoms?|rights|protections)", r"peaceful (?:transfer|handover) of power", r"concedes? defeat", r"reinstate[sd]? (?:the )?(?:judges?|journalists?|broadcaster|newspaper|union)")
ANNOUNCED = P(r"announces?", r"announced", r"pledges?", r"pledged", r"promises?", r"promised", r"plans? to", r"proposes?", r"proposed", r"vows?", r"vowed",
              r"will (?:release|lift|repeal|restore|free)", r"to release", r"set to")


def tag(title):
    """(tags, recovery) for a headline: recovery is None, "announced" or "implemented"."""
    tags = [k for k, (_, rx) in TAGS.items() if rx.search(title)]
    rec = None
    if RECOVERY.search(title):
        rec = "announced" if ANNOUNCED.search(title) else "implemented"
    return tags, rec


def country_summary(events, now, window_days=30):
    """Per country: count of stories per descriptive tag, and recovery signals split by announced and implemented."""
    out = {}
    cut = now - window_days * 86400
    for e in events:
        if e["ts"] < cut or e["type"] in ("drop", "unreviewed", "candidate"):
            continue
        tags, rec, inst = e.get("tags") or [], e.get("recovery"), e.get("inst") or []
        if not tags and not rec and not inst:
            continue
        for c in e["iso3"]:
            r = out.setdefault(c, {"tags": {}, "recovery": {"implemented": 0, "announced": 0}, "institutions": {}})
            for t in tags:
                r["tags"][t] = r["tags"].get(t, 0) + 1
            for t in inst:
                r["institutions"][t] = r["institutions"].get(t, 0) + 1
            if rec:
                r["recovery"][rec] += 1
    return out
