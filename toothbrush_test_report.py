"""Real-IAD toothbrush Faster R-CNN: saved-weights TEST evaluation and HTML report.

Run from your existing project directory (WSL Ubuntu):
    uv run --locked python toothbrush_test_report.py

Default locations:
    DATA_ROOT: $REALIAD_ROOT or the WSL Real-IAD folder defined below
    weights: outputs/toothbrush_frcnn/toothbrush_fasterrcnn_weights.pt
    manifest: outputs/toothbrush_frcnn/toothbrush_manifest.json
    threshold: outputs/toothbrush_frcnn/inference_config.json
    report: outputs/toothbrush_frcnn/test_report/

No training occurs. If the original manifest is missing, reconstructs splits using
THE SAME algorithm and seed as the original toothbrush_faster_rcnn.py, but warns
that a regenerated split is only reliable if the underlying dataset is unchanged.

Dependencies: torch, torchvision, pillow, numpy, opencv-python (opencv only needed
when manifest is missing). No pandas, pycocotools, or reportlab required.
"""
from __future__ import annotations

import argparse
import csv
import html
import json
import os
import random
import re
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
import torch
from torch.utils.data import Dataset, DataLoader
from torchvision.models.detection import fasterrcnn_resnet50_fpn
from torchvision.models.detection.faster_rcnn import FastRCNNPredictor
from torchvision.transforms.functional import to_tensor


DEFAULT_ROOT = Path('/mnt/c/Users/user1/Desktop/project/제조 5시점 프로젝트/data')
DEFAULT_EXP = Path('outputs/toothbrush_frcnn')
IOU_THRESHOLDS = [round(0.50 + 0.05 * i, 2) for i in range(10)]


def get_args():
    p = argparse.ArgumentParser(description='Saved toothbrush Faster R-CNN TEST evaluation (no training)')
    p.add_argument('--data-root', type=Path, default=Path(os.environ.get('REALIAD_ROOT', DEFAULT_ROOT)))
    p.add_argument('--experiment-dir', type=Path, default=DEFAULT_EXP)
    p.add_argument('--weights', type=Path, default=None, help='Path to .pt state_dict (optional)')
    p.add_argument('--batch-size', type=int, default=1, help='Evaluation images per batch (default: 1)')
    p.add_argument('--device', choices=['auto','cuda','cpu'], default='auto')
    p.add_argument('--seed', type=int, default=42, help='Used only if original manifest is missing')
    p.add_argument('--test-limit-groups', type=int, default=0, help='DEBUG ONLY: evaluate at most N five-view sets; 0=entire test')
    p.add_argument('--skip-ap', action='store_true', help='Skip custom AP50/AP50-95 metrics for faster reporting')
    return p.parse_args()


def to_manifest_group(filename):
    stem = Path(filename).stem
    match = re.search(r'_C([1-5])_', stem)
    if match is None:
        raise ValueError(f'No C1-C5 identifier in filename: {filename}')
    return re.sub(r'_C[1-5]_', '_', stem, count=1), f'C{match.group(1)}'


def extract_boxes(mask_path):
    # Matches original training code precisely: grayscale mask>0, 8-connectivity.
    import cv2
    with Image.open(mask_path) as m:
        b = np.ascontiguousarray((np.asarray(m.convert('L')) > 0).astype(np.uint8))
    n, _, stats, _ = cv2.connectedComponentsWithStats(b, connectivity=8)
    return [[float(x), float(y), float(x + w), float(y + h)]
            for x, y, w, h, area in stats[1:] if area > 0 and w > 0 and h > 0]


