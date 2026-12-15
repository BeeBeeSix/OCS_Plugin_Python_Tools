import ocs

doc = ocs.active_document

# --- Default Configuration (overridden automatically by AREADLG DCL settings) ---
CFG_LAYER = "OCS-PY-CFG"
CFG_APP = "OCS_AREA_CFG"

UNIT_OPTIONS = [
    (" m²", 1.0),
    (" ha", 0.0001),
    (" sq.m", 1.0),
    ("", 1.0),
]

def load_dcl_settings():
    cfg = {
        "prefix": "",
        "height": 2.5,
        "decimals": 2,
        "unit_idx": 0,
        "layer": "AREA-FIELDS",
        "clear": True,
    }
    for ent in doc.entities:
        if ent.kind == "Point" and ent.layer == CFG_LAYER:
            rec = ocs.read_record(ent.handle, CFG_APP)
            if rec:
                items = rec.get("values", []) if isinstance(rec, dict) else rec
                for item in items:
                    val = str(item.get("value", "")) if isinstance(item, dict) else str(item)
                    if "=" in val:
                        k, v = val.split("=", 1)
                        if k == "prefix":
                            cfg["prefix"] = v
                        elif k == "height":
                            try:
                                cfg["height"] = float(v)
                            except ValueError:
                                pass
                        elif k == "decimals":
                            try:
                                cfg["decimals"] = int(v)
                            except ValueError:
                                pass
                        elif k == "unit_idx":
                            try:
                                cfg["unit_idx"] = int(v)
                            except ValueError:
                                pass
                        elif k == "layer" and v.strip():
                            cfg["layer"] = v.strip()
                        elif k == "clear":
                            cfg["clear"] = (v.strip() == "1")
            break
    return cfg

PI = 3.14159265358979323846
HALF_PI = 1.57079632679489661923

def py_atan(x):
    if x < 0.0:
        return -py_atan(-x)
    if x > 1.0:
        return HALF_PI - py_atan(1.0 / x)
    if x > 0.2679491924311227:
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
        if abs(verts[0][0] - verts[-1][0]) < 1e-9 and abs(verts[0][1] - verts[-1][1]) < 1e-9:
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

        if abs(bulge) > 1e-12:
            dx = x2 - x1
            dy = y2 - y1
            chord = (dx * dx + dy * dy) ** 0.5
            if chord > 0.0:
                theta = 4.0 * py_atan(abs(bulge))
                sin_half = py_sin(theta * 0.5)
                if abs(sin_half) > 1e-12:
                    radius = chord / (2.0 * sin_half)
                    seg_area = 0.5 * (radius * radius) * (theta - py_sin(theta))
                    arc_signed_area += seg_area if bulge > 0.0 else -seg_area

    poly_signed_area = 0.5 * twice_signed_area
    total_area = abs(poly_signed_area + arc_signed_area)

    if abs(twice_signed_area) > 1e-12:
        cx = cx_acc / (3.0 * twice_signed_area)
        cy = cy_acc / (3.0 * twice_signed_area)
    else:
        cx = sum(v[0] for v in verts) / n
        cy = sum(v[1] for v in verts) / n

    return total_area, (cx, cy)

cfg = load_dcl_settings()
prefix_text = cfg["prefix"]
text_height = cfg["height"]
decimals = cfg["decimals"]
text_layer = cfg["layer"]
clear_existing = cfg["clear"]
unit_idx = cfg["unit_idx"] if 0 <= cfg["unit_idx"] < len(UNIT_OPTIONS) else 0
unit_suffix, conv_factor = UNIT_OPTIONS[unit_idx]

targets = list(doc.selection) if len(doc.selection) > 0 else list(doc.entities)
created = 0

with doc.transaction("Label Closed Polyline Areas"):
    existing_layers = {
        layer["name"] if isinstance(layer, dict) else getattr(layer, "name", str(layer))
        for layer in doc.layers
    }
    if text_layer not in existing_layers:
        if hasattr(doc.layers, "create"):
            doc.layers.create(text_layer)
        elif hasattr(doc.layers, "add"):
            doc.layers.add(text_layer)
        elif hasattr(doc, "create_layer"):
            doc.create_layer(text_layer)

    if clear_existing:
        for old_ent in list(doc.entities):
            if old_ent.layer == text_layer and old_ent.kind in ("MText", "Text"):
                doc.delete_entity(old_ent)

    for ent in targets:
        if ent.kind not in ("LwPolyline", "Polyline2D", "Polyline"):
            continue

        verts, is_closed, elevation = extract_vertices_and_closed(ent)
        if not is_closed or len(verts) < 3:
            continue

        area, (cx, cy) = area_and_centroid(verts)
        if area <= 0.0:
            continue

        val = area * conv_factor
        label_text = f"{prefix_text}{val:,.{decimals}f}{unit_suffix}"

        mtext = doc.create_entity(
            "MText",
            text=label_text,
            insertion={"x": cx, "y": cy, "z": elevation},
            height=text_height,
            attachment_point="MiddleCenter",
        )
        mtext.layer = text_layer
        created += 1

print(f"Labeled {created} closed polyline(s) on '{text_layer}' (Prefix='{prefix_text}', H={text_height}, dec={decimals}, unit='{unit_suffix.strip()}').")
