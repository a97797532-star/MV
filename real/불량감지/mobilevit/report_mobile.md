# Toothbrush training and evaluation

- Model: MobileViTv2-0.5 + SSD; defect=1 (+ background); input 320x320 RGB [0,1].
- Epochs completed: 50 / 50; batch 1, accumulation 20; FP32; frozen BN statistics.
- Device: NVIDIA GeForce GTX 1060 6GB; torch 2.11.0+cu126; CUDA build 12.6.
- Local inventory: 5005 images / 1001 products / 2027 masks.
- Split: existing CSV split, grouped by product_id across C1-C5; no product leakage.
- Maskless NG policy: NG is product-level. Views without masks/CSV defects are treated as empty detection targets; annotation completeness is not independently certified.
- Targets: defect_boxes.csv original exclusive XYXY, checked against PNG connected components; product boxes used only for split metadata.
- Best checkpoint: maximum validation mAP@0.5:0.95. Test is evaluated only after training from best.pt.

| Test metric | Value |
|---|---:|
| map_50 | 0.3212336182055675 |
| map_50_95 | 0.12196082300766138 |
| precision | 0.6770833333333334 |
| recall | 0.15587529976019185 |
| f1 | 0.253411306042885 |
| tp | 65 |
| fp | 31 |
| fn | 352 |
| images | 755 |

Precision/Recall/F1: confidence >= 0.5, IoU >= 0.5, one-to-one matching. mAP uses COCO 101-point AP, maxDets=100; candidate confidence floor 0.001.

- FPS: 67.055; mean latency: 14.913 ms.
- Timing scope: batch=1, FP32, GPU-resident 320x320 RGB; forward+decode+NMS; excludes disk, preprocessing and H2D; warmup 10, repetitions 100.
- Training peak allocated/reserved MiB: 153.70 / 182.00.
- Inference peak allocated/reserved MiB: 22.31 / 38.00.
- Memory is per-process PyTorch allocator peak, including live model tensors; not total board usage.
- last.pt is saved after validation and scheduler advancement at each completed epoch. Resume restores model, optimizer, scheduler, AMP/scaler, RNG and progress; an interrupted epoch is replayed. Before the first epoch checkpoint, restart begins from pretrained initialization.
- Accumulated loss is averaged over the actual window, including the final short window; accumulation does not emulate batch-normalization batch 20.
- Local inventory completeness relative to the official distribution and independent annotation completeness have not been certified.

![Training curves](training_curves.png)

See data_audit.json, history.csv, metrics.json, resolved_config.json and verification.json for evidence.
