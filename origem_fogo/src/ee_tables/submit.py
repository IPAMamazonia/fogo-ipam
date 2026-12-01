"""Submit the monthly origin tables to the MapBiomas Super Accounts (mbsa) queue.

usage: python submit.py {muni|pa_hex10|br_hex50} [dry]

Initialise Earth Engine with your own profile before running (edit init() below).
Months go newest first; task ids are appended to task_ids_<route>.csv.
"""
import sys, os, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ee, mbsa
import muni_table, pa_hex10_table, br_hex50_table

ROUTES = {'muni': (muni_table, 'WS_IPAM-FOGO_origin_muni_BR'),
          'pa_hex10': (pa_hex10_table, 'WS_IPAM-FOGO_origin_hex10km_PA'),
          'br_hex50': (br_hex50_table, 'WS_IPAM-FOGO_origin_hex50km_BR')}

def init():
    ee.Initialize(project='mapbiomas-fire-485203')

def main(route, dry=False):
    init(); muni_table.setup()
    R, batch_name = ROUTES[route]
    months = sorted(ee.ImageCollection(muni_table.TRAJ).aggregate_array('system:index').getInfo(), reverse=True)
    print(route, len(months), 'months', months[0], '->', months[-1])
    if dry:
        print('graph bytes', len(ee.serializer.toJSON(R.month_table(2026, 9))))
        return
    try: ee.data.getAsset(R.FOLDER)
    except Exception: ee.data.createAsset({'type': 'FOLDER'}, R.FOLDER)
    out = f'task_ids_{route}.csv'; new = not os.path.exists(out)
    with open(out, 'a', newline='') as f:
        w = csv.writer(f)
        if new: w.writerow(['name', 'via', 'task_id'])
        sa = mbsa.Client(); lote = sa.batch(batch_name, tags=['fogo', 'origem'])
        for m in months:
            y, mm = int(m[:4]), int(m[5:])
            name, task = R.task(y, mm)
            h = sa.submit(task, batch=lote, max_attempts=2)   # never task.start() for mbsa
            w.writerow([name, 'mbsa', h.id]); f.flush(); print(name, h.id)

if __name__ == '__main__':
    main(sys.argv[1], len(sys.argv) > 2 and sys.argv[2] == 'dry')
