"""趋势记录 —— 每次扫描后追加历史快照"""
import json
from pathlib import Path

MAX_RECORDS = 30

def extract_trend_snapshot(snapshot: dict) -> dict:
    assets = snapshot.get("assets", {})
    res_root = Path(snapshot.get("root", ""))
    
    cats = {}
    
    # character
    char_data = assets.get("character", {})
    char_files = sum(c.get("count", 0) for c in char_data.values())
    char_issues = sum(len(i.get("issues",[])) for c in char_data.values() for i in c.get("instances",[]))
    char_size = 0
    if (res_root/"Character").exists():
        for f in (res_root/"Character").rglob("*"):
            if f.is_file() and not f.name.endswith(".meta"):
                char_size += f.stat().st_size
    cats["character"] = {"files": char_files, "size_mb": round(char_size/(1024*1024), 1), "issues": char_issues}
    
    # ui (atlas + fgui)
    atlas = assets.get("atlas", {})
    fgui_data = assets.get("fgui", {})
    cats["ui"] = {"files": atlas.get("count",0) + fgui_data.get("count",0),
                  "size_mb": atlas.get("total_size_mb",0), "issues": 0}
    
    # effect
    effect = assets.get("effect", {})
    cats["effect"] = {"files": sum(m.get("total",0) for m in effect.values()),
                      "size_mb": 0, "issues": sum(len(m.get("issues",[])) for m in effect.values())}
    
    # scenes/builds
    scenes = assets.get("scenes", {})
    builds = assets.get("builds", {})
    scn = sum(l.get("prefab",0) for l in scenes.get("levels",[]))
    scn += sum(e.get("prefab",0) for e in scenes.get("environments",{}).values())
    scn += builds.get("count", 0)
    cats["scenes"] = {"files": scn, "size_mb": 0, "issues": 0}
    
    # spine
    sp = assets.get("spine", {})
    cats["spine"] = {"files": len(sp.get("instances",[])), "size_mb": 0, "issues": 0}
    
    # other
    known = ["character","atlas","fgui","effect","scenes","builds","spine"]
    other = sum(assets.get(k,{}).get("total",0) or assets.get(k,{}).get("count",0) or 0 
                for k in ["config","guide","devicesetting","pipelineassets","debug"] if k in assets)
    cats["other"] = {"files": other, "size_mb": 0, "issues": 0}
    
    total_files = sum(c["files"] for c in cats.values())
    total_size = round(sum(c["size_mb"] for c in cats.values()), 1)
    total_issues = sum(c["issues"] for c in cats.values())
    
    return {"scan_time": snapshot["scan_time"], "scan_time_human": snapshot["scan_time_human"],
            "categories": cats, "total": {"files": total_files, "size_mb": total_size, "issues": total_issues}}

def record_snapshot(snapshot: dict, history_path: str) -> dict:
    path = Path(history_path)
    history = {"records": []}
    if path.exists():
        try: history = json.loads(path.read_text())
        except: pass
    
    today = snapshot["scan_time_human"][:10]
    history["records"] = [r for r in history["records"] if r.get("scan_time_human","")[:10] != today]
    record = extract_trend_snapshot(snapshot)
    history["records"].append(record)
    history["records"] = history["records"][-MAX_RECORDS:]
    
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(history, ensure_ascii=False, indent=2))
    return history
