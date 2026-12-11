import os,sys,time
y=sys.argv[1]; sfx=sys.argv[2] if len(sys.argv)>2 else 'v2'; D=r'C:\Users\wallace.silva\Documents\fire_origin_preliminar\pa'
need=[f'origin_hex10km_PA_{y}_{m:02d}_{sfx}.csv' for m in range(1,13 if y!='2026' else 10)]
while True:
    miss=[n for n in need if not os.path.exists(os.path.join(D,n))]
    if not miss: print('all',y,'downloaded',time.strftime('%H:%M:%S')); break
    time.sleep(60)
