"""Real-IAD 30 products / Faster R-CNN single-class defect detection.

ONE COMMAND (inside user's uv project):
    uv run --locked python realiad30_frcnn_auto50.py

Does: source JPG/PNG -> mask-to-box -> leak-cautious split -> preview ->
50-epoch training (batch 1) with per-epoch resumable checkpoints ->
validation-based model selection/threshold -> held-out test evaluation.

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
DEFAULT_OUT = Path('outputs/all30_frcnn_50epochs_batch1')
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


def load_or_create_manifest(root: Path, out: Path, seed: int):
    p = out / 'all30_manifest.json'
    if p.is_file():
        doc = json.loads(p.read_text(encoding='utf-8'))
        if doc['schema'] != 1 or doc['seed'] != seed or Path(doc['root']).resolve() != root.resolve():
            raise RuntimeError('Existing manifest uses a different root/seed/schema. Use a different --out (do not overwrite checkpoints).')
        rows = doc['rows']
        say(f'[PREPARE] Reusing {p}: {len(rows)} image records')
    else:
        rows = build_manifest(root, out, seed)
    return rows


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
        say('[DEVICE] CPU selected: full 30-class / 50-epoch run will be extremely slow.')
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


def run(root: Path, out: Path, args):
    if not root.is_dir():
        raise FileNotFoundError(f'Data root missing: {root}')
    out.mkdir(parents=True, exist_ok=True)
    say('[CONFIG] Root:', root)
    say('[CONFIG] Output:', out)
    say(f'[CONFIG] 30 products, common defect class=1, epochs={args.epochs}, batch_size={args.batch_size}, seed={args.seed}')
    say('[WARNING] This is NOT 30 distinct defect types or 30 separate models.')
    say('[WARNING] Two concurrent GPU trainings can slow down or fail with CUDA OOM.')
    rows = load_or_create_manifest(root, out, args.seed)
    draw_preview(root, rows, out)
    manifest_sha = manifest_digest(out)

    train_records = training_rows(rows)
    val_records = eval_rows(rows, 'val')
    test_records = eval_rows(rows, 'test')
    preview_val = sample_validation_rows(rows, args.val_groups_per_category_status, args.seed)
    say(f'[SPLIT] train_used={len(train_records)}, validation_full={len(val_records)}, test_full={len(test_records)}')
    say(f'[SPLIT] sample validation for checkpoint selection={len(preview_val)} views')
    say('[ANNOTATION] NG with no positive Mask is omitted from box training, but kept in all 5-view classification evaluation.')

    if args.prepare_only:
        say('[PREPARE] Finished (no GPU training requested).')
        return

    device = pick_device(args.device, args.min_free_gb)
    latest = out / 'checkpoint_latest.pt'
    best_path = out / 'best_model_weights.pt'
    optimizer_lr = 0.002
    if latest.is_file():
        say(f'[RESUME] Loading {latest}')
        checkpoint = torch.load(latest, map_location='cpu', weights_only=True)
        if checkpoint.get('manifest_sha') != manifest_sha or checkpoint.get('batch_size') != args.batch_size:
            raise RuntimeError('Checkpoint manifest or batch_size differs. Use separate --out.')
        start_epoch = int(checkpoint['epoch']) + 1
        model = make_model(pretrained=False)
        model.load_state_dict(checkpoint['model'])
    else:
        checkpoint = None
        start_epoch = 1
        model = make_model(pretrained=True)
    model = model.to(device)
    optimizer = torch.optim.SGD([p for p in model.parameters() if p.requires_grad],
                                lr=optimizer_lr, momentum=0.9, weight_decay=0.0005)
    scheduler = torch.optim.lr_scheduler.MultiStepLR(optimizer,
                         milestones=[max(1, round(args.epochs*0.6)), max(2, round(args.epochs*0.8))], gamma=0.1)
    best_f1 = -1.
    best_fpr = 1.
    best_epoch = 0
    history = []
    if checkpoint is not None:
        optimizer.load_state_dict(checkpoint['optimizer'])
        scheduler.load_state_dict(checkpoint['scheduler'])
        best_f1 = float(checkpoint.get('best_f1', -1))
        best_fpr = float(checkpoint.get('best_fpr', 1))
        best_epoch = int(checkpoint.get('best_epoch', 0))
        history = checkpoint.get('history', [])
        if start_epoch <= args.epochs:
            say(f'[RESUME] Continuing at epoch {start_epoch}/{args.epochs}. Best checkpoint epoch {best_epoch}.')
        else:
            say(f'[RESUME] Training already completed through epoch {start_epoch-1}; proceeding to final validation/test.')

    train_loader = DataLoader(BoxDataset(train_records, root), batch_size=args.batch_size,
                              shuffle=True, num_workers=args.workers, collate_fn=collate)
    for epoch in range(start_epoch, args.epochs + 1):
        begin = time.monotonic()
        model.train()
        running = 0.
        say(f'[TRAIN] Epoch {epoch}/{args.epochs} begins: {len(train_loader)} steps | lr={optimizer.param_groups[0]["lr"]:.6g}')
        for step, (images, targets) in enumerate(train_loader, 1):
            try:
                img_gpu = [im.to(device) for im in images]
                target_gpu = [{k: v.to(device) for k, v in t.items()} for t in targets]
                losses = model(img_gpu, target_gpu)
                loss = sum(losses.values())
                if not torch.isfinite(loss):
                    raise RuntimeError(f'Non-finite loss in epoch {epoch}, step {step}: {loss.item()}')
                optimizer.zero_grad(set_to_none=True)
                loss.backward()
                optimizer.step()
            except torch.cuda.OutOfMemoryError as e:
                raise RuntimeError(
                    'CUDA out of memory: the toothbrush process may be using this GPU. '
                    f'The newest saved epoch checkpoint is {latest} (if it exists). '
                    'Wait until GPU memory is free or use a second GPU, then rerun the SAME command to resume.'
                ) from e
            running += float(loss.detach().item())
            if step % args.log_every == 0 or step == len(train_loader):
                say(f'[TRAIN] epoch {epoch}/{args.epochs} step {step}/{len(train_loader)} avg_loss={running/step:.5f}')
        scheduler.step()
        avg_loss = running / len(train_loader)
        val_f1 = ''
        val_threshold = ''
        if epoch % args.val_every == 0 or epoch == args.epochs:
            groups, _ = evaluate_stream(model, preview_val, root, device, args.batch_size, workers=args.workers)
            threshold = best_threshold(groups)
            metrics = product_metrics(groups, threshold)
            val_f1 = metrics['F1']
            val_threshold = threshold
            say(f'[VAL SAMPLE] epoch={epoch}, {len(groups)} 5-view groups, threshold={threshold:.2f}, F1={val_f1:.4f}, OK-FPR={metrics["OK_false_positive_rate"]:.4f}')
            if (val_f1, -metrics['OK_false_positive_rate']) > (best_f1, -best_fpr):
                best_f1, best_fpr, best_epoch = val_f1, metrics['OK_false_positive_rate'], epoch
                save_checkpoint(best_path, model.state_dict())
                say(f'[BEST] Saved model: epoch {epoch} -> {best_path}')
        seconds = round(time.monotonic() - begin, 1)
        history.append({'epoch': epoch, 'train_loss': round(avg_loss, 7), 'seconds': seconds,
                        'val_sample_f1': val_f1, 'val_sample_threshold': val_threshold})
        write_csv_loss(out / 'train_history.csv', history)
        save_checkpoint(latest, {
            'epoch': epoch, 'batch_size': args.batch_size, 'manifest_sha': manifest_sha,
            'model': model.state_dict(), 'optimizer': optimizer.state_dict(),
            'scheduler': scheduler.state_dict(), 'best_f1': best_f1, 'best_fpr': best_fpr,
            'best_epoch': best_epoch, 'history': history,
        })
        say(f'[CHECKPOINT] epoch={epoch}, loss={avg_loss:.5f}, elapsed={seconds:.0f}s, saved={latest}')

    if not best_path.is_file():
        # This should not happen with >= 1 epochs, but supports damaged/missing best files.
        raise FileNotFoundError(f'Best weights missing: {best_path}')
    say(f'[FINAL] Using best validation-sample checkpoint: epoch {best_epoch}')
    load_weights_file(model, best_path)
    model.to(device).eval()
    say('[FINAL VAL] Running inference on all held-out validation views to tune final threshold...')
    full_val_groups, _ = evaluate_stream(model, val_records, root, device, args.batch_size, workers=args.workers)
    threshold = best_threshold(full_val_groups)
    val_metrics = product_metrics(full_val_groups, threshold)
    atomic_json(out / 'inference_config.json', {
        'threshold': threshold, 'model': 'Faster R-CNN ResNet50 FPN', 'num_classes': 2,
        'class_map': {'0': 'background', '1': 'defect'}, 'best_epoch': best_epoch,
        'batch_size': args.batch_size, 'total_epochs_requested': args.epochs,
        'note': 'Custom split; threshold selected on validation, not test.',
    })
    say(f'[FINAL VAL] groups={len(full_val_groups)}, threshold={threshold:.2f}, {val_metrics}')
    say('[FINAL TEST] Running inference on all held-out test views...')
    full_test_groups, test_bbox = evaluate_stream(model, test_records, root, device, args.batch_size,
                                                  threshold=threshold, workers=args.workers)
    test_product = product_metrics(full_test_groups, threshold)
    atomic_json(out / 'test_metrics.json', {
        'model': 'Faster R-CNN ResNet50 FPN', 'product_category_count': 30,
        'defect_class_count': 1, 'best_epoch': best_epoch, 'threshold': threshold,
        'validation_product_level': val_metrics, 'test_product_level': test_product,
        'test_bbox_level': test_bbox,
        'evaluation_protocol': 'Custom group split; product-level by C1..C5 max confidence; missing mask NG ignored only for box metrics',
    })
    say('[RESULT TEST] 5-view OK/NG:', test_product)
    say('[RESULT TEST] BBox:', test_bbox)
    say(f'[DONE] Results saved under {out}')


def parse_args():
    p = argparse.ArgumentParser(description='One-command Real-IAD 30-product Faster R-CNN training+evaluation')
    p.add_argument('--data-root', type=Path, default=DEFAULT_DATA_ROOT)
    p.add_argument('--out', type=Path, default=DEFAULT_OUT)
    p.add_argument('--epochs', type=int, default=50)
    p.add_argument('--batch-size', type=int, default=1)
    p.add_argument('--seed', type=int, default=42)
    p.add_argument('--workers', type=int, default=0,
                   help='0 avoids WSL/Windows filesystem multiprocessing surprises')
    p.add_argument('--log-every', type=int, default=200)
    p.add_argument('--val-every', type=int, default=5)
    p.add_argument('--val-groups-per-category-status', type=int, default=2,
                   help='Mini-validation: 2 five-view sets per product and status (if available)')
    p.add_argument('--device', choices=['cuda', 'cpu'], default='cuda')
    p.add_argument('--min-free-gb', type=float, default=6.0,
                   help='Guard against concurrent GPU OOM; 6 GiB is only a conservative heuristic')
    p.add_argument('--prepare-only', action='store_true', help='Run manifest+preview but not GPU training')
    a = p.parse_args()
    if a.epochs <= 0 or a.batch_size <= 0 or a.log_every <= 0 or a.val_every <= 0 or a.val_groups_per_category_status <= 0:
        p.error('epochs, batch-size, log-every, val-every, val-groups-per-category-status must be positive')
    return a


if __name__ == '__main__':
    opts = parse_args()
    torch.manual_seed(opts.seed)
    random.seed(opts.seed)
    np.random.seed(opts.seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(opts.seed)
    run(opts.data_root.expanduser().resolve(), opts.out.expanduser().resolve(), opts)
