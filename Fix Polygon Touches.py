# -*- coding: utf-8 -*-
import arcpy
from collections import defaultdict

GDB = r"D:\GIS DATA\Database\QuocGia.gdb"
FC_NAME = "CapXa_VN"
MIN_AREA = 0.01        # ngưỡng dưới (đơn vị CRS, EPSG 3405 là m2)
MAKE_BACKUP = True     # sao lưu FC trước khi ghi


def uu_tien(oid, geom):
    """Khoá sắp xếp: polygon đứng trước thì GIỮ phần giao.
    Mặc định: diện tích lớn hơn trước, bằng nhau thì OID nhỏ trước."""
    return (-geom.area, oid)


def build_pairs(geoms):
    """Lọc cặp ứng viên bằng lưới + envelope (tránh O(n^2))."""
    exts = {oid: g.extent for oid, g in geoms.items()}
    avg = sum(max(e.width, e.height) for e in exts.values()) / len(exts)
    cell = (avg * 2) or 1.0

    cells = defaultdict(list)
    for oid, e in exts.items():
        for cx in range(int(e.XMin // cell), int(e.XMax // cell) + 1):
            for cy in range(int(e.YMin // cell), int(e.YMax // cell) + 1):
                cells[(cx, cy)].append(oid)

    pairs = set()
    for lst in cells.values():
        for i in range(len(lst)):
            for j in range(i + 1, len(lst)):
                a, b = lst[i], lst[j]
                ea, eb = exts[a], exts[b]
                if ea.XMin < eb.XMax and eb.XMin < ea.XMax and \
                   ea.YMin < eb.YMax and eb.YMin < ea.YMax:
                    pairs.add((a, b) if a < b else (b, a))
    return pairs


def find(parent, x):
    while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x


def main():
    arcpy.env.workspace = GDB
    arcpy.env.overwriteOutput = True
    fc = GDB + "\\" + FC_NAME

    sr = arcpy.Describe(fc).spatialReference
    if sr.type != "Projected":
        print("CANH BAO: FC không ở hệ tọa độ chiếu, diện tích tính theo độ.")

    geoms = {oid: shp for oid, shp in
             arcpy.da.SearchCursor(fc, ["OID@", "SHAPE@"]) if shp is not None}
    print("So polygon: {}".format(len(geoms)))

    # Pha 1: tim cap co vung giao co dien tich
    cands = build_pairs(geoms)
    overlaps = defaultdict(set)
    total = len(cands)
    for k, (a, b) in enumerate(cands, 1):
        x = geoms[a].intersect(geoms[b], 4)
        if x is not None and x.area > MIN_AREA:
            overlaps[a].add(b)
            overlaps[b].add(a)
        if k % 200 == 0 or k == total:
            print("\rKiem tra cap: {}/{}".format(k, total), end="")
    print("\nSo polygon co overlap: {}".format(len(overlaps)))
    if not overlaps:
        return

    # Gom nhom lien thong (union-find)
    parent = {oid: oid for oid in overlaps}
    for a, nbrs in overlaps.items():
        for b in nbrs:
            ra, rb = find(parent, a), find(parent, b)
            if ra != rb:
                parent[rb] = ra
    groups = defaultdict(list)
    for oid in overlaps:
        groups[find(parent, oid)].append(oid)
    print("So nhom: {}".format(len(groups)))

    # Pha 2: xu ly tung nhom theo thu tu uu tien
    result = {}      # oid -> geometry cuoi cung (cua cac polygon trong nhom)
    changed = {}     # oid -> geometry moi can ghi
    trum = []        # polygon bi trum hoan toan, khong sua
    for g in groups.values():
        order = sorted(g, key=lambda o: uu_tien(o, geoms[o]))
        for k, oid in enumerate(order):
            cur = geoms[oid]
            for h in order[:k]:
                if h in overlaps[oid]:
                    cur = cur.difference(result[h])
                    if cur is None or cur.area <= MIN_AREA:
                        break
            if cur is None or cur.area <= MIN_AREA:
                trum.append(oid)
                result[oid] = geoms[oid]
            else:
                result[oid] = cur
                if k > 0:
                    changed[oid] = cur

    # Ghi ket qua
    if MAKE_BACKUP:
        arcpy.management.CopyFeatures(fc, fc + "_bak")
    with arcpy.da.UpdateCursor(fc, ["OID@", "SHAPE@"]) as cur:
        for oid, shp in cur:
            if oid in changed:
                cur.updateRow([oid, changed[oid]])

    print("Da sua: {} polygon".format(len(changed)))
    if trum:
        print("Bi trum hoan toan (giu nguyen, can kiem tra tay): {}".format(trum))


if __name__ == "__main__":
    main()