import ocs

doc = ocs.active_document

CFG_LAYER = "OCS-PY-CFG-TXTCURVE"
CFG_APP = "OCS_PY_CFG"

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

def py_atan2(y, x):
    if x >= 0.0:
        if x == 0.0:
            if y >= 0.0:
                return 0.0 if y == 0.0 else HALF_PI
            return -HALF_PI
        return py_atan(y / x)
    if y >= 0.0:
        return py_atan(y / x) + PI
    return py_atan(y / x) - PI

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

def load_settings():
    cfg = {
        "text": "TEXT ALONG SPLINE",
        "height": 2.5,
        "spacing": 1.0,
        "offset": 0.5,
        "layer": "CURVE-TEXT",
        "reverse": False,
        "scale": 0.2,
    }
    live_scl = None
    for ent in doc.entities:
        if ent.kind == "Point" and ent.layer == "OCS-PY-LIVE-SCALE":
            kv = parse_xdata_dict(ocs.read_record(ent.handle, CFG_APP))
            if "scale" in kv:
                try:
                    live_scl = float(kv["scale"])
                except ValueError:
                    pass
        elif ent.kind == "Point" and ent.layer == CFG_LAYER:
            kv = parse_xdata_dict(ocs.read_record(ent.handle, CFG_APP))
            if kv.get("text"):
                cfg["text"] = kv["text"]
            if "height" in kv:
                try:
                    cfg["height"] = float(kv["height"])
                except ValueError:
                    pass
            if "spacing" in kv:
                try:
                    cfg["spacing"] = float(kv["spacing"])
                except ValueError:
                    pass
            if "offset" in kv:
                try:
                    cfg["offset"] = float(kv["offset"])
                except ValueError:
                    pass
            if kv.get("layer", "").strip():
                cfg["layer"] = kv["layer"].strip()
            if "reverse" in kv:
                cfg["reverse"] = (kv["reverse"].strip() == "1")
            if "scale" in kv:
                try:
                    cfg["scale"] = float(kv["scale"])
                except ValueError:
                    pass

    if live_scl is not None and live_scl > 0.0:
        cfg["scale"] = live_scl
    return cfg



def char_width_factor(ch):
    if ch in " iIl1.,;:'!|":
        return 0.45
    if ch in " fjrt()-/[]":
        return 0.58
    if ch in " MWmw@#%&":
        return 1.08
    if ord(ch) >= 0x2E80:
        return 1.12
    return 0.82

def eval_bspline(degree, knots, ctrl_pts, weights=None, num_samples=350):
    n_pts = len(ctrl_pts)
    if n_pts == 0:
        return []
    if n_pts == 1 or degree <= 0:
        return list(ctrl_pts)

    p = min(degree, n_pts - 1)
    if not (len(knots) >= n_pts + p + 1):
        knots = [0.0] * (p + 1)
        interior = n_pts - p - 1
        for j in range(1, interior + 1):
            knots.append(float(j) / float(interior + 1))
        knots.extend([1.0] * (p + 1))

    u_min = float(knots[p])
    u_max = float(knots[n_pts])
    if u_max <= u_min:
        return list(ctrl_pts)

    w = [float(weights[i]) for i in range(n_pts)] if weights and len(weights) == n_pts else [1.0] * n_pts
    sampled = []

    for s in range(num_samples + 1):
        u = (u_max - 1e-9) if s == num_samples else (u_min + (u_max - u_min) * (float(s) / float(num_samples)))
        N = [0.0] * (n_pts + p + 1)
        for i in range(len(knots) - 1):
            if knots[i] <= u and u <= knots[i + 1] and knots[i] != knots[i + 1]:
                if not (u >= knots[i + 1]) or abs(u - u_max) <= 1e-7:
                    N[i] = 1.0

        for k in range(1, p + 1):
            N_next = [0.0] * (n_pts + p + 1)
            for i in range(n_pts):
                d1 = knots[i + k] - knots[i]
                d2 = knots[i + k + 1] - knots[i + 1]
                c1 = ((u - knots[i]) / d1) * N[i] if abs(d1) >= 1e-12 else 0.0
                c2 = ((knots[i + k + 1] - u) / d2) * N[i + 1] if abs(d2) >= 1e-12 else 0.0
                N_next[i] = c1 + c2
            N = N_next

        wx = wy = wz = w_sum = 0.0
        for i in range(n_pts):
            bw = N[i] * w[i]
            if bw != 0.0:
                wx += bw * ctrl_pts[i][0]
                wy += bw * ctrl_pts[i][1]
                wz += bw * ctrl_pts[i][2]
                w_sum += bw

        if abs(w_sum) >= 1e-12:
            sampled.append((wx / w_sum, wy / w_sum, wz / w_sum))

    return sampled

