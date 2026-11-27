#!/usr/bin/env python3
"""Compare CPU inference for the trained Release v2 YOLO11 detector."""
import argparse
import csv
from importlib.metadata import PackageNotFoundError, version
import json
import os
import random
import tempfile
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from time import perf_counter

BACKBONE_INT8 = "ONNX Static INT8 Conv Backbone"
VIEWS = {"C1", "C2", "C3", "C4", "C5"}
GRAPHS = ("DISABLE", "BASIC", "EXTENDED", "ALL")
METRICS = (
    "images", "accuracy_images", "repeats", "warmup_batches", "model_fps", "model_p50_ms",
    "model_p95_ms", "e2e_fps", "e2e_p50_ms", "e2e_p95_ms", "model_ms_per_image",
    "e2e_ms_per_image", "peak_rss_mib", "product_p50_ms", "product_p95_ms",
    "defect_classes_with_gt", "map50", "map50_95", "precision", "recall",
    "boxes", "matched_boxes", "box_match_rate", "mean_box_iou",
    "matched_class_agreement", "mean_confidence_delta", "products",
    "product_ok_to_ng", "product_ng_to_ok", "product_false_ok", "product_false_ng",
    "delta_map50_pp", "delta_recall_pp", "accuracy_gate",
)


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        yield from csv.DictReader(stream)


def load_data(args):
    manifest = list(rows(args.release / "manifests/canonical.csv"))
    eligibility = {
        r["image_id"] for r in rows(args.release / "manifests/eligibility.csv")
        if r["split"] == "test" and r["detection_defect_eval_eligible"] == "True"
    }
    groups = defaultdict(list)
    splits = defaultdict(set)
    for row in manifest:
        product = row["product_id"]
        splits[product].add(row["split"])
        groups[product].append(row)
    if any(len(values) > 1 for values in splits.values()):
        raise ValueError("Product IDs overlap across data splits")
    buckets = defaultdict(list)
    calibration = []
    for product, group in sorted(groups.items()):
        first = group[0]
        split = first["split"]
        if split == "test":
            if len(group) == 5 and {r["view"] for r in group} == VIEWS:
                buckets[first["category"], first["status"]].append(group)
        elif split in {"train", "validation"}:
            calibration.append(group)
    rng = random.Random(args.seed)
    complete = {}
    selected = set()
    for _, candidates in sorted(buckets.items()):
        rng.shuffle(candidates)
        complete.update((group[0]["product_id"], group) for group in candidates)
        selected.update(group[0]["product_id"] for group in candidates[:args.products_per_status])
    # Supplement the balanced base with complete products covering rare defect classes.
    coverage = defaultdict(set)
    for row in rows(args.release / "annotations/defect_boxes.csv"):
        product = row["product_id"]
        if product in complete and row["image_id"] in eligibility:
            coverage[product].add((row["category"], row["defect_type"]))
    missing_classes = set().union(*coverage.values()) - set().union(
        *(coverage[product] for product in selected)
    )
    while missing_classes:
        product = min(complete, key=lambda p: (-len(coverage[p] & missing_classes), p))
        selected.add(product)
        missing_classes.difference_update(coverage[product])
    selected_counts = Counter(
        (complete[product][0]["category"], complete[product][0]["status"])
        for product in selected
    )
    for (category, status), candidates in sorted(buckets.items()):
        if status == "OK":
            difference = max(0, selected_counts[category, "NG"] - selected_counts[category, "OK"])
            unused = [group[0]["product_id"] for group in candidates
                      if group[0]["product_id"] not in selected]
            selected.update(unused[:difference])
    test = [row for product in sorted(selected) for row in sorted(
        complete[product], key=lambda r: r["view"]
    )]
    if not test:
        raise ValueError("No complete C1–C5 Test products")
    # Prefer one image per calibration product and distribute the sample across strata.
    calibration_buckets = defaultdict(list)
    for group in calibration:
        first = group[0]
        calibration_buckets[first["category"], first["status"], first["split"]].append(
            rng.choice(group)
        )
    for candidates in calibration_buckets.values():
        rng.shuffle(candidates)
    candidates = [
        bucket[index] for index in range(max(map(len, calibration_buckets.values()), default=0))
        for bucket in calibration_buckets.values() if index < len(bucket)
    ]
    test_paths = {r["image_path"] for r in test}
    test_hashes = {r["source_sha256"] for r in manifest if r["split"] == "test"}
    calibration = [
        r for r in candidates
        if r["source_sha256"] and r["source_sha256"] not in test_hashes
        and r["image_path"] not in test_paths
        and (args.images / r["image_path"]).is_file()
    ][:args.calibration_images]
    for row in test:
        if not (args.images / row["image_path"]).is_file():
            raise FileNotFoundError(args.images / row["image_path"])
    return test, calibration, eligibility


def class_mapping(path):
    # Ordered JSON array. Each entry records the exact checkpoint name and its GT key.
    entries = json.loads(path.read_text(encoding="utf-8"))
    keys = [(entry["category"], entry["defect_type"]) for entry in entries]
    names = [entry["name"] for entry in entries]
    if (len(keys) != 141 or len(set(keys)) != 141 or len(set(names)) != 141
            or sum(defect == "OK" for _, defect in keys) != 30
            or len({category for category, defect in keys if defect == "OK"}) != 30):
        raise ValueError("Expected 141 unique ordered classes, including 30 category/OK classes")
    return dict(zip(keys, range(141))), names


