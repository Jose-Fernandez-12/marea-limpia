shader_type canvas_item;
uniform sampler2D pantalla : hint_screen_texture, repeat_disable, filter_nearest;
uniform float alto = 720.0;
void fragment() { vec2 t = vec2(alto * SCREEN_PIXEL_SIZE.y / SCREEN_PIXEL_SIZE.x, alto); vec3 c = texture(pantalla, (floor(SCREEN_UV * t) + 0.5) / t).rgb; COLOR = vec4(floor(c * 14.0 + 0.5) / 14.0, 1.0); }