def eval_interpolating_spline(fit_pts, samples_per_seg=90):
    n = len(fit_pts)
    if n <= 1:
        return list(fit_pts)
    if n == 2:
        p0, p1 = fit_pts[0], fit_pts[1]
        return [
            (
                p0[0] + (p1[0] - p0[0]) * (i / float(samples_per_seg)),
                p0[1] + (p1[1] - p0[1]) * (i / float(samples_per_seg)),
                p0[2] + (p1[2] - p0[2]) * (i / float(samples_per_seg)),
            )
            for i in range(samples_per_seg + 1)
        ]

    t = [0.0]
    for i in range(1, n):
        dx = fit_pts[i][0] - fit_pts[i - 1][0]
        dy = fit_pts[i][1] - fit_pts[i - 1][1]
        dz = fit_pts[i][2] - fit_pts[i - 1][2]
        d = (dx * dx + dy * dy + dz * dz) ** 0.5
        t.append(t[-1] + (d if d >= 1e-9 else 1e-9))

    def solve_1d(vals):
        h = [t[i + 1] - t[i] for i in range(n - 1)]
        alpha = [0.0] * n
        for i in range(1, n - 1):
            alpha[i] = (3.0 / h[i]) * (vals[i + 1] - vals[i]) - (3.0 / h[i - 1]) * (vals[i] - vals[i - 1])

        l = [1.0] + [0.0] * (n - 1)
        mu = [0.0] * n
        z = [0.0] * n
        for i in range(1, n - 1):
            l[i] = 2.0 * (t[i + 1] - t[i - 1]) - h[i - 1] * mu[i - 1]
            mu[i] = h[i] / l[i]
            z[i] = (alpha[i] - h[i - 1] * z[i - 1]) / l[i]
        l[n - 1] = 1.0

        c = [0.0] * n
        b = [0.0] * (n - 1)
        d_coef = [0.0] * (n - 1)
        for j in range(n - 2, -1, -1):
            c[j] = z[j] - mu[j] * c[j + 1]
            b[j] = (vals[j + 1] - vals[j]) / h[j] - h[j] * (c[j + 1] + 2.0 * c[j]) / 3.0
            d_coef[j] = (c[j + 1] - c[j]) / (3.0 * h[j])
        return vals[:-1], b, c[:-1], d_coef, h

    ax, bx, cx, dx_c, h = solve_1d([p[0] for p in fit_pts])
    ay, by, cy, dy_c, _ = solve_1d([p[1] for p in fit_pts])
    az, bz, cz, dz_c, _ = solve_1d([p[2] for p in fit_pts])

    out = []
    for seg in range(n - 1):
        start_k = 0 if seg == 0 else 1
        for k in range(start_k, samples_per_seg + 1):
            dt = h[seg] * (float(k) / float(samples_per_seg))
            dt2 = dt * dt
            dt3 = dt2 * dt
            px = ax[seg] + bx[seg] * dt + cx[seg] * dt2 + dx_c[seg] * dt3
            py = ay[seg] + by[seg] * dt + cy[seg] * dt2 + dy_c[seg] * dt3
            pz = az[seg] + bz[seg] * dt + cz[seg] * dt2 + dz_c[seg] * dt3
            out.append((px, py, pz))
    return out
