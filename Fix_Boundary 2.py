import arcpy
import math
from functools import reduce
from itertools import combinations

# ====== CẤU HÌNH ======
GDB           = r"F:\GIS DATA\Database\ChinhLy.gdb"
FC_OLD        = GDB + r"\Capxa_23"
FC_NEW        = GDB + r"\CapXaMoi"
FLD_OLD_TINH  = "TinhMoi"
FLD_OLD_XAMOI = "XaMoi"
FLD_NEW_TINH  = "Tinh"
FLD_NEW_TEN   = "Ten"
FLD_RESULT    = "Result"
OUT_NAME      = "CapXa_Khuyet"      # lớp chứa phần khuyết không tự xử lý được
OUT_FC        = GDB + "\\" + OUT_NAME
EPSG          = 3405
MIN_AREA      = 0.0     # m2, phần khuyết <= giá trị này coi như bằng 0
LIMIT_RATIO   = 0.75    # mảnh >= 75% diện tích xã cũ nhỏ nhất thì đưa vào lớp khuyết; None = không giới hạn
EXT           = 1.0     # m, kéo dài hai đầu đường chia để cắt hẳn qua mảnh
TOL_J         = 0.05    # m, đầu mút đoạn biên chung cách biên mảnh trong khoảng này thì coi là thuộc mảnh
BACKUP        = True

# ====== KIỂM TRA HỆ TỌA ĐỘ ======
sr = arcpy.SpatialReference(EPSG)
for fc in (FC_OLD, FC_NEW):
    code = arcpy.Describe(fc).spatialReference.factoryCode
    if code != EPSG:
        raise ValueError("%s có hệ tọa độ %s, khác %s" % (fc, code, EPSG))


# ====== HÀM TIỆN ÍCH ======
def key(tinh, ten):
    f = lambda v: v.strip() if isinstance(v, str) else v
    return (f(tinh), f(ten))


def is_empty(g):
    try:
        return g is None or g.area <= 0
    except Exception:
        return True


def split_parts(poly):
    if is_empty(poly):
        return []
    return [arcpy.Polygon(poly.getPart(i), sr) for i in range(poly.partCount)]


def shared_len(a, b):
    """Độ dài đoạn biên chung của hai polygon."""
    try:
        return a.boundary().intersect(b.boundary(), 2).length
    except Exception:
        return 0.0


def junctions(ga, gb, P):
    """Đầu mút các đoạn biên chung của ga và gb nằm trên biên mảnh P."""
    try:
        shared = ga.boundary().intersect(gb.boundary(), 2)
    except Exception:
        return []
    if shared is None or shared.partCount == 0:
        return []
    pb = P.boundary()
    res = []
    for i in range(shared.partCount):
        part = [p for p in shared.getPart(i) if p is not None]
        if len(part) < 2:
            continue
        for p in (part[0], part[-1]):
            if pb.distanceTo(arcpy.PointGeometry(p, sr)) <= TOL_J:
                res.append((p.X, p.Y))
    return res


def divide_line(J, Nb):
    """Đường từ điểm chung J đến điểm gần nhất trên ring xã mới, kéo dài hai đầu."""
    q = Nb.queryPointAndDistance(arcpy.PointGeometry(arcpy.Point(J[0], J[1]), sr))[0].firstPoint
    dx, dy = q.X - J[0], q.Y - J[1]
    d = math.hypot(dx, dy)
    if d == 0:
        return None
    ux, uy = dx / d, dy / d
    a = arcpy.Point(J[0] - ux * EXT, J[1] - uy * EXT)
    b = arcpy.Point(q.X + ux * EXT, q.Y + uy * EXT)
    return arcpy.Polyline(arcpy.Array([a, b]), sr)


def cut_parts(parts, line):
    out = []
    for part in parts:
        try:
            res = part.cut(line)
        except Exception:
            res = None
        got = []
        for g in (res or []):
            got.extend(split_parts(g))
        out.extend(got if len(got) >= 2 else [part])
    return out


# ====== SAO LƯU, TẠO LỚP KHUYẾT, TRƯỜNG RESULT ======
if BACKUP:
    bak = FC_OLD + "_bak2"
    if arcpy.Exists(bak):
        print("Đã tồn tại " + bak + ", hãy đổi tên hoặc xóa trước")
    arcpy.management.CopyFeatures(FC_OLD, bak)

if arcpy.Exists(OUT_FC):
    arcpy.management.Delete(OUT_FC)
arcpy.management.CreateFeatureclass(GDB, OUT_NAME, "POLYGON", spatial_reference=sr)
arcpy.management.AddField(OUT_FC, "Tinh", "TEXT", field_length=255)
arcpy.management.AddField(OUT_FC, "Ten", "TEXT", field_length=255)
arcpy.management.AddField(OUT_FC, "DienTich", "DOUBLE")
arcpy.management.AddField(OUT_FC, "GhiChu", "TEXT", field_length=255)

