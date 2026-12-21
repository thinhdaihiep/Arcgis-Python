import arcpy


def tinhLyTrinhTu2DoiTuong(return_string=False):
    """
    Tính lý trình từ 2 đối tượng được chọn trong Project ArcGIS Pro.

    - Layer đường phải là layer có tên chứa "Phuong an" (không phân biệt hoa thường)
    - Đối tượng đo là một đối tượng được chọn khác (thường là point)
    - Trả về chuỗi dạng 'km+meters (meters)' mặc định và in ra
    - Nếu `return_string=True` sẽ trả về chuỗi kết quả
    """

    aprx = arcpy.mp.ArcGISProject('CURRENT')
    road_geom = None
    meas_geom = None

    # tìm các geometry được chọn, phân loại theo tên layer
    for m in aprx.listMaps():
        for lyr in m.listLayers():
            if not lyr.isFeatureLayer:
                continue
            try:
                oids = lyr.getSelectionSet()
            except Exception:
                oids = []
            if not oids:
                continue

            # lấy geometry đầu tiên được chọn ở lớp này
            desc = arcpy.Describe(lyr)
            oid_field = desc.OIDFieldName
            oid_list = ','.join(map(str, oids))
            where = f"{arcpy.AddFieldDelimiters(lyr.dataSource, oid_field)} IN ({oid_list})"
            with arcpy.da.SearchCursor(lyr, ['SHAPE@'], where) as cur:
                row = next(cur, None)
                if not row:
                    continue
                geom = row[0]

            if 'phuong an' in lyr.name.lower():
                # road layer
                road_geom = geom
            else:
                # measurement object (the other selected)
                if meas_geom is None:
                    meas_geom = geom

    if road_geom is None:
        msg = 'Không tìm thấy layer đường (tên chứa "Phuong an") với đối tượng được chọn.'
        print(msg)
        if return_string:
            return None
        return

    if meas_geom is None:
        msg = 'Không tìm thấy đối tượng đo (vui lòng chọn đối tượng khác ngoài lớp đường).'
        print(msg)
        if return_string:
            return None
        return

    # Chiếu measurement về hệ tọa độ của đường để tính khoảng cách đúng đơn vị
    road_sr = road_geom.spatialReference
    try:
        meas_proj = meas_geom.projectAs(road_sr)
    except Exception:
        meas_proj = meas_geom

    # lấy điểm tham chiếu: nếu là point dùng point đầu, else centroid
    if meas_proj.type == 'point':
        mp = meas_proj.firstPoint
        pt_geom = arcpy.PointGeometry(mp, road_sr)
    else:
        c = meas_proj.centroid
        pt_geom = arcpy.PointGeometry(c, road_sr)

    # tính khoảng cách dọc theo polyline từ điểm đầu đến vị trí gần nhất
    distance = None
    try:
        # queryPointAndDistance thường trả về (pointOnLine, partIndex, segmentIndex, distance)
        res = road_geom.queryPointAndDistance(pt_geom, False)
        if res and len(res) >= 4:
            distance = res[3]
    except Exception:
        pass

    # thử measureOnLine nếu có
    if distance is None:
        try:
            distance = road_geom.measureOnLine(pt_geom)
        except Exception:
            distance = None

    if distance is None:
        msg = 'Không thể tính lý trình (không tìm được khoảng cách dọc theo đường).'
        print(msg)
        if return_string:
            return None
        return

    # format: Km+Meters (meters)
    km = int(distance // 1000)
    meters = distance - km * 1000
    s = f"{km}+{meters:.2f} m ({distance:.2f} m)"
    print(s)
    if return_string:
        return s


if __name__ == '__main__':
    tinhLyTrinhTu2DoiTuong()
