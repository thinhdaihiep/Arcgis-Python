import arcpy
m48 = '3405'
# Nạp dữ liệu không gian cấp xã mới
wsp = r'D:\GIS DATA\Database\ChinhLy.gdb'
arcpy.env.workspace = wsp
XaMoi=[]
print('Nạp dữ liệu hành chính cấp xã mới...')
with arcpy.da.SearchCursor('CapXaMoi',['SHAPE@','Ten','Tinh','PhanLoai'],spatial_reference=m48)as cursor:
    for row in cursor:
        tenXa= str(row[3]) +' ' + str(row[1])
        tenTinh=str(row[2])
        if tenTinh.endswith('ẵng'):
            tenTinh='TP ' + tenTinh
        XaMoi.append([row[0],tenXa,tenTinh])
if not XaMoi:
    raise SystemExit
def getOverLapSquare(geo1, geo2):
    overlap=geo1.intersect(geo2,4)
    return overlap.area
#Tiến hành cập nhật hành chính
# wsp = r'D:\GIS DATA\Database\ChinhLy.gdb'
# arcpy.env.workspace = wsp
layer_name ='CapXa23_Fixed'
i=j=0
print(f'Cập nhật hành chính cho lớp dữ liệu: [{layer_name}]')
with arcpy.da.UpdateCursor(layer_name,['SHAPE@','xaMoi','tinhMoi','ten'],spatial_reference=m48) as cur:
    for row in cur:
        j+=1
        # if row[1]:
        #     continue
        cGeo = row[0]
        maxLap=0
        for xGeo,xa,tinh in XaMoi:
            if xGeo.disjoint(cGeo):
                continue
            sLap = getOverLapSquare(xGeo,cGeo)
            if sLap >maxLap:
                newXa=xa
                newTinh=tinh
                maxLap=sLap
            # subXa.append(xa)
            # subTinh.append(tinh)
    
        if newXa:
            # strXa= ', '.join(sorted(set(subXa)))
            # strTinh=', '.join(sorted(set(subTinh)))
            row[1]=newXa
            row[2]=newTinh
            i+=1
            cur.updateRow(row)
            print(f'{layer_name}: {newXa} - {i}/{j}', end='\n',flush=True)
        else:
            print(f'{row[3]}: Không tìm thấy hành chính')
print('------')
print(f'Đã cập nhật: {i}/{j}')  
