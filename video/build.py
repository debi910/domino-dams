import json, subprocess, os
V = "/home/claude/domino-dams/video/voice"
def run(c): subprocess.run(c, shell=True, check=True)
def dur(f): return float(subprocess.check_output(f"ffprobe -v error -show_entries format=duration -of csv=p=0 {f}", shell=True))
segs = []  # (mp4, duration)
def from_frames(name, d, fps=30, start=0, length=None):
    out = f"/tmp/vid/{name}.mp4"
    cut = f"-start_number {int(start*fps)} "; lim = f"-frames:v {int(length*fps)} " if length else ""
    run(f"ffmpeg -loglevel error -y -framerate {fps} {cut}-i {d}/f%05d.jpg {lim}-vf \"fade=in:st=0:d=0.35:color=0xf4efe4,format=yuv420p\" -c:v libx264 -preset slow -crf 18 -r 30 {out}")
    return out
def from_app(name, d, t0, t1):
    m = json.load(open(f"{d}/meta.json")); fr = m["frames"]; base = m["marks"]
    sel = [(f, ts) for f, ts in fr if t0 <= ts <= t1]
    lst = f"/tmp/vid/{name}.txt"
    with open(lst, "w") as fh:
        for i, (f, ts) in enumerate(sel):
            nxt = sel[i + 1][1] if i + 1 < len(sel) else t1
            fh.write(f"file '{d}/{f}'\nduration {max(0.001, nxt - ts):.4f}\n")
        fh.write(f"file '{d}/{sel[-1][0]}'\n")
    out = f"/tmp/vid/{name}.mp4"
    run(f"ffmpeg -loglevel error -y -f concat -safe 0 -i {lst} -vf \"fps=30,scale=1920:1080,fade=in:st=0:d=0.35:color=0xf4efe4,format=yuv420p\" -c:v libx264 -preset slow -crf 18 {out}")
    return out
plan = json.load(open("/tmp/vid/plan.json"))
t = 0.0; voice = []; files = []
for s in plan:
    f = from_frames(s["name"], s["frames"], start=s.get("start_s", 0), length=s.get("len_s")) if "frames" in s else from_app(s["name"], s["app"], s["t0"], s["t1"])
    d = dur(f); files.append(f)
    for line, at in s["voice"]: voice.append((line, t + at))
    s["start"] = round(t, 2); s["dur"] = round(d, 2); t += d
with open("/tmp/vid/concat.txt", "w") as fh: fh.writelines(f"file '{f}'\n" for f in files)
run("ffmpeg -loglevel error -y -f concat -safe 0 -i /tmp/vid/concat.txt -c copy /tmp/vid/video_only.mp4")
ins = " ".join(f"-i {V}/{l}.wav" for l, _ in voice)
fil = ";".join(f"[{i}]aresample=48000,adelay={int(a*1000)}|{int(a*1000)}[a{i}]" for i, (l, a) in enumerate(voice))
mix = "".join(f"[a{i}]" for i in range(len(voice))) + f"amix=inputs={len(voice)}:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=11,apad[v]"
run(f"ffmpeg -loglevel error -y {ins} -filter_complex \"{fil};{mix}\" -map \"[v]\" -t {t:.2f} -ac 2 -ar 48000 /tmp/vid/voice_mix.wav")
run(f"ffmpeg -loglevel error -y -i /tmp/vid/video_only.mp4 -i /tmp/vid/voice_mix.wav -c:v copy -c:a aac -b:a 192k -movflags +faststart -shortest /tmp/vid/domino-demo.mp4")
json.dump({"segments": plan, "voice": voice, "total": t}, open("/tmp/vid/timeline.json", "w"), indent=1)
print("total", round(t, 2))
