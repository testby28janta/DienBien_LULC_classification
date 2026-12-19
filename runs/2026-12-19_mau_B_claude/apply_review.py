import json
def rng(*a):
    out=set()
    for x in a:
        if isinstance(x,tuple): out|=set(range(x[0],x[1]+1))
        else: out.add(x)
    return out
REJ={1: rng(1,6,8,(24,33),(38,41),43,51,69,70,71,78,89,90,92,96,97,98,128,130,131,141,143,145,146,147,179,196,197,199,205,208,210,226,227,228,242,243,248,252,253,259,264,265,266,267,273,275,276,278,284,289,295,296,297,298),
     7: rng(9,10,30,31,37,40,41,42,43,44,45,53,55,60,63,69,70,71,72,73,74,82,83,84,89,(90,104),108,109,(110,115),(117,126),129),
     6: rng(82,83,84,93,94,95,106,108,109)}
TO7={1: rng(4,9,22,57,58,85,86,87,88,108,109,110,111,117,127,129,206,250,251,272,274,283,285)}
fc=json.load(open('/home/claude/dienbien_lulc_classification/data/samples/mau_B_auto.geojson'))
idx={}; keep=[]
for f in fc['features']:
    c=f['properties']['class']; i=idx.get(c,0); idx[c]=i+1
    if i in REJ.get(c,()): continue
    if i in TO7.get(c,()): f['properties']['class']=7; f['properties']['note']+=' | duyệt: đổi 1→7'
    f['properties']['interp']='auto, Claude duyệt trên ảnh hai mùa 10 m'
    keep.append(f)
from collections import Counter
print(Counter(f['properties']['class'] for f in keep), len(keep))
json.dump({'type':'FeatureCollection','features':keep},open('/home/claude/work/mau_B_duyet_auto.geojson','w'),ensure_ascii=False)
