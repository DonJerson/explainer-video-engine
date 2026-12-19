"""Scene timing from measured narration, the Blender manifest, and picture/word sync checks.

Scene length = lead + segments + beats + tail + hold (seconds, rounded up to frames), never shorter
than min_frames[id]. Per scene: `lead` and `beat` override the script defaults.
"""
import json
import math


def plan(script, min_frames=None):
    min_frames = min_frames or {}
    voice = {v["id"]: v["segs"] for v in json.loads((script.WORK / "voice.json").read_text())}
    fps, frame, edit = script.FPS, 0, []
    for scene in script.SCENES:
        segs = voice[scene["id"]]
        t = scene.get("lead", script.LEAD)
        cues = []
        for n, seg in enumerate(segs):
            start = round(t * fps)
            cues.append(dict(file=seg["file"], text=seg["text"], start=start,
                             words=[dict(w, start=start + round(w["start"] * fps), end=start + round(w["end"] * fps))
                                    for w in seg["words"]]))
            t += seg["seconds"] + (scene.get("beat", script.BEAT) if n < len(segs) - 1 else 0)
        length = max(math.ceil((t + script.TAIL + scene["hold"]) * fps), min_frames.get(scene["id"], 0))
        edit.append(dict(id=scene["id"], shot=scene["shot"], frame=frame, length=length,
                         speech_end=round(t * fps), cues=cues))
        frame += length
    return edit


def write(script, items, manifest, title):
    """WORK/edit.json plus a Blender manifest with one shot per scene at its exact length."""
    (script.WORK / "edit.json").write_text(json.dumps(items, indent=1))
    shots = [dict(id=i["id"], label=[i["id"]], frames=i["length"], global_frames=[i["frame"], i["frame"] + i["length"]])
             for i in items]
    manifest.write_text(json.dumps(dict(title=title, fps=script.FPS, width=1080, height=1920, shots=shots), indent=1))
    total = sum(i["length"] for i in items)
    for i in items:
        print(f"{i['frame'] / script.FPS:6.1f}s  {i['length'] / script.FPS:5.1f}s  {i['id']:10} {i['shot']}")
    print(f"total {total} frames, {total // script.FPS // 60}:{total // script.FPS % 60:02d}")


def word_frame(item, word, nth=1):
    """Local frame where `word` (case and punctuation ignored) starts, nth occurrence in the scene."""
    key = word.lower().strip(".,?!")
    hits = [w["start"] for c in item["cues"] for w in c["words"] if w["word"].lower().strip(".,?!") == key]
    if len(hits) < nth:
        raise KeyError(f"{item['id']}: no word {word!r} (#{nth})")
    return hits[nth - 1]


def check_sync(items, sync, lead=10, lag=6):
    """sync = {scene: [(word, picture_frame, label[, tolerance]), ...]}: picture_frame is the local
    frame of the event on screen. Returns (problems, report_lines). The picture may lead its word by
    `lead` frames (anticipation reads well) but lag it by only `lag`; an explicit tolerance is
    symmetric. Word times are syllable estimates (about +-4 frames)."""
    by_id = {i["id"]: i for i in items}
    problems, lines = [], []
    for sid, events in sync.items():
        for word, pic, label, *tol in events:
            w = word_frame(by_id[sid], word)
            d = pic - w
            ok = abs(d) <= tol[0] if tol else -lead <= d <= lag
            lines.append(f"{'ok ' if ok else 'BAD'} {sid:9} {label:28} picture {pic:4}  word '{word}' {w:4}  ({d:+d})")
            if not ok:
                problems.append((sid, label, d))
    return problems, lines


def shot_value(shots_dir, ref):
    """Resolve 'rust.POP' or 'cage.TIE[0]' from a shot module's literal top-level constants without
    importing it (shots import bpy). Plain ints pass through."""
    import ast
    import re
    if isinstance(ref, int):
        return ref
    m = re.fullmatch(r"(\w+)\.(\w+)(?:\[(\d+)\])?", ref)
    if not m:
        raise ValueError(ref)
    mod, name, idx = m.groups()
    tree = ast.parse((shots_dir / f"{mod}.py").read_text(encoding="utf8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == name for t in node.targets):
            value = ast.literal_eval(node.value)
            return value[int(idx)] if idx is not None else value
    raise KeyError(ref)


def resolve_sync(sync, shots_dir):
    """Turn SYNC entries (word, ref, label[, tolerance]) into check_sync events with frames."""
    return {sid: [(e[0], shot_value(shots_dir, e[1]), e[2]) + tuple(e[3:]) for e in events]
            for sid, events in sync.items()}
