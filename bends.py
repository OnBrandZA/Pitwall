import numpy as np
import build
def bends(c,n,length,ref,zones):
 # Estimate the change of heading between consecutive 70 m segments.
 pts=c.read('map%d'%n) if (c.year,n)!=(2025,17) else build.Championship(2026).read('map15')
 xy=np.array([[a['x'],a['y']] for a in pts],float)
 dist=np.r_[0,np.cumsum(np.linalg.norm(np.diff(xy,axis=0),axis=1))]
 if abs(dist[-1]/10-length)>.08*length:return []
 x,y=[np.interp(np.arange(len(ref))*5,dist*length/dist[-1],v) for v in xy.T]
 h=np.arctan2(y[14:]-y[:-14],x[14:]-x[:-14])
 angle=abs(np.degrees(np.angle(np.exp(1j*(h[14:]-h[:-14])))))
 out=[]
 for j in np.argsort(-angle):
  if angle[j]<15:break
  if angle[j]<max(angle[max(0,j-10):j+11]):continue
  i=int(j)+14; center=i*5
  if any(abs(center-a[0])<135 for a in zones+out):continue
  if min(ref[i-9:i+10])<200:continue
  out.append([center,round(float(angle[j])),round(float(min(ref[i-9:i+10])))])
 return sorted(out)


def bend_minimum(d,v,t,center):
 # A fast bend can have a monotonic speed trace. Accept edge minima
 # when samples cover both sides of the curvature peak.
 i,j=np.searchsorted(d,[center-50,center+50])
 if j-i<3 or d[i]>center-15 or d[j-1]<center+15:return None
 if max(np.diff(t[i:j]))>850:return None
 value=int(min(v[i:j]))
 return value if value>0 else None

def add_bends(out,c,n,curves,ref,ranked):
 new={}
 for center,angle,_ in bends(c,n,out['length'],ref,out['zones']):
  samples={k:bend_minimum(*trace,center) for k,trace in curves.items()}
  first=[v for (tag,s),v in samples.items() if tag in ranked and s==0 and v is not None]
  if len(first)<sum(tag in ranked and s==0 for tag,s in curves)*.5:continue
  baseline=float(np.median(first))
  if baseline<200:continue
  new[center]=samples
  out['zones'].append([center,2,baseline])
  for k,group in enumerate(out['laps']):
   for tag,values in group.items():
    sample=samples.get((tag,k))
    values.append(sample if sample and abs(sample-baseline)<=40 else None)
 order=sorted(range(len(out['zones'])),key=lambda i:out['zones'][i][0])
 out['zones']=[out['zones'][i] for i in order]
 out['bends']=sorted(new)
 for group in out['laps']:
  for tag,a in group.items():group[tag]=[a[i] for i in order]