def runtime(threads):
    os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
    os.environ["YOLO_AUTOINSTALL"] = "false"
    os.environ["YOLO_OFFLINE"] = "true"
    os.environ["OMP_NUM_THREADS"] = str(threads)
    os.environ["MKL_NUM_THREADS"] = str(threads)
    os.environ.setdefault("YOLO_CONFIG_DIR", str(Path(tempfile.gettempdir()) / "yolo11-cpu"))
    import cv2
    import torch

    cv2.setNumThreads(1)
    torch.set_num_threads(threads)
    torch.set_num_interop_threads(1)
    return cv2, torch


def load_model(args, names):
    from ultralytics import YOLO

    model = YOLO(str(args.weights), task="detect").model
    if [model.names[i] for i in range(len(model.names))] != names:
        raise ValueError("Checkpoint class names/order differ from the supplied mapping")
    config = Path(model.yaml.get("yaml_file") or "").name.lower()
    if config and not config.startswith("yolo11"):
        raise ValueError(f"Unexpected detector architecture config: {config}")
    if getattr(model.model[-1], "end2end", False):
        raise ValueError("Expected a YOLO11 detect head with external NMS")
    return model.to("cpu").float().eval().fuse(verbose=False)


def prep(args, batch, cv2):
    import numpy as np
    from ultralytics.data.augment import LetterBox

    images = []
    shapes = []
    letterbox = LetterBox(new_shape=(args.size, args.size), auto=False)
    for row in batch:
        image = cv2.imread(str(args.images / row["image_path"]))
        if image is None:
            raise ValueError(f"Cannot decode {row['image_path']}")
        shapes.append(image.shape[:2])
        images.append(letterbox(image=image))
    rgb = np.stack(images)[..., ::-1].transpose(0, 3, 1, 2)
    return np.ascontiguousarray(rgb, dtype=np.float32) / np.float32(255), shapes


def export_model(args, names, output):
    _, torch = runtime(1)
    import onnx

    class RawDetector(torch.nn.Module):
        def __init__(self, detector):
            super().__init__()
            self.detector = detector

        def forward(self, images):
            return self.detector(images)[0]

    model = RawDetector(load_model(args, names)).eval()
    with torch.no_grad():
        torch.onnx.export(
            model, torch.zeros(1, 3, args.size, args.size), str(output),
            input_names=["images"], output_names=["predictions"], opset_version=17,
            dynamic_axes={"images": {0: "batch"}, "predictions": {0: "batch"}},
            dynamo=False,
        )
    onnx.checker.check_model(str(output))


def quantize(args, source, target, calibration, backbone_only=False):
    cv2, _ = runtime(1)
    from onnxruntime.quantization import (
        CalibrationDataReader, QuantFormat, QuantType, quantize_dynamic, quantize_static,
    )
    if calibration is None:
        quantize_dynamic(str(source), str(target), weight_type=QuantType.QInt8)
        return

    class Reader(CalibrationDataReader):
        def __init__(self, sample):
            self.sample = iter(sample)

        def get_next(self):
            row = next(self.sample, None)
            return None if row is None else {"images": prep(args, [row], cv2)[0]}

    options = {}
    if backbone_only:
        import onnx

        blocks = tuple(f"/detector/model.{index}/" for index in range(11))
        conv_nodes = [
            node.name for node in onnx.load(source).graph.node
            if node.op_type == "Conv" and node.name.startswith(blocks)
        ]
        if not conv_nodes:
            raise ValueError("No YOLO11 backbone Conv nodes found in the exported graph")
        options.update(nodes_to_quantize=conv_nodes, per_channel=True)
    quantize_static(
        str(source), str(target), Reader(calibration), quant_format=QuantFormat.QDQ,
        activation_type=QuantType.QInt8, weight_type=QuantType.QInt8,
        calibration_providers=["CPUExecutionProvider"], **options,
    )


def peak_rss_mib():
    for line in Path("/proc/self/status").read_text().splitlines():
        if line.startswith("VmHWM:"):
            return int(line.split()[1]) / 1024
    raise RuntimeError("Linux VmHWM is unavailable")


