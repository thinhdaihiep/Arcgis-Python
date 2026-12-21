import arcpy
import openpyxl
fn ='D:\GIS DATA\Tools\AnhXa.xlsx'
wb = openpyxl.open(fn)
ws = wb.worksheets[1] # Chọn sheet bắt đầu từ 0
wsp = 'D:\\GIS DATA\\Database\\Gisqk5.gdb'
arcpy.env.workspace = wsp
dsn = 'DanCu' # Feature dataset cần lấy
fcn = '*' # Dùng dấu '*' để duyệt tất cả các feature class
fcs = arcpy.ListFeatureClasses(feature_dataset=dsn)
for fc in fcs:
    if fcn != '*' and fc != fcn:
        continue
    fds = arcpy.ListFields(fc)
    for fd in fds:
        # rw=[fd.aliasName, fd.name, fd.type, fd.length]
        ws.append([fd.aliasName, fd.name, fd.type, fd.length])
try:
    wb.save(fn)
except Exception as e:
                print (str(e))
