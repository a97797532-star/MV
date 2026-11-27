# Dinomaly 학습 요약

Run `run_20261118T135940_b8a983be12114d67be84df17427edd0a` / **COMPLETED**

| 항목 | 관측값 |
|---|---|
| backbone | dinov2reg_vit_base_14 |
| epochs | 50 |
| batch_size | 4 |
| input_resolution | [392, 392] |
| view_mode | joint_context |
| comparison_track | OPTIMIZED |
| device | cuda:0 |
| amp | False |
| activation_checkpointing | True |
| attention_denominator_epsilon | 1e-06 |

배치는 물체 단위이며 물체당 사진 5장이다. FPS는 사진/초다.

| 항목 | 관측값 |
|---|---|
| selected_epoch | 50 |
| validation_macro_image_auroc | 0.861523 |

## validation

| 항목 | 관측값 |
|---|---|
| image_n | 4500 |
| image_auroc | 0.801471 |
| image_ap | 0.821251 |
| image_precision | 0.678343 |
| image_recall | 0.800444 |
| image_f1 | 0.734353 |
| pixel_n | 3831062542 |
| pixel_auroc | 0.990344 |
| pixel_ap | 0.308981 |
| pixel_precision | 0.243443 |
| pixel_recall | 0.567697 |
| pixel_f1 | 0.34076 |
| object_n | 900 |
| object_auroc | 0.869264 |
| object_ap | 0.866421 |
| object_precision | 0.762575 |
| object_recall | 0.842222 |
| object_f1 | 0.800422 |
| AUPRO | 0.937987 |

## test

| 항목 | 관측값 |
|---|---|
| image_n | 4500 |
| image_auroc | 0.801152 |
| image_ap | 0.826278 |
| image_precision | 0.671434 |
| image_recall | 0.792889 |
| image_f1 | 0.727125 |
| pixel_n | 3913134408 |
| pixel_auroc | 0.992183 |
| pixel_ap | 0.360007 |
| pixel_precision | 0.331241 |
| pixel_recall | 0.547384 |
| pixel_f1 | 0.412727 |
| object_n | 900 |
| object_auroc | 0.87116 |
| object_ap | 0.871518 |
| object_precision | 0.735238 |
| object_recall | 0.857778 |
| object_f1 | 0.791795 |
| AUPRO | 0.948298 |

## 추론 속도 (FPS)

| 항목 | 관측값 |
|---|---|
| model_only FPS [images/s] | 34.8971 |
| model_only objects/s | 6.97942 |
| model_only mean latency [ms/batch] | 143.278 |
| end_to_end FPS [images/s] | 32.8634 |
| end_to_end objects/s | 6.57268 |
| end_to_end mean latency [ms/batch] | 152.145 |
| scope | Preloaded adapted batch: end_to_end includes contract checks, H2D, model, anomaly scores/maps, D2H and original-coordinate restoration. Excludes file decode, crop/resize/normalization, DataLoader, map saving and metric calculation. |
| fps_unit | images/second; one object has five images |
| batch_size | 5 |
| batch_size_objects | 1 |
| warmup | 5 |
| repetitions | 20 |
| device | cuda:0 |
| precision | float32 |

선택된 checkpoint를 고정한 뒤 validation 입력으로 측정한다. CUDA 타이머 양끝을 동기화하고 warmup을 제외한 반복 시간 합계로 처리량을 계산한다. Test는 checkpoint·임계값 선택에 사용하지 않는다.
