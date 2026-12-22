import unittest
import tempfile
from pathlib import Path
from datetime import datetime,timedelta,timezone
import numpy as np
from orbital_analysis import State,MU_EARTH,EARTH_RADIUS
from dynamics import acceleration,propagate,specific_energy,angular_momentum,compare_states,write_comparison,J2_EARTH

T=datetime(2014,1,23,tzinfo=timezone.utc)
R=7000.
V=np.sqrt(MU_EARTH/R)
S=State(T,'GCRS',(R,0.,0.),(0.,V,0.))
I=State(T,'GCRS',(R,0.,0.),(0.,V*.7,V*np.sqrt(1-.7**2)))

class DynamicsTests(unittest.TestCase):
    def test_central_acceleration(self):
        np.testing.assert_allclose(acceleration((R,0,0)),(-MU_EARTH/R**2,0,0),rtol=1e-13)

    def test_j2_equatorial(self):
        expected=-MU_EARTH/R**2*(1+1.5*J2_EARTH*(EARTH_RADIUS/R)**2)
        np.testing.assert_allclose(acceleration((R,0,0),'j2'),(expected,0,0),rtol=1e-13)

    def test_j2_polar(self):
        expected=-MU_EARTH/R**2*(1-3*J2_EARTH*(EARTH_RADIUS/R)**2)
        np.testing.assert_allclose(acceleration((0,0,R),'j2'),(0,0,expected),rtol=1e-13)

    def test_potential_gradient(self):
        r=np.array([5500.,3000.,3200.]); h=.01
        for m in ('two_body','j2'):
            def u(p): return specific_energy(State(T,'GCRS',tuple(p),(0,0,0)),m)
            grad=np.array([(u(r+h*x)-u(r-h*x))/(2*h) for x in np.eye(3)])
            np.testing.assert_allclose(acceleration(r,m),-grad,rtol=1e-7,atol=1e-10)

    def test_analytic_circular(self):
        end=T+timedelta(hours=3)
        for s in propagate(S,end,step_s=120):
            theta=V/R*(s.time-T).total_seconds()
            np.testing.assert_allclose(s.position_km,(R*np.cos(theta),R*np.sin(theta),0),atol=1e-5,rtol=0)
            np.testing.assert_allclose(s.velocity_km_s,(-V*np.sin(theta),V*np.cos(theta),0),atol=1e-8,rtol=0)

    def test_two_body_energy_and_momentum(self):
        s=State(T,'GCRS',(R,0,0),(0,7.8,1.))
        e=specific_energy(s); h=angular_momentum(s)
        for p in propagate(s,T+timedelta(hours=6),step_s=120):
            self.assertLess(abs(specific_energy(p)-e)/abs(e),1e-8)
            self.assertLess(np.linalg.norm(angular_momentum(p)-h)/np.linalg.norm(h),1e-8)

    def test_j2_invariants(self):
        e=specific_energy(I,'j2'); h=angular_momentum(I)
        for p in propagate(I,T+timedelta(hours=6),'j2',120):
            self.assertLess(abs(specific_energy(p,'j2')-e)/abs(e),1e-8)
            self.assertLess(abs(angular_momentum(p)[2]-h[2])/np.linalg.norm(h),1e-8)

    def test_model_difference(self):
        end=T+timedelta(hours=2)
        a=propagate(I,end); b=propagate(I,end,'j2')
        d=compare_states(a,b)
        self.assertEqual(d[0][1:],(0.,0.)); self.assertGreater(d[-1][1],.01)

    def test_output_endpoints(self):
        end=T+timedelta(seconds=125)
        s=propagate(S,end,step_s=60)
        self.assertEqual([x.time for x in s],[T,T+timedelta(seconds=60),T+timedelta(seconds=120),end])

    def test_invalid_inputs(self):
        for s in (State(T,'ITRS',(R,0,0),(0,V,0)),State(T,'GCRS',(0,0,0),(0,V,0)),State(T,'GCRS',(np.nan,0,0),(0,V,0))):
            with self.assertRaises(ValueError): propagate(s,T+timedelta(seconds=60))
        for end in (T,T-timedelta(seconds=1),T+timedelta(hours=25)):
            with self.assertRaises(ValueError): propagate(S,end)
        with self.assertRaises(ValueError): propagate(S,T+timedelta(seconds=60),'bad')
        with self.assertRaises(ValueError): propagate(S,T+timedelta(seconds=60),rtol=0)
        with self.assertRaises(ValueError): acceleration((0,0,0))

    def test_surface_stop(self):
        s=State(T,'GCRS',(EARTH_RADIUS+20,0,0),(-1,0,0))
        with self.assertRaisesRegex(RuntimeError,'intersects'): propagate(s,T+timedelta(minutes=5))

    def test_mismatch_and_csv(self):
        with self.assertRaises(ValueError): compare_states([S],[])
        with self.assertRaises(ValueError): compare_states([S],[State(T+timedelta(seconds=1),'GCRS',S.position_km,S.velocity_km_s)])
        with tempfile.TemporaryDirectory() as d:
            path=write_comparison({'sgp4':[S],'two_body':[S],'j2':[S]},Path(d)/'a.csv')
            self.assertEqual(len(path.read_text().splitlines()),2)
            self.assertIn('j2_position_diff_km',path.read_text())

if __name__=='__main__': unittest.main()
