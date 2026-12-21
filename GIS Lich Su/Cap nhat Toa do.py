import arcpy

def ddToDms(deg):
    d = int(abs(deg))
    m_full = (abs(deg) - d) * 60
    m = int(m_full)
    s = (m_full - m) * 60
    return d, m, s

def formatToaDo(geo, fmt='DMS'):
   
    # 'DD' -> Decimal Degree (6 số lẻ)
    #     'DMS' -> Degree Minute Second
   
    if not geo:
        return None
    if geo.type.lower() in ('point', 'multipoint', 'polyline'):
        pt = geo.firstPoint
    else:
        pt = geo.centroid
    wgs_pt = arcpy.PointGeometry(pt, geo.spatialReference).projectAs(
        arcpy.SpatialReference(4326)
    ).firstPoint
    lat, lon = wgs_pt.Y, wgs_pt.X
    if fmt.upper() == 'DMS':
        latD, latM, latS = ddToDms(lat)
        lonD, lonM, lonS = ddToDms(lon)
        lat_str = f'{latD}°{latM}\'{latS:.0f}"{"N" if lat >= 0 else "S"}'
        lon_str = f'{lonD}°{lonM}\'{lonS:.0f}"{"E" if lon >= 0 else "W"}'
        return f'{lat_str} - {lon_str}'
    else:  # DD
        return f'{abs(lat):.6f}{"N" if lat >= 0 else "S"} - {abs(lon):.6f}{"E" if lon >= 0 else "W"}'
def capnhatToaDo(fc):
    try:
        print(f'Đang cập nhật tọa độ "{fc}": ')
        with arcpy.da.UpdateCursor(fc, ['SHAPE@', 'ToaDo']) as cursor:
            i = 0
            for cur in cursor:
                geo = cur[0]
                cur[1] = formatToaDo(geo)
                cursor.updateRow(cur)
                i += 1
                print(f'\rĐã cập nhật: {i}', end='')
    except Exception as e:
        print(f'Lỗi: "{e}"')

gdb = r'D:\GIS DATA\Database\GISQK5.gdb'
arcpy.env.workspace = gdb
capnhatToaDo('TranDanh')

     