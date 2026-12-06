"""The locked picture edit. Times are seconds from first frame."""
import os
from pathlib import Path

R=Path(os.environ.get('FILM_DIR','dist/film')).resolve()
OUT=R/'output'
OUT.mkdir(parents=True,exist_ok=True)
LENGTH=79.6
TEMPO=1.065
VO=[
 (0.20,1.0, '00-hook',[(0,1.52,'One hole moved.'),(1.55,4.02,'Would you catch it before printing the next revision?')]),
 (5.04,TEMPO,'01-intro',[(0,2.29,'This is Orion Workbench.'),(2.58,6.95,'It puts 3D inspection, revision comparison,'),(7.26,10.0,'and a command console in one workspace.')]),
 (14.82,TEMPO,'02-import',[(0,2.02,'Start with a real file.'),(2.30,6.01,'Drop in a GLB or STL,'),(6.28,9.51,'then check the scale against a known dimension.'),(9.72,11.77,'The model stays in this browser.')]),
 (26.53,TEMPO,'03-inspect',[(0,2.87,'Back on the enclosure, select the mount plate.'),(3.06,4.68,'Pull the assembly apart.'),(4.95,7.24,'Then slice through it and look inside.'),(7.49,11.01,'These controls change the view, not the source file.')]),
 (37.67,TEMPO,'04-compare',[(.14,3.18,'Now compare revision six with revision seven.'),(3.42,5.21,'Same two hole centres:'),(5.49,8.69,'42 millimetres before, 44 after.'),(8.92,12.60,'Open the evidence to see exactly where those numbers come from.')]),
 (50.48,TEMPO,'05-review',[(0,3.60,'Ask Orion to compare the revisions and prepare a review.'),(4.00,7.57,'The local engine pins the part, the camera, and the measurement.'),(7.96,9.64,'You decide whether to save it.')]),
 (60.76,TEMPO,'06-reopen',[(0,3.04,'Switch views, then reopen the saved review.'),(3.36,5.77,'The camera and evidence come back together.'),(6.00,10.05,'Export an annotated image or a review record with the source details.')]),
 (72.25,1.02,'07-outro',[(.15,.99,'Inspect it.'),(1.38,2.04,'Prove it.'),(2.39,3.56,'Keep the evidence.'),(3.82,6.08,'Try Orion Workbench in your browser.')]),
]
CHAPTERS=[(0,'01','THE QUESTION'),(4.85,'02','WORKBENCH'),(14.65,'03','IMPORT'),(26.4,'04','INSPECT'),(37.52,'05','COMPARE'),(50.3,'06','REVIEW'),(60.55,'07','REOPEN & EXPORT'),(72.1,'08','ORION WORKBENCH')]


def subtitles():
    return [(start+a/rate,start+b/rate,text) for start,rate,_,cues in VO for a,b,text in cues]


def vtt_time(t):
    ms=round(t*1000)
    return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02}.{ms%1000:03}'


def export_captions():
    (OUT/'orion-workbench-en.vtt').write_text('WEBVTT\n\n'+'\n\n'.join(f'{vtt_time(a)} --> {vtt_time(b)}\n{s}' for a,b,s in subtitles())+'\n')

if __name__=='__main__': export_captions()
