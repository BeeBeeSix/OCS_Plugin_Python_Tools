import ocs

doc = ocs.active_document

CFG_LAYER = "OCS-PY-CFG-UNFOLD"
CFG_APP = "OCS_PY_CFG"

PI = 3.14159265358979323846
HALF_PI = 1.57079632679489661923

def py_sqrt(x):
    return x ** 0.5 if x > 0.0 else 0.0

def py_hypot(x, y):
    return (x * x + y * y) ** 0.5

def _py_atan(x):
    if x <= 0.0:
        return 0.0 if x == 0.0 else -_py_atan(-x)
    if x >= 1.0:
        return HALF_PI - _py_atan(1.0 / x)
    if x >= 0.2679491924311227:
        num = x * 1.7320508075688772 - 1.0
        den = 1.7320508075688772 + x
        return (PI / 6.0) + _py_atan(num / den)
    x2 = x * x
    term = total = x
    for k in range(1, 15):
        term *= -x2
        total += term / (2 * k + 1)
    return total

def py_atan2(y, x):
    if x > 0.0:
        return _py_atan(y / x)
    if x < 0.0:
        return _py_atan(y / x) + (PI if y >= 0.0 else -PI)
    if y > 0.0:
        return HALF_PI
    if y < 0.0:
        return -HALF_PI
    return 0.0

def py_acos(x):
    if x <= -1.0:
        return PI
    if x >= 1.0:
        return 0.0
    return py_atan2(py_sqrt(1.0 - x * x), x)

def load_settings():
    cfg = {
        "file": "_ocs_unfold_tmp.fbx",
        "scale": 1.0,
        "tab_width": 5.0,
        "flat_angle": 1.0,
        "tabs": True,
        "labels": True,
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
                        if k == "file" and v.strip():
                            cfg["file"] = v.strip()
                        elif k == "scale":
                            try:
                                cfg["scale"] = float(v)
                            except ValueError:
                                pass
                        elif k == "tab_width":
                            try:
                                cfg["tab_width"] = float(v)
                            except ValueError:
                                pass
                        elif k == "flat_angle":
                            try:
                                cfg["flat_angle"] = float(v)
                            except ValueError:
                                pass
                        elif k == "tabs":
                            cfg["tabs"] = (v.strip() == "1")
                        elif k == "labels":
                            cfg["labels"] = (v.strip() == "1")
            break
    return cfg

def v_sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])

def v_scale(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)

def v_dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]

def v_cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )

def v_len(a):
    return py_sqrt(v_dot(a, a))

def v_norm(a):
    l = v_len(a)
    return (a[0] / l, a[1] / l, a[2] / l) if l > 1e-12 else (0.0, 0.0, 1.0)

def export_and_load_mesh(cfg):
    mesh_path = cfg["file"]
    if "__ocs_py_dir__" in globals() and "/" not in mesh_path and "\\" not in mesh_path:
        mesh_path = __ocs_py_dir__ + "/" + mesh_path

    sel = list(doc.selection)
    if sel or mesh_path.endswith("_ocs_unfold_tmp.fbx"):
        try:
            ocs.command_step("run", {"line": f'FBXEXPORT "{mesh_path}"'})
        except Exception as exc:
            print(f"MY_UNFOLD: Auto-FBXEXPORT note ({exc}); reading '{mesh_path}'...")

    verts, faces = ocs.read_fbx_mesh(mesh_path)
    if not verts or not faces:
        raise RuntimeError(f"MY_UNFOLD: Could not extract mesh faces from '{mesh_path}'.")
    return [(v[0], v[1], v[2]) for v in verts], faces
# 2
# PART 2

def weld_vertices(verts, faces, tol=1e-5):
    inv = 1.0 / tol
    buckets = {}
    new_verts = []
    remap = []
    for x, y, z in verts:
        key = (round(x * inv), round(y * inv), round(z * inv))
        found = None
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    idx = buckets.get((key[0] + dx, key[1] + dy, key[2] + dz))
                    if idx is not None:
                        vx, vy, vz = new_verts[idx]
                        if abs(vx - x) <= tol and abs(vy - y) <= tol and abs(vz - z) <= tol:
                            found = idx
                            break
                if found is not None:
                    break
            if found is not None:
                break
        if found is None:
            found = len(new_verts)
            new_verts.append((x, y, z))
            buckets[key] = found
        remap.append(found)

    new_faces = []
    for poly in faces:
        cleaned = []
        for vi in poly:
            nvi = remap[vi]
            if not cleaned or cleaned[-1] != nvi:
                cleaned.append(nvi)
        if len(cleaned) >= 2 and cleaned[0] == cleaned[-1]:
            cleaned.pop()
        if len(cleaned) >= 3:
            new_faces.append(cleaned)
    return new_verts, new_faces

