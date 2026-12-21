import arcpy


def LyTrinh2():

    spr = arcpy.SpatialReference(3405)
    aprx = arcpy.mp.ArcGISProject('CURRENT')
    m = aprx.activeMap

    road_geom = None
    meas_geom = None

    for lyr in m.listLayers(): # Duyệt qua các layer
        if not lyr.isFeatureLayer: # Bỏ qua các layer không phải feature layer
            continue
        # print(f'Kiểm tra layer: {lyr.name}')
        if not lyr.getSelectionSet(): # Bỏ qua các layer không có đối tượng được chọn
            continue

        # lấy geometry đầu tiên được chọn ở lớp này
        with arcpy.da.SearchCursor(lyr, ['SHAPE@'],spatial_reference=spr) as cur:
            row = next(cur, None)
            if not row:
                continue
            geom = row[0]

        if 'Chính thức' in lyr.name :
            # print(f'Đường chính thức: {lyr.name}')
            road_geom = geom
            if meas_geom is not None:
                break
        else:
            # chọn đối tượng đo (point hoặc line)
            if meas_geom is None:
                print(f'Đối tượng đo: {lyr.name}')
                meas_geom = geom
                if road_geom is not None:
                    break

    # nếu meas là polyline, lấy midpoint
    if meas_geom.type == 'polyline':
        try:
            mid = meas_geom.positionAlongLine(0.5, True)
            meas_point = mid
        except Exception:
            # fallback: centroid
            meas_point = arcpy.PointGeometry(meas_geom.centroid, spr)
    elif meas_geom.type == 'point':
        meas_point = arcpy.PointGeometry(meas_geom.firstPoint, spr)
    else:
        meas_point = arcpy.PointGeometry(meas_geom.centroid, spr)

    # tính khoảng cách dọc theo đường
    try:
        cLength = road_geom.measureOnLine(meas_point)/1000 # km
        TotalLength = road_geom.length / 1000 # km
        print(f'Độ dài toàn tuyến: {TotalLength:.3f} km')
        print(f'Khoảng cách đến điểm đo: {cLength:.3f} km')
        print(f'Khoảng cách đến điểm còn lại: {(TotalLength - cLength):.3f} km')
    except Exception:
        print('Không thể tính lý trình !')
