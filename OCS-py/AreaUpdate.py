import ocs

doc = ocs.active_document
CFG_APP = "OCS_PY_CFG"

UNIT_OPTIONS = [
    (" m²", 1.0),
    (" ha", 0.0001),
    (" sq.m", 1.0),
    ("", 1.0),
]

PI = 3.14159265358979323846
HALF_PI = 1.57079632679489661923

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

linked_polys = []
labels_by_owner = {}

for ent in doc.entities:
    kv = parse_xdata_dict(ocs.read_record(ent.handle, CFG_APP))
    tool = kv.get("tool")
    if tool == "AREA_LINK" and ent.kind in ("LwPolyline", "Polyline2D", "Polyline"):
        linked_polys.append((ent, kv))
    elif tool == "AREA_LABEL" and ent.kind in ("MText", "Text") and "owner" in kv:
        labels_by_owner.setdefault(kv["owner"], []).append(ent)

if not linked_polys:
    print("AREA_UPD: No XDATA-linked polygons found in this drawing.")
else:
    updated = 0
    with doc.transaction("Update Linked Area Labels"):
        for poly, kv in linked_polys:
            owner_tag = str(poly.handle)

            # Delete old linked label(s) for this polygon
            for old_lbl in labels_by_owner.get(owner_tag, []):
                try:
                    doc.delete_entity(old_lbl)
                except Exception:
                    pass

            verts, is_closed, elevation = extract_vertices_and_closed(poly)
            if not is_closed or not (len(verts) >= 3):
                continue

            area, (cx, cy) = area_and_centroid(verts)
            if area <= 0.0:
                continue

            prefix_text = kv.get("prefix", "")
            raw_height = float(kv.get("height", 2.5))
            scl = float(kv.get("scale", 0.2))
            text_height = raw_height * scl
            decimals = int(kv.get("decimals", 2))
            text_layer = kv.get("layer", "AREA-FIELDS")
            unit_idx = int(kv.get("unit_idx", 0))
            if not (0 <= unit_idx and unit_idx <= len(UNIT_OPTIONS) - 1):
                unit_idx = 0
            unit_suffix, conv_factor = UNIT_OPTIONS[unit_idx]

            ocs.ensure_layer(text_layer, 7)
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

            ocs.write_record(
                mtext.handle,
                CFG_APP,
                [
                    {"kind": "String", "value": "tool=AREA_LABEL"},
                    {"kind": "String", "value": f"owner={owner_tag}"},
                ],
            )
            updated += 1

    print(f"AREA_UPD: Updated {updated} linked polygon area label(s).")
