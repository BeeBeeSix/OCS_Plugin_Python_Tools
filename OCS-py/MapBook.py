import ocs

doc = ocs.active_document

CFG_LAYER = "OCS-PY-CFG-MAPBOOK"
CFG_APP = "OCS_PY_CFG"

def ceil_int(val):
    i = int(val)
    return i if (val <= 0.0 or val == i) else (i + 1)

def pad2(n):
    return f"0{n}" if n < 10 else f"{n}"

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

def load_mapbook_settings():
    cfg = {
        "min_x": 0.0,
        "min_y": 0.0,
        "max_x": 0.0,
        "max_y": 0.0,
        "scale": 2500.0,
        "overlap": 10.0,
        "vp_w": 380.0,
        "vp_h": 250.0,
        "vp_cx": 210.0,
        "vp_cy": 158.0,
        "blk_name": "A3L-MAPBOOK",
        "att_tag": "MB-ID",
        "clear": True,
    }
    for ent in doc.entities:
        if ent.kind == "Point" and ent.layer == CFG_LAYER:
            kv = parse_xdata_dict(ocs.read_record(ent.handle, CFG_APP))
            for fkey in ("min_x", "min_y", "max_x", "max_y", "scale", "overlap", "vp_w", "vp_h", "vp_cx", "vp_cy"):
                if fkey in kv:
                    try:
                        cfg[fkey] = float(kv[fkey])
                    except ValueError:
                        pass
            for skey in ("blk_name", "att_tag"):
                if kv.get(skey, "").strip():
                    cfg[skey] = kv[skey].strip()
            if "clear" in kv:
                cfg["clear"] = (kv["clear"].strip() == "1")
            break
    return cfg

def extent_from_selection():
    xs = []
    ys = []
    for ent in doc.selection:
        if ent.kind in ("LwPolyline", "Polyline2D", "Polyline"):
            snap = ent.snapshot
            data = snap.get(ent.kind, snap)
            for v in (data.get("vertices") or []):
                if isinstance(v, dict):
                    loc = v.get("location") if isinstance(v.get("location"), dict) else v
                    xs.append(float(loc.get("x", 0.0)))
                    ys.append(float(loc.get("y", 0.0)))
                elif isinstance(v, (list, tuple)) and len(v) >= 2:
                    xs.append(float(v[0]))
                    ys.append(float(v[1]))
    if len(xs) >= 2 and (max(xs) > min(xs)) and (max(ys) > min(ys)):
        return min(xs), min(ys), max(xs), max(ys)
    return None

def lock_viewport(vp):
    editable = set(vp.coverage.get("editable", []))
    for prop in ("display_locked", "locked", "is_locked"):
        if prop in editable:
            with doc.transaction("Lock MapBook Viewport"):
                setattr(vp, prop, True)
            return

cfg = load_mapbook_settings()
min_x = cfg["min_x"]
min_y = cfg["min_y"]
max_x = cfg["max_x"]
max_y = cfg["max_y"]

sel_ext = extent_from_selection()
if sel_ext is not None:
    min_x, min_y, max_x, max_y = sel_ext

if abs(max_x - min_x) < 1e-6 or abs(max_y - min_y) < 1e-6:
    raise RuntimeError(
        "No MapBook area set. Click Pick MapBook Area and select your boundary rectangle first."
    )

scale = cfg["scale"]
overlap_pct = cfg["overlap"]
vp_w_mm = cfg["vp_w"]
vp_h_mm = cfg["vp_h"]
vp_cx_mm = cfg["vp_cx"]
vp_cy_mm = cfg["vp_cy"]
blk_name = cfg["blk_name"]
att_tag = cfg["att_tag"]
clear_old = cfg["clear"]

if scale <= 0.0 or vp_w_mm <= 0.0 or vp_h_mm <= 0.0:
    raise RuntimeError("Scale and viewport width/height must be positive.")

if overlap_pct < 0.0 or overlap_pct >= 95.0:
    raise RuntimeError("Overlap % must be between 0 and 94.")

ground_w = (vp_w_mm / 1000.0) * scale
ground_h = (vp_h_mm / 1000.0) * scale

keep_ratio = 1.0 - (overlap_pct / 100.0)
step_x = ground_w * keep_ratio
step_y = ground_h * keep_ratio

span_x = max(0.0, max_x - min_x)
span_y = max(0.0, max_y - min_y)

cols = 1 if span_x <= ground_w else ceil_int((span_x - ground_w) / step_x) + 1
rows = 1 if span_y <= ground_h else ceil_int((span_y - ground_h) / step_y) + 1

if cols * rows > 200:
    raise RuntimeError(f"Grid exceeds 200 sheets ({rows} x {cols}). Increase scale or reduce area.")

LY = doc.layouts
B = doc.blocks
has_block = blk_name in B
scale_str = f"1:{scale:g}"