def benchmark(args, names, test, timing, backend, graph, threads, batch_size, artifact):
    cv2, torch = runtime(threads)
    import numpy as np
    from ultralytics.utils.nms import non_max_suppression
    from ultralytics.utils.ops import scale_boxes

    if backend == "PyTorch FP32":
        model = load_model(args, names)

        def forward(images):
            return model(images)[0]
    else:
        import onnxruntime as ort

        options = ort.SessionOptions()
        options.intra_op_num_threads = threads
        options.inter_op_num_threads = 1
        options.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
        if graph != "DEFAULT":
            level = "ORT_DISABLE_ALL" if graph == "DISABLE" else f"ORT_ENABLE_{graph}"
            options.graph_optimization_level = getattr(ort.GraphOptimizationLevel, level)
        session = ort.InferenceSession(
            str(artifact), sess_options=options, providers=["CPUExecutionProvider"]
        )

        def forward(images):
            return session.run(None, {"images": images})[0]

    def run(batch):
        start = perf_counter()
        images, shapes = prep(args, batch, cv2)
        model_input = torch.from_numpy(images) if backend == "PyTorch FP32" else images
        model_start = perf_counter()
        raw = forward(model_input)
        model_end = perf_counter()
        if isinstance(raw, np.ndarray):
            raw = torch.from_numpy(raw)
        if raw.ndim != 3 or raw.shape[:2] != (len(batch), 145):
            raise ValueError(f"Unexpected YOLO11 output shape: {tuple(raw.shape)}")
        detections = non_max_suppression(
            raw, conf_thres=args.conf, iou_thres=args.iou,
            max_det=300, nc=141, multi_label=True, max_time_img=float("inf"),
        )
        for detection, shape in zip(detections, shapes):
            scale_boxes(images.shape[2:], detection[:, :4], shape)
        predictions = [d.numpy() for d in detections]
        return model_end - model_start, perf_counter() - start, predictions

    batches = [timing[i:i + batch_size] for i in range(0, len(timing), batch_size)]
    model_samples, e2e_samples, product_samples = [], [], []
    predictions = {}
    with torch.inference_mode():
        full_batches = [batch for batch in batches if len(batch) == batch_size]
        for index in range(args.warmup):
            run(full_batches[index % len(full_batches)])
        for repeat in range(args.repeats):
            for batch in batches:
                model_time, elapsed, outputs = run(batch)
                model_samples.append(model_time)
                e2e_samples.append(elapsed)
                if repeat == 0:
                    predictions.update((row["image_id"], d) for row, d in zip(batch, outputs))
        if args.product_latency and batch_size in (1, 5):
            batches_per_product = 5 // batch_size
            product_samples = [
                sum(e2e_samples[i:i + batches_per_product])
                for i in range(0, len(e2e_samples), batches_per_product)
            ]
        peak = peak_rss_mib()
        print(
            f"{backend} {graph} t={threads} b={batch_size}: "
            f"finished {args.repeats} timed passes on {len(timing)} images",
            flush=True,
        )
        remaining = [row for row in test if row["image_id"] not in predictions]
        for start in range(0, len(remaining), batch_size):
            batch = remaining[start:start + batch_size]
            _, _, outputs = run(batch)
            predictions.update((row["image_id"], d) for row, d in zip(batch, outputs))
    image_count = len(timing) * args.repeats
    measured = dict(
        images=len(timing), accuracy_images=len(test), repeats=args.repeats, warmup_batches=args.warmup,
        peak_rss_mib=peak,
    )
    for prefix, values in (("model", model_samples), ("e2e", e2e_samples)):
        measured[f"{prefix}_fps"] = image_count / sum(values)
        measured[f"{prefix}_ms_per_image"] = 1000 * sum(values) / image_count
        for q in (50, 95):
            measured[f"{prefix}_p{q}_ms"] = float(np.percentile(values, q) * 1000)
    for q in (50, 95):
        if product_samples:
            measured[f"product_p{q}_ms"] = float(np.percentile(product_samples, q) * 1000)
    return measured, predictions


def ground_truth(args, test, eligibility, mapping):
    selected = {r["image_id"]: r for r in test if r["image_id"] in eligibility}
    truth = {image_id: [] for image_id in selected}
    for row in rows(args.release / "annotations/defect_boxes.csv"):
        image_id = row["image_id"]
        if image_id not in selected:
            continue
        source = selected[image_id]
        key = row["category"], row["defect_type"]
        if (row["split"] != "test" or row["product_id"] != source["product_id"]
                or row["coordinate_space"] != "ORIGINAL_XYXY_EXCLUSIVE"
                or source["status"] != "NG" or key[1] == "OK"):
            raise ValueError(f"Invalid defect annotation for {image_id}")
        x0, y0, x1, y1 = (float(row[k]) for k in ("x0", "y0", "x1", "y1"))
        if not (0 <= x0 < x1 <= int(source["original_width"])
                and 0 <= y0 < y1 <= int(source["original_height"])):
            raise ValueError(f"Invalid box coordinates for {image_id}")
        truth[image_id].append([x0, y0, x1, y1, mapping[key]])
    for image_id, source in selected.items():
        if source["status"] == "NG" and not truth[image_id]:
            raise ValueError(f"Eligible NG image lacks boxes: {image_id}")
    return truth


def iou_matrix(left, right):
    import numpy as np

    low = np.maximum(left[:, None, :2], right[None, :, :2])
    high = np.minimum(left[:, None, 2:4], right[None, :, 2:4])
    intersect = np.maximum(high - low, 0).prod(axis=2)
    left_area = (left[:, 2:4] - left[:, :2]).prod(axis=1)
    right_area = (right[:, 2:4] - right[:, :2]).prod(axis=1)
    return intersect / np.maximum(left_area[:, None] + right_area[None, :] - intersect, 1e-12)


