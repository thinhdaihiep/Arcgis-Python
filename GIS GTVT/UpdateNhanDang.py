import arcpy
wsp = r'D:\\GIS DATA\Nguon\Dieu tra GIS 2026\\San pham\\4. Co so du lieu\\CSDLMGTVTQS_QK5_2026.gdb'
arcpy.env.workspace = wsp
# dataset_name = 'DaNang' #arcpy.GetParamet'er(0)
# layers = arcpy.ListFeatureClasses()
# for lyr in layers:
lyr='TramXangDauP'
i=0
j=0
with arcpy.da.UpdateCursor(lyr,['OID@','maDoiTuong','maNhanDang','mucDoHienThi','diaBan','nguonDuLieu', 'thoiGianCapNhat'],"donViCapNhat = 'Quân khu 5 - 2026'") as cursor:
    for row in cursor:
        try:
            j+=1
            s ='025N' + str(row[1]) + str(row[0]).zfill(8) 
            # Dùng cho field calculator: '025N' + str(!maDoiTuong!) + str(!OBJECTID!).zfill(8)
            row[2]= s # Mã nhận dạng
            row[3]= 0 # Mức độ hiển thị
            row[4]= 6 # Cập nhật địa bàn
            if not row[5]:
                row[5]='Quân khu 5 điều tra ngoại nghiệp'
            row[6]= '2026-07-20' # Cập nhật thời gian
            cursor.updateRow(row)
            i+=1
        except:
            pass
    print(f'Cập nhật mã nhận dạng cho lớp [{lyr}]: {i}/{j}')