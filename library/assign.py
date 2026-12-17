"""Fill stock clips for an Overload batch so the footage always matches what the video talks about.

Each video in batchN.json carries "pools": one pool name per beat (or one name for every beat).
This script picks clips from library/clips.json whose tags match each beat's pool, writes them into
beat["clips"], then runs check() — which fails if any beat or caption names an exercise that its clip
doesn't show. Run it before render.py; never hand-pick clip ids.

Usage: python3 library/assign.py batchN/batchN.json [--check-only]
"""
import json, os, random, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = json.load(open(os.path.join(HERE, "clips.json")))["clips"]

# Pool name -> clips with ANY of these tags. "lift" = recognizable lifts for videos that name no exercise.
POOLS = {
    "bench": ["bench"], "incline": ["incline"], "chest": ["chest"], "chestfly": ["chestfly"], "machine": ["machine"],
    "curl": ["curl"], "arms": ["arms"], "deadlift": ["deadlift"], "row": ["row"], "pulldown": ["pulldown"],
    "pullup": ["pullup"], "back": ["back"], "shoulderpress": ["shoulderpress"], "water": ["water"], "shake": ["shake"],
    "rest": ["rest"], "cardio": ["cardio"], "warmup": ["warmup"], "freepress": ["freepress"], "machinepress": ["pressmachine"], "heavy": ["heavy", "deadlift", "bench"],
    "lift": ["bench", "curl", "row", "pulldown", "pullup", "shoulderpress", "chestfly", "chestmachine"],
}

# Words in beat text / caption -> the tag a clip must have. LEG/TRICEPS/etc. have no clips yet, so they always fail.
NAMED = [
    (r"\bbench|\bchest(?! up)|\bpec", "chest"), (r"\bincline|upper chest", "chest"),
    (r"\bcurl|\bbicep", "biceps"), (r"(?<!in a )\brows?\b", "row"), (r"pull-?ups?|chin-?ups?", "pullup"),
    (r"pulldown|\blats?\b", "lats"), (r"deadlift|\brdl|\bhinge|hamstring", "hinge"),
    (r"overhead press|shoulder press|\bohp\b", "shoulders"),
    (r"squat|leg day|leg press|\blegs\b|\bquads?|glute|\bcalf|\bcalves|lunge|heels", "LEG"),
    (r"lateral raise|side delt|rear delt|\bdelts\b", "DELTS"), (r"tricep", "TRICEPS"),
]


def named(text):
    t = text.lower()
    return {tag for pat, tag in NAMED if re.search(pat, t)}


def clips_for(pool):
    tags = POOLS[pool]
    return [i for i, c in LIB.items() if any(t in c["tags"] for t in tags)]


def assign(data, seed=7):
    rng = random.Random(seed)
    last = []  # clips used by the previous video, to avoid back-to-back repeats
    for v in data["videos"]:
        if v.get("dropped"):
            continue
        pools = v["pools"] if isinstance(v["pools"], list) else [v["pools"]] * len(v["beats"])
        used = []
        for b, pool in zip(v["beats"], pools):
            if "screen" in b:
                continue
            n = 2 if len(b.get("clips", [])) > 1 or b is v["beats"][0] else 1
            cands = clips_for(pool)
            picks = []
            for _ in range(n):
                fresh = [c for c in cands if c not in used and c not in last] or [c for c in cands if c not in used] or cands
                c = rng.choice(fresh); used.append(c)
                lo, hi = LIB[c]["t"]; picks.append({"id": c, "t": round(rng.uniform(lo, hi), 1)})
            b["clips"] = picks
        last = used
    return data


def check(data):
    errors = []
    for v in data["videos"]:
        if v.get("dropped"):
            continue
        vid_named = named(v.get("tiktok", "") + " " + " ".join(" ".join(b["text"]) for b in v["beats"]))
        for k, b in enumerate(v["beats"]):
            if "screen" in b:
                continue
            need = named(" ".join(b["text"])) or vid_named
            for c in b["clips"]:
                if c["id"] not in LIB:
                    errors.append(f"{v['id']} beat {k}: clip {c['id']} not in library"); continue
                tags = set(LIB[c["id"]]["tags"])
                if need and not (need & tags) and not ({"biceps", "arms"} & need and "flex" in tags):
                    errors.append(f"{v['id']} beat {k} '{' '.join(b['text'])}': needs {sorted(need)}, clip {c['id']} shows {LIB[c['id']]['shows']}")
    return errors


if __name__ == "__main__":
    path = sys.argv[1]
    data = json.load(open(path))
    if "--check-only" not in sys.argv:
        data = assign(data)
    errs = check(data)
    if errs:
        print("FOOTAGE MISMATCH — fix pools or drop these videos:\n" + "\n".join(errs)); sys.exit(1)
    if "--check-only" not in sys.argv:
        json.dump(data, open(path, "w"), indent=1, ensure_ascii=False)
    print(f"OK: every beat in {path} matches its footage")
