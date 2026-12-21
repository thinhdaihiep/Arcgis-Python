import arcpy
import arcpy.management
import arcpy.da
wsp='D:\GIS DATA\Database\ChinhLy.gdb'
layer='DuongBo'
def getLabel(label,type):
        if label is None:
                if type == 3: return 'ĐH'
                if type == 4: return "QL"
                if type == 5: return 'ĐT'
        if type==3:
                return label
        pst = label.split('.')
        if len(pst)>1: pst.pop(0)
        return ''.join(pst)

def fixLabel(label):
        if label == '1': return '1A'
        if label == '01': return 'CT01'
        if label == 'ĐHCM': return 'HCM'
        if label == 'ĐTS': return 'TSĐ'
        if len(label)>5: return label[:5]
        return label

arcpy.env.workspace = wsp
fns = [fn.name for fn in arcpy.ListFields(layer)]
if 'nhanDuong' not in fns:
        arcpy.management.AddField(layer,'nhanDuong','TEXT',field_length=5,field_alias='Nhãn')
fields = ['soHieu','doiTuong','nhanDuong']
with arcpy.da.UpdateCursor(layer,fields) as cursor:
        i=0
        for row in cursor:
                i+=1
                nhan=getLabel(row[0],row[1])
                row[2]=fixLabel(nhan)
                cursor.updateRow(row)
print(f'Đã cập nhật: {i} đối tượng')