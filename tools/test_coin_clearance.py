"""Conservative coin-box reachability: synthetic voxel models only."""
import itertools
import random
import unittest
from collections import deque
from r2_coin_geometry import clearance_path, coin_box_cells


def grid(shape, blocked=(), unknown=()):
    nx,ny,nz=shape; data=bytearray(nx*ny*nz)
    for value,items in ((1,blocked),(2,unknown)):
        for x,y,z in items: data[(z*ny+y)*nx+x]=value
    return data


def oracle(data, shape, size, start, goal):
    nx,ny,nz=shape;sx,sy,sz=size
    bounds=(nx-sx+1,ny-sy+1,nz-sz+1)
    def free(p):
        x,y,z=p
        return all(data[((z+k)*ny+y+j)*nx+x+i]==0 for i in range(sx) for j in range(sy) for k in range(sz))
    if not free(start) or not free(goal):return False
    seen={start};todo=deque([start])
    while todo:
        p=todo.popleft()
        if p==goal:return True
        for axis in range(3):
            for step in (-1,1):
                q=list(p);q[axis]+=step;q=tuple(q)
                if all(0<=v<n for v,n in zip(q,bounds)) and q not in seen and free(q):
                    seen.add(q);todo.append(q)
    return False


class CoinClearance(unittest.TestCase):
    def test_coin_box_dimensions_and_two_orientations(self):
        self.assertEqual((28,5,28),coin_box_cells((1,1,1)))
        self.assertEqual((5,28,28),coin_box_cells((1,1,1),'Y'))
        self.assertEqual((56,5,14),coin_box_cells((.5,1,2)))
        for cell in ((0,1,1),(float('nan'),1,1),(1,1)):
            with self.assertRaises(ValueError):coin_box_cells(cell)

    def test_connected_hollow_space_and_closed_internal_floor(self):
        shape=(8,7,8); size=(3,2,3); start=(2,2,0); goal=(2,2,5)
        path=clearance_path(grid(shape),shape,size,start,goal)
        self.assertEqual(start,path[0]);self.assertEqual(goal,path[-1])
        floor=list(itertools.product(range(8),range(7),[4]))
        self.assertIsNone(clearance_path(grid(shape,floor),shape,size,start,goal))

    def test_unknown_and_slit_wider_than_one_voxel_are_blocked(self):
        shape=(7,7,4);size=(2,2,2);start=(0,0,0);goal=(5,5,2)
        wall=[(3,y,z) for y in range(7) for z in range(4) if y!=3]
        self.assertIsNone(clearance_path(grid(shape,wall),shape,size,start,goal))
        self.assertIsNone(clearance_path(grid(shape,unknown=[(x,y,2) for x in range(7) for y in range(7)]),shape,size,start,goal))

    def test_obstacle_detour_is_continuous(self):
        shape=(8,8,4);size=(2,2,2)
        wall=[(3,y,z) for y in range(6) for z in range(4)]
        path=clearance_path(grid(shape,wall),shape,size,(0,0,0),(6,0,0))
        self.assertIsNotNone(path)
        self.assertTrue(any(y>=6 for x,y,z in path))
        self.assertTrue(all(sum(abs(a-b) for a,b in zip(p,q))==1 for p,q in zip(path,path[1:])))

    def test_random_grids_match_independent_brute_force_oracle(self):
        rng=random.Random(420)
        shape=(6,5,4)
        for _ in range(300):
            size=tuple(rng.randint(1,3) for _ in range(3))
            bounds=tuple(n-s+1 for n,s in zip(shape,size))
            start=tuple(rng.randrange(n) for n in bounds); goal=tuple(rng.randrange(n) for n in bounds)
            data=bytearray(rng.choices([0,1,2],[.88,.09,.03],k=120))
            self.assertEqual(oracle(data,shape,size,start,goal),clearance_path(data,shape,size,start,goal) is not None)

    def test_invalid_inputs_and_limits_fail_closed(self):
        for args in [(bytes(8),(2,2,2),(3,1,1),(0,0,0),(0,0,0)),
                     (bytes(8),(2,2,2),(1,1,1),(0,0,0),(2,0,0)),
                     (bytes([0]*7+[9]),(2,2,2),(1,1,1),(0,0,0),(0,0,0)),
                     (b'',(1024,1024,2),(1,1,1),(0,0,0),(0,0,0)),
                     (bytes(8),(2,2,2),(True,1,1),(0,0,0),(0,0,0))]:
            with self.assertRaises(ValueError):clearance_path(*args)