block_attdefs = []
if has_block:
    with doc.transaction("Prepare MapBook Title Block"):
        for member in B[blk_name].get("entities", []):
            if member.get("kind") == "AttributeDefinition":
                attdef = doc.entities[member["handle"]]
                tag = getattr(attdef, "tag", "")
                default_val = getattr(attdef, "default_value", "")
                pt = getattr(attdef, "insertion_point", (0.0, 0.0, 0.0))
                hgt = getattr(attdef, "height", 2.5)
                rot = getattr(attdef, "rotation", 0.0)
                lyr = getattr(attdef, "layer", "0")
                tsty = getattr(attdef, "text_style", None)
                block_attdefs.append((tag, default_val, pt, hgt, rot, lyr, tsty))
                if tag.upper() in (att_tag.upper(), "MB-SCALE"):
                    try:
                        attdef.default_value = ""
                    except Exception:
                        pass

ocs.ensure_layer("MAPBOOK-GRID", 4)
if "MAPBOOK-VPORTS" not in doc.layers:
    doc.layers.create("MAPBOOK-VPORTS", color=5, plottable=False)

LY.current = "Model"

if clear_old:
    for ent in list(doc.entities):
        if ent.layer == "MAPBOOK-GRID":
            doc.delete_entity(ent)
    for lname in list(LY.names()):
        if len(lname) == 7 and lname[0] == "R" and lname[3] == "-" and lname[4] == "C":
            LY.delete(lname)

created_layouts = []

for r in range(rows):
    tile_top = max_y - (r * step_y)
    tile_bot = tile_top - ground_h
    cy = 0.5 * (tile_top + tile_bot)

    for c in range(cols):
        tile_left = min_x + (c * step_x)
        tile_right = tile_left + ground_w
        cx = 0.5 * (tile_left + tile_right)

        lay_name = f"R{pad2(r + 1)}-C{pad2(c + 1)}"

        # 1. Draw sheet index rectangle & label in Model Space
        LY.current = "Model"
        rect_h = ocs.add_closed_polyline(
            [
                [tile_left, tile_bot],
                [tile_right, tile_bot],
                [tile_right, tile_top],
                [tile_left, tile_top],
            ],
            0.0,
        )
        ocs.set_entity_layer(rect_h, "MAPBOOK-GRID")

        lbl_h = ocs.add_text_centered(
            lay_name,
            cx,
            cy,
            0.0,
            ground_h * 0.08,
            0.0,
        )
        ocs.set_entity_layer(lbl_h, "MAPBOOK-GRID")

        # 2. Create A3 Landscape layout (420 x 297 mm)
        if lay_name in LY:
            LY.delete(lay_name)
        before_handles = set(ocs.entity_handles())
        LY.create(lay_name)
        LY.set_page(lay_name, paper_size=(420.0, 297.0), rotation=0, scale=(1, 1))
        LY.current = lay_name

        ps_owner = None
        for h in ocs.entity_handles():
            if h not in before_handles:
                desc = ocs.entity_descriptor(h) or {}
                if desc.get("owner_handle"):
                    ps_owner = desc["owner_handle"]
                    break

        # 3. Insert title block at (0, 0, 0) & create all AttributeEntities (MB-ID, MB-SCALE, etc.)
        if has_block:
            ins = doc.create_entity(
                "Insert",
                block_name=blk_name,
                insert_point={"x": 0.0, "y": 0.0, "z": 0.0},
            )
            for tag, default_val, pt, hgt, rot, lyr, tsty in block_attdefs:
                tag_up = tag.upper()
                if att_tag and tag_up == att_tag.upper():
                    val = lay_name
                elif tag_up == "MB-SCALE":
                    val = scale_str
                else:
                    val = default_val

                att_kwargs = dict(
                    owner_handle=ins.handle,
                    tag=tag,
                    value=val,
                    insertion_point={"x": pt[0], "y": pt[1], "z": pt[2] if len(pt) > 2 else 0.0},
                    height=hgt,
                    rotation=rot,
                    layer=lyr,
                )
                if tsty:
                    att_kwargs["text_style"] = tsty

                try:
                    doc.create_entity("AttributeEntity", **att_kwargs)
                except Exception:
                    doc.create_entity(
                        "AttributeEntity",
                        owner_handle=ins.handle,
                        tag=tag,
                        value=val,
                        insertion_point={"x": pt[0], "y": pt[1], "z": pt[2] if len(pt) > 2 else 0.0},
                        height=hgt,
                    )

        # 4. Create paper-space Viewport owned by this layout's paper-space block & lock it
        vp_kwargs = dict(
            center=(vp_cx_mm, vp_cy_mm, 0.0),
            width=vp_w_mm,
            height=vp_h_mm,
            view_center=(cx, cy, 0.0),
            view_height=ground_h,
        )
        if ps_owner is not None:
            vp_kwargs["owner_handle"] = ps_owner

        vp = doc.create_entity("Viewport", **vp_kwargs)
        ocs.set_entity_layer(vp.handle, "MAPBOOK-VPORTS")
        lock_viewport(vp)

        # 5. Zoom this paper-space layout to extents
        try:
            doc.command("ZOOM E")
        except Exception:
            pass

        created_layouts.append(lay_name)

LY.current = "Model"
print(
    f"MapBook generated {len(created_layouts)} layouts ({rows} rows x {cols} cols) "
    f"at {scale_str} ({overlap_pct:g}% overlap): {created_layouts[0]} .. {created_layouts[-1]}"
)
