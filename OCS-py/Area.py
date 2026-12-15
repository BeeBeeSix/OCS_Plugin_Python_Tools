import ocs

doc = ocs.active_document

CFG_LAYER = "OCS-PY-CFG-AREA"
CFG_APP = "OCS_PY_CFG"

UNIT_OPTIONS = [
    (" m²", 1.0),
    (" ha", 0.0001),
    (" sq.m", 1.0),
    ("", 1.0),
]

def parse_xdata_dict(rec):
    out = {}
    if not rec:
        return out
    items = rec.get("values", []) if isinstance(rec, dict) else rec
    for item in items:
        val = str(item.get("value", "")) if isinstance(item, dict) else str(item)
        if "=" in val:
            k, v = val.split("=", 1)
            out[k] = v
    return out

def load_dcl_settings():
    cfg = {
        "prefix": "",
        "height": 2.5,
        "decimals": 2,
        "unit_idx": 0,
        "layer": "AREA-FIELDS",
        "clear": True,
        "scale": 0.2,
    }
    for ent in doc.entities:
        if ent.kind == "Point" and ent.layer == CFG_LAYER:
            kv = parse_xdata_dict(ocs.read_record(ent.handle, CFG_APP))
            if "prefix" in kv:
                cfg["prefix"] = kv["prefix"]
            if "height" in kv:
                try:
                    cfg["height"] = float(kv["height"])
                except ValueError:
                    pass
            if "decimals" in kv:
                try:
                    cfg["decimals"] = int(kv["decimals"])
                except ValueError:
                    pass
            if "unit_idx" in kv:
                try:
                    cfg["unit_idx"] = int(kv["unit_idx"])
                except ValueError:
                    pass
            if kv.get("layer", "").strip():
                cfg["layer"] = kv["layer"].strip()
            if "clear" in kv:
                cfg["clear"] = (kv["clear"].strip() == "1")
            if "scale" in kv:
                try:
                    cfg["scale"] = float(kv["scale"])
                except ValueError:
                    pass
            break
    return cfg

PI = 3.14159265358979323846
HALF_PI = 1.57079632679489661923

def py_atan(x):
    if x <= 0.0:
        return 0.0 if x == 0.0 else -py_atan(-x)
    if x >= 1.0:
        return HALF_PI - py_atan(1.0 / x)
    if x >= 0.2679491924311227:
        num = x * 1.7320508075688772 - 1.0
        den = 1.7320508075688772 + x
        return (PI / 6.0) + py_atan(num / den)
    x2 = x * x
    term = x
    total = x
    for k in range(1, 15):
        term *= -x2
        total += term / (2 * k + 1)
    return total

def py_sin(x):
    term = x
    total = x
    x2 = x * x
    for k in range(1, 14):
        term *= -x2 / ((2 * k) * (2 * k + 1))
        total += term
    return total

def extract_vertices_and_closed(ent):
    snap = ent.snapshot
    data = snap.get(ent.kind, snap)
    is_closed = bool(data.get("is_closed", False) or data.get("closed", False))
    elevation = float(data.get("elevation", 0.0))

    raw_verts = data.get("vertices") or []
    verts = []
    for v in raw_verts:
        if isinstance(v, dict):
            loc = v.get("location") if isinstance(v.get("location"), dict) else v
            x = float(loc.get("x", 0.0))
            y = float(loc.get("y", 0.0))
            bulge = float(v.get("bulge", 0.0))
            verts.append((x, y, bulge))
        elif isinstance(v, (list, tuple)) and len(v) >= 2:
            x = float(v[0])
            y = float(v[1])
            bulge = float(v[2]) if len(v) >= 3 else 0.0
            verts.append((x, y, bulge))

    if len(verts) >= 3 and not is_closed:
        if abs(verts[0][0] - verts[-1][0]) <= 1e-9 and abs(verts[0][1] - verts[-1][1]) <= 1e-9:
            is_closed = True

    return verts, is_closed, elevation

