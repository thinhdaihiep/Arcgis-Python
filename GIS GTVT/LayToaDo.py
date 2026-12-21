import arcpy
import subprocess


def LayToaDo():
    """
    Lấy tọa độ của đối tượng được chọn, chuyển trực tiếp từ VN2000 sang WGS84
    bằng transformation VN_2000_To_WGS_1984_2.
    """

    def _copy_to_clipboard(text):
        subprocess.run(['clip'], input=text.encode('utf-8'), check=True)

    def _get_selected_geometry():
        aprx = arcpy.mp.ArcGISProject('CURRENT')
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

                desc = arcpy.Describe(lyr)
                oid_field = desc.OIDFieldName
                oid_list = ','.join(map(str, oids))
                where = f"{arcpy.AddFieldDelimiters(lyr.dataSource, oid_field)} IN ({oid_list})"
                with arcpy.da.SearchCursor(lyr, ['SHAPE@'], where) as cur:
                    for row in cur:
                        return row[0]
        return None

    geom = _get_selected_geometry()
    if not geom:
        print('Không có đối tượng được chọn.')
        return

    target_sr = arcpy.SpatialReference(4326)
    try:
        geom_wgs = geom.projectAs(target_sr, 'VN_2000_To_WGS_1984_2')
    except Exception:
        geom_wgs = geom.projectAs(target_sr)

    if geom_wgs.type == 'point':
        pt = geom_wgs.firstPoint
        lat = pt.Y
        lon = pt.X
    else:
        c = geom_wgs.centroid
        lat = c.Y
        lon = c.X

    s = f"{abs(lat):.6f} {'N' if lat >= 0 else 'S'}, {abs(lon):.6f} {'E' if lon >= 0 else 'W'}"

    try:
        _copy_to_clipboard(s)
    except Exception:
        pass
    print(s)
