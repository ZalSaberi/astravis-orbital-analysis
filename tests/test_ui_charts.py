import csv,json,tempfile,unittest
from pathlib import Path
from xml.etree import ElementTree as ET
from ui.charts import views,bars,xy

class ChartTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.root=Path(self.tmp.name)
    def write(self,name,data):
        p=self.root/'output'/name; p.parent.mkdir(parents=True,exist_ok=True)
        if name.endswith('.json'): p.write_text(json.dumps(data),encoding='utf8')
        else:
            with p.open('w',newline='',encoding='utf8') as f:
                w=csv.DictWriter(f,fieldnames=list(data[0])); w.writeheader(); w.writerows(data)
    def charts(self,key,v):
        result=dict(views(key,v,self.root));
        for svg in result.values(): ET.fromstring(svg)
        return result
    def test_missing(self): self.assertEqual(self.charts('ml',{'mode':'full'}),{})
    def test_ml_metrics(self):
        self.write('ml/full/metrics.json',{'models':{'mean':{'mae_pp':11.361,'rmse_pp':13.87},'random_forest':{'mae_pp':6.237,'rmse_pp':7.619}},'rf_feature_importance':{'mask_deg':.34}})
        r=self.charts('ml',{'mode':'full'}); self.assertEqual(len(r),3); self.assertIn('6.24 pp',r['Model MAE']); self.assertIn('34.00 %',r['Feature importance'])
        self.assertEqual(self.charts('ml',{'mode':'smoke'}),{})
    def test_ml_predictions(self):
        self.write('ml/full/predictions.csv',[{'simulated_coverage_percent':30,'random_forest_prediction_percent':35,'rf_error_pp':5},{'simulated_coverage_percent':40,'random_forest_prediction_percent':37,'rf_error_pp':-3}]); r=self.charts('ml',{'mode':'full'}); self.assertIn('Predicted vs simulated',r); self.assertIn('Residuals',r)
    def test_passes(self):
        a='2014-01-23T00:00:00+00:00'; b='2014-01-23T01:00:00+00:00'; self.write('batch_1_1d.json',{'start_utc':a,'end_utc':b,'satellite_ids':[90001],'pass_count':1,'coverage_percent':5,'data_kind':'synthetic','seconds':[.4]}); self.write('batch_1_1d_passes.csv',[{'catalog_id':90001,'start_utc':a,'end_utc':b,'peak_elevation_deg':12}]); r=self.charts('passes',{'count':1,'days':1}); self.assertEqual(len(r),3); self.assertIn('5.00% coverage',r['Access timeline'])
    def test_region(self):
        self.write('coverage_report.json',{'weighted_mean_percent':25,'all_samples_percent':20}); self.write('coverage_region.csv',[{'latitude_deg':40,'longitude_deg':-80,'coverage_percent':25}]); self.write('coverage_sites.csv',[{'name':'Reference A','coverage_percent':25}]); self.write('coverage_timeline.csv',[{'start_utc':'2014-01-23T00:00:00+00:00','end_utc':'2014-01-23T01:00:00+00:00','visible_count':1}]); r=self.charts('coverage',{}); self.assertEqual(len(r),3); self.assertIn('25.0%',r['Regional heatmap'])
    def test_orbit(self):
        self.write('historical_ground_track.csv',[{'latitude_deg':2,'longitude_deg':179,'height_wgs84_km':400},{'latitude_deg':3,'longitude_deg':-179,'height_wgs84_km':401}]); r=self.charts('orbit',{}); self.assertEqual(len(r),2); self.assertIn('M',r['Ground track'])
    def test_dynamics(self):
        self.write('dynamics_comparison.csv',[{'time_utc':'2014-01-23T00:00:00+00:00','two_body_position_diff_km':0,'j2_position_diff_km':0,'two_body_velocity_diff_km_s':0,'j2_velocity_diff_km_s':0},{'time_utc':'2014-01-23T01:00:00+00:00','two_body_position_diff_km':10,'j2_position_diff_km':2,'two_body_velocity_diff_km_s':.1,'j2_velocity_diff_km_s':.02}]); self.assertEqual(set(self.charts('dynamics',{})),{'Position difference','Velocity difference','J2 detail','Log position difference'})
    def test_sensitivity(self):
        self.write('sensitivity_all_24h.csv',[{'case':'base','coverage_percent':10,'delta_coverage_pp':0},{'case':'other','coverage_percent':5,'delta_coverage_pp':-5}]); r=self.charts('sensitivity',{'factor':'all','hours':'24'}); self.assertIn('-5.00 pp',r['Coverage change'])
    def test_validation(self):
        self.write('validation/self_check_report.json',{'aos':{'max_abs_s':2},'los':{'max_abs_s':3}}); self.assertIn('NOT external validation',self.charts('validation',{})['Self-check errors'])
    def test_light_and_escaping(self):
        svg=bars('A & B','<test>',[('A&B',3)],light=True); ET.fromstring(svg); self.assertIn('#F9F8FF',svg); self.assertIn('A&amp;B',svg)
    def test_invalid_nonfinite(self):
        self.write('ml/full/metrics.json',{'models':{'mean':{'mae_pp':'nan'}}}); self.assertEqual(self.charts('ml',{'mode':'full'}),{})
