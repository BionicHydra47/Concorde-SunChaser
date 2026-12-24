"""All cuts, media, annotation windows and audio references for the long cut.
Times are given in integer frames, in inclusive, out exclusive. No V1 picture inputs.
"""
from pathlib import Path
from bisect import bisect_right
from dataclasses import dataclass
from functools import lru_cache
import json, csv
B=Path(__file__).resolve().parent
FPS=24
SR=48000
SPF=SR//FPS
N=2920
SAMPLES=N*SPF
TRIM=4001000
assert TRIM/SR==83+17/48
def source_time(frame):return (TRIM+frame*SPF)/SR
def video_time(sec):return (sec*SR-TRIM)/SR
def smpte(k):return '%02d:%02d:%02d:%02d'%(k//86400,k//1440%60,k//24%60,k%24)
@dataclass(frozen=True)
class Reel:
 id:str
 root:str
 start:int
 stop:int
 first:int=0
 def path(self,k):
  assert self.start<=k<self.stop
  if self.root=='credits':return None
  return B/self.root/f'{k-self.start+self.first:04}.png'
REELS=[
 Reel('OPEN','blueprint/final4k',0,119),
 Reel('ORBIT','orbit/final4k',119,416),
 Reel('FRAME','blueprint/final4k',416,475,119),
 Reel('WING','wing/final4k',475,594),
 Reel('ENGINE','power/final4k',594,832),
 Reel('IGNITION','ignition/final4k',832,1010),
 Reel('BANK','rush/bank4k',1010,1065),
 Reel('SAHARA','layers/eye4k',1065,1121),
 Reel('UMBRA','layers/final4k',1121,1299),
 Reel('FLYBY','rush/flyby4k',1299,1366),
 Reel('CHASE','chase/final4k',1366,1663),
 Reel('CRESCENT','rush/crescent4k',1663,1723),
 Reel('DIAMOND','diamond/final4k',1723,1961),
 Reel('PORT','port/final4k',1961,2199),
 Reel('FILM','film/strip4k',2199,2434),
 Reel('CORONA','sun/final4k',2434,2698),
 Reel('PRINT','film/print4k',2698,2789),
 Reel('CREDIT','credits',2789,2920)]
assert all(r.stop==s.start for r,s in zip(REELS,REELS[1:])) and REELS[-1].stop==N
@lru_cache(4096)
def shot(k):
 return REELS[bisect_right([s.start for s in REELS],k)-1]
def source(k):return shot(k).path(k)
CHAPTERS=[
 (0,'原型机','AIRFRAME'),
 (594,'动力系统','PROPULSION'),
 (1010,'月影追逐','THE UMBRA'),
 (1366,'飞行摄影','IN FLIGHT'),
 (1961,'机载观测','OBSERVATION'),
 (2434,'日冕合成','THE CORONA'),
 (2789,'协和逐日','CREDITS')]
@dataclass(frozen=True)
class Note:
 start:int
 title:str
 line:str
 code:str
 panel:str
# Labels stay in the border. Short shots share a continuous explanation.
NOTES=[
 Note(0,'协和 001','1973 年，这架原型机在月影里飞了 74 分钟。','EXPLODED VIEW','inventory'),
 Note(119,'穿过爆炸图','镜头从机头斜上方俯冲，穿过两台发动机之间的空隙。','CAMERA PATH','orbit'),
 Note(251,'翼下穿行','镜头贴着翼梁回转，透过斜撑看向机身。','CAMERA PATH','orbit'),
 Note(333,'反向全景','绕到机尾另一侧，镜头拉高，零部件重新排开。','ASSEMBLY','orbit'),
 Note(416,'机身剖面','沿机舱中轴线穿行 11 米。','SECTION','body'),
 Note(475,'三角翼内部','沿原有轴线重建斜撑，给梁帽加上捕捉高光的倒角。','DELTA WING','wing'),
 Note(594,'进气道','移开外壳，从进气口看向压气机。','INTAKE','motor'),
 Note(684,'双转子','两轴同心，各自旋转。铜色为高压轴，蓝色为低压轴。','TWIN SPOOL','shaft'),
 Note(772,'尾喷管','再热管归位，喷口开始发亮。','EXHAUST','motor'),
 Note(832,'加力点火','线框换成金属表面，内衬从暗红开始发亮。','EMISSION','ignite'),
 Note(906,'热折射','格线将热气引起的折射位移放大六倍，合成时恢复原幅度。','DISTORTION','heat'),
 Note(1010,'飞越撒哈拉','飞机追着月影飞，机上看到的全食时长超过地面的十倍。','INTERCEPT','duration'),
 Note(1121,'地表与云层','从等高线开始，逐层叠上沙漠纹理和体积云。','ENVIRONMENT','terrain'),
 Note(1210,'进入本影','阳光斜射，飞机越过地面橙线后才进入本影。','ECLIPSE SHADOW','shadow'),
 Note(1299,'迎面飞越','掠过镜头的一瞬间，收短快门留住轮廓。','FLYBY','pass'),
 Note(1366,'伴飞长镜头','镜头从尾喷口旁起步，绕到机翼上方。','TRACKING SHOT','chase'),
 Note(1497,'越过机翼','沿舷窗追到驾驶舱，再从机头前方回望。','TRACKING SHOT','chase'),
 Note(1591,'进入夜色','月影扫过机身，地平线上只剩下一道余晖。','INTO SHADOW','chase'),
 Note(1663,'掠过日面','镜头对准太阳，机身化作一道剪影。','TRANSIT','phase'),
 Note(1723,'月缘的一点光','机翼和喷管依次遮住亮点。每一帧都重新计算有多少光能透过。','OCCLUSION','glint'),
 Note(1871,'拉远','从一束光退到整个日冕，露出飞机完整的剪影。','PULL BACK','phase'),
 Note(1961,'机背观测窗','沿机翼升到机背，两道灯光勾出玻璃的曲面。','OPTICAL PORT','port'),
 Note(2074,'穿过镜片','橙线扫过玻璃，逐步显出透过光阑的日冕。','TRANSMISSION','rays'),
 Note(2199,'两条胶片','上排模拟地面观测，下排模拟机上观测。','CONTACT SHEET','film'),
 Note(2293,'追上月影','地面已经恢复日光，机上的底片还在记录日冕。','TOTALITY','duration'),
 Note(2434,'日珥与日冕','用橙色标出日珥，细线连接亮度相同的位置。','RADIANCE','corona'),
 Note(2528,'遮罩与光照','白色遮罩挡住日光，机身叠上天空的反光。','COMPOSITING','mask'),
 Note(2612,'飞越黑日','光从机翼后方重现，镜头停在这一刻。','FINAL SHOT','phase'),
 Note(2698,'相纸显影','用上一镜的末帧做贴图，让画面随相纸弯曲。','MATCH CUT','pass'),
 Note(2789,'','','','')]
@lru_cache(4096)
def note(k):
 i=bisect_right([s.start for s in NOTES],k)-1
 return i,NOTES[i],NOTES[i+1].start if i<len(NOTES)-1 else N
def chapter(k):
 i=bisect_right([c[0] for c in CHAPTERS],k)-1
 return (i+1,*CHAPTERS[i])
def check():
 paths=[source(i) for i in range(2789)]
 assert len(set(paths))==len(paths) and all(p.is_relative_to(B) for p in paths)
 assert abs(source_time(1366)-140.275)<.021 and abs(source_time(1842)-160.08)<.03
 assert abs(source_time(891)-120.48)<.021
 assert N/FPS>204.967-TRIM/SR
 with (B/'edit'/'EDL.csv').open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f);w.writerow(['镜头','起始帧','结束帧(含)','起始时码','输入目录','起始序号','原曲秒数(首段例外)'])
  for r in REELS:w.writerow([r.id,r.start,r.stop-1,smpte(r.start),r.root,r.first,round(source_time(r.start),4) if r.start>154 else '见混音表'])
 print('frames',N,'seconds',N/FPS,'unique source frame paths',len(set(paths)),'synth',video_time(140),video_time(160))
if __name__=='__main__':check()
