from shlex import join
import arcpy
import os
# def loadPoints():
#     dts = arcpy.ListDatasets(feature_type='feature')
#     pts = []
#     for ds in dts:
#          arcpy.env.workspace=os.path.join(gdb,ds)
#          lst=arcpy.ListFeatureClasses(feature_type='point')
#          if lst:
#               pts.extend(lst)
#     arcpy.env.workspace = gdb
#     return pts

def FixDictrict():
    dts = arcpy.ListDatasets("*","Feature") or []
    dts.append("")
    for ds in dts:
        fcs=arcpy.ListFeatureClasses("*","",ds) or []
        for fc in fcs:
            fp = os.path.join(gdb,ds,fc) if ds else os.path.join(gdb,fc)
            fds = arcpy.listfileds(fp) or []
            for fd in fds:
                if fd.name =="Huyen":
                    fd.aliasname="Huyện cũ"

    arcpy.env.workspace = gdb
    
def loadPolygons():
    fc_name = 'CapXaMoi'
    pgs = []
    # Kiểm tra workspace và feature class tồn tại
    if not arcpy.Exists(fc_name):
        return None
    try:
            tinh_string="Đăk Lăk,Đắk Lắk"
            tinh_list = tinh_string.split(',')
            tinh_where = " OR ".join([f"Tinh = '{t}'" for t in tinh_list])

            with arcpy.da.SearchCursor(fc_name, ['SHAPE@', 'Ten','Tinh','PhanLoai']) as cursor:
                for shape, xa, tinh, loai in cursor:
                    if shape:
                        pgs.append([shape,loai + ' ' + xa,tinh])
    except Exception as e:
        print(f'Lỗi: "{e}"')
        return None
    return pgs
def checkPoint(pt,force=False):
    min=1000
    cXa=[]
    cTinh=[]

    # cLoai=None
    for plg,xa,tinh in polygons:
            if not plg.disjoint(pt):
                # dis = pt.distanceTo(plg)
                # if dis<min:
                #     min=dis
                #     cXa=xa
                #     cTinh=tinh
            # else:
               cXa.append (xa)
               if not tinh in cTinh:
                   cTinh.append(tinh) 
                    # cLoai=loai
    return ','.join(cXa), ','.join(cTinh)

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

def ensure_field_exists(fc, field_name, field_type='TEXT', field_length=50):
    fields = [f.name for f in arcpy.ListFields(fc) or []]
    if field_name not in fields:
        arcpy.AddField_management(fc, field_name, field_type, field_length=field_length)

def capnhatXa(fc):
    try:
        print(f'Đang cập nhật "{fc}": ',end='')
        ensure_field_exists(fc, 'ToaDo', 'TEXT', 20)
        with arcpy.da.UpdateCursor(fc, ['SHAPE@', 'Xa', 'Tinh', 'ToaDo']) as cursor:
            i=0
            j=0
            for cur in cursor:
                geo=cur[0]
                if geo is None or cur[1] is not None: # Bỏ qua nếu đã có tên xã hoặc không có hình học
                    continue
                xa,tinh = checkPoint(geo)
                j+=1
                cur[3] = formatToaDo(geo,"DMS")
                if xa:
                    cur[1]=xa
                    cur[2]=tinh
                    # cur[3]=loai
                    i+=1
                    cursor.updateRow(cur)   
                    print (f'\r Đã cập nhật {xa}: {i}/{j}')
                else:
                    cursor.updateRow(cur)
                    print (f'{j} - Không tìm được: {cur[1]}')
    except Exception as e:
        print(f'Lỗi: "{e}"')
gdb = r'D:\GIS DATA\Database\ChinhLy.gdb'
arcpy.env.workspace = gdb
# points = loadPoints()
polygons=loadPolygons()
if polygons is None:
    print('🚫 Không nạp được dữ liệu xã phường !')
    raise SystemExit
# for fc in points:
#     capnhatXa(fc)
capnhatXa('NghiaTrang')

     