def face_normal(verts, poly):
    n = (0.0, 0.0, 0.0)
    for i in range(len(poly)):
        p0 = verts[poly[i]]
        p1 = verts[poly[(i + 1) % len(poly)]]
        n = (
            n[0] + (p0[1] - p1[1]) * (p0[2] + p1[2]),
            n[1] + (p0[2] - p1[2]) * (p0[0] + p1[0]),
            n[2] + (p0[0] - p1[0]) * (p0[1] + p1[1]),
        )
    return v_norm(n)

def project_face_initial(verts, poly):
    p0 = verts[poly[0]]
    p1 = verts[poly[1]]
    n = face_normal(verts, poly)
    x_axis = v_norm(v_sub(p1, p0))
    y_axis = v_cross(n, x_axis)
    return [(v_dot(v_sub(verts[vi], p0), x_axis), v_dot(v_sub(verts[vi], p0), y_axis)) for vi in poly]

def attach_face_to_edge(verts, poly, edge_idx_in_poly, target_p0, target_p1):
    n_v = len(poly)
    va = verts[poly[edge_idx_in_poly]]
    vb = verts[poly[(edge_idx_in_poly + 1) % n_v]]
    fn = face_normal(verts, poly)

    ex3 = v_norm(v_sub(vb, va))
    ey3 = v_cross(fn, ex3)

    dx = target_p0[0] - target_p1[0]
    dy = target_p0[1] - target_p1[1]
    elen = py_hypot(dx, dy)
    if elen <= 1e-12:
        return None
    ux, uy = dx / elen, dy / elen
    vx, vy = -uy, ux

    pts2d = []
    for vi in poly:
        rel = v_sub(verts[vi], va)
        lx, ly = v_dot(rel, ex3), v_dot(rel, ey3)
        pts2d.append((target_p1[0] + lx * ux + ly * vx, target_p1[1] + lx * uy + ly * vy))
    return pts2d

def segs_intersect(a1, a2, b1, b2):
    def ccw(p1, p2, p3):
        return (p3[1] - p1[1]) * (p2[0] - p1[0]) > (p2[1] - p1[1]) * (p3[0] - p1[0])
    for p in (a1, a2):
        for q in (b1, b2):
            if py_hypot(p[0] - q[0], p[1] - q[1]) < 1e-6:
                return False
    return (ccw(a1, b1, b2) != ccw(a2, b1, b2)) and (ccw(a1, a2, b1) != ccw(a1, a2, b2))

def point_in_poly(pt, poly):
    x, y = pt
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if ((y1 > y) != (y2 > y)) and (x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-30) + x1):
            inside = not inside
    return inside

def face_aabb(poly):
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    return (min(xs), min(ys), max(xs), max(ys))

def polys_overlap_fast(poly_a, aabb_a, poly_b, aabb_b):
    if (
        aabb_a[2] < aabb_b[0] - 1e-6
        or aabb_b[2] < aabb_a[0] - 1e-6
        or aabb_a[3] < aabb_b[1] - 1e-6
        or aabb_b[3] < aabb_a[1] - 1e-6
    ):
        return False

    na, nb = len(poly_a), len(poly_b)
    for i in range(na):
        a1, a2 = poly_a[i], poly_a[(i + 1) % na]
        for j in range(nb):
            b1, b2 = poly_b[j], poly_b[(j + 1) % nb]
            if segs_intersect(a1, a2, b1, b2):
                return True

    ca = (sum(p[0] for p in poly_a) / na, sum(p[1] for p in poly_a) / na)
    cb = (sum(p[0] for p in poly_b) / nb, sum(p[1] for p in poly_b) / nb)
    return point_in_poly(ca, poly_b) or point_in_poly(cb, poly_a)

