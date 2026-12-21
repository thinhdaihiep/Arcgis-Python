import string
import arcpy
from pandas import isnull
wsp = 'D:\GIS DATA\database\GISQK5.gdb'
arcpy.env.workspace = wsp
lyr = 'DonVi_QuanKhu'
# dataset_name = 'DaNang' #arcpy.GetParameter(0)
j=0
i=0
with arcpy.da.UpdateCursor(lyr,['KyHieu','PhanCap','Nganh']) as cursor:
    for cur in cursor:
        try:
            j+=1
            if cur[0] is None:
                s = str(cur[1]).lower() + ' ' + str(cur[2]).lower()
            else:
                s = str(cur[0]).lower()
            if s.count(' ')==0:
                 continue
            
            ond='xăng dầu,quân đoàn kinh tế,tiểu đoàn đồn biên phòng tây,tiểu đoàn đồn biên phòng đông,tiểu đội dân quân,kho cấp tỉnh,trại tạm giam,trại giam'.split(',')
            onn='khoXD,qdDo,donBPT,donBPD,chotDQ,khoTinh,tamGiam,traiGiam'.split(',')
            for i in range(len(ond)):
                if s.count(ond[i])>0:
                    s=onn[i]
                    break
            ngd ='bệnh viện,bộ binh địa phương,cqqs địa phương,đại đội kho,tiểu đoàn kho,trung đoàn kho,tác chiến điện tử,trung đoàn xưởng,kinh tế,biên phòng,tiểu đoàn hải đội,trung đoàn hải đoàn'.split(',')
            ngn = 'BV,DP,CQQS,kho,kho,kho,TCDT,xg,TV,BP,HDoi,HDoan'.split(',')

            for i in range(len(ngd)):
                s =s.replace(ngd[i],ngn[i])

            bcdo ='bộ binh,hải quân,không quân,nhà trường,hậu cần,kỹ thuật,đặc công,quân báo,tăng - thiết giáp,nhà trường,lục quân,cảnh sát biển'.split(',')
            for bc in bcdo:
                s = s.replace(bc,'Do')

            bcden = 'công binh,pháo binh,phòng không,thông tin,hóa học'.split(',')
            for bc in bcden:
                s = s.replace(bc,'Den')

            pcd = 'tiểu đội,trung đội,đại đội,tiểu đoàn,trung đoàn,lữ đoàn,sư đoàn,quân khu,quân đoàn,binh đoàn'.split(',')
            pcn = 'a,b,c,d,e,lu,f,qk,qd,bd'.split(',')
            for i in range(len(pcd)):
                s = s.replace(pcd[i],pcn[i])

            s=s.replace(' ','')
            cur[0]=s
            cursor.updateRow(cur)
            i+=1
        except Exception as e:
            print(str(e))
print(lyr,':',i,'/',j)
