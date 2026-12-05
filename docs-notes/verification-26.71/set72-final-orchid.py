import sys,json
from pathlib import Path
sys.path[:0]=['tools']
from verify_bricks_sets import verify
from test_release49_bricks_gcode import settings
root=Path('.cache/inventory63')
verify(['6569161-1'],root/'inventories.csv',root/'colors.csv',sorted(root.glob('parts*.csv')),'.cache/ldraw-current54','releases/set-proof72-final-orchid/6569161-1',dict(settings(),nozzle=.3,orientation='AUTO',support_mode='MODEL',color_mode='MANUAL'),revision='official:7445329b39b9f28d23e0b4ee8121e9faddddc8fb;unofficial:6f7e653882f19734f988c77032491021ed7a4e9a',unofficial='.cache/ldraw-unofficial55')