def accuracy(args, test, truth, defect_ids, predictions, baseline, thresholds):
    import numpy as np
    from ultralytics.utils.metrics import ap_per_class

    ious = np.linspace(0.5, 0.95, 10)
    positive_classes, assignments, scores, classes = [], [], [], []
    for image_id, gt in truth.items():
        labels = np.asarray(gt).reshape(-1, 5)
        pred = predictions[image_id]
        pred = pred[np.isin(pred[:, 5], defect_ids)]
        pred = pred[np.argsort(-pred[:, 4], kind="stable")]
        possible = iou_matrix(pred, labels) * (pred[:, 5, None] == labels[None, :, 4])
        matches = np.zeros((len(pred), len(ious)), dtype=bool)
        for column, threshold in enumerate(ious):
            available = possible.copy()
            for index, overlaps in enumerate(available):
                if len(overlaps) and overlaps.max() >= threshold:
                    matches[index, column] = True
                    available[:, overlaps.argmax()] = 0
        assignments.extend(matches)
        scores.extend(pred[:, 4])
        classes.extend(pred[:, 5])
        positive_classes.extend(labels[:, 4])

    result = {"defect_classes_with_gt": len(set(positive_classes))}
    if positive_classes:
        matched = np.asarray(assignments, dtype=bool).reshape(-1, len(ious))
        if matched.any():
            ap = ap_per_class(
                matched, np.asarray(scores), np.asarray(classes), np.asarray(positive_classes)
            )[5]
            result.update(map50=float(ap[:, 0].mean()), map50_95=float(ap.mean()))
        else:
            result.update(map50=0.0, map50_95=0.0)
        operating = np.asarray(scores) >= args.box_conf
        tp = int(matched[operating, 0].sum())
        result.update(
            precision=tp / int(operating.sum()) if operating.any() else 0.0,
            recall=tp / len(positive_classes),
        )

    box_ious, same_class, confidence_deltas = [], [], []
    products = {}
    for row in test:
        image_id = row["image_id"]
        old, new = baseline[image_id], predictions[image_id]
        overlaps = iou_matrix(old, new)
        for old_index in np.argsort(-old[:, 4], kind="stable"):
            if not len(new) or overlaps[old_index].max() < 0.5:
                continue
            new_index = overlaps[old_index].argmax()
            box_ious.append(overlaps[old_index, new_index])
            same_class.append(old[old_index, 5] == new[new_index, 5])
            confidence_deltas.append(abs(old[old_index, 4] - new[new_index, 4]))
            overlaps[:, new_index] = 0
        values = products.setdefault(row["product_id"], [False, False, row["status"] == "NG"])
        threshold = thresholds.get(row["category"], args.product_conf)
        for offset, pred in enumerate((old, new)):
            values[offset] |= bool(np.any(
                (pred[:, 4] >= threshold) & np.isin(pred[:, 5], defect_ids)
            ))

    total = sum(len(p) for p in predictions.values())
    old_total = sum(len(p) for p in baseline.values())
    result.update(
        boxes=total, matched_boxes=len(box_ious),
        box_match_rate=2 * len(box_ious) / (total + old_total) if total + old_total else None,
        mean_box_iou=float(np.mean(box_ious)) if box_ious else None,
        matched_class_agreement=float(np.mean(same_class)) if same_class else None,
        mean_confidence_delta=float(np.mean(confidence_deltas)) if confidence_deltas else None,
        products=len(products),
        product_ok_to_ng=sum(not old and new for old, new, _ in products.values()),
        product_ng_to_ok=sum(old and not new for old, new, _ in products.values()),
        product_false_ok=sum(not new and gt for _, new, gt in products.values()),
        product_false_ng=sum(new and not gt for _, new, gt in products.values()),
    )
    return result


def cpu_threads():
    allowed = os.sched_getaffinity(0)
    cores = set()
    for cpu in allowed:
        topology = Path(f"/sys/devices/system/cpu/cpu{cpu}/topology")
        cores.add(tuple((topology / field).read_text().strip()
                        for field in ("physical_package_id", "core_id")))
    return sorted({count for count in (1, 2, 4, len(cores)) if count <= len(allowed)})


def configurations():
    threads = cpu_threads()
    for count in threads:
        yield "PyTorch FP32", "", count, 1
    yield "ONNX FP32", "DEFAULT", threads[-1], 1
    for graph in GRAPHS[:-1]:
        yield "ONNX FP32", graph, threads[-1], 1
    for count in threads[:-1]:
        yield "ONNX FP32", "ALL", count, 1
    for backend in ("ONNX Dynamic INT8", "ONNX Static INT8"):
        yield backend, "ALL", threads[-1], 1



def write_results(path, results):
    temp = path.with_suffix(".tmp")
    with temp.open("w", encoding="utf-8", newline="") as stream:
        columns = ("backend", "graph", "threads", "batch", "status", "reason", *METRICS)
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows(results)
    temp.replace(path)