def reconstruct_manifest(root, manifest_path, seed):
    print('[WARNING] Original toothbrush_manifest.json is missing.')
    print('[WARNING] Recreating the original seed-based split. Ensure dataset and seed are unchanged.')
    folder = root / 'toothbrush'
    if not folder.is_dir():
        raise FileNotFoundError(f'Cannot locate toothbrush folder: {folder}')
    rows = []
    for status in ('OK','NG'):
        base = folder / status
        paths = sorted(p for p in base.rglob('*') if p.is_file() and p.suffix.lower() in {'.jpg','.jpeg'}) if base.is_dir() else []
        if not paths:
            raise FileNotFoundError(f'No image JPG files: {base}')
        for ix, path in enumerate(paths, 1):
            key, view = to_manifest_group(path.name)
            mask = path.with_suffix('.png')
            has_mask = status == 'NG' and mask.is_file()
            boxes = extract_boxes(mask) if has_mask else ([] if status == 'OK' else None)
            rows.append({'image':path.relative_to(root).as_posix(),
                         'mask':mask.relative_to(root).as_posix() if has_mask else None,
                         'status':status, 'sample_id':path.parent.name,
                         'group_key':key, 'view':view, 'boxes':boxes})
            if ix % 1000 == 0:
                print(f'  {status}: processed {ix}/{len(paths)} images')
    ids = sorted({r['sample_id'] for r in rows})
    if len(ids) < 6:
        raise ValueError('Not enough sample_id values for deterministic splitting')
    rng = random.Random(seed); rng.shuffle(ids)
    n_test, n_val = max(1, round(len(ids) * .15)), max(1, round(len(ids) * .15))
    test_set, val_set = set(ids[:n_test]), set(ids[n_test:n_test + n_val])
    for r in rows:
        r['split'] = 'test' if r['sample_id'] in test_set else 'val' if r['sample_id'] in val_set else 'train'
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps({'data_root_hint':str(root),'seed':seed,'rows':rows},ensure_ascii=False,indent=2),encoding='utf-8')
    print('Regenerated manifest:', manifest_path)
    return rows, 'regenerated (verify original split)'


def load_rows(root, manifest_path, seed):
    if manifest_path.is_file():
        payload = json.loads(manifest_path.read_text(encoding='utf-8'))
        print('Using ORIGINAL split:', manifest_path)
        return payload['rows'], 'original manifest'
    return reconstruct_manifest(root, manifest_path, seed)


def check_data(root, rows):
    if not root.is_dir():
        raise FileNotFoundError(f'Original Real-IAD data directory not found: {root}')
    for r in rows[:50]:
        if not (root / r['image']).is_file():
            raise FileNotFoundError(f'Missing image: {root / r["image"]}')
    test = [r for r in rows if r['split'] == 'test']
    val = [r for r in rows if r['split'] == 'val']
    if not test or not val:
        raise ValueError('Manifest has no test or val rows')
    for subset, name in ((test,'test'),(val,'val')):
        groups = defaultdict(set)
        for r in subset:
            groups[(r['status'],r['group_key'])].add(r['view'])
        incomplete = [k for k, views in groups.items() if views != {'C1','C2','C3','C4','C5'}]
        if incomplete:
            raise ValueError(f'{name} has {len(incomplete)} incomplete five-view groups; example={incomplete[:2]}')
    ids_by_split = defaultdict(set)
    for r in rows:
        ids_by_split[r['split']].add(r['sample_id'])
    for a,b in (('train','val'),('train','test'),('val','test')):
        if ids_by_split[a] & ids_by_split[b]:
            raise ValueError(f'SAMPLE-ID LEAKAGE between {a} and {b}')
    print('Dataset split OK. TEST:',len(test),'images;',len({(r['status'],r['group_key']) for r in test}),'five-view sets')
    print('TEST statuses:', dict(Counter(r['status'] for r in test)))
    print('TEST no-mask NG views:', sum(r['status']=='NG' and not r['boxes'] for r in test))
    return val, test


