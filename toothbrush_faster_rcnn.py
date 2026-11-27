"""Real-IAD toothbrush: group-safe Faster R-CNN baseline.

Examples (Ubuntu/WSL, inside the project environment):
  python toothbrush_faster_rcnn.py --data-root '/mnt/c/.../data' --mode prepare
  python toothbrush_faster_rcnn.py --data-root '/mnt/c/.../data' --mode preview
  python toothbrush_faster_rcnn.py --data-root '/mnt/c/.../data' --mode train --epochs 1 --train-limit 30 --eval-limit-groups 6
  python toothbrush_faster_rcnn.py --data-root '/mnt/c/.../data' --mode evaluate --eval-limit-groups 6

The official Real-IAD benchmark split may differ from this custom *supervised*
train/val/test split. Never compare metrics to published official benchmarks directly.
"""
from __future__ import annotations
import argparse
import json
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw
import torch
from torch.utils.data import Dataset, DataLoader
from torchvision.transforms.functional import to_tensor
from torchvision.models.detection import (
    fasterrcnn_resnet50_fpn,
    FasterRCNN_ResNet50_FPN_Weights,
)
from torchvision.models.detection.faster_rcnn import FastRCNNPredictor


def group_key_from_name(filename: str) -> tuple[str, str]:
    stem = Path(filename).stem
    match = re.search(r"_C([1-5])_", stem)
    if match is None:
        raise ValueError(f"Cannot parse C1-C5 view from filename: {filename}")
    return re.sub(r"_C[1-5]_", "_", stem, count=1), f"C{match.group(1)}"


def boxes_from_mask(mask_path: Path) -> list[list[float]]:
    with Image.open(mask_path) as mask_im:
        mask = np.asarray(mask_im.convert("L"))
    binary = np.ascontiguousarray((mask > 0).astype(np.uint8))
    n, _labels, stats, _centers = cv2.connectedComponentsWithStats(binary, connectivity=8)
    boxes = []
    # Preserve every annotated connected component; inspect tiny/fragmented masks.
    for k in range(1, n):
        x, y, w, h, area = [int(v) for v in stats[k]]
        if area > 0 and w > 0 and h > 0:
            boxes.append([float(x), float(y), float(x + w), float(y + h)])
    return boxes


def build_manifest(root: Path, out: Path, seed: int) -> None:
    folder = root / "toothbrush"
    if not folder.is_dir():
        raise FileNotFoundError(f"toothbrush folder not found: {folder}")

    rows = []
    for status in ("OK", "NG"):
        base = folder / status
        paths = sorted(p for p in base.rglob("*") if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg"}) if base.is_dir() else []
        if not paths:
            raise FileNotFoundError(f"No JPG images found under {base}")
        for path in paths:
            group_key, view = group_key_from_name(path.name)
            mask_path = path.with_suffix(".png")
            has_mask = status == "NG" and mask_path.is_file()
            boxes = boxes_from_mask(mask_path) if has_mask else ([] if status == "OK" else None)
            rows.append({
                "image": path.relative_to(root).as_posix(),
                "mask": mask_path.relative_to(root).as_posix() if has_mask else None,
                "status": status,
                "sample_id": path.parent.name,
                "group_key": group_key,
                "view": view,
                "boxes": boxes,
            })

    groups = defaultdict(list)
    for r in rows:
        groups[(r["status"], r["group_key"])].append(r["view"])
    bad = [(k, views) for k, views in groups.items() if len(views) != 5 or set(views) != {f"C{i}" for i in range(1, 6)}]
    if bad:
        print("First incomplete/duplicate camera groups:", bad[:5])
        raise ValueError(f"Cannot assemble five-view samples for {len(bad)} groups. Fix file grouping before training.")

    # Conservative: same Sxxxx (across NG defect codes and across OK/NG)
    # stays in the same split. This is a *candidate* physical-object key.
    sample_ids = sorted(set(r["sample_id"] for r in rows))
    if len(sample_ids) < 6:
        raise ValueError("Need at least 6 distinct sample_ids for stable train/val/test splits")
    rng = random.Random(seed)
    rng.shuffle(sample_ids)
    n = len(sample_ids)
    n_test = max(1, round(n * 0.15))
    n_val = max(1, round(n * 0.15))
    test_set = set(sample_ids[:n_test])
    val_set = set(sample_ids[n_test:n_test + n_val])
    for r in rows:
        r["split"] = "test" if r["sample_id"] in test_set else "val" if r["sample_id"] in val_set else "train"
    assert not (test_set & val_set)
    out.mkdir(parents=True, exist_ok=True)
    manifest = out / "toothbrush_manifest.json"
    manifest.write_text(json.dumps({"data_root_hint": str(root), "seed": seed, "rows": rows}, ensure_ascii=False, indent=2), encoding="utf-8")

    for sp in ("train", "val", "test"):
        subset = [r for r in rows if r["split"] == sp]
        c = Counter(r["status"] for r in subset)
        annotated = sum(r["status"] == "NG" and bool(r["boxes"]) for r in subset)
        missing = sum(r["status"] == "NG" and r["mask"] is None for r in subset)
        empty = sum(r["status"] == "NG" and r["mask"] is not None and not r["boxes"] for r in subset)
        print(f"{sp:5} images={len(subset):5} OK={c['OK']:5} NG={c['NG']:5} NG+boxes={annotated:5} NG no-mask={missing:5} NG empty-mask={empty}")
    print(f"5-view sets: {len(groups)}; sample_id groups: {n}; saved: {manifest}")
    print("Note: NG without a valid positive mask is NOT silently treated as OK for supervised box training.")


def load_manifest(out: Path):
    p = out / "toothbrush_manifest.json"
    if not p.is_file():
        raise FileNotFoundError(f"Run --mode prepare first. Missing: {p}")
    return json.loads(p.read_text(encoding="utf-8"))["rows"]


class DefectDataset(Dataset):
    def __init__(self, rows, root):
        self.rows = rows
        self.root = root

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, idx):
        rec = self.rows[idx]
        with Image.open(self.root / rec["image"]) as pil:
            image = to_tensor(pil.convert("RGB"))
        if rec["boxes"] is None:
            # Allows test-only inference; these entries must be skipped for bbox metrics.
            boxes = []
        else:
            boxes = rec["boxes"]
        t_boxes = torch.tensor(boxes, dtype=torch.float32).reshape(-1, 4)
        target = {
            "boxes": t_boxes,
            "labels": torch.ones((len(boxes),), dtype=torch.int64),
            "image_id": torch.tensor(idx),
            "area": (t_boxes[:, 2] - t_boxes[:, 0]) * (t_boxes[:, 3] - t_boxes[:, 1]),
            "iscrowd": torch.zeros((len(boxes),), dtype=torch.int64),
        }
        return image, target


