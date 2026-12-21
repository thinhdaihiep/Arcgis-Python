from shlex import join
import arcpy
import arcpy.da
    
def loadPolygons():
    fc_name = 'CapXa_23'
    pgs = []
    if not arcpy.Exists(fc_name):
        return None
    tinh_string="Đà Nẵng,Quảng Nam,Quảng Ngãi,Kon Tum"
    tinh_list = tinh_string.split(',')
    tinh_where = " OR ".join([f"Tinh = '{t}'" for t in tinh_list])

    try:
        with arcpy.da.SearchCursor(fc_name, ['SHAPE@', 'Ten', 'Huyen', 'Tinh', 'PhanLoai']) as cursor:
            for shape, xa, huyen, tinh, loai in cursor:
                if shape:
                    pgs.append([shape, loai + ' ' + xa + ', ' + huyen + ', ' + tinh])
    except Exception as e:
        print(f'Lỗi: "{e}"')
        return None
    return pgs
def checkPoint(pt):

    for plg,ten in polygons:
            if not plg.disjoint(pt):
                return ten
    return None


def capnhatXa(fc):
    try:
        print(f'Đang cập nhật "{fc}": ')
        with arcpy.da.UpdateCursor(fc, ['SHAPE@', 'DiaDanh3C','xa']) as cursor:
            i=0
            for cur in cursor:
                geo=cur[0]
                ten = checkPoint(geo)
                i+=1
                if ten:
                    cur[1] = ten
                    cursor.updateRow(cur)
                    print(f'{i} - Đã cập nhật: {cur[2]} - {ten}')
                else:
                    print(f'{i} - Không tìm thấy: {cur[2]}')
                    
    except Exception as e:
        print(f'Lỗi: "{e}"')
gdb = r'D:\GIS DATA\Database\GISQK5.gdb'
arcpy.env.workspace = gdb
# points = loadPoints()
polygons=loadPolygons()
if polygons is None:
    print('🚫 Không nạp được dữ liệu xã phường cũ !')
    raise SystemExit
# for fc in points:
#     capnhatXa(fc)
capnhatXa('QuyTap')

     