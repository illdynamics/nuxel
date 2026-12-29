#!/usr/bin/env python3
"""M23 physical runner — dry-run by default and never auto-detects a phone.

An explicitly provisioned operator invokes --run-device against a named test
service/command environment.  This source does not SSH/ADB/Heimdall/TWRP or
deploy anything; it emits a checklist and validates opt-in artifacts.  `--mock`
proves counters/cleanup only and is always labelled synthetic.
"""
from __future__ import annotations
import argparse, hashlib, json, pathlib, time

PLAN = [
    ('front_front_switches', 50, 'alternate front_main <-> front_aux; require verified frame after each direction'),
    ('front_rear_switches', 50, 'front_aux <-> each rear_main/rear_wide/rear_tele in both directions'),
    ('preview_cycles', 20, 'verified first frame then clean release, no retained owner'),
    ('genuine_aux_photos', 20, 'fresh physical samples, count pixel identity rather than retries'),
    ('front_wide_recording', 1, 'single continuous >=600 s; 4HA-A00 native ~24 fps, natural microphone, no concatenation'),
]
MIN_REC_SECONDS = 600

def status_rows(records, mode='dry_run'):
    out=[]; by={}
    for rec in records: by.setdefault(rec.get('kind'), []).append(rec)
    # Strict uniqueness: reject wrong sensor IDs, duplicate same sensor/frame
    # hashes and any incomplete switch direction.  A genuine run fails closed.
    for kind, required, requirement in PLAN:
        rows=by.get(kind, [])
        if mode=='dry_run':
            out.append({'gate':kind, 'status':'DRY_RUN', 'required':required, 'planned':len(rows),
                        'requirement':requirement}); continue
        if mode=='mock':
            out.append({'gate':kind, 'status':'MOCK_ONLY', 'required':required, 'planned':len(rows),
                        'requirement':requirement}); continue
        bad=[r for r in rows if r.get('synthetic') or r.get('sensor') not in ('s5k3j1','s5k4ha','s5k2l4','s5k3p9','s5k3m3')]
        complete=not bad and bool(rows) and all(r.get('verified') and r.get('cleanup') for r in rows)
        complete &= len({r.get('plan_id') for r in rows}) == len(rows)
        if kind=='front_front_switches':
            complete &= sum(r.get('from')=='front_main' and r.get('to')=='front_aux' for r in rows) >= required//2
            complete &= sum(r.get('from')=='front_aux' and r.get('to')=='front_main' for r in rows) >= required//2
        elif kind=='front_rear_switches':
            for rear in ('rear_main','rear_wide','rear_tele'):
                complete &= sum(r.get('from')=='front_aux' and r.get('to')==rear for r in rows) >= required//10
                complete &= sum(r.get('from')==rear and r.get('to')=='front_aux' for r in rows) >= required//10
        elif kind=='genuine_aux_photos':
            unique={r.get('sha256') for r in rows if r.get('sensor')=='s5k4ha'}
            complete &= len(unique)==len(rows) and len(rows)==required
        elif kind=='front_wide_recording':
            r=rows[0] if rows else {}
            complete &= (len(rows)==1 and r.get('duration_s',0)>=MIN_REC_SECONDS and
                         r.get('single_continuous') is True and r.get('natural_audio') is True and
                         r.get('concatenated') is False and r.get('sensor')=='s5k4ha' and
                         r.get('mode_id')=='4HA-A00' and r.get('role')=='front_aux')
        elif kind=='genuine_aux_photos':
            complete &= all(isinstance(r.get('sha256'),str) and len(r['sha256'])==64 for r in rows)
        out.append({'gate':kind,'status':'PASS' if complete and len(rows)>=required else 'INCOMPLETE',
                    'required':required,'records':len(rows),'requirement':requirement})
    return out

def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--records', type=pathlib.Path)
    ap.add_argument('--out', type=pathlib.Path)
    ap.add_argument('--mock', action='store_true', help='explicit synthetic counter-validation mode')
    ap.add_argument('--run-device', action='store_true', help='opt in to an externally provisioned handset executor (not implemented here)')
    ap.add_argument('--acknowledge-physical-test', action='store_true')
    args=ap.parse_args(argv)
    if args.run_device and not args.acknowledge_physical_test:
        ap.error('--run-device requires --acknowledge-physical-test; dry-run remains default')
    if args.run_device:
        # Isolation: no auto discovery or deployment code may be added here.
        ap.error('no embedded handset executor: run the checked handover commands explicitly')
    recs=[]
    if args.records:
        recs=json.loads(args.records.read_text())
        if not isinstance(recs,list): ap.error('records must be a JSON list')
    mode='mock' if args.mock else 'dry_run'
    if mode=='mock':
        recs=[{'kind':k,'plan_id':i,'synthetic':True,'verified':True,'cleanup':True}
              for k,n,_ in PLAN for i in range(n)]
    result={'mode':mode,'synthetic':mode=='mock','device_records_used_for_acceptance':False if mode!='physical' else True,
            'handset_accesses':0,'physical_tests_run':0,'gates':status_rows(recs,mode),
            'exclusive_use_required':True,'scene': 'printed asymmetric target at marked handset position; fixed exposure tolerance; natural ambient microphone',
            'recording':'single continuous >=600s; no concatenation; assertion rejects mock or stale frames'}
    text=json.dumps(result,indent=2)+'\n'
    if args.out: args.out.write_text(text)
    print(text,end='')

if __name__=='__main__': main()
