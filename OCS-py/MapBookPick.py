import ocs

doc = ocs.active_document

CFG_LAYER = "OCS-PY-CFG-MAPBOOK"
CFG_APP = "OCS_PY_CFG"

def extract_bounds(entities):
    xs = []
    ys = []
    for ent in entities:
        snap = ent.snapshot
        data = snap.get(ent.kind, snap)
        if ent.kind in ("LwPolyline", "Polyline2D", "Polyline"):
            for v in (data.get("vertices") or []):
                if isinstance(v, dict):
                    loc = v.get("location") if isinstance(v.get("location"), dict) else v
                    xs.append(float(loc.get("x", 0.0)))
                    ys.append(float(loc.get("y", 0.0)))
                elif isinstance(v, (list, tuple)) and len(v) >= 2:
                    xs.append(float(v[0]))
                    ys.append(float(v[1]))
        elif ent.kind == "Line":
            for end_key in ("start", "end"):
                pt = data.get(end_key)
                if isinstance(pt, dict):
                    xs.append(float(pt.get("x", 0.0)))
                    ys.append(float(pt.get("y", 0.0)))
    if len(xs) >= 2 and (max(xs) > min(xs)) and (max(ys) > min(ys)):
        return round(min(xs), 3), round(min(ys), 3), round(max(xs), 3), round(max(ys), 3)
    return None

bounds = extract_bounds(doc.selection)
if bounds is None:
    raise RuntimeError("Select a boundary rectangle/polyline first, then click Pick MapBook Area.")

min_x, min_y, max_x, max_y = bounds

kv = {
    "tool": "MAPBOOK",
    "scale": "2500",
    "overlap": "10",
    "vp_w": "380",
    "vp_h": "250",
    "vp_cx": "210",
    "vp_cy": "158",
    "tpl_file": "F:\\GIS-DATA\\A3L-MAPBOOK.dwg",
    "blk_name": "A3L-MAPBOOK",
    "att_tag": "MB-ID",
    "clear": "1",
}

cfg_pt = None
for ent in doc.entities:
    if ent.kind == "Point" and ent.layer == CFG_LAYER:
        cfg_pt = ent
        rec = ocs.read_record(ent.handle, CFG_APP)
        items = rec.get("values", []) if isinstance(rec, dict) else (rec or [])
        for item in items:
            val = str(item.get("value", "")) if isinstance(item, dict) else str(item)
            if "=" in val:
                k, v = val.split("=", 1)
                kv[k] = v
        break

kv["min_x"] = f"{min_x:.3f}"
kv["min_y"] = f"{min_y:.3f}"
kv["max_x"] = f"{max_x:.3f}"
kv["max_y"] = f"{max_y:.3f}"

with doc.transaction("Set MapBook Area"):
    ocs.ensure_layer(CFG_LAYER, 7)
    if cfg_pt is None:
        cfg_pt = doc.create_entity("Point", location={"x": 0.0, "y": 0.0, "z": 0.0})
        cfg_pt.layer = CFG_LAYER

    records = [{"kind": "String", "value": f"{k}={v}"} for k, v in kv.items()]
    ocs.write_record(cfg_pt.handle, CFG_APP, records)

print(f"Saved MapBook extents: ({min_x:.3f}, {min_y:.3f}) to ({max_x:.3f}, {max_y:.3f})")
