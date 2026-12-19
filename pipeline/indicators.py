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
        tags, rec = e.get("tags") or [], e.get("recovery")
        if not tags and not rec:
            continue
        for c in e["iso3"]:
            r = out.setdefault(c, {"tags": {}, "recovery": {"implemented": 0, "announced": 0}})
            for t in tags:
                r["tags"][t] = r["tags"].get(t, 0) + 1
            if rec:
                r["recovery"][rec] += 1
    return out
