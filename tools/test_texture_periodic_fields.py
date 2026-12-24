"""The actual procedural fields close continuously, including one-sided limits."""
import math
import unittest
import r2_texture as texture

class TextureFields(unittest.TestCase):
    def test_all_procedural_patterns_wrap_on_both_axes(self):
        # Odd/even counts and single repeat exercise weave parity and wrapping.
        for k,n in ((7,5),(8,6),(1,1),(3,2)):
            fields=texture._build_patterns(k,n,91,None)
            for name,fn in fields.items():
                if name=='MAP':
                    continue  # image-backed mapping has its own placement semantics
                with self.subTest(pattern=name,k=k,n=n):
                    for v in (.02,.15,.31,.51,.71,.92):
                        values=(fn(1e-7,v),fn(1-1e-7,v),fn(v,1e-7),fn(v,1-1e-7))
                        self.assertTrue(all(math.isfinite(x) for x in values))
                        self.assertLess(abs(values[0]-values[1]),.005)
                        self.assertLess(abs(values[2]-values[3]),.005)

    def test_selected_cell_boundaries_have_no_step(self):
        fields=texture._build_patterns(7,5,91,None)
        for name in ('BASKET','SCALES','LAMINATE','CARBON','CHAINLINK','NETGRID','MOSAIC','SEAM_ZIP'):
            fn=fields[name]
            with self.subTest(pattern=name):
                for i in range(1,56):
                    for j in (1,7,13,19,23,31,37):
                        a=i/56;b=j/40
                        self.assertLess(abs(fn(a-1e-6,b)-fn(a+1e-6,b)),.02)
