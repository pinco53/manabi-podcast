"""音声の写しを作る（元のファイルは変えない）"""
import json, subprocess

def seconds(f):
    return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(f)]))

def level(src, out, rate='128k'):
    """音量を配信の目安（-16 LUFS、ピーク -1.5 dB）にそろえる。1回目で量り、2回目で合わせる"""
    base = 'loudnorm=I=-16:TP=-1.5:LRA=11'
    log = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(src), '-af', base + ':print_format=json', '-f', 'null', '-'], capture_output=True, text=True, check=True).stderr
    m = json.loads(log[log.rindex('{'):log.rindex('}') + 1])
    af = f"{base}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true"
    tmp = out.with_suffix('.tmp.mp3')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(src), '-af', af, '-ar', '44100', '-b:a', rate, '-map_metadata', '-1', str(tmp)], check=True)
    assert abs(seconds(tmp) - seconds(src)) < 1, f'長さが変わった: {src}'
    tmp.replace(out)
