import ocs

doc = ocs.active_document

CFG_LAYER = "OCS-PY-CFG-GTD"
CFG_APP = "OCS_PY_CFG"

USE_ARIAL_LENGTHS = True
TEXT_HEIGHT_FACTOR = 2.5
HALF_PI = 1.5707963267948966  # +90 degrees in radians (reads from the right)

def load_gtd_settings():
    cfg = {
        "gs": 200.0,
        "tl": True,
        "lel": True,
        "rl": True,
        "bl": True,
        "ds": 0.2,
    }
    live_ds = None
    for ent in doc.entities:
        if ent.kind == "Point" and ent.layer == "OCS-PY-LIVE-SCALE":
            rec = ocs.read_record(ent.handle, CFG_APP)
            if rec:
                items = rec.get("values", []) if isinstance(rec, dict) else rec
                for item in items:
                    val = str(item.get("value", "")) if isinstance(item, dict) else str(item)
                    if val.startswith("scale="):
                        try:
                            live_ds = float(val.split("=", 1)[1])
                        except ValueError:
                            pass
        elif ent.kind == "Point" and ent.layer == CFG_LAYER:
            rec = ocs.read_record(ent.handle, CFG_APP)
            if rec:
                items = rec.get("values", []) if isinstance(rec, dict) else rec
                for item in items:
                    val = str(item.get("value", "")) if isinstance(item, dict) else str(item)
                    if "=" in val:
                        k, v = val.split("=", 1)
                        if k == "gs":
                            cfg["gs"] = float(v)
                        elif k == "tl":
                            cfg["tl"] = (v.strip() == "1")
                        elif k == "lel":
                            cfg["lel"] = (v.strip() == "1")
                        elif k == "rl":
                            cfg["rl"] = (v.strip() == "1")
                        elif k == "bl":
                            cfg["bl"] = (v.strip() == "1")
                        elif k == "ds":
                            cfg["ds"] = float(v)

    if live_ds is not None and live_ds > 0.0:
        cfg["ds"] = live_ds
    return cfg


def tick_length_multiplier(max_coord, arial=True):
    thresholds = [100, 1000, 10000, 100000, 1000000, 10000000]
    vals = [13.0, 14.5, 16.0, 17.5, 18.0, 19.5, 21.0] if arial else [19.0, 20.5, 22.0, 23.5, 25.0, 26.5, 28.0]
    for limit, length in zip(thresholds, vals):
        if max_coord < limit:
            return length
    return vals[-1]

def extract_xy(pt):
    if isinstance(pt, dict):
        return float(pt.get("x", 0.0)), float(pt.get("y", 0.0))
    return float(pt[0]), float(pt[1])

done = doc.resume()

if done is None:
    print("MY_GTD: Pick SW corner, then NE corner...")
    doc.request_drag(["Pick SW extent", "Pick NE extent"], [], "line", "gtd")