def select_group_limit(rows, limit, seed=42):
    if limit <= 0: return rows
    available = {'OK':[], 'NG':[]}
    seen = set()
    for r in rows:
        k=(r['status'],r['group_key'])
        if k not in seen:
            available[r['status']].append(k); seen.add(k)
    rng=random.Random(seed)
    for vals in available.values(): rng.shuffle(vals)
    n_ng = min(len(available['NG']), limit // 2)
    n_ok = min(len(available['OK']), limit - n_ng)
    selected=set(available['NG'][:n_ng]+available['OK'][:n_ok])
    return [r for r in rows if (r['status'],r['group_key']) in selected]


class ImageOnlyDataset(Dataset):
    def __init__(self, rows, root): self.rows,self.root=rows,root
    def __len__(self): return len(self.rows)
    def __getitem__(self,i):
        with Image.open(self.root / self.rows[i]['image']) as im:
            img=to_tensor(im.convert('RGB'))
        return img,i


def collate(items): return list(zip(*items))


def make_model():
    model = fasterrcnn_resnet50_fpn(weights=None, weights_backbone=None, min_size=800, max_size=1333)
    feat=model.roi_heads.box_predictor.cls_score.in_features
    model.roi_heads.box_predictor = FastRCNNPredictor(feat, 2)
    return model


def find_weights(arg_path, experiment):
    choices = ([arg_path] if arg_path else [experiment/'toothbrush_fasterrcnn_weights.pt',Path('toothbrush_fasterrcnn_weights.pt')])
    for path in choices:
        if path is not None and path.is_file(): return path.resolve()
    raise FileNotFoundError('Cannot find toothbrush_fasterrcnn_weights.pt. Use --weights /path/to/file.pt')


def load_model(path, device):
    print('Loading model weights:', path)
    raw = torch.load(path, map_location='cpu', weights_only=True)
    if isinstance(raw,dict) and 'model_state_dict' in raw:
        raw=raw['model_state_dict']
    if not isinstance(raw,dict) or 'roi_heads.box_predictor.cls_score.weight' not in raw:
        raise ValueError('Weights are not a compatible Faster R-CNN state_dict')
    classes=int(raw['roi_heads.box_predictor.cls_score.weight'].shape[0])
    if classes != 2:
        raise ValueError(f'This evaluator expects 2 classes (background+defect), found {classes}')
    model=make_model()
    model.load_state_dict(raw,strict=True)
    model.to(device).eval()
    print('Model loaded successfully: background=0, defect=1; device=',device)
    return model


def predict_rows(model, rows, root, device, batch_size, name):
    loader=DataLoader(ImageOnlyDataset(rows,root), batch_size=batch_size, shuffle=False,
                      num_workers=0, collate_fn=collate)
    results=[None]*len(rows)
    with torch.inference_mode():
        for batch_no,(images,indices) in enumerate(loader,1):
            inputs=[im.to(device) for im in images]
            batch_outputs=model(inputs)
            for idx,out in zip(indices,batch_outputs):
                results[idx]={
                    'boxes':out['boxes'].detach().cpu().tolist(),
                    'scores':out['scores'].detach().cpu().tolist(),
                }
            count=min(batch_no*batch_size,len(rows))
            if batch_no==1 or batch_no%50==0 or count==len(rows):
                print(f'{name}: {count}/{len(rows)} images evaluated',flush=True)
    return results


def build_groups(rows, predictions):
    result={}
    for r,p in zip(rows,predictions):
        key=(r['status'],r['group_key'])
        if key not in result:
            match=re.search(r'_NG_([A-Z]{2})_',r['group_key']+'_')
            result[key]={'status':r['status'], 'true':int(r['status']=='NG'),
                         'group_key':r['group_key'], 'sample_id':r['sample_id'],
                         'defect_code':match.group(1) if match else '',
                         'score':0.0,'views':{}}
        v=max(p['scores'],default=0.0)
        result[key]['views'][r['view']]=v
        result[key]['score']=max(result[key]['score'],v)
    for g in result.values():
        if set(g['views'])!={'C1','C2','C3','C4','C5'}:
            raise ValueError('Incomplete five-view group: '+g['group_key'])
    return result


def class_metrics(groups, threshold):
    tp=fp=fn=tn=0
    for g in groups.values():
        yhat=int(g['score']>=threshold)
        if g['true'] and yhat: tp+=1
        elif not g['true'] and yhat: fp+=1
        elif g['true'] and not yhat: fn+=1
        else: tn+=1
    precision=tp/(tp+fp) if tp+fp else 0.0
    recall=tp/(tp+fn) if tp+fn else 0.0
    specificity=tn/(tn+fp) if tn+fp else 0.0
    return {'TP':tp,'FP':fp,'FN':fn,'TN':tn,
            'precision':precision,'recall':recall,
            'F1':2*precision*recall/(precision+recall) if precision+recall else 0.0,
            'accuracy':(tp+tn)/(tp+fp+fn+tn) if tp+fp+fn+tn else 0.0,
            'specificity':specificity,'OK_false_positive_rate':fp/(fp+tn) if fp+tn else 0.0,
            'OK_groups':fp+tn,'NG_groups':tp+fn}


def select_threshold(groups):
    thresholds=[round(t*0.05,2) for t in range(2,20)]
    return max(thresholds,key=lambda t:(class_metrics(groups,t)['F1'],-class_metrics(groups,t)['OK_false_positive_rate']))


def get_threshold(exp, model, rows, root, device, batch_size):
    cfg_path=exp/'inference_config.json'
    if cfg_path.is_file():
        cfg=json.loads(cfg_path.read_text(encoding='utf-8'))
        thresh=float(cfg['threshold'])
        print(f'Using ORIGINAL validation threshold from {cfg_path}: {thresh:.2f}')
        return thresh,'original inference_config.json',None
    print('[INFO] Original inference_config.json missing. Tuning threshold on VALIDATION only.')
    predictions=predict_rows(model,rows,root,device,batch_size,'VALIDATION')
    groups=build_groups(rows,predictions)
    t=select_threshold(groups)
    vm=class_metrics(groups,t)
    config={'threshold':t,'num_classes':2,'label_map':{'1':'defect'},'source':'recomputed from VALIDATION'}
    cfg_path.parent.mkdir(parents=True,exist_ok=True)
    cfg_path.write_text(json.dumps(config,indent=2,ensure_ascii=False),encoding='utf-8')
    print(f'Selected threshold={t:.2f}; validation F1={vm["F1"]:.4f}')
    return t,'recomputed validation',vm


def box_iou(box1,box2):
    xa,ya=max(box1[0],box2[0]),max(box1[1],box2[1])
    xb,yb=min(box1[2],box2[2]),min(box1[3],box2[3])
    inter=max(0.,xb-xa)*max(0.,yb-ya)
    aa=max(0.,box1[2]-box1[0])*max(0.,box1[3]-box1[1])
    bb=max(0.,box2[2]-box2[0])*max(0.,box2[3]-box2[1])
    return inter/(aa+bb-inter) if (aa+bb-inter)>0 else 0.0


def eval_bbox_at_threshold(rows,predictions,conf_thresh,iou_thresh=0.5):
    tp=fp=fn=skipped=0
    for r,p in zip(rows,predictions):
        # Missing / empty NG masks do not prove no defect in this view.
        if r['status']=='NG' and not r['boxes']:
            skipped+=1
            continue
        gt=r['boxes'] or []
        used=set()
        dets=sorted(((b,s) for b,s in zip(p['boxes'],p['scores']) if s>=conf_thresh),key=lambda x:-x[1])
        for b,_ in dets:
            best_iou,best_j=-1.,-1
            for j,g in enumerate(gt):
                if j in used: continue
                v=box_iou(b,g)
                if v>best_iou: best_iou,best_j=v,j
            if best_j>=0 and best_iou>=iou_thresh:
                tp+=1; used.add(best_j)
            else: fp+=1
        fn+=len(gt)-len(used)
    return {'IoU_threshold':iou_thresh,'confidence_threshold':conf_thresh,
            'bbox_TP':tp,'bbox_FP':fp,'bbox_FN':fn,
            'bbox_precision':tp/(tp+fp) if tp+fp else 0.0,
            'bbox_recall':tp/(tp+fn) if tp+fn else 0.0,
            'NG_views_excluded_missing_or_empty_mask':skipped}


def custom_ap_at_iou(rows,predictions,iou_threshold):
    """Single-class 101-point interpolated AP. Not the full COCO evaluation protocol."""
    gt_by_image={}
    dets=[]
    total_gt=0
    for i,(r,p) in enumerate(zip(rows,predictions)):
        if r['status']=='NG' and not r['boxes']:
            continue   # no trustworthy box truth
        gt=r['boxes'] or []
        gt_by_image[i]=gt
        total_gt+=len(gt)
        dets.extend((float(s),i,b) for b,s in zip(p['boxes'],p['scores']))
    if total_gt==0: return None
    dets.sort(key=lambda x:-x[0])
    matched=defaultdict(set)
    tp=0;fp=0
    recalls=[];precisions=[]
    for score,i,box in dets:
        best,best_j=-1.,-1
        for j,g in enumerate(gt_by_image[i]):
            if j in matched[i]:continue
            iou=box_iou(box,g)
            if iou>best:best,best_j=iou,j
        if best_j>=0 and best>=iou_threshold:
            matched[i].add(best_j);tp+=1
        else:fp+=1
        recalls.append(tp/total_gt)
        precisions.append(tp/(tp+fp))
    if not recalls:return 0.0
    # COCO-style 101 point interpolation (not maxDets/area-range/ignore-crowd semantics).
    return float(np.mean([max((pr for rc,pr in zip(recalls,precisions) if rc>=target),default=0.0)
                          for target in np.linspace(0,1,101)]))


def write_csv(path,rows,fieldnames):
    with path.open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=fieldnames,extrasaction='ignore')
        w.writeheader();w.writerows(rows)


