"""Frozen device dictionary and use cues from the Medical XR first-pass register.

Source: November 30, 2026 device register.
build-device-register.py, SHA-256 65fa84e88b482ccf4a0c218787e0081b56588f647500d7930230362a5fabb5ab.
"""
import re

DEVICES = [
    ("Meta Quest 2", "Quest", r"(?:(?:Meta|Oculus)\s+)?Quest[-\s]+2(?!\w)"),
    ("Meta Quest 3S", "Quest", r"(?:(?:Meta|Oculus)\s+)?Quest[-\s]+3S(?!\w)"),
    ("Meta Quest 3", "Quest", r"(?:(?:Meta|Oculus)\s+)?Quest[-\s]+3(?!\w)"),
    ("Meta Quest Pro", "Quest", r"(?:(?:Meta|Oculus)\s+)?Quest\s+Pro\b"),
    ("Oculus Quest 1", "Quest", r"(?:(?:Meta|Oculus)\s+)?Quest[-\s]+1\b|first-generation Oculus Quest\b"),
    ("Quest (model unspecified)", "Quest", r"(?:Meta|Oculus)\s+Quest\b"),
    ("Oculus Rift S", "Rift", r"(?:Oculus\s+)?Rift[-\s]+S\b"),
    ("Oculus Rift CV1", "Rift", r"(?:Oculus\s+)?(?:Rift[-\s]+)?CV1\b"),
    ("Oculus Rift DK2", "Rift", r"(?:Oculus\s+)?(?:Rift[-\s]+)?DK2\b"),
    ("Oculus Rift DK1", "Rift", r"(?:Oculus\s+)?(?:Rift[-\s]+)?DK1\b"),
    ("Oculus Rift (model unspecified)", "Rift", r"Oculus\s+Rift\b"),
    ("Oculus Go", "Oculus Go", r"Oculus[-\s]+Go\b"),
    ("Microsoft HoloLens 2", "HoloLens", r"(?:Microsoft\s+)?HoloLens[-\s]*2\b"),
    ("Microsoft HoloLens 1", "HoloLens", r"(?:Microsoft\s+)?HoloLens[-\s]*1\b|first-generation HoloLens\b"),
    ("HoloLens (generation unspecified)", "HoloLens", r"(?:Microsoft\s+)?HoloLens\b"),
    ("Vive Pro Eye II (as reported)", "HTC Vive", r"(?:HTC\s+)?Vive\s+Pro[-\s]+Eye\s+II\b"),
    ("HTC Vive Pro Eye", "HTC Vive", r"(?:HTC\s+)?Vive\s+Pro[-\s]+Eye\b"),
    ("HTC Vive Pro 2", "HTC Vive", r"(?:HTC\s+)?Vive\s+Pro\s+2\b"),
    ("HTC Vive Pro", "HTC Vive", r"(?:HTC\s+)?Vive\s+Pro\b"),
    ("HTC Vive Focus 3", "HTC Vive", r"(?:HTC\s+)?Vive\s+Focus\s+3\b"),
    ("HTC Vive Focus (model unspecified)", "HTC Vive", r"(?:HTC\s+)?Vive\s+Focus\b"),
    ("HTC Vive Cosmos", "HTC Vive", r"(?:HTC\s+)?Vive\s+Cosmos\b"),
    ("HTC Vive (model unspecified)", "HTC Vive", r"HTC\s+Vive\b|Vive\s+(?=headsets?\b|HMDs?\b)"),
    ("Pico 4 Ultra", "Pico", r"Pico[-\s]*4\s+Ultra\b"),
    ("Pico 4 Enterprise", "Pico", r"Pico[-\s]*4\s+Enterprise\b"),
    ("Pico 4", "Pico", r"Pico[-\s]*4\b"),
    ("Pico Neo 3", "Pico", r"Pico\s+Neo[-\s]*3\b"),
    ("Pico Neo 2", "Pico", r"Pico\s+Neo[-\s]*2\b"),
    ("Pico G2 4K", "Pico", r"Pico\s+G2\s+4K\b"),
    ("Pico G2", "Pico", r"Pico\s+G2\b"),
    ("Pico (model unspecified)", "Pico", r"Pico\s+(?=headsets?\b|HMDs?\b)"),
    ("Samsung Gear VR", "Samsung Gear VR", r"(?:Samsung\s+)?Gear\s*VR\b"),
    ("Google Cardboard", "Google Cardboard", r"Google\s+Cardboard\b|\bCardboard(?:-style)?\s+(?:headset|viewer)\b"),
    ("Google Daydream View", "Google Daydream", r"(?:Google\s+)?Daydream\s+View\b"),
    ("Apple Vision Pro", "Apple Vision Pro", r"Apple\s+Vision\s+Pro\b|\bVision\s+Pro\s+headset\b"),
    ("Magic Leap 2", "Magic Leap", r"Magic\s+Leap\s+2\b"),
    ("Magic Leap One", "Magic Leap", r"Magic\s+Leap\s+(?:One|1)\b"),
    ("Magic Leap (model unspecified)", "Magic Leap", r"Magic\s+Leap\b"),
    ("Sony PlayStation VR2", "PlayStation VR", r"(?:Sony\s+)?PlayStation\s+VR\s*2\b|PSVR2\b"),
    ("Sony PlayStation VR", "PlayStation VR", r"(?:Sony\s+)?PlayStation\s+VR\b|PSVR\b"),
    ("Valve Index", "Valve Index", r"Valve\s+Index\b"),
    ("Lenovo Mirage Solo", "Lenovo Mirage Solo", r"(?:Lenovo\s+)?Mirage\s+Solo\b"),
    ("HP Reverb G2", "HP Reverb", r"(?:HP\s+)?Reverb\s+G2\b"),
    ("HP Reverb", "HP Reverb", r"HP\s+Reverb\b"),
    ("Epson Moverio", "Epson Moverio", r"(?:Epson\s+)?Moverio(?:\s+BT[-\s]?(?:200|300|350|40))?\b"),
    ("Vuzix smart glasses", "Vuzix", r"Vuzix(?:\s+(?:Blade|M[34]00|M4000))?\b"),
    ("Google Glass", "Google Glass", r"Google\s+Glass(?:\s+Enterprise(?:\s+Edition)?(?:\s+2)?)?\b"),
    ("Vuzix AV", "Vuzix", r"Vuzix\s+Wrap\b"),
    ("Augmedics xvision", "Augmedics xvision", r"(?:Augmedics\s+)?xvision\b"),
    ("Brainlab Curve", "Brainlab Curve", r"Brainlab\s+Curve\b"),
    ("Medivis SurgicalAR", "Medivis", r"(?:Medivis\s+)?SurgicalAR\b"),
    ("Novarad VisAR", "Novarad VisAR", r"(?:Novarad\s+)?VisAR\b"),
    ("Eyesi surgical simulator", "Eyesi", r"\bEYE\s*Si\s*(?:surg(?:ical|\b)|cataract|ophthalmic|simulator)\b|\bEyeSi\b"),
    ("Nintendo Wii", "Nintendo Wii", r"\bNintendo\s+Wii\b|\bWii\s+(?:Fit|Sports|Balance\s+Board)\b"),
    ("Microsoft Kinect", "Kinect", r"(?:Microsoft\s+|Xbox\s+)?Kinect(?:\s+(?:v[12]|2\.0))?\b"),
    ("Motek CAREN", "Motek CAREN", r"(?:Motek\s+)?CAREN\b"),
    ("GRAIL gait laboratory", "GRAIL", r"Gait\s+Real[- ]?time\s+Analysis\s+Interactive\s+Lab(?:oratory)?\b|\bGRAIL\s+(?:system|treadmill|lab)\b"),
    ("NeuroCom Balance Master", "NeuroCom", r"(?:NeuroCom\s+)?(?:Balance\s+Master|SMART\s+EquiTest)\b"),
    ("VR BOX", "VR BOX", r"VR\s*BOX(?:\s*2\.0)?\b"),
    ("Merge VR", "Merge VR", r"Merge\s+(?:VR|Goggles)\b"),
    ("Shinecon headset", "Shinecon", r"(?:VR\s+)?Shinecon\b"),
    ("BoboVR headset", "BoboVR", r"BOBOVR\b"),
    ("Samsung Odyssey", "Samsung Odyssey", r"Samsung\s+Odyssey(?:\+)?\b"),
    ("Varjo XR-3", "Varjo", r"Varjo\s+XR[-\s]*3\b"),
    ("Varjo XR-4", "Varjo", r"Varjo\s+XR[-\s]*4\b"),
    ("DAQRI smart glasses", "DAQRI", r"DAQRI\s+(?:Smart\s+Glasses|Smart\s+Helmet)\b"),
    ("zSpace display", "zSpace", r"\bzSpace\b"),
    ("RealWear HMT-1", "RealWear", r"(?:RealWear\s+)?HMT[-\s]*1\b"),
    ("Leap Motion controller", "Leap Motion", r"(?:Ultraleap\s+)?Leap\s+Motion(?:\s+Controller)?\b"),
    ("Meta Quest 2", "Quest", r"\bQuest2\b"),
]
DEVICES = [(model, family, re.compile(r"(?<!\w)(?:" + pattern + r")", re.I))
           for model, family, pattern in DEVICES]