def compare(args):
    args.output.mkdir(parents=True, exist_ok=True)
    results = []
    csv_path = args.output / "optimization_results.csv"

    def record(backend, graph="", threads="", batch="", status="BLOCKED", reason="", **data):
        results.append(dict(backend=backend, graph=graph, threads=threads, batch=batch,
                            status=status, reason=reason, **data))
        write_results(csv_path, results)
        print(f"{backend} {graph} t={threads} b={batch} {status} {reason[:220]}", flush=True)

    record("FP16", status="SKIP", reason="CPU FP32/INT8 protocol has no validated FP16 path")
    record("CUDA", status="SKIP", reason="CPU-only protocol")
    missing = []
    if args.weights is None or not args.weights.is_file():
        missing.append("Trained YOLO11 best.pt unavailable")
    if args.classes is None or not args.classes.is_file():
        missing.append("Ordered 141-class checkpoint mapping unavailable")
    test, calibration, eligibility = load_data(args)
    timing_products = {}
    for row in test:
        timing_products.setdefault((row["category"], row["status"]), row["product_id"])
    timing_ids = set(timing_products.values())
    timing = [row for row in test if row["product_id"] in timing_ids]
    eligible = sum(r["image_id"] in eligibility for r in test)
    inventory = dict(
        test_images=len(test), timing_images=len(timing), test_products=len(test) // 5, box_eligible_images=eligible,
        categories=len({r["category"] for r in test}), calibration_images=len(calibration),
        test_status=dict(Counter(r["status"] for r in test)), threads=cpu_threads(),
    )
    print(json.dumps(inventory, ensure_ascii=False), flush=True)
    cases = list(configurations())
    if missing:
        for operation in ("ONNX export", "ONNX Dynamic INT8 conversion", "ONNX Static INT8 conversion"):
            record(operation, reason=", ".join(missing))
        record("ONNX FP32", "ALL", cpu_threads()[-1], 1, status="DUPLICATE",
               reason="ONNX Runtime DEFAULT already uses ALL at the same threads and batch")
        for case in cases:
            record(*case, reason=", ".join(missing))
        for batch in (4, 5, 8):
            record("Batch comparison", batch=batch, reason="Requires evaluated batch-1 candidates")
        record("Combination selection", reason="Requires measured accuracy and speed")
        return False

    mapping, names = class_mapping(args.classes)
    expected_defects = {
        (r["category"], r["defect_type"])
        for r in rows(args.release / "annotations/defect_boxes.csv")
    }
    expected_normal = {(r["category"], "OK") for r in test}
    if set(mapping) != expected_defects | expected_normal:
        record("Class mapping validation", status="FAILED",
               reason="Checkpoint mapping does not cover the Release v2 category/defect keys")
        return False
    truth = ground_truth(args, test, eligibility, mapping)
    defect_ids = [idx for (_, defect), idx in mapping.items() if defect != "OK"]
    thresholds = {}
    if args.product_thresholds:
        thresholds = json.loads(args.product_thresholds.read_text(encoding="utf-8"))
        if (set(thresholds) != {r["category"] for r in test}
                or not all(args.conf <= value <= 1 for value in thresholds.values())):
            raise ValueError("Supply a valid Validation product threshold for each Test category")
    artifact_dir = Path(tempfile.mkdtemp(prefix="models-", dir=args.output))
    paths = {backend: artifact_dir / filename for backend, filename in (
        ("ONNX FP32", "yolo11-fp32.onnx"),
        ("ONNX Dynamic INT8", "yolo11-dynamic-int8.onnx"),
        ("ONNX Static INT8", "yolo11-static-int8.onnx"),
        (BACKBONE_INT8, "yolo11-static-int8-backbone.onnx"),
    )}
    fp32 = paths["ONNX FP32"]
    baseline_predictions = None
    baseline_accuracy = None
    unavailable = {}
    with ProcessPoolExecutor(max_workers=1, max_tasks_per_child=1) as worker:
        def evaluate(case):
            nonlocal baseline_predictions, baseline_accuracy
            backend, graph, threads, batch = case
            if backend in unavailable:
                status, reason = unavailable[backend]
                record(*case, status=status, reason=reason)
                return
            if len(timing) < batch:
                record(*case, status="SKIP", reason="Insufficient Test images to fill a batch")
                return
            try:
                data, predictions = worker.submit(
                    benchmark, args, names, test, timing, *case, paths.get(backend)
                ).result()
                if baseline_predictions is None and case == baseline_case:
                    baseline_predictions = predictions
                data.update(accuracy(args, test, truth, defect_ids, predictions,
                                     baseline_predictions or predictions, thresholds))
                if case == baseline_case:
                    baseline_accuracy = data
                data["accuracy_gate"] = "UNVERIFIED"
                if baseline_accuracy and "map50" in data and "map50" in baseline_accuracy:
                    data["delta_map50_pp"] = 100 * (data["map50"] - baseline_accuracy["map50"])
                    data["delta_recall_pp"] = 100 * (data["recall"] - baseline_accuracy["recall"])
                    passes = min(data["delta_map50_pp"], data["delta_recall_pp"]) >= -1.000000001
                    data["accuracy_gate"] = "PASS" if passes else "FAIL"
                reason = ""
                if data["accuracy_gate"] == "FAIL":
                    reason = (
                        f"Accuracy tolerance exceeded: {data['boxes']} detections, "
                        f"mAP50 {data['delta_map50_pp']:+.3f} pp, "
                        f"Recall {data['delta_recall_pp']:+.3f} pp"
                    )
                record(*case, status="MEASURED", reason=reason, **data)
            except Exception as exc:
                record(*case, status="FAILED", reason=f"{type(exc).__name__}: {exc}")

        baseline_case = next(case for case in reversed(cases) if case[0] == "PyTorch FP32")
        evaluate(baseline_case)
        try:
            worker.submit(export_model, args, names, fp32).result()
            record("ONNX export", status="CREATED", reason=str(fp32))
        except Exception as exc:
            unavailable["ONNX FP32"] = ("BLOCKED", "FP32 export failed")
            record("ONNX export", status="FAILED", reason=f"{type(exc).__name__}: {exc}")
        for backend in ("ONNX Dynamic INT8", "ONNX Static INT8"):
            operation = f"{backend} conversion"
            sample = calibration if backend == "ONNX Static INT8" else None
            if "ONNX FP32" in unavailable or sample == []:
                unavailable[backend] = ("BLOCKED", "FP32 export or isolated calibration unavailable")
                record(operation, reason=unavailable[backend][1])
                continue
            try:
                worker.submit(quantize, args, fp32, paths[backend], sample).result()
                record(operation, status="CREATED", reason=str(paths[backend]))
            except Exception as exc:
                unavailable[backend] = ("BLOCKED", "INT8 conversion failed")
                record(operation, status="FAILED", reason=f"{type(exc).__name__}: {exc}")
        for case in cases:
            if case != baseline_case:
                evaluate(case)
        static_passes = any(r["backend"] == "ONNX Static INT8" and
                            r.get("accuracy_gate") == "PASS" for r in results)
        if not static_passes and calibration and fp32.is_file():
            try:
                worker.submit(
                    quantize, args, fp32, paths[BACKBONE_INT8], calibration, True
                ).result()
                record(f"{BACKBONE_INT8} conversion", status="CREATED",
                       reason=str(paths[BACKBONE_INT8]))
                evaluate((BACKBONE_INT8, "ALL", baseline_case[2], 1))
            except Exception as exc:
                record(f"{BACKBONE_INT8} conversion", status="FAILED",
                       reason=f"{type(exc).__name__}: {exc}")
        record("ONNX FP32", "ALL", baseline_case[2], 1, status="DUPLICATE",
               reason="ONNX Runtime DEFAULT already uses ALL at the same threads and batch")
        passing = [r for r in results if r.get("accuracy_gate") == "PASS"]
        passing.sort(key=lambda r: (-r["e2e_fps"], r["e2e_p95_ms"], r["peak_rss_mib"]))
        candidates = []
        for backend in dict.fromkeys(row["backend"] for row in passing):
            candidates.append(next(row for row in passing if row["backend"] == backend))
        candidates = candidates[:2]
        if not candidates:
            for batch in (4, 5, 8):
                record("Batch comparison", batch=batch, reason="No verified batch-1 candidates")
        for row in candidates:
            for batch in (4, 5, 8):
                evaluate((row["backend"], row["graph"], row["threads"], batch))
    measured_report(args, inventory, results, baseline_accuracy)
    return bool(baseline_accuracy)


