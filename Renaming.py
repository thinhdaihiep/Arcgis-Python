# import os
# folder = 'D:\\Thinh-2024\\San pham GTVT QK5 2024\\5. Hinh anh'
# for filename in os.listdir(folder):
#     # if filename.startswith('TL'):
#         newname=filename.replace(' ','_')
#         # newname=filename.replace('HL','DH')
#         oldfile = os.path.join(folder,filename)
#         newfile = os.path.join(folder,newname)
#         if oldfile != newfile:
#             os.rename(oldfile,newfile)
#             print(newfile)
import os
folder = r'F:\WGS84_1975\Uploaded'
for filename in os.listdir(folder):
        oldfile = os.path.join(folder,filename)
        # if not os.path.isdir(oldfile): continue
    # if filename.startswith('TL'):
        newname=filename.replace('-1','-I')
        newname=newname.replace('-2','-II')
        newname=newname.replace('-3','-III')
        newname=newname.replace('-4','-IV')
        # newname=filename.replace('HL','DH')
        newfile = os.path.join(folder,newname)
        if oldfile != newfile:
            os.rename(oldfile,newfile)
            print(newfile)
