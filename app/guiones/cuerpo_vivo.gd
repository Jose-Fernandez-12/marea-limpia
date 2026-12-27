class_name CuerpoVivo extends SkeletonModifier3D
# Encima de la animación: la columna se arquea en las curvas y la cabeza voltea hacia lo que interesa.
var arriba := Vector3.UP # "arriba" del mundo visto desde el cuerpo
var arco := 0.0          # curva de la espalda (radianes)
var mira := Vector2.ZERO # giro e inclinación de la cabeza
var _i := {}
func _process_modification_with_delta(_d: float) -> void:
	var sk := get_skeleton()
	if sk == null: return
	if _i.is_empty():
		for h in ["espalda1", "espalda2", "pecho", "cuello", "cabeza"]: _i[h] = sk.find_bone(h)
	for h in [["espalda1", .28], ["espalda2", .34], ["pecho", .38]]: _gira(sk, _i[h[0]], Basis(arriba, arco * h[1]))
	for h in [["cuello", .4], ["cabeza", .6]]: _gira(sk, _i[h[0]], Basis(arriba, mira.x * h[1]) * Basis(Vector3.RIGHT, mira.y * h[1]))
func _gira(sk: Skeleton3D, i: int, r: Basis) -> void:
	if i < 0: return
	var p := sk.get_bone_parent(i); var gp := sk.get_bone_global_pose(p).basis.orthonormalized() if p >= 0 else Basis.IDENTITY
	sk.set_bone_pose_rotation(i, (gp.inverse() * r * sk.get_bone_global_pose(i).basis.orthonormalized()).get_rotation_quaternion())