def merge_coplanar_faces(verts, faces, tol_rad):
    cos_tol = 1.0 - (tol_rad * tol_rad * 0.5)
    n_faces = len(faces)
    normals = [face_normal(verts, p) for p in faces]

    edge_lookup = {}
    for fi, p in enumerate(faces):
        for ei in range(len(p)):
            a, b = p[ei], p[(ei + 1) % len(p)]
            edge_lookup.setdefault((min(a, b), max(a, b)), []).append(fi)

    adj = [[] for _ in range(n_faces)]
    for inc in edge_lookup.values():
        if len(inc) == 2:
            f1, f2 = inc[0], inc[1]
            if f1 != f2 and v_dot(normals[f1], normals[f2]) >= cos_tol:
                adj[f1].append(f2)
                adj[f2].append(f1)

    visited = [False] * n_faces
    merged_polys = []

    for seed in range(n_faces):
        if visited[seed]:
            continue
        visited[seed] = True
        cluster = [seed]
        q = [seed]
        while q:
            cur = q.pop()
            for nb in adj[cur]:
                if not visited[nb]:
                    visited[nb] = True
                    cluster.append(nb)
                    q.append(nb)

        if len(cluster) == 1:
            merged_polys.append(list(faces[seed]))
            continue

        directed = {}
        for fi in cluster:
            p = faces[fi]
            nv = len(p)
            for ei in range(nv):
                a, b = p[ei], p[(ei + 1) % nv]
                directed[(a, b)] = directed.get((a, b), 0) + 1

        next_vert = {}
        for (a, b), cnt in directed.items():
            if directed.get((b, a), 0) == 0:
                next_vert.setdefault(a, []).append(b)

        while next_vert:
            start_v = next(iter(next_vert))
            cur_v = start_v
            ring = [cur_v]
            guard = 0
            while guard < 10000:
                guard += 1
                nxts = next_vert.get(cur_v)
                if not nxts:
                    break
                nxt_v = nxts.pop(0)
                if not nxts:
                    del next_vert[cur_v]
                if nxt_v == start_v:
                    break
                ring.append(nxt_v)
                cur_v = nxt_v
            if len(ring) >= 3:
                merged_polys.append(ring)

    return merged_polys
# 3
# PART 3

def build_island_outline_loops(island_faces, faces, placed_2d, edge_info, connected_edges, cfg, tab_w, smooth_tol_rad):
    directed_edges = {}
    pt_lookup = {}
    snap = 1e4

    def pkey(pt):
        return (round(pt[0] * snap), round(pt[1] * snap))

    for fi in island_faces:
        poly = faces[fi]
        pts = placed_2d[fi]
        n_v = len(poly)
        for ei in range(n_v):
            v1, v2 = poly[ei], poly[(ei + 1) % n_v]
            ekey = (min(v1, v2), max(v1, v2))
            info = edge_info[ekey]
            is_hinge = False
            if len(info["faces"]) == 2:
                f1, f2 = info["faces"][0][0], info["faces"][1][0]
                is_hinge = (min(f1, f2), max(f1, f2), ekey) in connected_edges
            if is_hinge:
                continue

            p1, p2 = pts[ei], pts[(ei + 1) % n_v]
            seg_pts = [p1]
            if (
                len(info["faces"]) == 2
                and cfg["tabs"]
                and info["angle"] > smooth_tol_rad
                and fi == min(info["faces"][0][0], info["faces"][1][0])
            ):
                ex, ey = p2[0] - p1[0], p2[1] - p1[1]
                elen = py_hypot(ex, ey)
                if elen > 1e-6:
                    ux, uy = ex / elen, ey / elen
                    nx, ny = uy, -ux
                    tw = min(tab_w, elen * 0.35)
                    bevel = min(tw * 0.7, elen * 0.25)
                    t1 = (p1[0] + ux * bevel + nx * tw, p1[1] + uy * bevel + ny * tw)
                    t2 = (p2[0] - ux * bevel + nx * tw, p2[1] - uy * bevel + ny * tw)
                    seg_pts.extend([t1, t2])
            seg_pts.append(p2)

            for k in range(len(seg_pts) - 1):
                a, b = seg_pts[k], seg_pts[k + 1]
                ka, kb = pkey(a), pkey(b)
                if ka != kb:
                    pt_lookup[ka] = a
                    pt_lookup[kb] = b
                    directed_edges.setdefault(ka, []).append(kb)

    loops = []
    while directed_edges:
        start_k = next(iter(directed_edges))
        cur_k = start_k
        loop_pts = [pt_lookup[cur_k]]
        guard = 0
        while guard < 10000:
            guard += 1
            nxts = directed_edges.get(cur_k)
            if not nxts:
                break
            nxt_k = nxts.pop(0)
            if not nxts:
                del directed_edges[cur_k]
            if nxt_k == start_k:
                break
            loop_pts.append(pt_lookup[nxt_k])
            cur_k = nxt_k
        if len(loop_pts) >= 3:
            loops.append(loop_pts)
    return loops