USE_CUE = re.compile(
    r"\b(?:us(?:ed|es|ing)|wore|worn|wearing|equipped with|received|implemented|"
    r"delivered|visualized|displayed|projected|tracked|rendered|ran|running|"
    r"performed|played|viewed|watched|controlled|interacted|assigned|tested|"
    r"compar(?:ed|ing)|evaluat(?:ed|ing)|train(?:ed|ing)|simulat(?:ed|ing)|"
    r"via|through|on|with)\b", re.I
)
AFTER_ACTION = re.compile(r"^\W*(?:[A-Za-z0-9-]+\s+){0,5}(?:presented|displayed|delivered|provided|enabled|tracked|rendered|captured|recorded|were used|was used|were worn|was worn|groups? viewed|groups? performed)\b", re.I)
DEVICE_AFTER = re.compile(r"^\W*(?:headset|HMD|goggles|glasses|controller|display|simulator|system|viewer)\b", re.I)
NEGATED = re.compile(
    r"\b(?:not (?:used|worn|tested|delivered)|did not use|without using|"
    r"(?:proposed|future|could use|planned|example|such as|rather than|"
    r"instead of|as opposed to|versus a proposed))\b", re.I
)
CONTEXT_ONLY = re.compile(r"\b(?:only (?:mentioned|proposed|described)|mentioned only|future (?:work|use|plans)|not (?:used|worn|tested|evaluated))\b", re.I)
PHRASES = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9])|\n+")