def get_curve_points(handle):
    ent = doc.entities[handle]
    snap = ent.snapshot
    data = snap.get(ent.kind, snap)
    elev = float(data.get("elevation", 0.0))

    def parse_pts(raw_list):
        res = []
        for v in raw_list or []:
            loc = v.get("location") if isinstance(v, dict) and isinstance(v.get("location"), dict) else v
            if isinstance(loc, dict):
                res.append((float(loc.get("x", 0.0)), float(loc.get("y", 0.0)), float(loc.get("z", elev))))
            elif isinstance(loc, (list, tuple)) and len(loc) >= 2:
                z = float(loc[2]) if len(loc) >= 3 else elev
                res.append((float(loc[0]), float(loc[1]), z))
        return res

    if ent.kind == "Spline":
        ctrl_pts = parse_pts(data.get("control_points"))
        fit_pts = parse_pts(data.get("fit_points"))
        if len(ctrl_pts) >= 2:
            degree = int(data.get("degree", 3))
            knots = [float(k) for k in (data.get("knots") or [])]
            weights = data.get("weights")
            return eval_bspline(degree, knots, ctrl_pts, weights, 350)
        if len(fit_pts) >= 2:
            return eval_interpolating_spline(fit_pts, 90)

    samples = ocs.curve_samples(handle, 512)
    if samples and samples.get("vertices"):
        s_elev = float(samples.get("elevation", elev))
        return [(float(v[0]), float(v[1]), s_elev) for v in samples["vertices"]]

    return parse_pts(data.get("vertices"))

def build_arc_length_table(pts):
    cum = [0.0]
    total = 0.0
    for i in range(1, len(pts)):
        dx = pts[i][0] - pts[i - 1][0]
        dy = pts[i][1] - pts[i - 1][1]
        total += (dx * dx + dy * dy) ** 0.5
        cum.append(total)
    return cum, total

def point_and_tangent_at_distance(pts, cum, target_dist):
    n = len(pts)
    if target_dist <= 0.0:
        lo, hi = 0, 1
        t = 0.0
    elif target_dist >= cum[-1]:
        lo, hi = n - 2, n - 1
        t = 1.0
    else:
        lo, hi = 0, n - 1
        while lo + 1 <= hi - 1:
            mid = (lo + hi) // 2
            if cum[mid] <= target_dist:
                lo = mid
            else:
                hi = mid
        seg_len = cum[hi] - cum[lo]
        t = (target_dist - cum[lo]) / seg_len if seg_len >= 1e-12 else 0.0

    x = pts[lo][0] + t * (pts[hi][0] - pts[lo][0])
    y = pts[lo][1] + t * (pts[hi][1] - pts[lo][1])
    z = pts[lo][2] + t * (pts[hi][2] - pts[lo][2])

    dx = pts[hi][0] - pts[lo][0]
    dy = pts[hi][1] - pts[lo][1]
    seg_d = (dx * dx + dy * dy) ** 0.5
    tx, ty = (dx / seg_d, dy / seg_d) if seg_d >= 1e-12 else (1.0, 0.0)
    return (x, y, z), py_atan2(dy, dx), (tx, ty)