cfg = load_settings()
scale = cfg["scale"] if cfg["scale"] > 0 else 1.0
tab_w = cfg["tab_width"]
flat_tol_rad = max(0.0, cfg["flat_angle"]) * PI / 180.0
smooth_tol_rad = 15.0 * PI / 180.0

verts, faces = export_and_load_mesh(cfg)
verts = [v_scale(v, scale) for v in verts]
verts, faces = weld_vertices(verts, faces, tol=1e-5)
faces = merge_coplanar_faces(verts, faces, flat_tol_rad)
normals = [face_normal(verts, f) for f in faces]

edge_map = {}
for fi, poly in enumerate(faces):
    n_v = len(poly)
    for ei in range(n_v):
        v1, v2 = poly[ei], poly[(ei + 1) % n_v]
        key = (min(v1, v2), max(v1, v2))
        edge_map.setdefault(key, []).append((fi, ei))

edge_info = {}
for key, inc in edge_map.items():
    if len(inc) == 2:
        (f1, e1), (f2, e2) = inc
        n1, n2 = normals[f1], normals[f2]
        dot_n = max(-1.0, min(1.0, v_dot(n1, n2)))
        angle = py_acos(dot_n)
        v1 = faces[f1][e1]
        v2 = faces[f1][(e1 + 1) % len(faces[f1])]
        edir = v_norm(v_sub(verts[v2], verts[v1]))
        sign = v_dot(v_cross(n1, n2), edir)
        fold_type = "FLAT" if angle <= flat_tol_rad else ("MOUNTAIN" if sign >= 0 else "VALLEY")
        edge_info[key] = {"faces": inc, "angle": angle, "type": fold_type}
    else:
        edge_info[key] = {"faces": inc, "angle": PI, "type": "BOUNDARY"}

placed_2d = {}
placed_aabbs = {}
connected_edges = set()
islands = []
unvisited = set(range(len(faces)))

while unvisited:
    seed = max(
        unvisited,
        key=lambda fi: sum(
            py_hypot(
                verts[faces[fi][(i + 1) % len(faces[fi])]][0] - verts[faces[fi][i]][0],
                verts[faces[fi][(i + 1) % len(faces[fi])]][1] - verts[faces[fi][i]][1],
            )
            for i in range(len(faces[fi]))
        ),
    )
    unvisited.remove(seed)
    p_init = project_face_initial(verts, faces[seed])
    placed_2d[seed] = p_init
    placed_aabbs[seed] = face_aabb(p_init)
    island_faces = [seed]
    cand_hinges = []

    def push_face_hinges(f_idx):
        poly = faces[f_idx]
        n_v = len(poly)
        for ei in range(n_v):
            v1, v2 = poly[ei], poly[(ei + 1) % n_v]
            key = (min(v1, v2), max(v1, v2))
            info = edge_info[key]
            if len(info["faces"]) != 2:
                continue
            other_f, other_ei = info["faces"][1] if info["faces"][0][0] == f_idx else info["faces"][0]
            if other_f in unvisited:
                elen = v_len(v_sub(verts[v2], verts[v1]))
                cand_hinges.append((elen, f_idx, ei, other_f, other_ei, key))

    push_face_hinges(seed)

    while cand_hinges:
        best_idx = 0
        for idx in range(1, len(cand_hinges)):
            if cand_hinges[idx][0] > cand_hinges[best_idx][0]:
                best_idx = idx
        _, cur_f, ei, other_f, other_ei, key = cand_hinges.pop(best_idx)
        if other_f not in unvisited:
            continue

        cur_pts = placed_2d[cur_f]
        n_v = len(faces[cur_f])
        cand_pts = attach_face_to_edge(verts, faces[other_f], other_ei, cur_pts[ei], cur_pts[(ei + 1) % n_v])
        if cand_pts is None:
            continue

        cand_box = face_aabb(cand_pts)
        if any(polys_overlap_fast(cand_pts, cand_box, placed_2d[pf], placed_aabbs[pf]) for pf in island_faces):
            continue

        unvisited.remove(other_f)
        placed_2d[other_f] = cand_pts
        placed_aabbs[other_f] = cand_box
        island_faces.append(other_f)
        connected_edges.add((min(cur_f, other_f), max(cur_f, other_f), key))
        push_face_hinges(other_f)

    islands.append(island_faces)