def sentences(text):
    return [s.strip() for s in PHRASES.split(text) if s.strip()]

def used_devices(clauses):
    found = {}
    raw = set()
    for text in clauses:
        matches = []
        for model, family, pattern in DEVICES:
            for hit in pattern.finditer(text):
                matches.append((hit.start(), -len(hit.group()), hit.end(), model, family, hit.group()))
        spans = []
        for start, _, end, model, family, literal in sorted(matches):
            if any(start < b and a < end for a, b in spans):
                continue
            spans.append((start, end))
            raw.add(model)
            prior = text[max(0, start - 95):start]
            after = text[end:end + 85]
            latest_phrase = re.split(r"[,;:]|\bbut\b|\bwhile\b|\bwhereas\b", prior, flags=re.I)[-1]
            if NEGATED.search(latest_phrase[-43:]) or CONTEXT_ONLY.search(after[:45]):
                continue
            if re.search(r"\b(?:prior studies|previous studies|previous work|earlier work)\b", latest_phrase, re.I):
                continue
            if not (USE_CUE.search(prior) or AFTER_ACTION.search(after)
                    or (DEVICE_AFTER.search(after) and USE_CUE.search(text))):
                continue
            previous = found.get(model)
            if not previous or len(text) < len(previous[2]):
                found[model] = (family, literal, text)
    explicit_families = {f for m, (f, _, _) in found.items() if "unspecified" not in m}
    kept = {m: item for m, item in found.items()
            if "unspecified" not in m or item[0] not in explicit_families}
    return kept, raw
