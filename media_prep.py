#!/usr/bin/env python3
"""Portable media preparation helpers: official LRC conversion and safe clip rendering."""
import argparse, re, subprocess, json
from pathlib import Path
from production_tools import clip_command

def parse_lrc(text,duration):
    if not 0<duration:raise ValueError("Invalid duration")
    cues=[]
    for line in text.splitlines():
        stamps=list(re.finditer(r"\[(\d+):(\d{2}(?:\.\d+)?)\]",line))
        if not stamps:continue
        body=line[stamps[-1].end():].strip()
        if not body:continue
        for m in stamps:
            sec=float(m[2])
            if sec>=60:raise ValueError("Invalid LRC timestamp")
            t=int(m[1])*60+sec
            if t>=duration:raise ValueError("Cue beyond media duration")
            cues.append((t,body))
    cues.sort()
    result=[]
    for t,body in cues:
        if result and t==result[-1][0]:
            if body!=result[-1][1]:result[-1]=(t,result[-1][1]+"\n"+body)
        else:result.append((t,body))
    if not result:raise ValueError("No official timed lyric cues")
    return result

def srt_time(t):
    ms=round(t*1000);h,ms=divmod(ms,3600000);m,ms=divmod(ms,60000);s,ms=divmod(ms,1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

def lrc_to_srt(text,duration,max_hold=8):
    cues=parse_lrc(text,duration);out=[]
    if max_hold<=0:raise ValueError("Invalid hold")
    for i,(t,body) in enumerate(cues):
        end=min(duration,t+max_hold,cues[i+1][0] if i+1<len(cues) else duration)
        if end<=t:continue
        # Do not interpolate or invent words. Display duration is only a presentation choice.
        out.append(f"{len(out)+1}\n{srt_time(t)} --> {srt_time(end)}\n{body}\n")
    return "\n".join(out)

def render_clip(src,dst,start,end):
    src=Path(src).resolve(strict=True);dst=Path(dst).resolve()
    if dst.exists():raise FileExistsError(dst)
    info=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","json",str(src)]))
    if end>float(info["format"]["duration"])+.05:raise ValueError("Clip exceeds recording")
    dst.parent.mkdir(parents=True,exist_ok=True)
    subprocess.run(clip_command(src,dst,start,end),check=True)
    return str(dst)

def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest="cmd",required=True)
    a=s.add_parser("lrc-to-srt");a.add_argument("source");a.add_argument("out");a.add_argument("--duration",required=True,type=float)
    a=s.add_parser("clip");a.add_argument("source");a.add_argument("out");a.add_argument("--start",required=True,type=float);a.add_argument("--end",required=True,type=float)
    a=p.parse_args()
    if a.cmd=="clip":print(render_clip(a.source,a.out,a.start,a.end))
    else:
        with Path(a.out).open("x",encoding="utf-8") as f:f.write(lrc_to_srt(Path(a.source).read_text(encoding="utf-8-sig"),a.duration))
if __name__=="__main__":main()