class CoinVoxelization(unittest.TestCase):
    def test_closed_floor_blocks_a_coin_box_path(self):
        from r2_coin_geometry import rasterize_bead_envelopes
        shape=(12,12,12)
        # The generous AABB of each printed parallel strand blocks the full
        # cross-section; the 3D clearance query must not tunnel through it.
        lines=[((2,y,6),(10,y,6)) for y in range(2,11)]
        occ=rasterize_bead_envelopes(shape,(0,0,0),(1,1,1),lines,bead_width=1,layer_height=.5)
        self.assertIsNone(clearance_path(occ,shape,(3,3,3),(4,4,1),(4,4,8)))
        self.assertIsNotNone(clearance_path(bytes(len(occ)),shape,(3,3,3),(4,4,1),(4,4,8)))

    def test_diagonal_envelope_is_a_safe_superset_not_just_endpoints(self):
        from r2_coin_geometry import rasterize_bead_envelopes
        shape=(10,10,5)
        occ=rasterize_bead_envelopes(shape,(0,0,0),(1,1,1),[((2,2,2),(7,7,2))],bead_width=.4,layer_height=.2)
        # Full bounding box is conservatively blocked, including its corners.
        for x in range(1,8):
            for y in range(1,8): self.assertEqual(1,occ[(1*10+y)*10+x])
        self.assertEqual(0,occ[(1*10+9)*10+9])

    def test_exact_grid_boundary_touch_marks_both_neighbors(self):
        from r2_coin_geometry import rasterize_bead_envelopes
        shape=(8,8,6)
        occ=rasterize_bead_envelopes(shape,(0,0,0),(1,1,1),[((2.5,3,3),(5.5,3,3))],bead_width=1,layer_height=1)
        # Bead starts exactly at x=2; cells 1 and 2 touch the material.
        self.assertEqual(1,occ[(2*8+3)*8+1]);self.assertEqual(1,occ[(2*8+3)*8+2])

    def test_rejects_boundary_escape_and_invalid_dimensions(self):
        from r2_coin_geometry import rasterize_bead_envelopes
        for segs, width,height in [([((0,2,2),(1,2,2))],1,1),([((2,2,2),(2,2,2))],1,1),([((2,2,2),(3,2,2))],0,1)]:
            with self.assertRaises(ValueError):rasterize_bead_envelopes((8,8,8),(0,0,0),(1,1,1),segs,bead_width=width,layer_height=height)
        with self.assertRaises(ValueError):coin_box_cells((1e-320,1,1))

    def test_nominal_coin_in_slotted_enclosure_and_hidden_blocking_shelf(self):
        # 2 mm voxels, 80 x 80 mm chamber, roof and floor. The slot has a
        # conservative extra-voxel rim; the whole upright 2-euro box moves
        # through it. Roof access is represented by empty voxels above it.
        shape=(40,40,56);size=coin_box_cells((2,2,2));self.assertEqual((14,3,14),size)
        shell=[]
        for z in range(2,38):
            for i in range(2,38):
                shell.extend(((2,i,z),(37,i,z),(i,2,z),(i,37,z)))
        shell.extend((x,y,2) for x in range(2,38) for y in range(2,38))
        shell.extend((x,y,37) for x in range(2,38) for y in range(2,38)
                     if not (12<=x<=28 and 17<=y<=22))
        entry=(13,18,38);goal=(13,18,5)
        self.assertIsNotNone(clearance_path(grid(shape,shell),shape,size,entry,goal))
        # A solid inner shelf hidden well below the entry is a genuine block,
        # even though the slot and its immediate surface are still unchanged.
        shelf=[(x,y,20) for x in range(2,38) for y in range(2,38)]
        self.assertIsNone(clearance_path(grid(shape,shell+shelf),shape,size,entry,goal))

