"""Real-IAD 30 products / stratified SAMPLE 10 OK + 10 NG 5-view sets per category.

This CPU-friendly baseline reads and NEVER edits the existing full 151,050-image manifest.
Its checkpoint and report output directories are separate.


ONE COMMAND (inside user's uv project):
    uv run --locked python realiad30_frcnn_full_report.py

Does: reuse the original 30-product mask-derived manifest, select balanced
5-view capture sets within existing Train/Val/Test splits -> preview -> 50-epoch training (batch 1) with per-epoch resumable checkpoints ->
validation-based model selection/threshold -> held-out test evaluation -> Markdown report.
Supports --eval-only to test an existing trained checkpoint without retraining.

IMPORTANT:
- One model detects ONE common 'defect' class across 30 PRODUCT categories.
- This is a custom supervised baseline, NOT the official Real-IAD benchmark protocol.
- NG frames without a positive mask are EXCLUDED from supervised box training,
  but INCLUDED in 5-view OK/NG classification evaluation.
- A repeated Sxxxx might or might not denote the same physical object;
  splitting by (product category, Sxxxx) is conservative, not a proven identity.
- Product-level NG labels are capture-set labels, not proof every view is defective.
- Original images/masks are never modified.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import random
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import cv2
import numpy as np
import torch
from PIL import Image, ImageDraw
from torch.utils.data import DataLoader, Dataset
from torchvision.models.detection import (
    FasterRCNN_ResNet50_FPN_Weights,
    fasterrcnn_resnet50_fpn,
)
from torchvision.models.detection.faster_rcnn import FastRCNNPredictor
from torchvision.transforms.functional import to_tensor


DEFAULT_DATA_ROOT = Path('/mnt/c/Users/user1/Desktop/project/제조 5시점 프로젝트/data')
DEFAULT_OUT = Path('outputs/all30_frcnn_sample10x2_cpu_50ep')
DEFAULT_SOURCE_MANIFEST = Path('outputs/all30_frcnn_50epochs_batch1/all30_manifest.json')
VIEW_RE = re.compile(r'_C([1-5])_')


def say(*args):
    print(*args, flush=True)


def atomic_json(path: Path, obj):
    temp = path.with_name(path.name + '.tmp')
    temp.write_text(json.dumps(obj, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    os.replace(temp, path)


def group_key_and_view(filename: str):
    stem = Path(filename).stem
    m = VIEW_RE.search(stem)
    if m is None:
        raise ValueError(f'No C1..C5 view in filename: {filename}')
    return VIEW_RE.sub('_', stem, count=1), f'C{m.group(1)}'


def mask_boxes(path: Path):
    with Image.open(path) as im:
        arr = np.asarray(im.convert('L'))
    binary = np.ascontiguousarray((arr > 0).astype(np.uint8))
    n, _, stats, _ = cv2.connectedComponentsWithStats(binary, connectivity=8)
    result = []
    for i in range(1, n):
        x, y, w, h, area = (int(v) for v in stats[i])
        if area > 0 and w > 0 and h > 0:
            result.append([x, y, x + w, y + h])
    return result


def build_manifest(root: Path, out: Path, seed: int):
    products = sorted(
        p for p in root.iterdir()
        if p.is_dir() and (p / 'OK').is_dir() and (p / 'NG').is_dir()
    )
    if len(products) != 30:
        raise ValueError(f'Expected 30 folders containing OK+NG under {root}, found {len(products)}: {[p.name for p in products]}')
    say(f'[PREPARE] 30 product folders: {", ".join(p.name for p in products)}')
    rows = []
    for pi, product in enumerate(products, 1):
        for status in ('OK', 'NG'):
            folder = product / status
            pictures = sorted(p for p in folder.rglob('*') if p.is_file() and p.suffix.lower() in ('.jpg', '.jpeg'))
            if not pictures:
                raise ValueError(f'No JPG/JPEG images: {folder}')
            for pic in pictures:
                group_key, view = group_key_and_view(pic.name)
                candidate_mask = pic.with_suffix('.png')
                mask = candidate_mask if status == 'NG' and candidate_mask.is_file() else None
                boxes = [] if status == 'OK' else (mask_boxes(mask) if mask is not None else None)
                rows.append({
                    'category': product.name,
                    'image': pic.relative_to(root).as_posix(),
                    'status': status,
                    'sample_id': pic.parent.name,
                    'group_key': group_key,
                    'view': view,
                    'mask': mask.relative_to(root).as_posix() if mask is not None else None,
                    'boxes': boxes,
                })
        say(f'[PREPARE] {pi}/30 {product.name}: collected {sum(r["category"] == product.name for r in rows)} views')

    fiveviews = defaultdict(list)
    samples = defaultdict(set)
    for r in rows:
        fiveviews[(r['category'], r['status'], r['group_key'])].append(r['view'])
        samples[r['category']].add(r['sample_id'])
    invalid = [(key, views) for key, views in fiveviews.items()
               if len(views) != 5 or set(views) != {'C1', 'C2', 'C3', 'C4', 'C5'}]
    if invalid:
        raise ValueError(f'{len(invalid)} incomplete/duplicate 5-view sets; first examples: {invalid[:3]}')

    assignment = {}
    for category, ids in sorted(samples.items()):
        ids = sorted(ids)
        if len(ids) < 6:
            raise ValueError(f'Not enough Sxxxx sample IDs in {category}: {len(ids)}')
        random.Random(seed).shuffle(ids)
        n = len(ids)
        n_test = max(1, round(n * 0.15))
        n_val = max(1, round(n * 0.15))
        for j, sid in enumerate(ids):
            assignment[(category, sid)] = 'test' if j < n_test else 'val' if j < n_test + n_val else 'train'
    for r in rows:
        r['split'] = assignment[(r['category'], r['sample_id'])]

    path = out / 'all30_manifest.json'
    atomic_json(path, {'schema': 1, 'seed': seed, 'root': str(root), 'rows': rows})
    for split in ('train', 'val', 'test'):
        subset = [r for r in rows if r['split'] == split]
        c = Counter(r['status'] for r in subset)
        positive = sum(r['status'] == 'NG' and bool(r['boxes']) for r in subset)
        missing = sum(r['status'] == 'NG' and r['mask'] is None for r in subset)
        empty = sum(r['status'] == 'NG' and r['mask'] is not None and not r['boxes'] for r in subset)
        say(f'[PREPARE] {split:5} {len(subset):6} images | OK={c["OK"]:6} NG={c["NG"]:6} NG+box={positive:6} NG-no-mask={missing:6} NG-empty-mask={empty:4}')
    say(f'[PREPARE] {len(rows)} images, {len(fiveviews)} 5-view sets; saved {path}')
    return rows


def choose_capture_sets(rows, *, seed: int, train_ok: int, train_ng: int, val_each: int, test_each: int):
    """Choose COMPLETE 5-view sets within original, untouched split boundaries.

    Balance by category/status and, for NG, rotate defect codes when possible.
    Try unique sample_ids first because multiple NG codes can share Sxxxx.
    """
    groups = defaultdict(list)
    for rec in rows:
        groups[(rec['category'], rec['split'], rec['status'], rec['group_key'])].append(rec)
    grouped = defaultdict(list)
    for (category, split, status, group_key), members in groups.items():
        members = sorted(members, key=lambda r: r['view'])
        if len(members) != 5 or {r['view'] for r in members} != {'C1', 'C2', 'C3', 'C4', 'C5'}:
            raise ValueError(f'Broken 5-view set: {category}/{split}/{status}/{group_key}')
        if split == 'train' and status == 'NG' and not any(r['boxes'] for r in members):
            continue  # no positive bbox: unsuitable for detection training
        grouped[(category, split, status)].append(members)

    selected = []
    chosen_summary = []
    categories = sorted({r['category'] for r in rows})
    if len(categories) != 30:
        raise ValueError(f'Expected 30 product categories, got {len(categories)}')
    config = {'train': {'OK': train_ok, 'NG': train_ng},
              'val': {'OK': val_each, 'NG': val_each},
              'test': {'OK': test_each, 'NG': test_each}}
    for category in categories:
        for split in ('train', 'val', 'test'):
            for status in ('OK', 'NG'):
                goal = config[split][status]
                candidates = grouped[(category, split, status)]
                if len(candidates) < goal:
                    raise ValueError(f'Not enough {category}/{split}/{status} 5-view sets: '
                                     f'available {len(candidates)}, requested {goal}')
                rng = random.Random(f'{seed}/{category}/{split}/{status}')
                by_type = defaultdict(list)
                for members in candidates:
                    if status == 'NG':
                        m = re.search(r'_NG_([A-Z]{2})_C[1-5]_', members[0]['image'])
                        defect_type = m.group(1) if m else 'UNKNOWN'
                    else:
                        defect_type = 'OK'
                    by_type[defect_type].append(members)
                types = sorted(by_type)
                for name in types:
                    rng.shuffle(by_type[name])
                # Round-robin across NG defect types, preferring distinct sample IDs.
                ordered = []
                while any(by_type[t] for t in types):
                    for t in types:
                        if by_type[t]:
                            ordered.append(by_type[t].pop())
                picked = []
                used_ids = set()
                for members in ordered:
                    sid = members[0]['sample_id']
                    if sid not in used_ids:
                        picked.append(members)
                        used_ids.add(sid)
                        if len(picked) == goal:
                            break
                if len(picked) < goal:
                    picked_keys = {g[0]['group_key'] for g in picked}
                    for members in ordered:
                        if members[0]['group_key'] not in picked_keys:
                            picked.append(members)
                            picked_keys.add(members[0]['group_key'])
                            if len(picked) == goal:
                                break
                if len(picked) != goal:
                    raise AssertionError('Could not select requested capture-set count')
                for members in picked:
                    selected.extend(members)
                    chosen_summary.append({
                        'category': category, 'split': split, 'status': status,
                        'sample_id': members[0]['sample_id'], 'group_key': members[0]['group_key'],
                        'annotated_ng_views': sum(bool(r['boxes']) for r in members) if status == 'NG' else 0,
                    })
    return selected, chosen_summary


def load_or_create_manifest(root: Path, out: Path, seed: int, args=None):
    dest = out / 'all30_manifest.json'
    choice_path = out / 'sample_selection.json'
    if args is None:
        raise ValueError('Sample configuration args are required')
    source = args.source_manifest.expanduser().resolve()
    expected = {'train_ok_sets': args.train_ok_sets,
                'train_ng_sets': args.train_ng_sets,
                'val_sets_per_status': args.val_sets_per_status,
                'test_sets_per_status': args.test_sets_per_status,
                'seed': seed, 'source_manifest_path': str(source)}
    if dest.is_file():
        doc = json.loads(dest.read_text(encoding='utf-8'))
        existing = json.loads(choice_path.read_text(encoding='utf-8')) if choice_path.exists() else {}
        for k, v in expected.items():
            if existing.get(k) != v:
                raise RuntimeError(f'Existing sampled run uses different {k}; choose another --out')
        if doc.get('schema') != 1 or doc.get('seed') != seed or Path(doc['root']).resolve() != root.resolve():
            raise RuntimeError('Saved sample dataset has different seed/root/schema. Use another --out')
        if source.is_file():
            checksum = hashlib.sha256(source.read_bytes()).hexdigest()
            if checksum != existing.get('source_manifest_sha256'):
                raise RuntimeError('Source full manifest has changed. Refusing to mix checkpoints.')
        say(f'[SAMPLE] Reusing saved sample: {len(doc["rows"]):,} images')
        return doc['rows']
    if not source.is_file():
        raise FileNotFoundError('Full manifest missing: ' + str(source) + '\n'
            'Run original realiad30_frcnn_full_report.py --prepare-only with --device cpu once, '
            'or provide --source-manifest PATH')
    full = json.loads(source.read_text(encoding='utf-8'))
    if full.get('schema') != 1 or Path(full.get('root','')).resolve() != root.resolve():
        raise RuntimeError('Full manifest root/schema mismatch')
    if full.get('seed') != seed:
        raise RuntimeError(f'Source split seed={full.get("seed")}, requested seed={seed}. '
                           'Keep the original split seed to avoid leakage.')
    picked, sets = choose_capture_sets(full['rows'], seed=seed,
        train_ok=args.train_ok_sets, train_ng=args.train_ng_sets,
        val_each=args.val_sets_per_status, test_each=args.test_sets_per_status)
    cfg = {**expected,
           'source_manifest_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
           'total_sampled_views': len(picked),
           'selected_sets': sets,
           'sampling_policy': '5-view group, product/status stratified; NG defect code round robin; unique Sxxxx preferred'}
    atomic_json(dest, {'schema': 1, 'seed': seed, 'root': str(root), 'rows': picked})
    atomic_json(choice_path, cfg)
    for split in ('train','val','test'):
        subset = [r for r in picked if r['split'] == split]
        eligible = sum(r['status']=='OK' or (r['status']=='NG' and bool(r['boxes'])) for r in subset)
        num_groups = len({(r['category'],r['status'],r['group_key']) for r in subset})
        say(f'[SAMPLE] {split}: {num_groups} complete 5-view sets, {len(subset)} images, '
            f'{eligible} images with usable training labels')
    say('[SAMPLE] Saved', choice_path)
    return picked


def manifest_digest(out: Path):
    sha = hashlib.sha256()
    with (out / 'all30_manifest.json').open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            sha.update(chunk)
    return sha.hexdigest()


def draw_preview(root: Path, rows: list[dict], out: Path):
    destination = out / 'bbox_preview.png'
    if destination.exists():
        say(f'[PREVIEW] Already exists: {destination}')
        return
    ok = next((r for r in rows if r['status'] == 'OK'), None)
    ng = next((r for r in rows if r['status'] == 'NG' and r['boxes']), None)
    if ok is None or ng is None:
        raise ValueError('Need at least one OK and one NG with positive mask')
    canvas = Image.new('RGB', (1024, 550), '#ffffff')
    d = ImageDraw.Draw(canvas)
    for i, (r, title) in enumerate(((ok, 'OK: zero defect boxes'), (ng, 'NG: mask-derived boxes'))):
        with Image.open(root / r['image']) as f:
            im = f.convert('RGB')
        w, h = im.size
        img = im.resize((500, 500))
        dd = ImageDraw.Draw(img)
        for x1, y1, x2, y2 in r['boxes'] or []:
            dd.rectangle((x1*500/w, y1*500/h, x2*500/w, y2*500/h), outline='red', width=2)
        canvas.paste(img, (i * 512 + 5, 37))
        d.text((i * 512 + 7, 10), title, fill='black')
    canvas.save(destination)
    say(f'[PREVIEW] Saved {destination}')


class BoxDataset(Dataset):
    def __init__(self, records: list[dict], root: Path):
        self.records = records
        self.root = root

    def __len__(self):
        return len(self.records)

    def __getitem__(self, i):
        r = self.records[i]
        with Image.open(self.root / r['image']) as f:
            image = to_tensor(f.convert('RGB'))
        boxes = r['boxes'] or []
        bb = torch.as_tensor(boxes, dtype=torch.float32).reshape(-1, 4)
        target = {
            'boxes': bb,
            'labels': torch.ones((len(boxes),), dtype=torch.int64),
            'image_id': torch.tensor(i, dtype=torch.int64),
            'area': (bb[:, 2] - bb[:, 0]) * (bb[:, 3] - bb[:, 1]),
            'iscrowd': torch.zeros((len(boxes),), dtype=torch.int64),
        }
        return image, target


def collate(batch):
    return tuple(zip(*batch))


def make_model(pretrained: bool):
    model = fasterrcnn_resnet50_fpn(
        weights=FasterRCNN_ResNet50_FPN_Weights.DEFAULT if pretrained else None,
        weights_backbone=None,
        min_size=800,
        max_size=1333,
    )
    feat = model.roi_heads.box_predictor.cls_score.in_features
    model.roi_heads.box_predictor = FastRCNNPredictor(feat, 2)  # 0 background, 1 defect
    return model


def training_rows(rows):
    return [r for r in rows if r['split'] == 'train'
            and (r['status'] == 'OK' or (r['status'] == 'NG' and bool(r['boxes'])))]


def eval_rows(rows, split: str):
    return [r for r in rows if r['split'] == split]


def sample_validation_rows(rows, per_category_status: int, seed: int):
    groups = defaultdict(list)
    for r in rows:
        if r['split'] == 'val':
            groups[(r['category'], r['status'], r['group_key'])].append(r)
    buckets = defaultdict(list)
    for key, value in groups.items():
        buckets[(key[0], key[1])].append(value)
    rng = random.Random(seed)
    selected = []
    for key in sorted(buckets):
        arr = buckets[key]
        rng.shuffle(arr)
        for group in arr[:per_category_status]:
            selected.extend(group)
    if not selected:
        raise ValueError('Validation split empty')
    return selected


def pick_device(requested: str, min_free_gb: float):
    if requested == 'cpu':
        say('[DEVICE] CPU selected: sampled 30-product training; still computationally expensive.')
        return torch.device('cpu')
    if not torch.cuda.is_available():
        raise RuntimeError('CUDA not found. For this very large run, use a GPU; --device cpu is available but extremely slow.')
    device = torch.device('cuda:0')
    torch.cuda.set_device(device)
    free, total = torch.cuda.mem_get_info(device)
    free_gb, total_gb = free / 2**30, total / 2**30
    say(f'[DEVICE] {torch.cuda.get_device_name(0)}; GPU total={total_gb:.2f} GiB, free={free_gb:.2f} GiB')
    if free_gb < min_free_gb:
        raise RuntimeError(
            f'Insufficient free GPU memory ({free_gb:.2f} GiB < {min_free_gb:.2f} GiB guard). '
            'The running toothbrush process may already occupy this GPU. '
            'Do not terminate it. Retry after it completes, use another GPU, '
            'or adjust --min-free-gb only if VRAM capacity is known to be safe.'
        )
    return device


def iou(a, b):
    xa, ya = max(a[0], b[0]), max(a[1], b[1])
    xb, yb = min(a[2], b[2]), min(a[3], b[3])
    intersection = max(0.0, xb - xa) * max(0.0, yb - ya)
    ar_a = max(0.0, a[2]-a[0]) * max(0.0, a[3]-a[1])
    ar_b = max(0.0, b[2]-b[0]) * max(0.0, b[3]-b[1])
    union = ar_a + ar_b - intersection
    return intersection / union if union else 0.0


def product_metrics(groups: dict, threshold: float):
    tp = fp = fn = tn = 0
    for g in groups.values():
        predicted = g['score'] >= threshold
        gt = g['true_ng']
        if gt and predicted:
            tp += 1
        elif not gt and predicted:
            fp += 1
        elif gt:
            fn += 1
        else:
            tn += 1
    prec = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * prec * recall / (prec + recall) if prec + recall else 0.0
    fpr = fp / (fp + tn) if fp + tn else 0.0
    return {'TP': tp, 'FP': fp, 'FN': fn, 'TN': tn,
            'precision': prec, 'recall': recall, 'F1': f1, 'OK_false_positive_rate': fpr}


def best_threshold(groups):
    candidates = [round(k * 0.05, 2) for k in range(1, 20)]
    return max(candidates, key=lambda t: (product_metrics(groups, t)['F1'], -product_metrics(groups, t)['OK_false_positive_rate']))


def evaluate_stream(model, records, root: Path, device, batch_size: int, *, threshold=None, workers=0):
    """Stream predictions: avoid retaining every per-image proposal for 30 categories."""
    model.eval()
    groups = {}
    box_counts = Counter()
    skipped_no_box_ng = 0
    loader = DataLoader(BoxDataset(records, root), batch_size=batch_size, num_workers=workers,
                        shuffle=False, collate_fn=collate)
    with torch.inference_mode():
        for step, (images, _targets) in enumerate(loader, 1):
            preds = model([im.to(device) for im in images])
            start = (step - 1) * batch_size
            for r, pred in zip(records[start:start + len(preds)], preds):
                key = (r['category'], r['status'], r['group_key'])
                if key not in groups:
                    groups[key] = {'true_ng': r['status'] == 'NG', 'score': 0.0, 'views': set()}
                scores = pred['scores'].detach().cpu().tolist()
                groups[key]['score'] = max(groups[key]['score'], max(scores, default=0.0))
                groups[key]['views'].add(r['view'])
                if threshold is None:
                    continue
                # A NG without a positive mask has unknown box truth, NOT an OK negative.
                if r['status'] == 'NG' and not r['boxes']:
                    skipped_no_box_ng += 1
                    continue
                truth = r['boxes'] or []
                pboxes = pred['boxes'].detach().cpu().tolist()
                candidates = sorted(((b, s) for b, s in zip(pboxes, scores) if s >= threshold),
                                    key=lambda x: -x[1])
                matched = set()
                for box, _score in candidates:
                    best_iou, best_idx = 0., None
                    for j, gt in enumerate(truth):
                        if j not in matched:
                            v = iou(box, gt)
                            if v > best_iou:
                                best_iou, best_idx = v, j
                    if best_idx is not None and best_iou >= 0.5:
                        matched.add(best_idx)
                        box_counts['tp'] += 1
                    else:
                        box_counts['fp'] += 1
                box_counts['fn'] += len(truth) - len(matched)
            if step % 2000 == 0:
                say(f'[EVAL] processed {min(step*batch_size, len(records))}/{len(records)} images')
    bad_groups = [k for k, v in groups.items() if v['views'] != {'C1','C2','C3','C4','C5'}]
    if bad_groups:
        raise RuntimeError(f'{len(bad_groups)} evaluation groups missing views (first: {bad_groups[0]})')
    if threshold is None:
        return groups, None
    tp, fp, fn = (box_counts[x] for x in ('tp','fp','fn'))
    bbox = {
        'bbox_TP': tp, 'bbox_FP': fp, 'bbox_FN': fn,
        'bbox_precision_IoU_0.5': tp / (tp + fp) if tp + fp else 0.,
        'bbox_recall_IoU_0.5': tp / (tp + fn) if tp + fn else 0.,
        'NG_views_skipped_no_positive_mask': skipped_no_box_ng,
        'note': 'Single-class IoU>=0.5 matching, NOT COCO mAP. Missing/empty-mask NG excluded from bbox evaluation.',
    }
    return groups, bbox


def write_csv_loss(path, history):
    temp = path.with_name(path.name + '.tmp')
    with temp.open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=['epoch', 'train_loss', 'seconds', 'val_sample_f1', 'val_sample_threshold'])
        writer.writeheader()
        writer.writerows(history)
    os.replace(temp, path)


def save_checkpoint(path, state):
    temp = path.with_name(path.name + '.tmp')
    torch.save(state, temp)
    os.replace(temp, path)


def load_weights_file(model, path):
    state = torch.load(path, map_location='cpu', weights_only=True)
    model.load_state_dict(state)


# ---- Reporting and test-only evaluation (uses the same dataset/model format above) ----
from datetime import datetime


def percent(value):
    return f'{value * 100:.2f}%'


def fmt_num(value):
    return f'{value:,}'


def csv_atomic(path: Path, fields: list[str], records: list[dict]):
    tmp = path.with_name(path.name + '.tmp')
    with tmp.open('w', newline='', encoding='utf-8-sig') as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(records)
    os.replace(tmp, path)


def match_boxes(pred_boxes, true_boxes, min_iou=0.5):
    """Greedy highest-score-first one-to-one matching; predictions already sorted."""
    matched = set()
    hit_flags = []
    for pb in pred_boxes:
        best_iou, best_idx = 0.0, None
        for j, gt in enumerate(true_boxes):
            if j not in matched:
                v = iou(pb, gt)
                if v > best_iou:
                    best_iou, best_idx = v, j
        hit = best_idx is not None and best_iou >= min_iou
        if hit:
            matched.add(best_idx)
        hit_flags.append(int(hit))
    return hit_flags, len(true_boxes) - len(matched)


def ap_101point(scores, hits, n_gt):
    """Interpolated AP from model-postprocessed detections at a single IoU threshold.

    This is NOT COCOeval AP (no maxDets/area handling; torchvision score filter applies).
    """
    if n_gt == 0:
        return None
    if len(scores) == 0:
        return 0.0
    sorted_idx = np.argsort(-np.asarray(scores, dtype=np.float32), kind='stable')
    h = np.asarray(hits, dtype=np.float64)[sorted_idx]
    tp = np.cumsum(h)
    fp = np.cumsum(1 - h)
    recall = tp / n_gt
    precision = tp / np.maximum(tp + fp, 1)
    points = np.linspace(0, 1, 101)
    return float(np.mean([float(np.max(precision[recall >= r])) if np.any(recall >= r) else 0.0
                          for r in points]))


def detailed_test(model, records, root, device, batch_size, workers, threshold, *, compute_ap=True,
                  example_count=12):
    model.eval()
    loader = DataLoader(BoxDataset(records, root), batch_size=batch_size, shuffle=False,
                        num_workers=workers, collate_fn=collate)
    groups = {}
    box_by_category = defaultdict(Counter)
    box_total = Counter()
    scores_ap, hits_ap = [], []
    total_gt_ap = 0
    images_csv = []
    examples = []
    example_categories = {'OK': set(), 'NG': set()}
    count_no_mask_ng = 0
    with torch.inference_mode():
        for step, (images, _) in enumerate(loader, 1):
            preds = model([im.to(device) for im in images])
            offset = (step - 1) * batch_size
            for r, pred in zip(records[offset:offset + len(preds)], preds):
                key = (r['category'], r['status'], r['group_key'])
                if key not in groups:
                    groups[key] = {'category': r['category'], 'status': r['status'],
                                   'group_key': r['group_key'], 'true_ng': r['status'] == 'NG',
                                   'score': 0.0, 'views': set()}
                pscores = [float(x) for x in pred['scores'].detach().cpu().tolist()]
                pboxes = pred['boxes'].detach().cpu().tolist()
                # Torchvision predicts sorted descending scores. Sort explicitly for matching.
                pairs = sorted(zip(pscores, pboxes), key=lambda x: -x[0])
                pscores = [s for s, _ in pairs]
                pboxes = [b for _, b in pairs]
                peak = pscores[0] if pscores else 0.0
                groups[key]['score'] = max(groups[key]['score'], peak)
                groups[key]['views'].add(r['view'])
                annotated = r['status'] == 'OK' or bool(r['boxes'])
                n_pred = sum(s >= threshold for s in pscores)
                images_csv.append({'category': r['category'], 'status': r['status'],
                                   'group_key': r['group_key'], 'view': r['view'],
                                   'image': r['image'], 'max_score': round(peak, 7),
                                   'detections_at_threshold': n_pred,
                                   'has_valid_box_ground_truth': int(annotated),
                                   'ground_truth_boxes': len(r['boxes'] or []) if annotated else ''})
                quota = (example_count + 1) // 2 if r['status'] == 'NG' else example_count // 2
                if (len(examples) < example_count
                    and len(example_categories[r['status']]) < quota
                    and r['category'] not in example_categories[r['status']]
                    and (r['status'] == 'OK' or bool(r['boxes']))):
                    examples.append((r['image'], r['category'], r['status'],
                                     [(b, s) for s, b in pairs if s >= threshold][:30]))
                    example_categories[r['status']].add(r['category'])
                if not annotated:
                    count_no_mask_ng += 1
                    continue  # IMPORTANT: absence of NG Mask is not a negative BBox label
                true_boxes = r['boxes'] or []
                active_boxes = [b for s, b in pairs if s >= threshold]
                flags, fn = match_boxes(active_boxes, true_boxes, 0.5)
                tp = sum(flags)
                fp = len(flags) - tp
                for ct in (box_total, box_by_category[r['category']]):
                    ct['tp'] += tp
                    ct['fp'] += fp
                    ct['fn'] += fn
                    ct['annotated_images'] += 1
                    ct['true_boxes'] += len(true_boxes)
                if compute_ap:
                    all_flags, _ = match_boxes(pboxes, true_boxes, 0.5)
                    scores_ap.extend(pscores)
                    hits_ap.extend(all_flags)
                    total_gt_ap += len(true_boxes)
            if step % 1000 == 0 or step == len(loader):
                say(f'[TEST] {min(step * batch_size, len(records)):,}/{len(records):,} images')
    incomplete = [k for k, v in groups.items() if v['views'] != {'C1','C2','C3','C4','C5'}]
    if incomplete:
        raise RuntimeError(f'Incomplete 5-view test groups: {len(incomplete)}, example: {incomplete[0]}')
    box_total['skipped_ng_without_positive_mask'] = count_no_mask_ng
    bbox_result = {
        'TP': box_total['tp'], 'FP': box_total['fp'], 'FN': box_total['fn'],
        'precision_iou50': box_total['tp'] / max(box_total['tp'] + box_total['fp'], 1),
        'recall_iou50': box_total['tp'] / max(box_total['tp'] + box_total['fn'], 1),
        'annotated_images': box_total['annotated_images'],
        'ground_truth_boxes': box_total['true_boxes'],
        'skipped_ng_without_positive_mask': count_no_mask_ng,
        'custom_AP50': ap_101point(scores_ap, hits_ap, total_gt_ap) if compute_ap else None,
        'ap_note': 'Single-class 101-point interpolated AP at IoU=0.5, not official COCO mAP; filtered detections returned by Torchvision.'
    }
    group_csv = []
    for g in sorted(groups.values(), key=lambda x: (x['category'], x['status'], x['group_key'])):
        pred_ng = g['score'] >= threshold
        group_csv.append({'category': g['category'], 'status': g['status'],
                          'capture_set_id': g['group_key'], 'views': len(g['views']),
                          'true_ng': int(g['true_ng']), 'max_score': round(g['score'], 7),
                          'predicted_ng': int(pred_ng), 'correct': int(pred_ng == g['true_ng'])})
    per_cat_csv = []
    for c in sorted({r['category'] for r in records}):
        cg = {key: g for key, g in groups.items() if g['category'] == c}
        m = product_metrics(cg, threshold)
        bc = box_by_category[c]
        row = {'category': c, 'groups': len(cg), **m,
               'bbox_TP': bc['tp'], 'bbox_FP': bc['fp'], 'bbox_FN': bc['fn'],
               'bbox_precision_iou50': bc['tp'] / max(bc['tp'] + bc['fp'], 1),
               'bbox_recall_iou50': bc['tp'] / max(bc['tp'] + bc['fn'], 1),
               'bbox_annotated_images': bc['annotated_images']}
        per_cat_csv.append(row)
    return groups, bbox_result, per_cat_csv, group_csv, images_csv, examples


def save_example_grid(root, examples, out):
    if not examples:
        return None
    cell_w, cell_h, columns = 330, 305, 3
    rows = (len(examples) + columns - 1) // columns
    canvas = Image.new('RGB', (cell_w * columns, cell_h * rows), '#F7F7F7')
    painter = ImageDraw.Draw(canvas)
    for i, (path, category, status, predictions) in enumerate(examples):
        col, row = i % columns, i // columns
        left, top = col * cell_w, row * cell_h
        try:
            with Image.open(root / path) as fp:
                im = fp.convert('RGB')
            w, h = im.size
            vis = im.resize((290, 275))
            p = ImageDraw.Draw(vis)
            for box, score in predictions:
                x0, y0, x1, y1 = box
                p.rectangle((x0 * 290 / w, y0 * 275 / h,
                             x1 * 290 / w, y1 * 275 / h), outline='#FF3030', width=2)
                p.text((min(260, x0 * 290 / w), max(0, y0 * 275 / h - 12)), f'{score:.2f}', fill='#FF3030')
            canvas.paste(vis, (left + 18, top + 24))
            painter.text((left + 18, top + 5), f'{category} | {status} | pred={len(predictions)}', fill='#111111')
        except Exception as exc:
            painter.text((left + 18, top + 40), f'Cannot draw: {str(exc)[:35]}', fill='#B00000')
    destination = out / 'prediction_examples.jpg'
    canvas.save(destination, quality=88)
    return destination


def benchmark(model, root, records, device, warmup=5, iterations=20):
    """Forward-only batch=1 timing; excludes disk I/O and CPU->GPU copy.

    Synchronize CUDA before/after the timed block (async GPU kernels).
    """
    row = records[0]
    with Image.open(root / row['image']) as im:
        tensor = to_tensor(im.convert('RGB')).to(device)
    model.eval()
    if device.type == 'cuda':
        torch.cuda.synchronize()
        torch.cuda.reset_peak_memory_stats(device)
    with torch.inference_mode():
        for _ in range(warmup):
            _ = model([tensor])
        if device.type == 'cuda':
            torch.cuda.synchronize()
        times = []
        for _ in range(iterations):
            if device.type == 'cuda':
                torch.cuda.synchronize()
            st = time.perf_counter()
            _ = model([tensor])
            if device.type == 'cuda':
                torch.cuda.synchronize()
            times.append(time.perf_counter() - st)
    avg = float(np.mean(times))
    p50 = float(np.median(times))
    return {
        'device': str(device),
        'gpu_name': torch.cuda.get_device_name(0) if device.type == 'cuda' else None,
        'image_width': int(tensor.shape[-1]), 'image_height': int(tensor.shape[-2]),
        'batch_size': 1, 'warmup_iterations': warmup, 'timed_iterations': iterations,
        'mean_latency_ms': avg * 1000, 'median_latency_ms': p50 * 1000,
        'FPS_mean': 1 / avg if avg > 0 else None,
        'max_cuda_allocated_MiB': (torch.cuda.max_memory_allocated(device) / 2**20)
                                  if device.type == 'cuda' else None,
        'scope': 'model forward only, same preloaded image, excludes disk, transforms, host-to-device transfer and visualization'
    }


def split_summary(rows):
    info = {}
    for split in ('train', 'val', 'test'):
        subset = [r for r in rows if r['split'] == split]
        info[split] = {
            'images': len(subset),
            'OK_images': sum(r['status'] == 'OK' for r in subset),
            'NG_images': sum(r['status'] == 'NG' for r in subset),
            'NG_images_with_boxes': sum(r['status'] == 'NG' and bool(r['boxes']) for r in subset),
            'NG_images_missing_mask': sum(r['status'] == 'NG' and not r['mask'] for r in subset),
            'NG_images_empty_mask': sum(r['status'] == 'NG' and r['mask'] is not None and not r['boxes'] for r in subset),
            'capture_sets': len({(r['category'],r['status'],r['group_key']) for r in subset}),
        }
    return info


def markdown_report(path, metadata, splits, val_m, test_m, bbox, per_cat, speed, files, history):
    def met(m):
        return f"P **{percent(m['precision'])}**, R **{percent(m['recall'])}**, F1 **{percent(m['F1'])}**, OK-FPR **{percent(m['OK_false_positive_rate'])}**"
    ap_text = percent(bbox['custom_AP50']) if bbox['custom_AP50'] is not None else '미계산'
    lines = [
        '# Real-IAD 30종 통합 Faster R-CNN — 학습 및 테스트 보고서', '',
        f"- 생성 시각: {metadata['date']}",
        f"- 모델: Faster R-CNN ResNet-50 FPN (Torchvision)",
        '- 검출 클래스: `background=0`, `defect=1` (30개 **제품 종류**를 묶은 단일 불량 클래스)',
        f"- 장비: `{speed['gpu_name'] or speed['device']}` | Torch `{metadata['torch_version']}` | Torchvision `{metadata['torchvision_version']}`",
        f"- 지정 학습 설정: {metadata['requested_epochs']} Epoch / Batch {metadata['batch_size']} / seed {metadata['seed']}",
        f"- 평가 가중치: `{files['weights']}` | 체크포인트 Epoch: {metadata['best_epoch']}",
        f"- 원본 데이터: `{metadata['data_root']}`", '',
        f"**표본 실험 주의:** 제품별 Train OK {metadata['sample_train_ok_sets_per_product']}세트 + "
        f"NG {metadata['sample_train_ng_sets_per_product']}세트를 선택했다. "
        f"Validation/Test는 각각 OK·NG {metadata['sample_val_sets_per_status_per_product']}세트 / "
        f"{metadata['sample_test_sets_per_status_per_product']}세트를 사용했다. "
        '아래 점수는 전체 Real-IAD 벤치마크 점수가 아니다.', '',
        '## 1. 데이터 구성', '',
        '| 분할 | 전체 이미지 | OK 이미지 | NG 이미지 | NG 정답 BBox 있음 | Mask 없는 NG | 5시점 촬영 세트 |',
        '|---|---:|---:|---:|---:|---:|---:|',
    ]
    for split, s in splits.items():
        lines.append(f"| {split} | {s['images']:,} | {s['OK_images']:,} | {s['NG_images']:,} | {s['NG_images_with_boxes']:,} | {s['NG_images_missing_mask']:,} | {s['capture_sets']:,} |")
    lines += [
        '',
        '데이터는 제품 카테고리와 `S번호`를 기준으로 분할했다. `S번호`가 실제 물리적 개체 식별자인지는 확인되지 않았으므로 **완전한 개체 독립성은 보증하지 않는다**.',
        'NG지만 유효한 Mask BBox가 없는 이미지는 BBox 학습·평가에서 제외한다. 그러나 OK/NG 5시점 촬영 세트 판정에는 유지한다.',
        '', '## 2. 5시점 촬영 세트 단위 OK/NG 성능', '',
        f"- Validation에서 선택한 임계값: **{metadata['threshold']:.2f}** (5시점 최고 결함 점수 ≥ 임계값이면 NG)",
        f"- Validation: {met(val_m)}",
        f"- **Test:** {met(test_m)}", '',
        '| 실제 / 예측 | NG로 예측 | OK로 예측 |', '|---|---:|---:|',
        f"| 실제 NG | TP {test_m['TP']:,} | FN {test_m['FN']:,} |",
        f"| 실제 OK | FP {test_m['FP']:,} | TN {test_m['TN']:,} |",
        '', '## 3. 결함 BBox 위치 검출 성능', '',
        '- BBox 매칭: 예측/정답 간 IoU ≥ 0.5, 점수 내림차순 1:1 매칭',
        f"- Precision@IoU0.5: **{percent(bbox['precision_iou50'])}**",
        f"- Recall@IoU0.5: **{percent(bbox['recall_iou50'])}**",
        f"- BBox TP/FP/FN: {bbox['TP']:,} / {bbox['FP']:,} / {bbox['FN']:,}",
        f"- Custom AP50 (101-point): **{ap_text}**",
        f"- 평가 가능한 BBox 정답: {bbox['ground_truth_boxes']:,}개, 평가 제외 NG 시점: {bbox['skipped_ng_without_positive_mask']:,}장",
        '- **주의:** Custom AP50은 Torchvision이 반환한 검출 결과를 이용한 근사 계산이며 정식 COCO mAP와 같지 않다. COCO mAP50:95는 이 보고서에서 산출하지 않는다.',
        '', '## 4. 모델 용량과 처리 속도', '',
        f"- 선택된 가중치 파일 크기: **{files['weights_mb']:.2f} MB** ({files['weights_mib']:.2f} MiB)",
        f"- 학습용 최신 체크포인트 크기: {files['checkpoint_mb']:.2f} MB" if files['checkpoint_mb'] is not None else '- 학습용 체크포인트: 없음',
        f"- 총 파라미터: {metadata['parameters']:,}개 (학습 가능 {metadata['trainable_parameters']:,}개)",
        f"- 순수 모델 추론 지연시간: **{speed['mean_latency_ms']:.2f} ms/이미지** (중앙값 {speed['median_latency_ms']:.2f} ms)",
        f"- 순수 모델 추론 FPS (batch 1): **{speed['FPS_mean']:.2f} FPS**",
        f"- 측정 조건: `{speed['image_width']}×{speed['image_height']}` 입력, warmup {speed['warmup_iterations']}회 + 측정 {speed['timed_iterations']}회, 같은 이미지를 장치에 미리 올려 반복 추론",
    ]
    if speed['max_cuda_allocated_MiB'] is not None:
        lines.append(f"- 해당 프로세스의 CUDA 최대 allocated 메모리: {speed['max_cuda_allocated_MiB']:.1f} MiB")
    lines += [
        '- FPS는 **디스크 읽기·전처리·GPU 전송·시각화 시간을 제외한 모델 forward 속도**다. 실제 제조라인 처리량이 아니고, 다른 GPU 작업이 동시에 수행되면 값이 달라질 수 있다.',
        '', '## 5. 30개 제품별 5시점 테스트 성능', '',
        '| 제품 | 세트 수 | Precision | Recall | F1 | OK-FPR | BBox P@0.5 | BBox R@0.5 |',
        '|---|---:|---:|---:|---:|---:|---:|---:|'
    ]
    for c in per_cat:
        lines.append(f"| {c['category']} | {c['groups']:,} | {percent(c['precision'])} | {percent(c['recall'])} | {percent(c['F1'])} | {percent(c['OK_false_positive_rate'])} | {percent(c['bbox_precision_iou50'])} | {percent(c['bbox_recall_iou50'])} |")
    lines += ['', '## 6. 학습 기록', '']
    if history:
        lines += [f"- 기록된 Epoch: {len(history)}", f"- 마지막 기록의 학습 Loss: {float(history[-1]['train_loss']):.5f}",
                  f"- 학습 누적 시간(기록 기준): {sum(float(h['seconds']) for h in history)/3600:.2f}시간",
                  '', '| Epoch | 학습 평균 Loss | 해당 Epoch 시간(s) | 소규모 Validation F1 |',
                  '|---:|---:|---:|---:|']
        for h in history:
            lines.append(f"| {h['epoch']} | {h['train_loss']} | {h['seconds']} | {h['val_sample_f1'] or '—'} |")
    else:
        lines.append('사용 가능한 학습 기록이 없음. 가중치만으로 Epoch별 Loss를 복원할 수 없다.')
    lines += ['', '## 7. 생성 결과', '',
              '- `experiment_report.md`: 이 보고서',
              '- `test_metrics.json`: 전반적인 성능·속도·모델 용량',
              '- `per_category_metrics.csv`: 30개 제품별 수치',
              '- `per_capture_set_predictions.csv`: 5시점 세트별 점수와 OK/NG 예측',
              '- `per_image_predictions.csv`: 개별 시점의 점수와 검출 개수',
              '- `prediction_examples.jpg`: 일부 예측 BBox 시각화',
              '- `train_history.csv`: Epoch별 학습 기록 (있을 경우)',
              '', '## 8. 해석할 때의 한계', '',
              '1. 결함 종류 8종을 구분하는 다중 클래스 검출기가 아니라 단일 `defect` 클래스 검출기다.',
              '2. Mask의 연결 성분을 그대로 BBox로 바꾸므로 미세한 분리 성분이 다수의 박스로 생성될 수 있다. 원본 Mask와 표본 대조가 필요하다.',
              '3. 유효 결함 주석이 없는 NG 시점은 위치 검출 성능 계산에서 제외한다. 이 때문에 검출 지표가 전체 NG 데이터를 대표하지 않을 수 있다.',
              '4. 5시점 세트의 OK/NG 라벨은 프레임별 BBox 정답과 같지 않다. 촬영 세트와 실물 제품 ID도 혼동하면 안 된다.',
              '5. 이 실험은 자체 분할이며 Real-IAD 공식 benchmark 점수와 직접 비교할 수 없다.',
              '6. 임계값과 최적 Epoch는 Validation을 통해 결정했고 Test에 맞춰 변경하지 않았다.',
              '', '---', '', f"SHA256(데이터 manifest): `{metadata['manifest_sha256']}`", ''
    ]
    path.write_text('\n'.join(lines), encoding='utf-8')


def run(root: Path, out: Path, args):
    if not root.is_dir():
        raise FileNotFoundError(f'Data root does not exist: {root}')
    out.mkdir(parents=True, exist_ok=True)
    say('[CONFIG] Data:', root)
    say('[CONFIG] Results:', out)
    say(f'[CONFIG] 30 products, per-product training 5-view sets: OK={args.train_ok_sets}, NG={args.train_ng_sets}; epochs={args.epochs}, batch={args.batch_size}')
    if args.eval_only and not (out / 'all30_manifest.json').is_file():
        raise FileNotFoundError('Evaluation requires the ORIGINAL all30_manifest.json from training. Refusing to invent a new test split.')
    records = load_or_create_manifest(root, out, args.seed, args)
    draw_preview(root, records, out)
    digest = manifest_digest(out)
    train_records = training_rows(records)
    val_records = eval_rows(records, 'val')
    test_records = eval_rows(records, 'test')
    mini_val = sample_validation_rows(records, args.val_groups_per_category_status, args.seed)
    say(f'[DATA] train supervision={len(train_records):,}; val={len(val_records):,}; test={len(test_records):,}')
    if args.prepare_only:
        say('[DONE] Data prepared only (no GPU training).')
        return

    device = pick_device(args.device, args.min_free_gb)
    latest = out / 'checkpoint_latest.pt'
    best = out / 'best_model_weights.pt'
    history = []
    best_epoch = None
    if not args.eval_only:
        if latest.is_file():
            say('[RESUME] Loading:', latest)
            cp = torch.load(latest, map_location='cpu', weights_only=True)
            if cp.get('manifest_sha') != digest or cp.get('batch_size') != args.batch_size:
                raise RuntimeError('Checkpoint manifest or batch size does not match. Use a different --out.')
            model = make_model(pretrained=False)
            model.load_state_dict(cp['model'])
            start_epoch = int(cp['epoch']) + 1
            best_f1 = float(cp.get('best_f1', -1.0))
            best_fpr = float(cp.get('best_fpr', 1.0))
            best_epoch = int(cp.get('best_epoch', 0))
            history = cp.get('history', [])
        else:
            say('[TRAIN] No checkpoint: initializing from COCO pretraining')
            cp = None
            model = make_model(pretrained=True)
            start_epoch = 1
            best_f1, best_fpr, best_epoch = -1., 1., 0
        model.to(device)
        optim = torch.optim.SGD([p for p in model.parameters() if p.requires_grad],
                                lr=0.002, momentum=0.9, weight_decay=0.0005)
        schedule = torch.optim.lr_scheduler.MultiStepLR(optim,
                        milestones=[max(1, round(args.epochs*0.6)), max(2, round(args.epochs*0.8))], gamma=0.1)
        if cp is not None:
            optim.load_state_dict(cp['optimizer'])
            schedule.load_state_dict(cp['scheduler'])
            if start_epoch <= args.epochs:
                say(f'[RESUME] Epoch {start_epoch}/{args.epochs}')
            else:
                say(f'[RESUME] Already at epoch {start_epoch - 1}, skipping training to report')
        train_loader = DataLoader(BoxDataset(train_records, root), batch_size=args.batch_size,
                                  shuffle=True, num_workers=args.workers, collate_fn=collate)
        for ep in range(start_epoch, args.epochs + 1):
            t0 = time.monotonic()
            model.train()
            epoch_loss = 0.0
            say(f'[TRAIN] Epoch {ep}/{args.epochs}, steps={len(train_loader):,}')
            for step, (images, targets) in enumerate(train_loader, 1):
                try:
                    img_gpu = [im.to(device) for im in images]
                    trg_gpu = [{k: v.to(device) for k, v in t.items()} for t in targets]
                    loss_map = model(img_gpu, trg_gpu)
                    loss = sum(loss_map.values())
                    if not torch.isfinite(loss):
                        raise RuntimeError(f'Non-finite Loss epoch={ep}, step={step}, value={loss.item()}')
                    optim.zero_grad(set_to_none=True)
                    loss.backward()
                    optim.step()
                except torch.cuda.OutOfMemoryError as exc:
                    raise RuntimeError(f'GPU VRAM 부족. 저장된 마지막 Epoch 체크포인트는 {latest}입니다. GPU 확보 후 같은 명령으로 재개하세요.') from exc
                epoch_loss += float(loss.item())
                if step % args.log_every == 0 or step == len(train_loader):
                    say(f'[TRAIN] Epoch {ep}/{args.epochs} | {step:,}/{len(train_loader):,} | avg_loss={epoch_loss/step:.5f}')
            schedule.step()
            v_f1, v_thr = '', ''
            if ep % args.val_every == 0 or ep == args.epochs:
                g, _ = evaluate_stream(model, mini_val, root, device, args.batch_size, workers=args.workers)
                thr = best_threshold(g)
                vm = product_metrics(g, thr)
                v_f1, v_thr = vm['F1'], thr
                say(f'[VAL SAMPLE] epoch={ep} threshold={thr:.2f} F1={v_f1:.4f}, FPR={vm["OK_false_positive_rate"]:.4f}')
                if (v_f1, -vm['OK_false_positive_rate']) > (best_f1, -best_fpr):
                    best_f1, best_fpr, best_epoch = v_f1, vm['OK_false_positive_rate'], ep
                    save_checkpoint(best, model.state_dict())
                    say('[BEST] Saved:', best)
            history.append({'epoch': ep, 'train_loss': round(epoch_loss / len(train_loader), 7),
                            'seconds': round(time.monotonic() - t0, 1),
                            'val_sample_f1': v_f1, 'val_sample_threshold': v_thr})
            write_csv_loss(out / 'train_history.csv', history)
            save_checkpoint(latest, {'epoch': ep, 'batch_size': args.batch_size, 'manifest_sha': digest,
                                     'model': model.state_dict(), 'optimizer': optim.state_dict(),
                                     'scheduler': schedule.state_dict(), 'best_f1': best_f1,
                                     'best_fpr': best_fpr, 'best_epoch': best_epoch, 'history': history})
            say(f'[CHECKPOINT] epoch={ep}, saved {latest}')
        del train_loader, optim, schedule
    else:
        say('[EVAL ONLY] No training will run')
        model = make_model(pretrained=False)

    if best.exists():
        load_weights_file(model, best)
        source = best
    elif latest.exists():
        cp = torch.load(latest, map_location='cpu', weights_only=True)
        if cp.get('manifest_sha') != digest:
            raise RuntimeError('Checkpoint vs current manifest mismatch; refusing test.')
        model.load_state_dict(cp['model'])
        best_epoch = int(cp['epoch'])
        history = cp.get('history', history)
        source = out / 'eval_model_weights.pt'
        save_checkpoint(source, model.state_dict())
        say('[WARN] Best weights missing: using latest checkpoint weights extracted to', source)
        del cp
    else:
        raise FileNotFoundError(f'No best_model_weights.pt or checkpoint_latest.pt in {out}')
    if best_epoch is None:
        if latest.exists():
            cp_meta = torch.load(latest, map_location='cpu', weights_only=True)
            if cp_meta.get('manifest_sha') == digest:
                best_epoch = cp_meta.get('best_epoch', cp_meta.get('epoch'))
                history = cp_meta.get('history', history)
            del cp_meta
    if not history and (out / 'train_history.csv').exists():
        with (out / 'train_history.csv').open('r', encoding='utf-8') as fh:
            history = list(csv.DictReader(fh))
    model.to(device).eval()
    say('[VAL] Full validation inference for threshold calibration...')
    val_groups, _ = evaluate_stream(model, val_records, root, device, args.batch_size, workers=args.workers)
    threshold = best_threshold(val_groups)
    validation = product_metrics(val_groups, threshold)
    atomic_json(out / 'inference_config.json', {'threshold': threshold, 'best_epoch': best_epoch,
                                                 'method': 'Validation F1 max, tie break by lower OK FPR',
                                                 '5view_aggregation': 'max confidence',
                                                 'num_classes': 2})
    say(f'[VAL] threshold={threshold:.2f} | F1={validation["F1"]:.4f}')
    say('[TEST] Held-out test evaluation ...')
    groups, bbox, per_cat, group_rows, image_rows, examples = detailed_test(
        model, test_records, root, device, args.batch_size, args.workers, threshold,
        compute_ap=not args.skip_ap, example_count=args.example_count)
    test = product_metrics(groups, threshold)
    say(f'[TEST] 5-view F1={test["F1"]:.4f}, Recall={test["recall"]:.4f}, OK-FPR={test["OK_false_positive_rate"]:.4f}')
    say(f'[TEST] BBox Precision={bbox["precision_iou50"]:.4f}, Recall={bbox["recall_iou50"]:.4f}, custom_AP50={bbox["custom_AP50"]}')
    say('[SPEED] Running batch-1 inference benchmark ...')
    speed = benchmark(model, root, test_records, device, args.warmup, args.benchmark_iters)
    weights_b = source.stat().st_size
    ckpt_b = latest.stat().st_size if latest.exists() else None
    sizes = {'weights': str(source), 'weights_mb': weights_b / 1e6, 'weights_mib': weights_b / 2**20,
             'checkpoint_mb': ckpt_b / 1e6 if ckpt_b is not None else None}
    import torchvision
    meta = {'date': datetime.now().astimezone().isoformat(timespec='seconds'),
            'data_root': str(root), 'requested_epochs': args.epochs, 'batch_size': args.batch_size,
            'seed': args.seed, 'best_epoch': best_epoch, 'threshold': threshold,
            'torch_version': str(torch.__version__), 'torchvision_version': str(torchvision.__version__),
            'parameters': sum(p.numel() for p in model.parameters()),
            'trainable_parameters': sum(p.numel() for p in model.parameters() if p.requires_grad),
            'manifest_sha256': digest, 'sampled_run': True,
            'sample_train_ok_sets_per_product': args.train_ok_sets,
            'sample_train_ng_sets_per_product': args.train_ng_sets,
            'sample_val_sets_per_status_per_product': args.val_sets_per_status,
            'sample_test_sets_per_status_per_product': args.test_sets_per_status}
    result = {'metadata': meta, 'split': split_summary(records),
              'validation_5view': validation, 'test_5view': test,
              'test_bbox_iou50': bbox, 'inference_benchmark': speed, 'files': sizes,
              'evaluation_protocol': 'SAMPLED sets from original custom 30-product group split; 5-view max; missing-mask NG excluded from box matching'}
    atomic_json(out / 'test_metrics.json', result)
    csv_atomic(out / 'per_category_metrics.csv', list(per_cat[0].keys()), per_cat)
    csv_atomic(out / 'per_capture_set_predictions.csv', list(group_rows[0].keys()), group_rows)
    csv_atomic(out / 'per_image_predictions.csv', list(image_rows[0].keys()), image_rows)
    visual = save_example_grid(root, examples, out)
    md = out / 'experiment_report.md'
    markdown_report(md, meta, split_summary(records), validation, test, bbox, per_cat, speed, sizes, history)
    say(f'[REPORT] {md.resolve()}')
    if visual:
        say(f'[EXAMPLES] {visual.resolve()}')
    say(f'[SPEED] {speed["FPS_mean"]:.2f} FPS | {speed["mean_latency_ms"]:.2f} ms | {sizes["weights_mb"]:.2f} MB')
    say('[DONE] Train/test/report pipeline complete.')


def parse_args():
    parser = argparse.ArgumentParser(description='Real-IAD 30-product Faster R-CNN: sampled OK 10 + NG 10 capture sets, CPU, Markdown')
    parser.add_argument('--data-root', type=Path, default=Path(os.environ.get('REALIAD_ROOT', DEFAULT_DATA_ROOT)))
    parser.add_argument('--out', type=Path, default=DEFAULT_OUT,
                        help='Separate NEW output directory: existing full run remains untouched')
    parser.add_argument('--epochs', type=int, default=50)
    parser.add_argument('--source-manifest', type=Path, default=DEFAULT_SOURCE_MANIFEST,
                        help='The PREVIOUS full 151050-image manifest; not modified')
    parser.add_argument('--train-ok-sets', type=int, default=10)
    parser.add_argument('--train-ng-sets', type=int, default=10)
    parser.add_argument('--val-sets-per-status', type=int, default=3)
    parser.add_argument('--test-sets-per-status', type=int, default=3)
    parser.add_argument('--batch-size', type=int, default=1)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--workers', type=int, default=0)
    parser.add_argument('--log-every', type=int, default=50)
    parser.add_argument('--val-every', type=int, default=10)
    parser.add_argument('--val-groups-per-category-status', type=int, default=2)
    parser.add_argument('--warmup', type=int, default=5)
    parser.add_argument('--benchmark-iters', type=int, default=20)
    parser.add_argument('--example-count', type=int, default=12)
    parser.add_argument('--skip-ap', action='store_true', help='Skip custom AP50 for lower memory use')
    parser.add_argument('--device', choices=['cuda', 'cpu'], default='cpu')
    parser.add_argument('--min-free-gb', type=float, default=6.0)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--prepare-only', action='store_true')
    mode.add_argument('--eval-only', action='store_true', help='Use existing weights; skip training')
    opts = parser.parse_args()
    for name in ('epochs', 'batch_size', 'val_every', 'log_every', 'val_groups_per_category_status', 'benchmark_iters',
                 'train_ok_sets', 'train_ng_sets', 'val_sets_per_status', 'test_sets_per_status'):
        if getattr(opts, name) < 1:
            parser.error(f'--{name.replace("_", "-")} must be >= 1')
    if opts.warmup < 0 or opts.example_count < 0:
        parser.error('warmup and example-count must be >= 0')
    return opts


if __name__ == '__main__':
    args = parse_args()
    torch.manual_seed(args.seed)
    random.seed(args.seed)
    np.random.seed(args.seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(args.seed)
    run(args.data_root.expanduser().resolve(), args.out.expanduser().resolve(), args)
