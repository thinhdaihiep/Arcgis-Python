import arcpy

# ====== CẤU HÌNH ======
GDB           = r"F:\GIS DATA\Database\ChinhLy.gdb"
FC_OLD        = GDB + r"\Capxa_23"
FC_NEW        = GDB + r"\CapXaMoi"
FLD_OLD_TINH  = "TinhMoi"    # Capxa_23.TinhMoi
FLD_OLD_XAMOI = "XaMoi"      # Capxa_23.XaMoi
FLD_NEW_TINH  = "Tinh"       # CapXaMoi.Tinh
FLD_NEW_TEN   = "Ten"        # CapXaMoi.Ten
FLD_RESULT    = "Result"    
EPSG          = 3405         # VN-2000 UTM zone 48
RATIO         = 0.75         # ngưỡng = 75% diện tích xã cũ nhỏ nhất trong cùng xã mới
BACKUP        = True

# ====== KIỂM TRA HỆ TỌA ĐỘ ======
sr = arcpy.SpatialReference(EPSG)
for fc in (FC_OLD, FC_NEW):
    code = arcpy.Describe(fc).spatialReference.factoryCode
    if code != EPSG:
        raise ValueError("%s có hệ tọa độ %s, khác %s" % (fc, code, EPSG))


# ====== HÀM TIỆN ÍCH ======
def key(tinh, ten):
    """Khóa ghép (Tỉnh, Tên xã), bỏ khoảng trắng thừa ở đầu/cuối chuỗi."""
    f = lambda v: v.strip() if isinstance(v, str) else v
    return (f(tinh), f(ten))


def is_empty(g):
    try:
        return g is None or g.area <= 0
    except Exception:
        return True


def split_parts(poly):
    """Tách polygon multipart thành list các polygon một part."""
    if is_empty(poly):
        return []
    return [arcpy.Polygon(poly.getPart(i), sr) for i in range(poly.partCount)]


# ====== SAO LƯU ======
if BACKUP:
    bak = FC_OLD + "_bak1"
    if arcpy.Exists(bak):
        print("Đã tồn tại " + bak + ", hãy đổi tên hoặc xóa trước")
    else:
        arcpy.management.CopyFeatures(FC_OLD, bak)

# ====== THÊM TRƯỜNG RESULT ======
if FLD_RESULT not in [f.name for f in arcpy.ListFields(FC_OLD)]:
    arcpy.management.AddField(FC_OLD, FLD_RESULT, "TEXT", field_length=255)

# ====== ĐỌC XÃ MỚI ======
new_geoms = {}
with arcpy.da.SearchCursor(FC_NEW, [FLD_NEW_TINH, FLD_NEW_TEN, "SHAPE@"]) as cur:
    for tinh, ten, g in cur:
        k = key(tinh, ten)
        new_geoms[k] = g if k not in new_geoms else new_geoms[k].union(g)

# ====== DIỆN TÍCH XÃ CŨ NHỎ NHẤT THEO TỪNG XÃ MỚI ======
min_area = {}
with arcpy.da.SearchCursor(FC_OLD, [FLD_OLD_TINH, FLD_OLD_XAMOI, "SHAPE@"]) as cur:
    for tinh, xamoi, g in cur:
        if is_empty(g):
            continue
        k = key(tinh, xamoi)
        a = g.area
        if k not in min_area or a < min_area[k]:
            min_area[k] = a

# ====== XỬ LÝ TỪNG XÃ CŨ ======
total = int(arcpy.management.GetCount(FC_OLD)[0])
idx = 0
done, merged, skipped = 0, 0, []
fields = ["OID@", FLD_OLD_TINH, FLD_OLD_XAMOI, "SHAPE@", FLD_RESULT]
with arcpy.da.UpdateCursor(FC_OLD, fields) as cur:
    for oid, tinh, xamoi, geom, _ in cur:
        idx += 1
        print("\rĐang xử lý: %d/%d (%.0f%%)  " % (idx, total, idx * 100.0 / total),
              end='', flush=True)

        k = key(tinh, xamoi)
        N = new_geoms.get(k)
        out_geom, msg = geom, None

        if N is None:
            msg = "Bỏ qua: không ghép được CapXaMoi theo (Tinh, Ten)"
        elif is_empty(geom):
            msg = "Bỏ qua: geometry rỗng"
        else:
            # OVERLAP = XaCu ∩ XaMoi (cắt bỏ phần tràn ra ngoài xã mới)
            result = geom.intersect(N, 4)
            if is_empty(result):
                msg = "Bỏ qua: nằm ngoài xã mới"
            else:
                # KHUYẾT = XaMoi - XaCu, xét từng mảnh
                limit = RATIO * min_area[k]
                n_piece = 0
                for piece in split_parts(N.difference(geom)):
                    if piece.area < limit and piece.touches(result):
                        result = result.union(piece)
                        n_piece += 1
                out_geom = result
                merged += n_piece
                done += 1
                msg = "Đã chỉnh: cắt phần tràn, nhập %d mảnh khuyết" % n_piece

        if out_geom is geom:
            skipped.append((oid, msg))
        cur.updateRow([oid, tinh, xamoi, out_geom, msg])

print()
print("Đã sửa: %d polygon | Mảnh đã nhập: %d | Bỏ qua: %d" % (done, merged, len(skipped)))