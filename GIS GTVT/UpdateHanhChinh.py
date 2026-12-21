import arcpy
m48 = '3405'
# Nạp dữ liệu không gian cấp xã mới
wsp = r'D:\GIS DATA\Nguon\Dieu tra GIS 2026\Project\DieuTra_2026.gdb'
arcpy.env.workspace = wsp
cap_xa=[]
print('Nạp dữ liệu hành chính cấp xã mới...')
with arcpy.da.SearchCursor('CapXaMoi',['SHAPE@','Ten','Tinh','PhanLoai'],spatial_reference=m48)as cursor:
    for row in cursor:
        tenXa= str(row[1])
        tenXa= str(row[3]).lower() + ' ' +tenXa
        tenTinh=str(row[2])
        if tenTinh.endswith('ẵng'):
            tenTinh='thành phố ' + tenTinh
        else:
            tenTinh='tỉnh ' + tenTinh
        cap_xa.append([row[0],tenXa,tenTinh])
if not cap_xa:
    raise SystemExit

#Tiến hành cập nhật hành chính
wsp = r'D:\\GIS DATA\Nguon\Dieu tra GIS 2026\\San pham\\4. Co so du lieu\\CSDLMGTVTQS_QK5_2026.gdb'
arcpy.env.workspace = wsp
layer_name ='TramXangDauP'
i=j=0
print(f'Cập nhật hành chính cho lớp dữ liệu: [{layer_name}]')
with arcpy.da.UpdateCursor(layer_name,['SHAPE@','xa','tinh','ten'],"donViCapNhat = 'Quân khu 5 - 2026'",m48) as cur:
    for row in cur:
        j+=1
        cGeo = row[0]
        subXa=[]
        subTinh=[]
        for xGeo,xa,tinh in cap_xa:
            if xGeo.disjoint(cGeo):
                continue
            subXa.append(xa)
            subTinh.append(tinh)
    
        if subXa:
            strXa= ', '.join(sorted(set(subXa)))
            strTinh=', '.join(sorted(set(subTinh)))
            row[1]=strXa
            row[2]=strTinh
            i+=1
            cur.updateRow(row)
            print(f'{layer_name}: {strXa} - {i}/{j}', end='\r')
        else:
            print(f'{row[3]}: Không tìm thấy hành chính')
print(f'Đã cập nhật: {i}/{j}')   