def example_grid(root,records,predictions,threshold,out):
    # Up to four different test images, preferring available positives and negatives.
    categories={'NG_hit':[], 'NG_missed':[], 'OK_false_alarm':[], 'OK_clean':[]}
    for i,(r,p) in enumerate(zip(records,predictions)):
        score=max(p['scores'],default=0.0)
        if r['status']=='NG' and r['boxes']:
            categories['NG_hit' if score>=threshold else 'NG_missed'].append((score,i))
        elif r['status']=='OK':
            categories['OK_false_alarm' if score>=threshold else 'OK_clean'].append((score,i))
    selected=[]
    for key in categories:
        if categories[key]:
            # highest score for hit / FP; lowest score for clean / miss
            cat=sorted(categories[key],reverse=key in ('NG_hit','OK_false_alarm'))
            selected.append((key,cat[0][1]))
    if not selected:return None
    W,H=530,565
    sheet=Image.new('RGB',(W*2,H*2),'white')
    d=ImageDraw.Draw(sheet)
    for cell,(title,i) in enumerate(selected[:4]):
        xoff=(cell%2)*W; yoff=(cell//2)*H
        r,p=records[i],predictions[i]
        with Image.open(root/r['image']) as im:
            source=im.convert('RGB')
        width,height=source.size
        view=source.resize((510,510))
        vd=ImageDraw.Draw(view)
        for b in (r['boxes'] or []):
            x1,y1,x2,y2=b
            vd.rectangle((x1*510/width,y1*510/height,x2*510/width,y2*510/height),outline='#25C18B',width=3)
        for b,s in zip(p['boxes'],p['scores']):
            if s>=threshold:
                x1,y1,x2,y2=b
                vd.rectangle((x1*510/width,y1*510/height,x2*510/width,y2*510/height),outline='#E04444',width=3)
        d.text((xoff+10,yoff+6),f'{title}  |  {r["view"]} score={max(p["scores"],default=0):.3f}',fill='black')
        sheet.paste(view,(xoff+10,yoff+34))
    sheet.save(out,quality=90)
    return out.name


def html_report(path,meta,product,bbox,ap,groups,by_defect,example_name):
    def pct(n):return 'N/A' if n is None else f'{n*100:.2f}%'
    def n(v):return html.escape(str(v))
    cards=[('5-view Precision',pct(product['precision'])),('5-view Recall',pct(product['recall'])),
           ('5-view F1',pct(product['F1'])),('5-view FPR',pct(product['OK_false_positive_rate'])),
           ('BBox Precision @ IoU .5',pct(bbox['bbox_precision'])),('BBox Recall @ IoU .5',pct(bbox['bbox_recall']))]
    tiles=''.join(f'<div class="tile"><small>{html.escape(label)}</small><strong>{html.escape(val)}</strong></div>' for label,val in cards)
    defect_tbody=''.join(f'<tr><td>{n(code)}</td><td>{v["NG_groups"]}</td><td>{v["TP"]}</td><td>{v["FN"]}</td><td>{pct(v["recall"])}</td></tr>' for code,v in sorted(by_defect.items()))
    fig=f'<h2>Prediction examples</h2><p>Green boxes: annotated ground truth; Red boxes: model predictions at the selected threshold.</p><img class="example" src="{html.escape(example_name)}" alt="Example predictions" />' if example_name else ''
    report=f'''<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>Real-IAD Toothbrush Faster R-CNN TEST report</title>
<style>body{{font-family:system-ui,-apple-system,'Noto Sans KR',sans-serif;margin:40px auto;padding:0 24px;max-width:1100px;line-height:1.6;color:#1f2937;background:#f8fafc}}h1{{font-size:26px}}h2{{margin-top:30px}}.sub{{color:#64748b}}.grid{{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}}.tile{{background:white;border:1px solid #e2e8f0;border-radius:10px;padding:18px}}small{{display:block;color:#64748b}}strong{{display:block;font-size:26px;margin-top:4px}}table{{border-collapse:collapse;width:100%;background:white}}th,td{{border-bottom:1px solid #e2e8f0;text-align:left;padding:10px}}th{{background:#eef2f7}}.note{{background:#fff7ed;border-left:4px solid #ea580c;padding:14px}}.example{{max-width:100%;border:1px solid #ddd}}</style></head><body>
<h1>Real-IAD Toothbrush — Faster R-CNN TEST Report</h1><p class="sub">Generated: {n(meta['generated_at'])} · Model: ResNet50-FPN Faster R-CNN · Classes: background + defect</p>
<div class="grid">{tiles}</div>
<h2>5-view product classification</h2>
<p>One five-view capture set is NG when its maximum defect confidence among C1–C5 is ≥ <strong>{meta['threshold']:.2f}</strong>. The threshold source is {n(meta['threshold_source'])}.</p>
<table><tr><th>Actual / Predicted</th><th>NG</th><th>OK</th></tr><tr><td>NG</td><td>TP: {product['TP']}</td><td>FN: {product['FN']}</td></tr><tr><td>OK</td><td>FP: {product['FP']}</td><td>TN: {product['TN']}</td></tr></table>
<p>Number of test capture sets: {len(groups)} (OK: {product['OK_groups']}; NG: {product['NG_groups']})</p>
<h2>Bounding-box detection</h2>
<p>At IoU ≥ 0.50 and confidence ≥ {meta['threshold']:.2f}: TP={bbox['bbox_TP']}, FP={bbox['bbox_FP']}, FN={bbox['bbox_FN']}.</p>
<p>Excluded NG camera images with no usable positive box annotations: <strong>{bbox['NG_views_excluded_missing_or_empty_mask']}</strong>. Such images are still included in 5-view product classification.</p>
<p>Custom 101-point AP50: <strong>{pct(ap.get('AP50_custom'))}</strong> · Custom AP50–95: <strong>{pct(ap.get('AP50_95_custom'))}</strong></p>
<h2>NG detection recall by defect code (five-view sets)</h2>
<table><tr><th>Code</th><th>NG sets</th><th>TP</th><th>FN</th><th>Recall</th></tr>{defect_tbody or '<tr><td colspan="5">N/A</td></tr>'}</table>
{fig}
<h2>Method and limitations</h2>
<div class="note"><p><b>These are test-set results, not training accuracy.</b> The split is taken from {n(meta['split_source'])}. If re-created, it is reproducible only when the data set and seed are unchanged. Real-IAD sample IDs have not been proven to be physical specimen IDs.</p>
<p>The AP calculations are single-class 101-point interpolated approximations, <b>not official COCO mAP</b> (no crowd/ignore, maxDets, or area-range policies). Bounding-box evaluation excludes NG camera frames without a confirmed positive annotation. The five-view classification uses the provided OK/NG capture-set labels, including these unannotated views. Results may differ from the official Real-IAD protocol.</p></div>
<p class="sub">Full results: test_metrics.json; per_capture_set_predictions.csv; per_image_predictions.csv</p></body></html>'''
    path.write_text(report,encoding='utf-8')


def main():
    args=get_args()
    if args.batch_size < 1: raise ValueError('--batch-size must be >= 1')
    root=args.data_root.expanduser().resolve()
    exp=args.experiment_dir.expanduser().resolve()
    exp.mkdir(parents=True,exist_ok=True)
    report_dir=exp/'test_report'; report_dir.mkdir(parents=True,exist_ok=True)
    weights=find_weights(args.weights,exp)
    rows,split_source=load_rows(root,exp/'toothbrush_manifest.json',args.seed)
    val,test=check_data(root,rows)
    test=select_group_limit(test,args.test_limit_groups,args.seed)
    if not test:raise ValueError('No TEST examples selected')
    device=torch.device('cuda' if (args.device=='auto' and torch.cuda.is_available()) or args.device=='cuda' else 'cpu')
    if device.type=='cuda' and not torch.cuda.is_available():raise RuntimeError('CUDA requested but unavailable')
    if device.type=='cpu':print('[WARNING] CPU inference can be very slow on 1024x1024 images.')
    model=load_model(weights,device)
    threshold,thresh_source,val_metrics=get_threshold(exp,model,val,root,device,args.batch_size)
    predictions=predict_rows(model,test,root,device,args.batch_size,'TEST')
    groups=build_groups(test,predictions)
    product=class_metrics(groups,threshold)
    bbox=eval_bbox_at_threshold(test,predictions,threshold)
    ap={'AP50_custom':None,'AP50_95_custom':None}
    if not args.skip_ap:
        print('Computing custom AP metrics (101-point interpolation) ...',flush=True)
        vals={thr:custom_ap_at_iou(test,predictions,thr) for thr in IOU_THRESHOLDS}
        ap['AP50_custom']=vals[0.5]
        v=[x for x in vals.values() if x is not None]
        ap['AP50_95_custom']=sum(v)/len(v) if v else None
        ap['AP_by_IoU_custom']={str(k):v for k,v in vals.items()}

    group_rows=[]
    per_defect=defaultdict(lambda:{'NG_groups':0,'TP':0,'FN':0,'recall':0.0})
    for g in groups.values():
        row={'status':g['status'],'sample_id':g['sample_id'],'group_key':g['group_key'],
             'defect_code':g['defect_code'],'true_NG':g['true'],'predicted_NG':int(g['score']>=threshold),
             'max_5view_confidence':round(g['score'],6)}
        for v in ('C1','C2','C3','C4','C5'): row[v+'_max_confidence']=round(g['views'][v],6)
        group_rows.append(row)
        if g['true']:
            m=per_defect[g['defect_code'] or 'UNKNOWN'];m['NG_groups']+=1
            m['TP' if row['predicted_NG'] else 'FN']+=1
    for m in per_defect.values():m['recall']=m['TP']/m['NG_groups'] if m['NG_groups'] else 0.0

    img_rows=[]
    for r,p in zip(test,predictions):
        img_rows.append({'image':r['image'],'status':r['status'],'sample_id':r['sample_id'],
                         'group_key':r['group_key'],'view':r['view'],'has_mask':bool(r['mask']),
                         'gt_boxes':len(r['boxes']) if r['boxes'] is not None else None,
                         'max_confidence':round(max(p['scores'],default=0),6),
                         'predicted_boxes_at_threshold':sum(s>=threshold for s in p['scores'])})

    write_csv(report_dir/'per_capture_set_predictions.csv',group_rows,
              ['status','sample_id','group_key','defect_code','true_NG','predicted_NG','max_5view_confidence',
               'C1_max_confidence','C2_max_confidence','C3_max_confidence','C4_max_confidence','C5_max_confidence'])
    write_csv(report_dir/'per_image_predictions.csv',img_rows,
              ['image','status','sample_id','group_key','view','has_mask','gt_boxes','max_confidence','predicted_boxes_at_threshold'])

    meta={'generated_at':datetime.now().astimezone().isoformat(timespec='seconds'),
          'weights_file':str(weights),'data_root':str(root),'threshold':threshold,
          'threshold_source':thresh_source,'split_source':split_source,'test_limit_groups':args.test_limit_groups,
          'num_test_images':len(test),'num_test_capture_sets':len(groups)}
    output={'meta':meta,'validation_metrics_if_recomputed':val_metrics,
            'product_level_5view':product,'bbox_level_IoU_0_5':bbox,'AP_custom':ap,
            'recall_by_defect_code':dict(per_defect)}
    (report_dir/'test_metrics.json').write_text(json.dumps(output,indent=2,ensure_ascii=False),encoding='utf-8')
    fig=example_grid(root,test,predictions,threshold,report_dir/'prediction_examples.jpg')
    html_report(report_dir/'toothbrush_test_report.html',meta,product,bbox,ap,groups,dict(per_defect),fig)
    print('\n'+'='*65)
    print('TOOTHBRUSH Faster R-CNN TEST RESULTS (NOT TRAINING LOSS)')
    print('Threshold:',threshold,'source:',thresh_source)
    print('5-view:',json.dumps(product,ensure_ascii=False))
    print('BBox@IoU0.5:',json.dumps(bbox,ensure_ascii=False))
    print('AP50_custom:',ap['AP50_custom'],'AP50_95_custom:',ap['AP50_95_custom'])
    print('HTML REPORT:',report_dir/'toothbrush_test_report.html')
    print('METRICS JSON:',report_dir/'test_metrics.json')
    print('GROUP CSV:',report_dir/'per_capture_set_predictions.csv')
    print('='*65)
    if args.test_limit_groups:
        print('WARNING: --test-limit-groups was used. Report is a partial-test result, NOT final full TEST performance.')


if __name__=='__main__':
    main()
