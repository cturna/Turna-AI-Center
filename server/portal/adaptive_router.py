"""Capability-aware local draft selection, independent of provider credentials."""
import re
import unicodedata
import uuid

PROFILES = {
    "chat": ("qwen3:8b", "qwen3.5:4b", "nemotron-mini:4b", "gemma3:4b", "qwen3:4b", "phi4-mini:3.8b", "qwen2.5-coder:7b", "qwen2.5-coder:3b"),
    "code": ("qwen2.5-coder:7b", "qwen3:8b", "qwen3.5:4b", "qwen2.5-coder:3b", "qwen3:4b"),
    "reasoning": ("deepseek-r1:8b", "qwen3:8b", "qwen3.5:4b", "qwen3:4b", "phi4-mini:3.8b"),
    "engineering": ("qwen3:8b", "deepseek-r1:8b", "qwen3.5:4b", "phi4-mini:3.8b", "qwen3:4b"),
    "documentation": ("qwen3:8b", "qwen3.5:4b", "gemma3:4b", "nemotron-mini:4b", "qwen3:4b"),
    "translation": ("qwen3:8b", "qwen3.5:4b", "gemma3:4b", "qwen3:4b"),
    "test": ("qwen2.5-coder:7b", "qwen3:8b", "qwen3.5:4b", "qwen2.5-coder:3b"),
    "vision": ("qwen3:8b", "qwen3.5:4b", "qwen3:4b"),
}
EXPLICIT = {"analysis": "reasoning", **{k: k for k in PROFILES}}
SMALL = {"qwen3.5:4b", "qwen3:4b", "qwen2.5-coder:3b", "gemma3:4b", "phi4-mini:3.8b", "nemotron-mini:4b"}
LABELS = {
    "chat": ("Genel sohbet", "Conversation"),
    "code": ("Yazılım", "Software"),
    "reasoning": ("Muhakeme / analiz", "Reasoning / analysis"),
    "engineering": ("Mühendislik taslağı", "Engineering draft"),
    "documentation": ("Dokümantasyon", "Documentation"),
    "translation": ("Çeviri", "Translation"),
    "test": ("Test tasarımı", "Test design"),
    "vision": ("Optik / görüntü hakkında metin", "Optics / vision text"),
}


def normalize(text):
    return "".join(c for c in unicodedata.normalize("NFKD", text.casefold().replace("ı","i"))
                   if not unicodedata.combining(c))


def classify(prompt, kind="auto"):
    if kind != "auto":
        if kind not in EXPLICIT:
            raise ValueError("Invalid task kind")
        return EXPLICIT[kind]
    p = normalize(prompt)
    # Compact SI values and schematic vocabulary are common in workshop prompts.
    # Respect explicit task selection, and leave translation/test intents first.
    for category, pattern in (
        ("translation", r"\b(translate|translation|cevir\w*|tercume\w*)\b"),
        ("test", r"\b(unit test|pytest|regression|test senaryo\w*|birim test\w*)\b"),
        ("engineering", r"\b(acir|dcir|ohm|ampere|amper|direnc\w*|gerilim\w*|volt\w*|akim\w*|devre\w*|circuit\w*|impedance|metrology|kalibrasyon\w*|pcb|spice|plc|resistance|voltage|current|led\w*|sema\w*|schematic\w*|resistor\w*|kondansator\w*|capacitor\w*|transistor\w*|mosfet\w*|regulator\w*|diyot\w*|diode\w*|guc kaynag\w*|power supply|buck converter)\b|(?<!\w)\d+(?:[.,]\d+)?\s*(?:mv|kv|v|ma|ua|µa|a|mohm|kohm|ohm|ω|w|mw|kw|uf|nf|pf|mh|uh)(?!\w)"),
        ("vision", r"\b(vision|kamera\w*|camera|goruntu\w*|optik\w*|segmentation|subpixel)\b"),
        ("documentation", r"\b(readme|documentation|dokuman\w*|kilavuz\w*|manual)\b"),
        ("code", r"\b(python|swift|javascript|typescript|debug\w*|refactor\w*|kod\w*|code|bug\w*|fonksiyon\w*|function|algorithm\w*)\b"),
        ("reasoning", r"\b(analy[sz]e|analysis|analiz\w*|compare|karsilastir\w*|arastir\w*|research|hesapla\w*|reasoning|muhakeme\w*)\b"),
    ):
        if re.search(pattern,p):
            return category
    return "chat"


def select(prompt, kind, inventory, devices, gpus, objective="balanced", language="tr"):
    if objective not in ("balanced","speed","economy") or language not in ("tr","en"):
        raise ValueError("Invalid selection policy")
    category = classify(prompt,kind)
    profiles = PROFILES[category]
    load = {}
    for d in devices:
        idx, util = d.get("index"), d.get("utilization_pct")
        if type(idx) is int and type(util) in (float,int) and 0 <= util <= 100:
            load[idx+1] = util
    candidates = []
    for row in inventory:
        gpu = row.get("gpu")
        if type(gpu) is not int or gpu not in gpus:
            continue
        for model in row.get("models",[]):
            name = model.get("name")
            if name not in profiles:
                continue
            candidates.append({"gpu":gpu,"model":name,"preference":profiles.index(name),
                               "gpu_load_pct":load.get(gpu)})
    def order(row):
        util = row["gpu_load_pct"]
        occupancy = (util is None, util if util is not None else 0)
        if objective in ("speed","economy"):
            # Small-model preference is a policy, not a measured energy/speed claim.
            return (row["model"] not in SMALL, *occupancy, row["preference"], row["gpu"])
        return (row["preference"], *occupancy, row["gpu"])
    candidates.sort(key=order)
    chosen = candidates[0] if candidates else None
    local = language == "tr"
    reason = (
        "Görev türü ve uygun kurulu model önceliği; GPU yükü eşit modellerde kullanıldı."
        if local else "Task type and installed model preference; GPU load breaks ties."
    ) if objective=="balanced" else (
        "Küçük model ve düşük ölçülen GPU yükü tercih edildi; hız/enerji ölçümü değildir."
        if local else "Small model and lower measured GPU load preferred; not a speed/energy benchmark."
    )
    if category=="vision":
        reason += " Yalnız metin; görüntü işlenmedi." if local else " Text only; no image processed."
    return {"decision_id":uuid.uuid4().hex,"provider":"Ollama","kind":category,
            "task_label":LABELS[category][0 if local else 1],"selected":chosen,
            "candidates":candidates,"reason":reason,
            "status":"PLANNED" if chosen else "UNAVAILABLE","quality":"UNVERIFIED_DRAFT"}
