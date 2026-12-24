"""Conditional cavity topology checks on synthetic, caller-certified grids only."""
import unittest
from r2_coin_geometry import assess_model_cavity


class CavityModel(unittest.TestCase):
    shape=(9,9,9)
    size=(2,2,2)
    entry=(3,3,7)
    goal=(3,3,2)
    portal=[(x,y,7) for x in (3,4) for y in (3,4)]

    @staticmethod
    def index(x,y,z):return (z*9+y)*9+x

    def shell(self):
        data=bytearray(9**3)
        for z in range(1,8):
            for y in range(1,8):
                for x in range(1,8):
                    if x in (1,7) or y in (1,7) or z in (1,7):
                        data[self.index(x,y,z)]=1
        for p in self.portal:data[self.index(*p)]=0
        return data

    def assess(self,data,**changes):
        args=dict(shape=self.shape,footprint=self.size,entry=self.entry,
                  goal=self.goal,portal=self.portal)
        args.update(changes)
        return assess_model_cavity(data,**args)

    def test_slot_reachable_and_air_enclosed_only_in_the_supplied_model(self):
        data=self.shell();before=data[:]
        result=self.assess(data)
        self.assertEqual('model_enclosed',result['status'])
        self.assertEqual(125,result['cells'])
        self.assertEqual(before,data)

    def test_side_leak_and_unknown_boundary_do_not_claim_enclosure(self):
        data=self.shell();data[self.index(1,4,4)]=0
        self.assertEqual('model_open',self.assess(data)['status'])
        data[self.index(1,4,4)]=2
        self.assertEqual('unknown',self.assess(data)['status'])

    def test_multiple_side_gaps_and_unknowns_preserve_status_precedence(self):
        import random
        rng=random.Random(422)
        sides=[(1,y,z) for y in range(2,7) for z in range(2,7)]
        for _ in range(100):
            data=self.shell(); chosen=rng.sample(sides,rng.randrange(7))
            values=[rng.choice((0,2)) for _ in chosen]
            for point,value in zip(chosen,values):data[self.index(*point)]=value
            expected='model_open' if 0 in values else 'unknown' if 2 in values else 'model_enclosed'
            self.assertEqual(expected,self.assess(data)['status'])

    def test_model_snapshot_is_not_changed_by_caller_during_search(self):
        from unittest.mock import patch
        import r2_coin_geometry as geom
        data=self.shell();real=geom.clearance_path
        def changed(snapshot,*args,**kwargs):
            data[self.index(1,4,4)]=0
            return real(snapshot,*args,**kwargs)
        with patch.object(geom,'clearance_path',side_effect=changed):
            self.assertEqual('model_enclosed',self.assess(data)['status'])
        self.assertEqual('model_open',self.assess(data)['status'])

    def test_internal_floor_blocks_fixed_coin_box(self):
        data=self.shell()
        for y in range(2,7):
            for x in range(2,7):data[self.index(x,y,4)]=1
        self.assertEqual('no_model_path',self.assess(data)['status'])

    def test_portal_must_be_crossed_and_goal_not_in_seal(self):
        data=self.shell()
        self.assertEqual('portal_mismatch',self.assess(data,portal=[(0,0,0)])['status'])
        self.assertEqual('portal_mismatch',self.assess(data,goal=(3,3,6))['status'])

    def test_rejects_invalid_inputs_and_bounded_generator(self):
        data=self.shell()
        for changes in (dict(portal=[]),dict(portal=[(3,3,7),(3,3,7)]),
                        dict(portal=[(1,1,1)]),dict(portal=[(20,0,0)]),
                        dict(portal=[(0,0,0),(1,1,1)]),
                        dict(entry=(3,3,5)),dict(footprint=(True,1,1)),
                        dict(shape=(1000,1000,1000))):
            with self.subTest(changes=changes),self.assertRaises(ValueError):
                self.assess(data,**changes)
        with self.assertRaises(ValueError):self.assess(data,portal=((0,0,0) for _ in range(10000)))
        data[0]=3
        with self.assertRaises(ValueError):self.assess(data)


if __name__=='__main__':unittest.main()
