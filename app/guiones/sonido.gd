class_name Sonido extends Node
var voces: Array[AudioStreamPlayer] = []
var mar := AudioStreamPlayer.new()
var musica := AudioStreamPlayer.new()
var fx := {}
func _ready() -> void:
	for n in ["recoge", "moneda", "mejora", "descubre", "lleno", "paso", "empuja", "placa", "sala", "pixel", "cuac"]: fx[n] = load("res://sonidos/%s.wav" % n)
	for i in 6:
		var v := AudioStreamPlayer.new()
		v.volume_db = -7
		add_child(v)
		voces.append(v)
	for par in [[mar, "mar", -14.0], [musica, "musica_pixel", -9.0]]:
		var s: AudioStreamWAV = load("res://sonidos/%s.wav" % par[1])
		s.loop_mode = AudioStreamWAV.LOOP_FORWARD
		s.loop_end = roundi(s.get_length() * s.mix_rate) # sirve también si Godot comprime el audio
		par[0].stream = s
		par[0].volume_db = par[2]
		add_child(par[0])
	mar.play()
func toca(n: String) -> void:
	for v in voces:
		if not v.playing:
			v.stream = fx[n]
			v.play()
			return
func pixel(si: bool) -> void:
	mar.volume_db = -24.0 if si else -14.0
	if si: musica.play()
	else: musica.stop()
func mudo(si: bool) -> void: AudioServer.set_bus_mute(0, si)