def measured_report(args, inventory, results, baseline):
    def number(row, key, scale=1):
        value = row.get(key)
        return "—" if value is None else f"{value * scale:.3f}"

    cpu_model = next(
        (line.partition(":")[2].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
         if line.startswith("model name")),
        "확인 불가",
    )
    packages = []
    for name in ("torch", "torchvision", "ultralytics", "onnx", "onnxruntime"):
        try:
            packages.append(f"{name} {version(name)}")
        except PackageNotFoundError:
            packages.append(f"{name} 미설치")
    report = [
        "# YOLO11 CPU 추론 최적화 보고서", "", "## 1) 실험 개요", "",
        f"- CPU {cpu_model}, 가용 논리 스레드 {len(os.sched_getaffinity(0))}, "
        f"스레드 후보 {inventory['threads']}. ORT는 CPUExecutionProvider만 사용했습니다.",
        f"- 런타임 {', '.join(packages)}.",
        f"- 가중치 `{args.weights}` 및 클래스 매핑 `{args.classes}`.",
        "- 체크포인트 클래스 이름과 ID를 Release v2의 품목×결함 정답과 대조했습니다.",
        "- Test는 `dataset/`, 분할 및 박스 평가 적격 여부는 Release v2의 "
        "`manifests/canonical.csv`와 `manifests/eligibility.csv`, "
        "정답은 `annotations/defect_boxes.csv`에서 읽었습니다.",
        f"- Test {inventory['test_images']}장, {inventory['test_products']}제품, "
        f"{inventory['categories']}품목, 박스 평가 적격 {inventory['box_eligible_images']}장",
        f"- Test OK/NG 이미지 {inventory['test_status']}, 고정 시드 {args.seed}",
        f"- 시간 측정 {inventory['timing_images']}장, 품목×OK/NG별 1제품 C1~C5를 고정해 반복. "
        "나머지 Test 이미지에는 동일 설정으로 1회 추가 추론해 정확도를 평가합니다.",
        f"- Calibration 후보 {inventory['calibration_images']}장, Train/Validation에서만 추출"
        + (f" ({inventory['calibration_splits']})" if "calibration_splits" in inventory else "")
        + ". Test의 제품 ID 및 원본 해시와 분리했습니다.",
        f"- {args.size}×{args.size} 고정 LetterBox, FP32 RGB/255, 외부 class-aware NMS "
        f"(confidence {args.conf}, IoU {args.iou}, 최대 300개), 워밍업 {args.warmup}배치, "
        f"동일 순서 {args.repeats}회 반복",
        "- 배치가 마지막에 덜 채워져도 모든 조건의 실제 이미지 수와 순서를 유지합니다.",
        f"- 결함 AP는 IoU별 confidence 순 매칭과 Ultralytics AP 적분을 사용하며 "
        f"Test 정답이 있는 클래스만 평균합니다. Precision/Recall은 IoU 0.5 및 "
        f"confidence {args.box_conf}에서 micro 집계합니다.",
        "- 제품 NG는 C1~C5의 최대 결함 confidence가 "
        + (f"Validation 기준 파일 `{args.product_thresholds}`의 품목별 임계값"
           if args.product_thresholds else f"비교용 고정 임계값 {args.product_conf}")
        + " 이상인 경우입니다.",
        "- 제품 시간은 배치 1에서 연속 5뷰 지연의 합, 배치 5에서 해당 배치의 완료 시간입니다.",
        "- 지연시간은 개별 배치 완료 시간입니다. End-to-End는 파일 읽기부터 좌표 복원까지이며 "
        "순수 모델 추론은 전처리된 배열의 모델 호출 구간입니다. RSS는 격리된 프로세스의 "
        "초기화·예열·시간 측정 구간의 VmHWM입니다.",
        "", "## 2) 최적화 기법별 비교", "",
        "| 기법 | FPS (E2E / 모델) | p50 ms (E2E / 모델) | p95 ms (E2E / 모델) | "
        "최대 RSS MiB | ΔmAP50 / ΔRecall (%p) | 판정 |",
        "|---|---:|---:|---:|---:|---:|---|",
    ]
    for row in results:
        label = row["backend"]
        if row["graph"]:
            label += f" {row['graph']}"
        if row["threads"]:
            label += f" · {row['threads']}스레드"
        if row["batch"]:
            label += f" · 배치 {row['batch']}"
        status = (row.get("accuracy_gate") or row["status"])
        detail = " ".join(row["reason"].split()).replace("|", "/")
        values = row
        if row["status"] == "DUPLICATE" and row["backend"] == "ONNX FP32" and row["graph"] == "ALL":
            values = next(
                (candidate for candidate in results
                 if candidate["status"] == "MEASURED" and candidate["backend"] == row["backend"]
                 and candidate["graph"] == "DEFAULT" and candidate["threads"] == row["threads"]
                 and candidate["batch"] == row["batch"]),
                row,
            )
            if values is not row:
                detail = "DEFAULT 실측값 참조"
        report.append(f"| {label} | {number(values, 'e2e_fps')} / {number(values, 'model_fps')} "
                      f"| {number(values, 'e2e_p50_ms')} / {number(values, 'model_p50_ms')} "
                      f"| {number(values, 'e2e_p95_ms')} / {number(values, 'model_p95_ms')} "
                      f"| {number(values, 'peak_rss_mib')} "
                      f"| {number(values, 'delta_map50_pp')} / {number(values, 'delta_recall_pp')} "
                      f"| {status} {detail} |")
    report.extend([
        "",
        "CREATED 행은 모델 파일을 생성하는 단계입니다. 추론 지표는 변환된 모델의 실행 행에 기록됩니다. "
        "SKIP 행은 기존 벤치마크의 실행 범위에서 제외된 조건이며, DUPLICATE의 수치는 동일 설정의 실측 행을 참조합니다.",
    ])
    measured = [r for r in results if r["status"] == "MEASURED"]
    eligible = [r for r in measured if r.get("accuracy_gate") == "PASS"]
    report.extend([
        "",
        f"실측 {len(measured)}조건 중 {len(eligible)}조건이 결함 mAP@0.5 및 Recall 하락 "
        "각 1%p 이내 기준을 충족했습니다.",
        "",
        "| 기법 | 결함 mAP50 | 결함 mAP50–95 | Precision | Recall | 박스 수 | 박스 일치율 | 평균 IoU | 클래스 일치율 | 평균 절대 confidence 차이 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for row in measured:
        label = f"{row['backend']} {row['graph']} · {row['threads']}스레드 · 배치 {row['batch']}"
        columns = [
            number(row, key, scale)
            for key, scale in (
                ("map50", 100), ("map50_95", 100), ("precision", 100), ("recall", 100),
                ("boxes", 1), ("box_match_rate", 100), ("mean_box_iou", 1),
                ("matched_class_agreement", 100), ("mean_confidence_delta", 1),
            )
        ]
        report.append(f"| {label} | " + " | ".join(columns) + " |")
    report.extend([
        "",
        "mAP, Precision, Recall, 박스 및 클래스 일치율의 단위는 %입니다. 박스 비교는 "
        "전체 141클래스에 대해 위치 IoU ≥0.5의 일대일 매칭을 사용하며, "
        "클래스 일치율은 매칭된 박스에서 계산합니다. "
        "박스 일치율의 분모는 양쪽 검출 개수의 합이며 분자는 매칭 쌍 수의 두 배입니다.",
        "",
        "[전체 측정값과 조건별 상태 CSV](optimization_results.csv)",
    ])
    fastest = lambda subset: min(subset, key=lambda r: (-r["e2e_fps"], r["e2e_p95_ms"]), default=None)
    single = fastest([r for r in eligible if r["batch"] == 1])
    bulk_batch = fastest([r for r in eligible if r["batch"] in (4, 8)])
    bulk_overall = fastest([r for r in eligible if r["batch"] in (1, 4, 8)])
    selected = (
        ("실시간 단일 이미지", single),
        ("대량 처리", bulk_overall),
        ("메모리 제한", min(eligible, key=lambda r: (r["peak_rss_mib"], -r["e2e_fps"]), default=None)),
        ("5시점 제품", min((r for r in eligible if "product_p95_ms" in r),
                        key=lambda r: r["product_p95_ms"], default=None)),
    )
    report.extend(["", "## 3) 핵심 발견 및 시나리오별 추천", ""])
    no_graph = next((r for r in measured if r["backend"] == "ONNX FP32"
                     and r["graph"] == "DISABLE" and r["batch"] == 1), None)
    if no_graph:
        graph_results = [r for r in measured if r["backend"] == "ONNX FP32"
                         and r["threads"] == no_graph["threads"] and r["batch"] == 1]
        graph_summary = ", ".join(
            f"{r['graph']} {number(r, 'e2e_fps')} FPS" for r in graph_results
        )
        report.append(f"- ORT FP32 그래프 수준 비교는 {no_graph['threads']}스레드·배치 1에서 "
                      f"{graph_summary}였습니다. DEFAULT와 ALL은 같은 수준입니다.")
    for row in measured:
        if "INT8" in row["backend"] and row["batch"] == 1:
            report.append(f"- {row['backend']}의 End-to-End 처리량은 {number(row, 'e2e_fps')} FPS, "
                          f"mAP@0.5 변화 {number(row, 'delta_map50_pp')}%p, "
                          f"Recall 변화 {number(row, 'delta_recall_pp')}%p였으며 "
                          f"유지 기준 판정은 {row.get('accuracy_gate', '미확인')}입니다.")
    for row in results:
        if row["status"] == "FAILED":
            reason = " ".join(row["reason"].split()).replace("|", "/")
            report.append(f"- {row['backend']} 실패. {reason}")
    for scenario, row in selected:
        if row:
            report.append(
                f"- {scenario} — {row['backend']} {row['graph']}, {row['threads']}스레드, "
                f"배치 {row['batch']}, {number(row, 'e2e_fps')} FPS, "
                f"E2E p95 {number(row, 'e2e_p95_ms')} ms, RSS {number(row, 'peak_rss_mib')} MiB"
                + (f", 제품 p95 {number(row, 'product_p95_ms')} ms"
                   if "product_p95_ms" in row else "")
            )
        else:
            report.append(f"- {scenario} — 정확도 통과 실측 결과 미확보")
    if bulk_batch and bulk_overall and bulk_overall["batch"] == 1:
        report.append(f"- 배치 4·8 중 최고 처리량은 {bulk_batch['backend']} 배치 "
                      f"{bulk_batch['batch']}의 {number(bulk_batch, 'e2e_fps')} FPS였습니다. "
                      f"이 CPU의 순차 파일 입력에서는 배치 1의 "
                      f"{number(bulk_overall, 'e2e_fps')} FPS가 더 높았습니다.")
    report.extend(["", "## 4) 최종 권장 조합 및 검증", ""])
    if single and baseline:
        report.append(f"단일 이미지 기준 {single['backend']} {single['graph']}, "
                      f"{single['threads']}스레드, 배치 1을 선정했습니다.")
        report.append("")
        report.append(f"- Baseline 대비 E2E FPS {(single['e2e_fps']/baseline['e2e_fps']-1)*100:+.2f}%")
        for label, key, unit, scale in (
            ("E2E p50", "e2e_p50_ms", "ms", 1),
            ("E2E p95", "e2e_p95_ms", "ms", 1),
            ("최대 RSS", "peak_rss_mib", "MiB", 1),
            ("결함 mAP@0.5", "map50", "%", 100),
            ("결함 mAP@0.5:0.95", "map50_95", "%", 100),
            ("결함 Recall", "recall", "%", 100),
            ("제품 NG→OK 변경", "product_ng_to_ok", "개", 1),
            ("제품 OK→NG 변경", "product_ok_to_ng", "개", 1),
            ("실제 NG 제품 미검", "product_false_ok", "개", 1),
            ("실제 OK 제품 오검", "product_false_ng", "개", 1),
        ):
            report.append(f"- {label} {number(baseline, key, scale)} → {number(single, key, scale)} {unit}")
        report.append(
            "- 동일한 NMS에 필요한 PyTorch 라이브러리도 ONNX Python 프로세스의 RSS에 포함됩니다. "
            "제품 지연시간은 이미지가 준비된 상태에서 측정해 카메라 촬영과 대기열은 포함하지 않습니다."
        )
        report.append(f"- 정답이 관측된 결함 클래스 {single['defect_classes_with_gt']}/111. "
                      "현장 적용 전 전체 Test 및 품목별 제품 미검을 확인합니다.")
    else:
        report.append("정확도 유지와 처리 속도가 확인된 조합이 없어 선정을 보류했습니다.")
    (args.output / "optimization_report.md").write_text(
        "\n".join(report) + "\n", encoding="utf-8"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--weights", type=Path, help="Local trusted trained checkpoint")
    parser.add_argument("--classes", type=Path,
                        help="Ordered JSON array of {name, category, defect_type}, using OK for normal classes")
    parser.add_argument("--release", type=Path, default=Path("MV_TEAM_DATA_RELEASE_v2"))
    parser.add_argument("--images", type=Path, default=Path("dataset"))
    parser.add_argument("--output", type=Path, default=Path("yolo11_outputs"))
    parser.add_argument("--products-per-status", type=int, default=2,
                        help="Initial complete products per category and OK/NG stratum, before defect coverage additions")
    parser.add_argument("--calibration-images", type=int, default=120)
    parser.add_argument("--seed", type=int, default=20261123)
    parser.add_argument("--size", type=int, default=640)
    parser.add_argument("--conf", type=float, default=0.001)
    parser.add_argument("--iou", type=float, default=0.7)
    parser.add_argument("--box-conf", type=float, default=0.25)
    parser.add_argument("--product-conf", type=float, default=0.25)
    parser.add_argument("--product-thresholds", type=Path, help="JSON object of category to Val threshold")
    parser.add_argument("--product-latency", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--warmup", type=int, default=10)
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args()
    if args.warmup < 10 or args.repeats < 3:
        parser.error("Use at least 10 warmup batches and 3 repeats")
    if args.size < 32 or args.size % 32 or args.products_per_status < 1 or args.calibration_images < 0:
        parser.error("Size must be a positive multiple of 32 and sample sizes must be valid")
    if not (0 < args.conf <= min(args.box_conf, args.product_conf)
            <= max(args.box_conf, args.product_conf) <= 1 and 0 < args.iou <= 1):
        parser.error("Invalid confidence or NMS IoU thresholds")
    os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
    os.environ["YOLO_AUTOINSTALL"] = "false"
    os.environ["YOLO_OFFLINE"] = "true"
    os.environ.setdefault("YOLO_CONFIG_DIR", str(Path(tempfile.gettempdir()) / "yolo11-cpu"))
    return 0 if compare(args) else 2


if __name__ == "__main__":
    raise SystemExit(main())