def area_and_centroid(verts):
    n = len(verts)
    twice_signed_area = 0.0
    cx_acc = 0.0
    cy_acc = 0.0
    arc_signed_area = 0.0

    for i in range(n):
        x1, y1, bulge = verts[i]
        x2, y2, _ = verts[(i + 1) % n]

        cross = x1 * y2 - x2 * y1
        twice_signed_area += cross
        cx_acc += (x1 + x2) * cross
        cy_acc += (y1 + y2) * cross

        if abs(bulge) >= 1e-12:
            dx = x2 - x1
            dy = y2 - y1
            chord = (dx * dx + dy * dy) ** 0.5
            if chord >= 1e-12:
                theta = 4.0 * py_atan(abs(bulge))
                sin_half = py_sin(theta * 0.5)
                if abs(sin_half) >= 1e-12:
                    radius = chord / (2.0 * sin_half)
                    seg_area = 0.5 * (radius * radius) * (theta - py_sin(theta))
                    arc_signed_area += seg_area if bulge >= 0.0 else -seg_area

    poly_signed_area = 0.5 * twice_signed_area
    total_area = abs(poly_signed_area + arc_signed_area)

    if abs(twice_signed_area) >= 1e-12:
        cx = cx_acc / (3.0 * twice_signed_area)
        cy = cy_acc / (3.0 * twice_signed_area)
    else:
        cx = sum(v[0] for v in verts) / n
        cy = sum(v[1] for v in verts) / n

    return total_area, (cx, cy)

cfg = load_dcl_settings()
prefix_text = cfg["prefix"]
raw_height = cfg["height"]
scl = float(cfg.get("scale", 0.2))
text_height = raw_height * scl
decimals = cfg["decimals"]
text_layer = cfg["layer"]
clear_existing = cfg["clear"]
unit_idx = cfg["unit_idx"] if 0 <= cfg["unit_idx"] and cfg["unit_idx"] <= len(UNIT_OPTIONS) - 1 else 0
unit_suffix, conv_factor = UNIT_OPTIONS[unit_idx]

targets = list(doc.selection) if len(doc.selection) >= 1 else list(doc.entities)
created = 0

with doc.transaction("Label Closed Polyline Areas"):
    ocs.ensure_layer(text_layer, 7)

    if clear_existing:
        for old_ent in list(doc.entities):
            if old_ent.layer == text_layer and old_ent.kind in ("MText", "Text"):
                doc.delete_entity(old_ent)

    # Index existing linked labels by owner handle so re-labeling replaces them cleanly
    existing_linked = {}
    for old_ent in list(doc.entities):
        if old_ent.kind in ("MText", "Text"):
            kv = parse_xdata_dict(ocs.read_record(old_ent.handle, CFG_APP))
            if kv.get("tool") == "AREA_LABEL" and "owner" in kv:
                existing_linked[kv["owner"]] = old_ent

    for ent in targets:
        if ent.kind not in ("LwPolyline", "Polyline2D", "Polyline"):
            continue

        verts, is_closed, elevation = extract_vertices_and_closed(ent)
        if not is_closed or not (len(verts) >= 3):
            continue

        area, (cx, cy) = area_and_centroid(verts)
        if area <= 0.0:
            continue

        owner_tag = str(ent.handle)
        if owner_tag in existing_linked:
            try:
                doc.delete_entity(existing_linked[owner_tag])
            except Exception:
                pass

        # Save settings directly onto the polygon via XDATA
        ocs.write_record(
            ent.handle,
            CFG_APP,
            [
                {"kind": "String", "value": "tool=AREA_LINK"},
                {"kind": "String", "value": f"prefix={prefix_text}"},
                {"kind": "String", "value": f"height={raw_height}"},
                {"kind": "String", "value": f"decimals={decimals}"},
                {"kind": "String", "value": f"unit_idx={unit_idx}"},
                {"kind": "String", "value": f"layer={text_layer}"},
                {"kind": "String", "value": f"scale={scl}"},
            ],
        )

        val = area * conv_factor
        label_text = f"{prefix_text}{val:,.{decimals}f}{unit_suffix}"

        mtext = doc.create_entity(
            "MText",
            text=label_text,
            insertion={"x": cx, "y": cy, "z": elevation},
            height=text_height,
            rectangle_width=0.0,
            attachment_point="MiddleCenter",
        )
        mtext.layer = text_layer

        # Tag the label with its owner polygon handle
        ocs.write_record(
            mtext.handle,
            CFG_APP,
            [
                {"kind": "String", "value": "tool=AREA_LABEL"},
                {"kind": "String", "value": f"owner={owner_tag}"},
            ],
        )
        created += 1

print(f"Labeled & linked {created} closed polyline(s) on '{text_layer}' (H={text_height:.3f}m).")