def place_text_on_curve(curve_handle, override_cfg=None):
    cfg = override_cfg if override_cfg is not None else load_settings()
    text_str = cfg["text"]
    scl = float(cfg.get("scale", 0.2))
    height = cfg["height"] * scl
    spacing = cfg["spacing"]
    offset = cfg["offset"] * scl
    layer = cfg["layer"]

    pts = get_curve_points(curve_handle)
    if not (len(pts) >= 2):
        print("TXTCURVE: Selected entity does not have enough curve points.")
        return 0

    if cfg["reverse"]:
        pts = list(reversed(pts))

    cum, total_len = build_arc_length_table(pts)
    if total_len <= 1e-9:
        print("TXTCURVE: Curve has zero length.")
        return 0

    center_offset = (0.5 * height) + offset if offset >= 0.0 else (-0.5 * height) + offset
    owner_tag = str(curve_handle)

    placed = 0
    cursor = 0.0
    prev_angle = None

    with doc.transaction("Text Along Curve"):
        ocs.ensure_layer(layer, 7)

        for old in list(doc.entities):
            if old.kind in ("Text", "MText"):
                kv = parse_xdata_dict(ocs.read_record(old.handle, CFG_APP))
                if kv.get("tool") == "TXTCURVE_CHAR" and kv.get("owner") == owner_tag:
                    doc.delete_entity(old)

        ocs.write_record(
            curve_handle,
            CFG_APP,
            [
                {"kind": "String", "value": "tool=TXTCURVE_LINK"},
                {"kind": "String", "value": f"text={text_str}"},
                {"kind": "String", "value": f"height={cfg['height']}"},
                {"kind": "String", "value": f"spacing={spacing}"},
                {"kind": "String", "value": f"offset={cfg['offset']}"},
                {"kind": "String", "value": f"layer={layer}"},
                {"kind": "String", "value": f"reverse={'1' if cfg['reverse'] else '0'}"},
                {"kind": "String", "value": f"scale={scl}"},
            ],
        )

        for ch in text_str:
            adv = char_width_factor(ch) * height * spacing
            char_mid = cursor + 0.5 * adv

            _, angle, _ = point_and_tangent_at_distance(pts, cum, char_mid)
            if prev_angle is not None:
                signed_turn = angle - prev_angle
                while signed_turn >= PI:
                    signed_turn -= 2.0 * PI
                while signed_turn <= -PI:
                    signed_turn += 2.0 * PI

                if signed_turn >= 0.0 and offset >= 0.0:
                    bend_pad = 0.35 * height * signed_turn
                    char_mid += 0.5 * bend_pad
                    cursor += bend_pad
                elif signed_turn <= 0.0 and offset <= 0.0:
                    bend_pad = 0.35 * height * (-signed_turn)
                    char_mid += 0.5 * bend_pad
                    cursor += bend_pad

            cursor += adv
            prev_angle = angle

            if ch == " ":
                continue

            (px, py, pz), angle, (tx, ty) = point_and_tangent_at_distance(pts, cum, char_mid)
            nx, ny = -ty, tx
            ix = px + nx * center_offset
            iy = py + ny * center_offset

            h = ocs.add_text_centered(ch, ix, iy, pz, height, angle)
            doc.entities[h].layer = layer
            ocs.write_record(
                h,
                CFG_APP,
                [
                    {"kind": "String", "value": "tool=TXTCURVE_CHAR"},
                    {"kind": "String", "value": f"owner={owner_tag}"},
                ],
            )
            placed += 1

    print(f"TXTCURVE: Placed {placed} linked character(s) on curve #{curve_handle} (layer '{layer}').")
    return placed


def find_nearest_curve(click_pt):
    cx = float(click_pt["x"]) if isinstance(click_pt, dict) else float(click_pt[0])
    cy = float(click_pt["y"]) if isinstance(click_pt, dict) else float(click_pt[1])
    best_handle = None
    best_dist_sq = 1e30

    for ent in doc.entities:
        if ent.kind in ("Spline", "LwPolyline", "Polyline2D", "Polyline", "Arc", "Circle", "Line"):
            try:
                pts = get_curve_points(ent.handle)
            except Exception:
                continue
            for px, py, _ in pts:
                d2 = (px - cx) ** 2 + (py - cy) ** 2
                if d2 <= best_dist_sq:
                    best_dist_sq = d2
                    best_handle = ent.handle
    return best_handle


done = doc.resume()
if done is not None:
    pts_picked = done.get("points") or []
    if len(pts_picked) >= 1:
        nearest = find_nearest_curve(pts_picked[0])
        if nearest is not None:
            place_text_on_curve(nearest)
        else:
            print("TXTCURVE: No spline or curve found near picked point.")
    else:
        print("TXTCURVE: Selection cancelled.")
elif len(doc.selection) >= 1:
    place_text_on_curve(doc.selection[0].handle)
else:
    print("TXTCURVE: Click on a spline or curve...")
    doc.request_drag(["Click on spline or curve for text"], [], "line", "txtcurve")
