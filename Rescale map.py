import arcpy


def get_current_project():
    """Lấy project ArcGIS Pro đang mở."""
    try:
        aprx = arcpy.mp.ArcGISProject("CURRENT")
        if aprx is None:
            raise ValueError("Project hiện tại không hợp lệ.")
        return aprx
    except Exception as ex:
        raise arcpy.ExecuteError(f"Không thể lấy project hiện tại: {str(ex)}")


def get_annotation_layers_from_project(aprx):
    """Lấy tất cả layer Annotation có trong project đang mở, dù nằm ở map nào."""
    annotation_layers = []

    for map_obj in aprx.listMaps():
        for lyr in map_obj.listLayers():
            if not lyr.isFeatureLayer:
                continue
            try:
                data_source = lyr.dataSource
                if not data_source:
                    continue

                desc = arcpy.Describe(data_source)
                if getattr(desc, "featureType", None) == "Annotation":
                    annotation_layers.append((map_obj.name, lyr, data_source))
            except Exception:
                pass

    return annotation_layers





def set_annotation_reference_scale(layer_obj, reference_scale):
    """Thiết lập Reference Scale cho layer Annotation bằng hàm ArcGIS Pro chuyên dụng."""
    try:
        if layer_obj is None:
            return False

        arcpy.cartography.UpdateAnnotationReferenceScale(layer_obj, reference_scale)
        arcpy.AddMessage(f"Đã đặt Reference Scale = 1:{reference_scale} cho layer: {layer_obj.name}")
        return True
    except Exception as ex:
        arcpy.AddError(f"Lỗi khi đặt Reference Scale cho layer {layer_obj.name}: {str(ex)}")
        return False


def upgrade_annotation_layers_in_project(reference_scale):
    """Nâng cấp Annotation và set scale theo 2 try/except riêng: upgrade trước, scale sau."""
    aprx = get_current_project()
    annotation_layers = get_annotation_layers_from_project(aprx)

    if not annotation_layers:
        arcpy.AddWarning("Không tìm thấy layer Annotation nào trong project đang mở.")
        return []

    arcpy.AddMessage(f"Tìm thấy {len(annotation_layers)} layer Annotation trong project. Đang kiểm tra nâng cấp và cập nhật Reference Scale 1:{reference_scale}...")

    upgraded = []
    for map_name, layer_obj, anno_path in annotation_layers:
        try:
            arcpy.management.UpgradeDataset(anno_path)
            arcpy.AddMessage(f"[Map: {map_name}] [Layer: {layer_obj.name}] Đã nâng cấp: {anno_path}")
        except Exception as ex:
            if "already upgraded" in str(ex).lower() or "đã nâng cấp" in str(ex).lower():
                arcpy.AddMessage(f"[Map: {map_name}] [Layer: {layer_obj.name}] Annotation đã được nâng cấp trước đó, bỏ qua bước upgrade.")
            else:
                arcpy.AddError(f"Lỗi khi nâng cấp layer {layer_obj.name} trong map {map_name}: {str(ex)}")
                continue

        try:
            if set_annotation_reference_scale(layer_obj, reference_scale):
                upgraded.append(anno_path)
        except Exception as ex:
            arcpy.AddError(f"Lỗi khi đặt scale cho layer {layer_obj.name} trong map {map_name}: {str(ex)}")

    return upgraded


def main():
    """Entry point: xử lý Annotation layer trong project đang mở."""
    reference_scale = arcpy.GetParameterAsText(0)
    arcpy.AddMessage(f"Tỷ lệ Annotation được đặt: 1:{reference_scale}")
    upgrade_annotation_layers_in_project(reference_scale)


if __name__ == "__main__":
    main()