class CoinSurfaceSearch(unittest.TestCase):
    def test_high_patch_wins_over_taller_but_unsuitable_peak(self):
        from r2_coin_geometry import ranked_slot_surfaces
        nx,ny=20,12; h=[2.]* (nx*ny)
        for y in range(2,8):
            for x in range(10,18):h[y*nx+x]=10.
        h[0]=100. # tallest point alone does not make a usable slot
        result=ranked_slot_surfaces(h,(nx,ny),(4,2),rim_cells=1,max_height_span=1,limit=1)
        self.assertEqual(10.,result[0]['z_min'])
        x,y=result[0]['slot'];self.assertTrue(11<=x<=13 and 3<=y<=5)

    def test_central_void_and_disconnected_islands_never_qualify(self):
        from r2_coin_geometry import ranked_slot_surfaces
        nx,ny=8,6;h=[10.]*(nx*ny);h[3*nx+4]=None
        self.assertEqual([],ranked_slot_surfaces(h,(nx,ny),(6,4),rim_cells=1))
        islands=[10. if x in (0,1,6,7) else None for y in range(ny) for x in range(nx)]
        self.assertEqual([],ranked_slot_surfaces(islands,(nx,ny),(3,2),rim_cells=1))

    def test_curved_surface_bounded_variation_and_stable_ranking(self):
        from r2_coin_geometry import ranked_slot_surfaces
        nx,ny=7,5;h=[float(10-abs(x-3)) for y in range(ny) for x in range(nx)]
        self.assertEqual([],ranked_slot_surfaces(h,(nx,ny),(3,3),rim_cells=1,max_height_span=.5))
        result=ranked_slot_surfaces(h,(nx,ny),(3,3),rim_cells=1,max_height_span=2,limit=2)
        self.assertEqual((2,1),result[0]['slot']);self.assertEqual((8.,10.),(result[0]['z_min'],result[0]['z_max']))

    def test_invalid_data_and_resource_limit(self):
        from r2_coin_geometry import ranked_slot_surfaces
        for args in [([0.]*8,(3,3),(1,1)),([float('inf')]*9,(3,3),(1,1)),([0.]*9,(3,3),(5,1))]:
            with self.assertRaises(ValueError):ranked_slot_surfaces(*args)
        with self.assertRaisesRegex(ValueError,'work limit'):
            ranked_slot_surfaces([1.]*(110*110),(110,110),(50,50))


class CoinSlotSelection(unittest.TestCase):
    def test_highest_reachable_candidate_wins_not_highest_point(self):
        from r2_coin_geometry import highest_reachable_slot
        shape=(8,8,8); size=(2,2,2); goal=(3,3,0)
        candidates=[{'entry':(0,0,6),'surface_z':50},
                    {'entry':(3,3,4),'surface_z':40},
                    {'entry':(3,3,2),'surface_z':30}]
        # Highest is visibly obstructed. The lower candidate connects to the
        # storage room and must win over a still lower reachable candidate.
        result=highest_reachable_slot(grid(shape,[(0,0,7)]),shape,size,candidates,goal)
        self.assertEqual(40.,result['candidate']['surface_z'])
        self.assertEqual((3,3,4),result['path'][0]);self.assertEqual(goal,result['path'][-1])

    def test_fails_closed_on_missing_inputs_or_too_many_candidates(self):
        from r2_coin_geometry import highest_reachable_slot
        with self.assertRaises(ValueError):highest_reachable_slot(bytes(8),(2,2,2),(1,1,1),[{}],(0,0,0))
        with self.assertRaises(ValueError):highest_reachable_slot(bytes(8),(2,2,2),(1,1,1),[{'entry':(0,0,0),'surface_z':1}]*17,(0,0,0))
        self.assertIsNone(highest_reachable_slot(bytes([1]*8),(2,2,2),(1,1,1),[{'entry':(0,0,0),'surface_z':1}],(1,1,1)))

if __name__=='__main__':unittest.main()
