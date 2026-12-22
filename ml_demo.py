"""Offline ML experiment on fictional historical coverage, without model serialization."""
import argparse
from pathlib import Path
from time import perf_counter
from ml_engine import generate, write_dataset, read_dataset, evaluate, write_evaluation


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mode',choices=('smoke','full'),default='smoke')
    p.add_argument('--reuse',action='store_true',help='Read and verify previously generated CSV instead of simulating again.')
    args=p.parse_args()
    groups=12 if args.mode=='smoke' else 100
    out=Path('output')/'ml'/args.mode
    path=out/'dataset.csv'
    if not args.reuse:
        t=perf_counter()
        def progress(i,n):
            if i%30==0 or i==n: print(f'Simulated {i}/{n}',flush=True)
        samples=generate(groups,progress=progress)
        write_dataset(path,samples)
        print(f'Dataset generation: {perf_counter()-t:.3f} s')
    samples,meta=read_dataset(path)
    if len(samples)!=groups*3: raise ValueError('Unexpected dataset size for mode.')
    report,rows=evaluate(samples)
    report['dataset_sha256']=meta['sha256']
    write_evaluation(out,report,rows)
    if args.mode=='full':
        from ml_predict import fit_model
        fit_model(path,out/'forest.json')
        print('Saved experimental forest (numeric JSON, verified dataset).')
    print('ASTRAVIS v0.9 | Experimental simulated geometric coverage')
    print(f"Rows: {report['rows']} | Train: {report['train_rows']} | Test: {report['test_rows']}")
    print(f"Groups: {len(report['train_groups'])} train / {len(report['test_groups'])} test; no overlap")
    for name,m in report['models'].items():
        r2='undefined' if m['r2'] is None else f"{m['r2']:.4f}"
        print(f"{name}: MAE {m['mae_pp']:.4f} pp | RMSE {m['rmse_pp']:.4f} pp | R2 {r2} | batch inference {m['inference_batch_s']:.6f} s")
    print('Status:',report['status'])
    print('Reports:',out,'| Not real coverage or communication availability.')

if __name__=='__main__': main()