def collate(batch):
    return tuple(zip(*batch))


def model_factory(pretrained: bool):
    weights = FasterRCNN_ResNet50_FPN_Weights.DEFAULT if pretrained else None
    model = fasterrcnn_resnet50_fpn(
        weights=weights, weights_backbone=None, min_size=800, max_size=1333
    )
    n_features = model.roi_heads.box_predictor.cls_score.in_features
    model.roi_heads.box_predictor = FastRCNNPredictor(n_features, 2)  # bg=0, defect=1
    return model


def select_rows(rows, split, training, limit, seed=42):
    part = [r for r in rows if r["split"] == split]
    if training:
        part = [r for r in part if r["status"] == "OK" or (r["status"] == "NG" and bool(r["boxes"]))]
        if limit and len(part) > limit:
            # Preserve some positives and negatives in a tiny smoke test.
            normals = [r for r in part if r["status"] == "OK"]
            positives = [r for r in part if r["status"] == "NG"]
            rng = random.Random(seed)
            rng.shuffle(normals)
            rng.shuffle(positives)
            n_pos = min(len(positives), limit // 2)
            n_ok = min(len(normals), limit - n_pos)
            part = positives[:n_pos] + normals[:n_ok]
            rng.shuffle(part)
    elif limit:  # limit is number of 5-view sets, not number of images
        by_status = {st: [] for st in ("OK", "NG")}
        seen = set()
        for r in part:
            k = (r["status"], r["group_key"])
            if k not in seen:
                seen.add(k)
                by_status[r["status"]].append(k)
        rng = random.Random(seed)
        for group_list in by_status.values():
            rng.shuffle(group_list)
        n_ng = min(len(by_status["NG"]), limit // 2)
        n_ok = min(len(by_status["OK"]), limit - n_ng)
        selected = set(by_status["NG"][:n_ng] + by_status["OK"][:n_ok])
        part = [r for r in part if (r["status"], r["group_key"]) in selected]
    return part


def prediction_records(model, records, root, device, batch_size=2):
    loader = DataLoader(DefectDataset(records, root), batch_size=batch_size, shuffle=False, num_workers=0, collate_fn=collate)
    model.eval()
    results = []
    with torch.inference_mode():
        for img_batch, _targets in loader:
            preds = model([im.to(device) for im in img_batch])
            for pred in preds:
                results.append({
                    "boxes": pred["boxes"].detach().cpu().tolist(),
                    "scores": pred["scores"].detach().cpu().tolist(),
                })
    return results


def group_scores(records, preds):
    groups = {}
    for rec, pred in zip(records, preds):
        key = (rec["status"], rec["group_key"])
        if key not in groups:
            groups[key] = {"true": int(rec["status"] == "NG"), "score": 0.0, "views": set()}
        groups[key]["score"] = max(groups[key]["score"], max(pred["scores"], default=0.0))
        groups[key]["views"].add(rec["view"])
    incomplete = sum(len(g["views"]) != 5 for g in groups.values())
    if incomplete:
        raise ValueError(f"Incomplete 5-view groups in evaluation: {incomplete}")
    return groups


def classification_metrics(groups, threshold):
    tp = fp = fn = tn = 0
    for g in groups.values():
        predicted = int(g["score"] >= threshold)
        true = g["true"]
        if true and predicted: tp += 1
        elif not true and predicted: fp += 1
        elif true and not predicted: fn += 1
        else: tn += 1
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    fpr = fp / (fp + tn) if fp + tn else 0.0
    return {"TP":tp,"FP":fp,"FN":fn,"TN":tn,"precision":prec,"recall":rec,"F1":f1,"OK_false_positive_rate":fpr}


def choose_threshold(groups):
    thresholds = [round(t * 0.05, 2) for t in range(2, 20)]
    best = max(thresholds, key=lambda t: (classification_metrics(groups, t)["F1"], -classification_metrics(groups, t)["OK_false_positive_rate"]))
    return best


def iou(box1, box2):
    x1 = max(box1[0], box2[0]); y1 = max(box1[1], box2[1])
    x2 = min(box1[2], box2[2]); y2 = min(box1[3], box2[3])
    inter = max(0.0, x2-x1) * max(0.0, y2-y1)
    a = max(0.0, box1[2]-box1[0]) * max(0.0, box1[3]-box1[1])
    b = max(0.0, box2[2]-box2[0]) * max(0.0, box2[3]-box2[1])
    return inter / (a+b-inter) if a+b-inter > 0 else 0.0


def bbox_metrics(records, preds, threshold):
    tp = fp = fn = skipped_ng = 0
    for row, pred in zip(records, preds):
        if row["status"] == "NG" and (row["mask"] is None or not row["boxes"]):
            skipped_ng += 1
            continue
        truths = row["boxes"] or []
        matched = set()
        candidates = sorted(((b,s) for b,s in zip(pred["boxes"], pred["scores"]) if s >= threshold), key=lambda p:-p[1])
        for box, _score in candidates:
            best_iou, best_idx = 0.0, None
            for j, gt in enumerate(truths):
                if j not in matched:
                    v = iou(box, gt)
                    if v > best_iou:
                        best_iou, best_idx = v, j
            if best_idx is not None and best_iou >= 0.5:
                matched.add(best_idx); tp += 1
            else:
                fp += 1
        fn += len(truths) - len(matched)
    precision = tp/(tp+fp) if tp+fp else 0.0
    recall = tp/(tp+fn) if tp+fn else 0.0
    return {"bbox_TP":tp, "bbox_FP":fp, "bbox_FN":fn, "bbox_precision_at_IoU_0.5":precision,"bbox_recall_at_IoU_0.5":recall, "NG_views_skipped_no_verified_positive_bbox":skipped_ng}


def preview(root, out, rows):
    pos = next((r for r in rows if r["status"] == "NG" and r["boxes"]), None)
    neg = next((r for r in rows if r["status"] == "OK"), None)
    if not pos or not neg:
        raise ValueError("Preview requires at least one positive-mask NG and one OK image")
    sheet = Image.new("RGB", (1024, 570), "#ffffff")
    draw = ImageDraw.Draw(sheet)
    for i, (r, title) in enumerate(((neg, "OK: 0 defect boxes"),(pos, "NG: mask-derived defect boxes"))):
        with Image.open(root / r["image"]) as im:
            rgb = im.convert("RGB")
        W, H = rgb.size
        display = rgb.resize((500, 500))
        d = ImageDraw.Draw(display)
        for x1,y1,x2,y2 in (r["boxes"] or []):
            d.rectangle((x1*500/W,y1*500/H,x2*500/W,y2*500/H), outline="#e43d30",width=3)
        sheet.paste(display, (i*512+6,42))
        draw.text((i*512+7,12), title, fill="black")
    p = out / "bbox_preview.png"
    sheet.save(p)
    print(f"Saved: {p}")


def train(root, out, rows, epochs, batch_size, train_limit, eval_limit_groups):
    records = select_rows(rows, "train", training=True, limit=train_limit)
    val_records = select_rows(rows, "val", training=False, limit=eval_limit_groups)
    if not records or not val_records:
        raise ValueError("No data in train or validation splits. Run prepare.")
    if not any(r["status"] == "NG" for r in records):
        raise ValueError("No labeled NG training images. Check masks.")
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Device: {device}; train images: {len(records)}; val images: {len(val_records)}")
    if device.type == "cpu": print("WARNING: CPU Faster R-CNN can be very slow. Use GPU for actual training.")
    model = model_factory(pretrained=True).to(device)
    model.train()
    loader = DataLoader(DefectDataset(records, root), batch_size=batch_size, shuffle=True, num_workers=0, collate_fn=collate)
    optimizer = torch.optim.SGD([p for p in model.parameters() if p.requires_grad], lr=0.002, momentum=0.9, weight_decay=0.0005)
    for epoch in range(1, epochs+1):
        model.train()
        total = 0.0
        for step,(images, targets) in enumerate(loader, 1):
            images = [im.to(device) for im in images]
            targets = [{k:v.to(device) for k,v in t.items()} for t in targets]
            losses = model(images, targets)
            loss = sum(losses.values())
            if not torch.isfinite(loss):
                raise RuntimeError(f"Non-finite training loss {loss.item()}")
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            optimizer.step()
            total += loss.item()
            if step % 20 == 0 or step == len(loader):
                print(f"epoch {epoch}/{epochs}, step {step}/{len(loader)}, avg loss={total/step:.4f}")
    weight_path = out / "toothbrush_fasterrcnn_weights.pt"
    torch.save(model.state_dict(), weight_path)
    print(f"Saved model: {weight_path}")
    print("Validation inference: selecting a product-level threshold (not using test data).")
    predictions = prediction_records(model, val_records, root, device, batch_size)
    groups = group_scores(val_records, predictions)
    threshold = choose_threshold(groups)
    print(f"Validation group-level threshold: {threshold:.2f}")
    print("Validation metrics:", classification_metrics(groups, threshold))
    (out / "inference_config.json").write_text(json.dumps({"threshold":threshold, "num_classes":2, "label_map":{"1":"defect"}}, indent=2), encoding="utf-8")
    return threshold


def evaluate(root, out, rows, batch_size, eval_limit_groups):
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    config_path = out / "inference_config.json"
    if not config_path.is_file(): raise FileNotFoundError("Run --mode train first")
    cfg = json.loads(config_path.read_text(encoding="utf-8"))
    threshold = float(cfg["threshold"])
    model = model_factory(pretrained=False).to(device)
    model.load_state_dict(torch.load(out / "toothbrush_fasterrcnn_weights.pt", map_location=device, weights_only=True))
    records = select_rows(rows, "test", training=False, limit=eval_limit_groups)
    if not records: raise ValueError("No test data")
    print(f"Test images: {len(records)}, 5-view sets: {len(set(r['group_key'] for r in records))}, threshold={threshold:.2f}")
    predictions = prediction_records(model, records, root, device, batch_size)
    groups = group_scores(records, predictions)
    product = classification_metrics(groups, threshold)
    bbox = bbox_metrics(records, predictions, threshold)
    print("Product-level OK/NG metrics:", product)
    print("BBox metrics (IoU>=0.5, available nonempty positive masks + OK):", bbox)
    (out / "test_metrics.json").write_text(json.dumps({"product_level":product,"bbox_level":bbox,"threshold":threshold}, indent=2),encoding="utf-8")
    # Example five-view results from the first test group.
    chosen = next(iter(groups))
    print("\nExample five-view detection scores:", chosen)
    for r,p in zip(records,predictions):
        if (r["status"],r["group_key"]) == chosen:
            print(f"  {r['view']} max_bbox_score={max(p['scores'],default=0.0):.3f} predicted_boxes_at_threshold={sum(s>=threshold for s in p['scores'])}")


def main():
    parser = argparse.ArgumentParser(description="Toothbrush Real-IAD Faster R-CNN experiment")
    parser.add_argument("--mode", choices=["prepare","preview","train","evaluate"], required=True)
    parser.add_argument("--data-root", type=Path, required=True, help="Root containing toothbrush/OK and toothbrush/NG")
    parser.add_argument("--out", type=Path, default=Path("outputs/toothbrush_frcnn"))
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--epochs", type=int, default=3)
    parser.add_argument("--batch-size", type=int, default=2)
    parser.add_argument("--train-limit", type=int, default=0, help="Smoke test: max training images, 0=all")
    parser.add_argument("--eval-limit-groups", type=int, default=0, help="Smoke test: max 5-view sets per evaluation split, 0=all")
    args = parser.parse_args()
    root = args.data_root.expanduser().resolve()
    out = args.out.expanduser().resolve()
    out.mkdir(parents=True, exist_ok=True)
    if args.mode == "prepare":
        build_manifest(root, out, args.seed)
        return
    rows = load_manifest(out)
    if args.mode == "preview": preview(root, out, rows)
    elif args.mode == "train": train(root, out, rows, args.epochs, args.batch_size,args.train_limit,args.eval_limit_groups)
    elif args.mode == "evaluate": evaluate(root, out, rows, args.batch_size,args.eval_limit_groups)


if __name__ == "__main__":
    main()