if FLD_RESULT not in [f.name for f in arcpy.ListFields(FC_OLD)]:
    arcpy.management.AddField(FC_OLD, FLD_RESULT, "TEXT", field_length=255)

# ====== ĐỌC DỮ LIỆU ======
new_geoms = {}
with arcpy.da.SearchCursor(FC_NEW, [FLD_NEW_TINH, FLD_NEW_TEN, "SHAPE@"]) as cur:
    for tinh, ten, g in cur:
        k = key(tinh, ten)
        new_geoms[k] = g if k not in new_geoms else new_geoms[k].union(g)

groups = {}   # (Tinh, Xamoi) -> {oid: geom}
with arcpy.da.SearchCursor(FC_OLD, ["OID@", FLD_OLD_TINH, FLD_OLD_XAMOI, "SHAPE@"]) as cur:
    for oid, tinh, xamoi, g in cur:
        if not is_empty(g):
            groups.setdefault(key(tinh, xamoi), {})[oid] = g

# ====== XỬ LÝ TỪNG XÃ MỚI ======
final_geoms, merged_cnt, whole_cnt = {}, {}, {}
n_split, n_whole, n_khuyet = 0, 0, 0
total = len(groups)
with arcpy.da.InsertCursor(OUT_FC, ["SHAPE@", "Tinh", "Ten", "DienTich", "GhiChu"]) as ins:
    for idx, (k, geoms) in enumerate(groups.items(), 1):
        print("\rĐang xử lý: %d/%d (%.0f%%)  " % (idx, total, idx * 100.0 / total),
              end="", flush=True)

        N = new_geoms.get(k)          # xã mới không khớp thì bỏ qua
        if is_empty(N):
            continue

        # KHUYẾT = XaMoi - hợp tất cả xã cũ trong nhóm
        G = N.difference(reduce(lambda a, b: a.union(b), geoms.values()))
        if G is None or G.area <= MIN_AREA:
            continue

        limit = LIMIT_RATIO * min(g.area for g in geoms.values()) if LIMIT_RATIO else None
        Nb = N.boundary()

        for P in split_parts(G):               # mỗi mảnh là một feature riêng
            if P.area <= MIN_AREA:
                continue

            reason = None
            if limit is not None and P.area >= limit:
                reason = "mảnh lớn (%.1f m2)" % P.area
            else:
                nb = [oid for oid, g in geoms.items() if shared_len(P, g) > 0]
                if len(nb) != 2:
                    reason = "chạm %d xã cũ" % len(nb)
                else:
                    lines = []
                    for J in junctions(geoms[nb[0]], geoms[nb[1]], P):
                        ln = divide_line(J, Nb)
                        if ln is not None:
                            lines.append(ln)

                    parts = [P]
                    for ln in lines:
                        parts = cut_parts(parts, ln)

                    assign = []
                    if len(parts) >= 2:
                        for part in parts:
                            best = max(nb, key=lambda o: shared_len(part, geoms[o]))
                            if shared_len(part, geoms[best]) <= 0:
                                assign = []
                                break
                            assign.append((best, part))

                    if assign:
                        n_split += 1
                    else:
                        # không tìm được điểm chung / không chia được:
                        # nhập nguyên mảnh vào xã có đoạn giáp ranh chung dài nhất
                        best = max(nb, key=lambda o: shared_len(P, geoms[o]))
                        assign = [(best, P)]
                        whole_cnt[best] = whole_cnt.get(best, 0) + 1
                        n_whole += 1

                    for best, part in assign:
                        geoms[best] = geoms[best].union(part)
                        final_geoms[best] = geoms[best]
                        merged_cnt[best] = merged_cnt.get(best, 0) + 1

            if reason is not None:
                ins.insertRow([P, k[0], k[1], P.area, reason])
                n_khuyet += 1
print()

# ====== GHI KẾT QUẢ VÀO CAPXA_23 ======
done = 0
with arcpy.da.UpdateCursor(FC_OLD, ["OID@", "SHAPE@", FLD_RESULT]) as cur:
    for oid, geom, res in cur:
        if oid not in final_geoms:
            continue
        note = "Chia khuyết: nhập %d phần" % merged_cnt[oid]
        if oid in whole_cnt:
            note += " (%d nguyên mảnh)" % whole_cnt[oid]
        text = ((res + " | ") if res else "") + note
        cur.updateRow([oid, final_geoms[oid], text[:255]])
        done += 1

print("Mảnh đã chia và nhập: %d | Mảnh nhập nguyên: %d | Xã cũ được sửa: %d | Mảnh đưa vào %s: %d"
      % (n_split, n_whole, done, OUT_NAME, n_khuyet))