else:
    pts = done.get("points") or []
    if len(pts) < 2:
        print("MY_GTD: Cancelled or fewer than 2 points picked.")
    else:
        cfg = load_gtd_settings()
        gs = cfg["gs"]
        ds = cfg["ds"] if cfg["ds"] > 0 else 1.0

        x_a, y_a = extract_xy(pts[0])
        x_b, y_b = extract_xy(pts[1])
        e1, e2 = min(x_a, x_b), max(x_a, x_b)
        n1, n2 = min(y_a, y_b), max(y_a, y_b)

        ch = tick_length_multiplier(e2, USE_ARIAL_LENGTHS)
        nch = tick_length_multiplier(n2, USE_ARIAL_LENGTHS)
        tick_e = ch * ds
        tick_n = nch * ds
        txt_h = TEXT_HEIGHT_FACTOR * ds
        clearance = 0.5 * ds

        ns1 = gs * int(n1 // gs)
        if ns1 < n1:
            ns1 += gs
        ns2 = gs * int(n2 // gs)
        if ns2 > n2:
            ns2 -= gs

        es1 = gs * int(e1 // gs)
        if es1 < e1:
            es1 += gs
        es2 = gs * int(e2 // gs)
        if es2 > e2:
            es2 -= gs

        eastings = []
        cur_e = es1
        while cur_e <= es2 + 1e-6:
            eastings.append(cur_e)
            cur_e += gs

        northings = []
        cur_n = ns1
        while cur_n <= ns2 + 1e-6:
            northings.append(cur_n)
            cur_n += gs

        with doc.transaction("Generate Grid Ticks & Labels"):
            ocs.ensure_layer("DEFPOINTS", 7)
            ocs.ensure_layer("GRID", 1)
            ocs.ensure_layer("GRID-labels", 7)

            # 1. Border rectangle on DEFPOINTS
            corners = [(e1, n1), (e2, n1), (e2, n2), (e1, n2)]
            for i in range(4):
                p1 = corners[i]
                p2 = corners[(i + 1) % 4]
                seg = doc.create_entity(
                    "Line",
                    start={"x": p1[0], "y": p1[1], "z": 0.0},
                    end={"x": p2[0], "y": p2[1], "z": 0.0},
                )
                seg.layer = "DEFPOINTS"

            # 2. Interior grid crosses on GRID (Red)
            cross_half = 1.5 * ds
            for gx in eastings:
                for gy in northings:
                    h_line = doc.create_entity(
                        "Line",
                        start={"x": gx - cross_half, "y": gy, "z": 0.0},
                        end={"x": gx + cross_half, "y": gy, "z": 0.0},
                    )
                    v_line = doc.create_entity(
                        "Line",
                        start={"x": gx, "y": gy - cross_half, "z": 0.0},
                        end={"x": gx, "y": gy + cross_half, "z": 0.0},
                    )
                    h_line.layer = "GRID"
                    v_line.layer = "GRID"

            # 3. Easting ticks & labels (Vertical: +90 deg = +HALF_PI, "above" / left of tick line)
            for gx in eastings:
                label_e = f"{gx:.0f} mE"
                if cfg["bl"]:
                    t_b = doc.create_entity(
                        "Line",
                        start={"x": gx, "y": n1, "z": 0.0},
                        end={"x": gx, "y": n1 + tick_e, "z": 0.0},
                    )
                    t_b.layer = "GRID"
                    lbl_b = doc.create_entity(
                        "MText",
                        text=label_e,
                        insertion={"x": gx - clearance, "y": n1 + clearance, "z": 0.0},
                        height=txt_h,
                        rectangle_width=0.0,
                        rotation=HALF_PI,
                        attachment_point="BottomLeft",
                    )
                    lbl_b.layer = "GRID-labels"

                if cfg["tl"]:
                    t_t = doc.create_entity(
                        "Line",
                        start={"x": gx, "y": n2, "z": 0.0},
                        end={"x": gx, "y": n2 - tick_e, "z": 0.0},
                    )
                    t_t.layer = "GRID"
                    lbl_t = doc.create_entity(
                        "MText",
                        text=label_e,
                        insertion={"x": gx - clearance, "y": n2 - clearance, "z": 0.0},
                        height=txt_h,
                        rectangle_width=0.0,
                        rotation=HALF_PI,
                        attachment_point="BottomRight",
                    )
                    lbl_t.layer = "GRID-labels"

            # 4. Northing ticks & labels (Horizontal: 0.0 radians, sitting just above tick line)
            for gy in northings:
                label_n = f"{gy:.0f} mN"
                if cfg["lel"]:
                    t_l = doc.create_entity(
                        "Line",
                        start={"x": e1, "y": gy, "z": 0.0},
                        end={"x": e1 + tick_n, "y": gy, "z": 0.0},
                    )
                    t_l.layer = "GRID"
                    lbl_l = doc.create_entity(
                        "MText",
                        text=label_n,
                        insertion={"x": e1 + clearance, "y": gy + clearance, "z": 0.0},
                        height=txt_h,
                        rectangle_width=0.0,
                        rotation=0.0,
                        attachment_point="BottomLeft",
                    )
                    lbl_l.layer = "GRID-labels"

                if cfg["rl"]:
                    t_r = doc.create_entity(
                        "Line",
                        start={"x": e2, "y": gy, "z": 0.0},
                        end={"x": e2 - tick_n, "y": gy, "z": 0.0},
                    )
                    t_r.layer = "GRID"
                    lbl_r = doc.create_entity(
                        "MText",
                        text=label_n,
                        insertion={"x": e2 - clearance, "y": gy + clearance, "z": 0.0},
                        height=txt_h,
                        rectangle_width=0.0,
                        rotation=0.0,
                        attachment_point="BottomRight",
                    )
                    lbl_r.layer = "GRID-labels"

        print(f"MY_GTD: Created {len(eastings)}x{len(northings)} grid (spacing={gs:.0f}m) on RED GRID / GRID-labels.")
