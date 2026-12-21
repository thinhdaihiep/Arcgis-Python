import arcpy

destData='D:\GIS DATA\Database\qk5_admin.sde'
sourceData='D:\GIS DATA\Database\GISQK5.gdb' #Backup_gisqk5.gdb
arcpy.env.workspace=sourceData
cds = arcpy.GetParameterAsText(0) or '*'
dss = arcpy.ListDatasets()
for ds in dss:
    # fcs = arcpy.ListFeatureClasses(feature_dataset=dds)
    # for fc in fcs:
    
    if cds!='*' and not ds.endswith(cds):
        continue
    arcpy.AddMessage(ds)
    sds = sourceData + '\\' + ds
    #dds = str(ds)
    dds = destData + '\\' + ds#.split('.')[-1]
    arcpy.env.workspace=sds
    fcs= arcpy.ListFeatureClasses()
    for fc in fcs:
        try:
            arcpy.AddMessage(' + ' + fc)
            sfc = sds + '\\' + fc
            dfc = dds + '\\' + fc
            
            if arcpy.Exists(dfc):
                arcpy.Delete_management(dfc)
            arcpy.Copy_management(sfc,dfc,'FeatureClass')

        except Exception as e:
            arcpy.AddMessage(str(e))
            print (str(e))

    # try:
    #     arcpy.AddMessage(ds)
    #     if arcpy.Exists(dds):
    #         arcpy.Delete_management(dds)
    #     arcpy.Copy_management( sds,dds,'FeatureDataset')
    # except Exception as e:
    #     arcpy.AddMessage(str(e))
    #     print (str(e))