cursor_x = 0.0
island_pad = max(tab_w * 3.0, 10.0)
for isl in islands:
    min_x = min(p[0] for fi in isl for p in placed_2d[fi])
    max_x = max(p[0] for fi in isl for p in placed_2d[fi])
    min_y = min(p[1] for fi in isl for p in placed_2d[fi])
    dx = cursor_x - min_x
    dy = -min_y
    for fi in isl:
        placed_2d[fi] = [(p[0] + dx, p[1] + dy) for p in placed_2d[fi]]
    cursor_x += (max_x - min_x) + island_pad

split_pair_ids = {}
next_pair_id = 1
for key, info in edge_info.items():
    if len(info["faces"]) == 2:
        f1, f2 = info["faces"][0][0], info["faces"][1][0]
        if (min(f1, f2), max(f1, f2), key) not in connected_edges:
            split_pair_ids[key] = next_pair_id
            next_pair_id += 1

with doc.transaction("Unfold Paper Model"):
    ocs.ensure_layer("PAPER-CUT", 7)
    ocs.ensure_layer("PAPER-FOLD-MTN", 1)
    ocs.ensure_layer("PAPER-FOLD-VAL", 4)
    ocs.ensure_layer("PAPER-LABELS", 3)

    poly_count = fold_count = 0
    for isl in islands:
        for loop_pts in build_island_outline_loops(isl, faces, placed_2d, edge_info, connected_edges, cfg, tab_w, smooth_tol_rad):
            pl_handle = ocs.add_closed_polyline([[p[0], p[1]] for p in loop_pts], 0.0)
            ocs.set_entity_layer(pl_handle, "PAPER-CUT")
            poly_count += 1

    for fi, poly in enumerate(faces):
        pts = placed_2d[fi]
        n_v = len(poly)
        for ei in range(n_v):
            v1, v2 = poly[ei], poly[(ei + 1) % n_v]
            key = (min(v1, v2), max(v1, v2))
            info = edge_info[key]
            p1, p2 = pts[ei], pts[(ei + 1) % n_v]
            is_hinge = False
            if len(info["faces"]) == 2:
                f1, f2 = info["faces"][0][0], info["faces"][1][0]
                is_hinge = (min(f1, f2), max(f1, f2), key) in connected_edges

            if is_hinge:
                if fi == min(info["faces"][0][0], info["faces"][1][0]) and info["angle"] > smooth_tol_rad:
                    lyr = "PAPER-FOLD-MTN" if info["type"] == "MOUNTAIN" else "PAPER-FOLD-VAL"
                    ln = doc.create_entity("Line", start={"x": p1[0], "y": p1[1], "z": 0.0}, end={"x": p2[0], "y": p2[1], "z": 0.0})
                    ln.layer = lyr
                    fold_count += 1
            elif key in split_pair_ids and info["angle"] > smooth_tol_rad:
                draw_tab = cfg["tabs"] and (fi == min(info["faces"][0][0], info["faces"][1][0]))
                if draw_tab and info["type"] != "FLAT":
                    lyr = "PAPER-FOLD-MTN" if info["type"] == "MOUNTAIN" else "PAPER-FOLD-VAL"
                    tfold = doc.create_entity("Line", start={"x": p1[0], "y": p1[1], "z": 0.0}, end={"x": p2[0], "y": p2[1], "z": 0.0})
                    tfold.layer = lyr
                    fold_count += 1

                if cfg["labels"]:
                    pair_num = split_pair_ids[key]
                    ex, ey = p2[0] - p1[0], p2[1] - p1[1]
                    elen = py_hypot(ex, ey)
                    if elen > 1e-6:
                        nx, ny = ey / elen, -ex / elen
                        mid_x, mid_y = 0.5 * (p1[0] + p2[0]), 0.5 * (p1[1] + p2[1])
                        lbl_h = max(0.8, min(tab_w * 0.45, elen * 0.22))
                        off = (tab_w * 0.5) if draw_tab else (-lbl_h * 0.8)
                        ang = py_atan2(ey, ex)
                        if ang > PI * 0.5 or ang < -PI * 0.5:
                            ang += PI
                        lbl = doc.create_entity("MText", text=str(pair_num), insertion={"x": mid_x + nx * off, "y": mid_y + ny * off, "z": 0.0}, height=lbl_h, rectangle_width=0.0, rotation=ang, attachment_point="MiddleCenter")
                        lbl.layer = "PAPER-LABELS"
print(f"MY_UNFOLD: Unfolded {len(faces)} faces into {len(islands)} connected net(s) ({poly_count} closed polyline(s), {fold_count} fold lines).")