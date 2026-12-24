#!/usr/bin/env python3
"""A LiDAR height map round a landmark, turned to its own axis: the drawing tools/model_landmarks.py is measured from.

  python3 tools/lidar_heightmap.py "Nassau Hall" USGS_LPC_DE_DelawareValley_HD_2015_LAS_2017 17.2 40 [folder]
      name, EPT set on usgs-lidar-public (or noaa:9306, New York City in 2017, for what NY_NewYorkCity of 2013-14 is too early for), the axis in degrees anticlockwise from east, half the width in metres.   AT=lon,lat for a place of your own.   Writes hm-<name>.png and .npy
Needs: pip install numpy matplotlib "laspy[lazrs]" pyproj
"""
import os
import sys,re,json,math,numpy as np;ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));sys.path.insert(0,os.path.join(ROOT,'tools'));import ept_read as E
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
n,ds,ang,R=sys.argv[1],sys.argv[2],float(sys.argv[3]),float(sys.argv[4]);OUT=sys.argv[5] if len(sys.argv)>5 else '.';slug=re.sub(r'\W+','-',n).lower()
every=[x for f in ('nj-landmarks.json','landmarks.json','skyscrapers.json') for x in json.load(open(os.path.join(ROOT,'data',f))) if isinstance(x,dict)]+[{'n':t['n'],'p':[t['lon'],t['lat']]} for t in json.load(open(os.path.join(ROOT,'data/landmark-meshes.json')))['t']]
lo,la=[float(q) for q in os.environ['AT'].split(',')] if os.environ.get('AT') else next(x for x in every[::-1] if x['n']==n and 'p' in x)['p']
noaa=ds.startswith('noaa:')                                                     # (UTM metres there, web-mercator ones on usgs-lidar-public)
X,Y,Z,C,k=E.points('geoid18/'+ds[5:] if noaa else ds,lo,la,R*1.42/(1 if noaa else math.cos(math.radians(la))),base='https://noaa-nos-coastal-lidar-pds.s3.amazonaws.com/entwine/' if noaa else None);print(n,ds,len(X),k)
if len(X):
    f=math.cos(math.radians(la));cx,cy=E.merc(lo,la);turn=0
    if noaa: from pyproj import Transformer;cx,cy=Transformer.from_crs(4326,6347,always_xy=True).transform(lo,la);f=1;turn=(lo+75)*math.sin(math.radians(la))   # (zone 18: its grid north is not north)
    x=(X-cx)*f;y=(Y-cy)*f
    a=math.radians(ang)+math.radians(turn);u=x*math.cos(a)+y*math.sin(a);v=-x*math.sin(a)+y*math.cos(a);ok=~np.isin(C,[7,18]);u,v,Z,C=u[ok],v[ok],Z[ok],C[ok]
    g=np.percentile(Z[C==2],30) if (C==2).any() else np.percentile(Z,5)
    c=max(.6,R/110);N=int(2*R/c);G=np.full((N,N),np.nan);i=((u+R)/c).astype(int);j=((v+R)/c).astype(int);m=(i>=0)&(i<N)&(j>=0)&(j<N)
    o=np.argsort(Z[m]);G[j[m][o],i[m][o]]=Z[m][o]-g
    np.save(os.path.join(OUT,f'hm-{slug}.npy'),G)
    t=int(np.nanargmax(G));print('top',np.nanmax(G),'at u,v',(t%N)*c-R,(t//N)*c-R)
    fig=plt.figure(figsize=(11,11));plt.imshow(G,origin='lower',extent=(-R,R,-R,R),cmap='nipy_spectral',vmin=0,vmax=np.nanpercentile(G,99.7));plt.colorbar(shrink=.6);plt.xticks(np.arange(-R,R+1,10),rotation=90,fontsize=7);plt.yticks(np.arange(-R,R+1,10),fontsize=7);plt.grid(alpha=.3);plt.title(n);plt.savefig(os.path.join(OUT,f'hm-{slug}.png'),dpi=65,bbox_inches='tight')
