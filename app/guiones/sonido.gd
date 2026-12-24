class_name Sonido extends Node
var voces: Array[AudioStreamPlayer] = []
var mar := AudioStreamPlayer.new()
var oleaje := AudioStreamPlayer.new()
var musica := AudioStreamPlayer.new()
var fx := {}
var _en_superficie := false
var _en_pixel := false
var _fade: Tween

func _ready() -> void:
	for n in [
		"recoge", "moneda", "mejora", "descubre", "lleno",
		"paso", "empuja", "placa", "sala", "pixel", "cuac",
		"chapoteo", "corte", "rescate", "sonar", "herramienta",
		"secreto", "historia", "aspiradora"
	]:
		fx[n] = load("res://sonidos/%s.wav" % n)
	for i in 8:
		var v := AudioStreamPlayer.new()
		v.volume_db = -7
		add_child(v)
		voces.append(v)
	for par in [[mar, "mar", -14.0], [oleaje, "superficie", -60.0], [musica, "musica_pixel", -9.0]]:
		var s: AudioStreamWAV = load("res://sonidos/%s.wav" % par[1])
		s.loop_mode = AudioStreamWAV.LOOP_FORWARD
		s.loop_end = roundi(s.get_length() * s.mix_rate) # sirve también si Godot comprime el audio
		par[0].stream = s
		par[0].volume_db = par[2]
		add_child(par[0])
	mar.play()

func nota(i: int, espera := 0.0) -> void: # do re mi... con el mismo sonido, más agudo
	if espera > 0.0: await get_tree().create_timer(espera).timeout
	toca("descubre", pow(2.0, [0, 2, 4, 5, 7, 9, 11, 12][clampi(i, 0, 7)] / 12.0) * .8)
func toca(n: String, tono := 1.0) -> void:
	if not fx.has(n): return
	for v in voces:
		if not v.playing:
			v.stream = fx[n]; v.pitch_scale = tono
			v.play()
			return

func superficie(en_superficie: bool) -> void:
	if en_superficie == _en_superficie: return
	_en_superficie = en_superficie
	if _en_superficie and not oleaje.playing: oleaje.play()
	_actualizar_ambiente(0.45)

func pixel(si: bool) -> void:
	_en_pixel = si
	if si: musica.play()
	else: musica.stop()
	_actualizar_ambiente(0.18)

func _actualizar_ambiente(dur: float) -> void:
	var mar_db := -24.0 if _en_pixel else -14.0
	var ola_db := -26.0 if _en_pixel else -12.0
	var t_mar := -52.0 if _en_superficie else mar_db
	var t_ola := ola_db if _en_superficie else -60.0
	if _fade: _fade.kill()
	if not is_inside_tree() or dur <= 0.0:
		mar.volume_db = t_mar
		oleaje.volume_db = t_ola
		if not _en_superficie: oleaje.stop()
		return
	_fade = create_tween().set_parallel(true)
	_fade.tween_property(mar, "volume_db", t_mar, dur)
	_fade.tween_property(oleaje, "volume_db", t_ola, dur)
	if not _en_superficie:
		_fade.chain().tween_callback(func(): if not _en_superficie: oleaje.stop())

func mudo(si: bool) -> void: AudioServer.set_bus_mute(0, si)

func _exit_tree() -> void:
	if _fade: _fade.kill(); _fade = null
	for p in [mar, oleaje, musica]:
		p.stop()
		p.stream = null
	for v in voces:
		v.stop()
		v.stream = null
	fx.clear()
	OS.delay_msec(40)
