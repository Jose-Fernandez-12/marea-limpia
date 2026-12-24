extends SceneTree
# Guarda las alturas del fondo ya calculadas: godot --headless --path app --script res://pruebas/hornear.gd
func _init() -> void:
	var m := Mundo.new(); m.calcular_alturas()
	var im := Image.create_from_data(Mundo.N, Mundo.N, false, Image.FORMAT_RF, m.h.to_byte_array())
	print("alturas: ", error_string(ResourceSaver.save(im, Mundo.ALTURAS, ResourceSaver.FLAG_COMPRESS))); m.free(); quit()
