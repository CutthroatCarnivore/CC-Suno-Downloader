import sys,tempfile,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from release_bundle import package
from creative_plan import sha
with tempfile.TemporaryDirectory() as t:
 p=Path(t);a=p/"a.wav";b=p/"b.jpg";a.write_bytes(b"synthetic audio");b.write_bytes(b"synthetic image")
 m={"artist":"Fixture","title":"Fixture","rights_confirmed":True,"release_date":"2030-01-01","tracks":[{"id":"fixture","title":"Example","version":"1","writers":["Fixture"],"explicit":False,"audio":"a.wav","artwork":"b.jpg","audio_sha256":sha(a),"artwork_sha256":sha(b)}]}
 r=package(m,p,p/"out.zip");assert r["files_verified"]==2
 with zipfile.ZipFile(p/"out.zip") as z:assert z.read("tracks/001/audio.wav")==a.read_bytes()
 try:package(m,p,p/"out.zip");raise AssertionError("overwrote archive")
 except FileExistsError:pass
 a.write_bytes(b"changed")
 try:package(m,p,p/"changed.zip");raise AssertionError("changed source")
 except ValueError:pass
print("Release bundle integrity tests passed.")
