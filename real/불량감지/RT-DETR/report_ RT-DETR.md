# REAL 실험 보고서 — RT-DETRv2

Run `run_20261120T022604_ac728f354d724049a82564279bfac96b` / 상태 **COMPLETED** / 실제 학습 실행 `True`

SYNTHETIC이면 모든 점수·Loss·예측 예시는 인프라 검증용이며 실제 모델 성능으로 해석하면 안 된다.

## 1. 실험 개요

| 항목 | 관측값 |
|---|---|
| experiment_id | rtdetrv2-r18vd-team111-defect-only |
| run_id | run_20261120T022604_ac728f354d724049a82564279bfac96b |
| model_family | detection |
| data_kind | REAL |
| comparison_track | COMMON_INPUT |

## 2. 모델 및 공식 구현

| 항목 | 관측값 |
|---|---|
| model_name | RT-DETRv2 |
| official_repo | https://github.com/lyuwenyu/RT-DETR |
| official_commit | df2a96c8c3a098567a1149bf0248da6efe6d495d |
| project_commit | f9ecb2ff6794ca7d50104016a080fdad267820c7 |

## 3. 데이터와 Manifest 버전

| 항목 | 관측값 |
|---|---|
| manifest_sha256 | 98cd47086afc939fc960b92e32ee70f38a13cfde54df71b7a54b5d68aa0222ed |
| annotation_sha256 | 0c63f8519f05b6a4263b69a2273c4346f7c4f097104f6590be13df772b030198 |
| evaluation_set_sha256 | 0f343304651b8f5895e4b47acdac43105ecbfca292bd6d779e81c88b28000a1b |
| class_mapping_sha256 | 4bc2c0de65821458e7bbcfc6326bdda23110a32cb7c8773cb6f1af02892caffa |
| split_version | release-v2-dinomaly-30000-reference-all-approved-train-positive |
| crop_policy_version | approved_crop |
| model_adapter_version | manifest_preserving_v1 |

## 4. 학습 환경

| 항목 | 관측값 |
|---|---|
| python | 3.12.16 |
| system | Linux-6.18.58.1-microsoft-standard-WSL2-x86_64-with-glibc2.39 |
| cpu | AMD Ryzen 5 5600X 6-Core Processor |
| logical_cpus | 12 |
| ram_bytes | 16731877376 |
| torch_version | 2.5.1+cu121 |
| cuda_version | 12.1 |
| gpu | [{'index': 0, 'name': 'NVIDIA GeForce RTX 3070', 'vram_bytes': 8589410304}] |
| torch_threads | 2 |

## 5. 학습 설정

| 항목 | 관측값 |
|---|---|
| seed | 20261117 |
| device | cuda:0 |
| batch_size | 4 |
| epochs | 50 |
| optimizer | AdamW |
| scheduler | MultiStepLR |
| learning_rate | 0.0001 |
| input_resolution | [640, 640] |
| normalization | none |

기록된 checkpoint 메타데이터(가중치 파일은 별도 전달):

| 항목 | 관측값 |
|---|---|
| 0 | {'path': 'epoch_0001.pt', 'sha256': 'b494467562d037d9749e23563b586732f88253dde26c293d0115ce603995d846', 'bytes': 324776449, 'epoch': 1, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-20T03:17:24.325144+00:00', 'retained': False, 'superseded_by': '/home/taeyang/MV/outputs/rt_detrv2_team111_runs/run_20261120T022604_ac728f354d724049a82564279bfac96b/epoch_0002.pt'} |
| 1 | {'path': 'epoch_0002.pt', 'sha256': '09b003a3a7218ea13c9895ecbc85f5ee7b34b4d0fe2ecc907bf3d1832cc92f8e', 'bytes': 324776449, 'epoch': 2, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-20T04:09:11.205987+00:00', 'retained': False, 'superseded_by': '/home/taeyang/MV/outputs/rt_detrv2_team111_runs/run_20261120T022604_ac728f354d724049a82564279bfac96b/epoch_0003.pt'} |
| 2 | {'path': 'epoch_0003.pt', 'sha256': '04fa756ad02d7fddeb4eaee301bf3c702c565cc52f5b7a64525a9167ce713d84', 'bytes': 324776449, 'epoch': 3, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-20T05:00:34.256222+00:00', 'retained': False, 'superseded_by': '/home/taeyang/MV/outputs/rt_detrv2_team111_runs/run_20261120T022604_ac728f354d724049a82564279bfac96b/epoch_0004.pt'} |
| 3 | {'path': 'epoch_0004.pt', 'sha256': '4d02f9f9704c8446b52251fde38f368e0c0ea13eb380382d316c3d7d5d8d5b91', 'bytes': 324776449, 'epoch': 4, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-20T05:51:52.789304+00:00', 'retained': False, 'superseded_by': '/home/taeyang/MV/outputs/rt_detrv2_team111_runs/run_20261120T022604_ac728f354d724049a82564279bfac96b/epoch_0005.pt'} |
| 4 | {'path': 'epoch_0005.pt', 'sha256': '71d101c796e42baf5641592e1a942b45f889bc78d3ab83cf2587754a9c84f3d0', 'bytes': 324776449, 'epoch': 5, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-20T06:43:10.311506+00:00', 'retained': False, 'superseded_by': '/home/taeyang/MV/outputs/rt_detrv2_team111_runs/run_20261120T022604_ac728f354d724049a82564279bfac96b/epoch_0006.pt'} |
| 5 | {'path': 'epoch_0006.pt', 'sha256': 'b47b57622626086e8d7cfb7abd97690ff5ff24c830678cf14ecd315a188ec17d', 'bytes': 324776449, 'epoch': 6, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-20T07:34:20.422551+00:00', 'retained': False, 'superseded_by': '/home/taeyang/MV/outputs/rt_detrv2_team111_runs/run_20261120T022604_ac728f354d724049a82564279bfac96b/epoch_0007.pt'} |
| 6 | {'path': 'epoch_0007.pt', 'sha256': 'bc52b3b5e7bcc40d6d7c551e02c189b48179142a5a96b7538a6e28689b776199', 'bytes': 324776449, 'epoch': 7, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-20T08:25:39.141352+00:00', 'retained': False, 'superseded_by': '/home/taeyang/MV/outputs/rt_detrv2_team111_runs/run_20261120T022604_ac728f354d724049a82564279bfac96b/epoch_0008.pt'} |
| 7 | {'path': 'epoch_0008.pt', 'sha256': '5657cec1bb30d6cb88c68726612bca888ba124aee726b9077042e4940e8d3e6a', 'bytes': 324776449, 'epoch': 8, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-20T09:16:51.183208+00:00', 'retained': False, 'superseded_by': '/home/taeyang/MV/outputs/rt_detrv2_team111_runs/run_20261120T022604_ac728f354d724049a82564279bfac96b/epoch_0009.pt'} |
| 8 | {'path': 'epoch_0009.pt', 'sha256': '5d280de1d5f51b902165544110cb35f8c4d74d055e500ac87e6f575bf36daac5', 'bytes': 324776449, 'epoch': 9, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-20T10:08:14.365437+00:00', 'retained': False, 'superseded_by': '/home/taeyang/MV/outputs/rt_detrv2_team111_runs/run_20261120T022604_ac728f354d724049a82564279bfac96b/epoch_0010.pt'} |
| 9 | {'path': 'epoch_0010.pt', 'sha256': 'ba20b85d1bfef0fcba2f786ddf3526d71838a2d1158945ed91345743956fec78', 'bytes': 324776449, 'epoch': 10, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-20T10:59:17.609240+00:00', 'retained': False, 'superseded_by': '/home/taeyang/MV/outputs/rt_detrv2_team111_runs/run_20261120T022604_ac728f354d724049a82564279bfac96b/epoch_0011.pt'} |
| 10 | {'path': 'epoch_0011.pt', 'sha256': 'dd7fdde0e9f8349d21162920c511dd77d404118c1e69f1eb21592549ef4c19d9', 'bytes': 324776449, 'epoch': 11, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-20T11:51:51.045257+00:00', 'retained': False, 'superseded_by': '/home/taeyang/MV/outputs/rt_detrv2_team111_runs/run_20261120T022604_ac728f354d724049a82564279bfac96b/epoch_0012.pt'} |
| 11 | {'path': 'epoch_0012.pt', 'sha256': 'f30433339ae7aa482c35d0d2c983359a888fe37b6ea8cc8e0d0bd85771028c08', 'bytes': 324776449, 'epoch': 12, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-20T12:43:24.616617+00:00', 'retained': False, 'superseded_by': '/home/taeyang/MV/outputs/rt_detrv2_team111_runs/run_20261120T022604_ac728f354d724049a82564279bfac96b/epoch_0013.pt'} |
| 12 | {'path': 'epoch_0013.pt', 'sha256': '5cb7ebb3ec9ad1efdc1ca90f7e3b989b0909f39265745ee7f87d069dda5d3c97', 'bytes': 324776449, 'epoch': 13, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-20T13:36:02.407716+00:00', 'retained': False, 'superseded_by': '/home/taeyang/MV/outputs/rt_detrv2_team111_runs/run_20261120T022604_ac728f354d724049a82564279bfac96b/epoch_0015.pt'} |
| 13 | {'path': 'epoch_0014.pt', 'sha256': '11b26d5d7cbefd8a91a9321ae9d38dc6f99f13bc01c52aca4cd0d2facc0f97b8', 'bytes': 324776449, 'epoch': 14, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-20T14:27:44.315390+00:00', 'retained': False, 'superseded_by': '/home/taeyang/MV/outputs/rt_detrv2_team111_runs/run_20261120T022604_ac728f354d724049a82564279bfac96b/epoch_0015.pt'} |
| 14 | {'path': 'epoch_0015.pt', 'sha256': '176e2615efdf3a1e01c6277182c3c442c0d38fd19af84149f867c57a1e85496a', 'bytes': 324776449, 'epoch': 15, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-20T15:19:18.902598+00:00'} |
| 15 | {'path': 'epoch_0016.pt', 'sha256': 'e298294b223ff4a7487b93c9234ef7ec11e6a6aa2ba60eb600d306515c74c951', 'bytes': 324776449, 'epoch': 16, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-20T16:10:41.843915+00:00', 'retained': False, 'superseded_by': '/home/taeyang/MV/outputs/rt_detrv2_team111_runs/run_20261120T022604_ac728f354d724049a82564279bfac96b/epoch_0017.pt'} |
| 16 | {'path': 'epoch_0017.pt', 'sha256': 'bad504af04402d45bdd66faea18cce69b174efb40fa048eb7eab9442c865dd21', 'bytes': 324776449, 'epoch': 17, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-20T17:02:01.142080+00:00', 'retained': False, 'superseded_by': '/home/taeyang/MV/outputs/rt_detrv2_team111_runs/run_20261120T022604_ac728f354d724049a82564279bfac96b/epoch_0018.pt'} |
| 17 | {'path': 'epoch_0018.pt', 'sha256': '5d009124d4495623afdf68627d7df4177934d4cfda570c4a3603ce783fe2217e', 'bytes': 324776449, 'epoch': 18, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-20T17:53:35.402188+00:00', 'retained': False, 'superseded_by': '/home/taeyang/MV/outputs/rt_detrv2_team111_runs/run_20261120T022604_ac728f354d724049a82564279bfac96b/epoch_0019.pt'} |
| 18 | {'path': 'epoch_0019.pt', 'sha256': 'aa7e707d81ee503f78661e89fa706882b2fdb61e1bed4ac20a1dedf461dc62d1', 'bytes': 324776449, 'epoch': 19, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-20T18:45:34.428971+00:00', 'retained': False, 'superseded_by': '/home/taeyang/MV/outputs/rt_detrv2_team111_runs/run_20261120T022604_ac728f354d724049a82564279bfac96b/epoch_0020.pt'} |
| 19 | {'path': 'epoch_0020.pt', 'sha256': '81fcf1a1a91667ebc0cffe86cbb4bdddd092bbba7af1e17d4e0914005ad27b4c', 'bytes': 324776449, 'epoch': 20, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-20T19:37:21.106152+00:00', 'retained': False, 'superseded_by': '/home/taeyang/MV/outputs/rt_detrv2_team111_runs/run_20261120T022604_ac728f354d724049a82564279bfac96b/epoch_0021.pt'} |
| 20 | {'path': 'epoch_0021.pt', 'sha256': 'd44102c6899e62b30083a3a172774a15b289819314d5010fb5f487b39ca0aece', 'bytes': 324776449, 'epoch': 21, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-20T20:29:53.617849+00:00', 'retained': False, 'superseded_by': '/home/taeyang/MV/outputs/rt_detrv2_team111_runs/run_20261120T022604_ac728f354d724049a82564279bfac96b/epoch_0022.pt'} |
| 21 | {'path': 'epoch_0022.pt', 'sha256': '5ba6ec4e0a6b9cfd3c910262ac48aaf235c96668cd479876e1b5e435d345138e', 'bytes': 324776449, 'epoch': 22, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-20T21:21:29.955595+00:00', 'retained': False, 'superseded_by': '/home/taeyang/MV/outputs/rt_detrv2_team111_runs/run_20261120T022604_ac728f354d724049a82564279bfac96b/epoch_0023.pt'} |
| 22 | {'path': 'epoch_0023.pt', 'sha256': 'e9d2906e75db25aa7d3ee062687cc2242ca4f3dad960593dd51265e6512ba862', 'bytes': 324776449, 'epoch': 23, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-20T22:13:04.085289+00:00', 'retained': False, 'superseded_by': '/home/taeyang/MV/outputs/rt_detrv2_team111_runs/run_20261120T022604_ac728f354d724049a82564279bfac96b/epoch_0024.pt'} |
| 23 | {'path': 'epoch_0024.pt', 'sha256': 'fb3736424fb95117e4d80225a80891678ada8eee261f00578320f86af03fc5e2', 'bytes': 324776449, 'epoch': 24, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-20T23:04:42.625276+00:00', 'retained': False, 'superseded_by': '/home/taeyang/MV/outputs/rt_detrv2_team111_runs/run_20261120T022604_ac728f354d724049a82564279bfac96b/epoch_0025.pt'} |
| 24 | {'path': 'epoch_0025.pt', 'sha256': 'e481fb6e4dfaf861c7ff85262c225284ac6f56d4761c6ba9cd38d6e3697462db', 'bytes': 324776449, 'epoch': 25, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-20T23:56:16.837566+00:00', 'retained': False, 'superseded_by': '/home/taeyang/MV/outputs/rt_detrv2_team111_runs/run_20261120T022604_ac728f354d724049a82564279bfac96b/epoch_0026.pt'} |
| 25 | {'path': 'epoch_0026.pt', 'sha256': '172f93fb2352c5ceff2ba0e6eb7db8f488d9d97a7f42cd6eae15232d02d1b262', 'bytes': 324776449, 'epoch': 26, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-21T00:47:43.771880+00:00', 'retained': False, 'superseded_by': '/home/taeyang/MV/outputs/rt_detrv2_team111_runs/run_20261120T022604_ac728f354d724049a82564279bfac96b/epoch_0027.pt'} |
| 26 | {'path': 'epoch_0027.pt', 'sha256': 'a214e255433c19fa05dd24010f059bda435f6e6b069a8e14042dd50a02040f6a', 'bytes': 324776449, 'epoch': 27, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-21T01:39:10.515868+00:00', 'retained': False, 'superseded_by': '/home/taeyang/MV/outputs/rt_detrv2_team111_runs/run_20261120T022604_ac728f354d724049a82564279bfac96b/epoch_0028.pt'} |
| 27 | {'path': 'epoch_0028.pt', 'sha256': '2b2a18f0e318dae3575e44f726a81ecb0daeb2345dfafee042e3dd19c3945be2', 'bytes': 324776449, 'epoch': 28, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-21T02:30:48.801080+00:00', 'retained': False, 'superseded_by': '/home/taeyang/MV/outputs/rt_detrv2_team111_runs/run_20261120T022604_ac728f354d724049a82564279bfac96b/epoch_0029.pt'} |
| 28 | {'path': 'epoch_0029.pt', 'sha256': '38a93517aacabd55820ccd55da01121e40c810bf315b4542cc39ca82d2f55d0a', 'bytes': 324776449, 'epoch': 29, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-21T03:22:38.471459+00:00', 'retained': False, 'superseded_by': '/home/taeyang/MV/outputs/rt_detrv2_team111_runs/run_20261120T022604_ac728f354d724049a82564279bfac96b/epoch_0030.pt'} |
| 29 | {'path': 'epoch_0030.pt', 'sha256': 'c935f6bc1037e9e6caecc1a84d2a9b272b0dacf92147532ceee97b12c4d17b0e', 'bytes': 324776449, 'epoch': 30, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-21T04:14:17.921257+00:00', 'retained': False, 'superseded_by': '/home/taeyang/MV/outputs/rt_detrv2_team111_runs/run_20261120T022604_ac728f354d724049a82564279bfac96b/epoch_0031.pt'} |
| 30 | {'path': 'epoch_0031.pt', 'sha256': 'b38dd767f6c738c886c236f337d0329560d05af10686cb1e216298b7102d7bed', 'bytes': 324776449, 'epoch': 31, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-21T05:05:23.967442+00:00', 'retained': False, 'superseded_by': '/home/taeyang/MV/outputs/rt_detrv2_team111_runs/run_20261120T022604_ac728f354d724049a82564279bfac96b/epoch_0032.pt'} |
| 31 | {'path': 'epoch_0032.pt', 'sha256': '23a00daba8fd9fd1c5548ef45f9843721bd4f6f89102583bd73e635609f8b8c0', 'bytes': 324776449, 'epoch': 32, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-21T05:56:59.464673+00:00', 'retained': False, 'superseded_by': '/home/taeyang/MV/outputs/rt_detrv2_team111_runs/run_20261120T022604_ac728f354d724049a82564279bfac96b/epoch_0033.pt'} |
| 32 | {'path': 'epoch_0033.pt', 'sha256': '649012ab76e6e540d6cc6870142508eaa0e134020158863ca1263e9a228bcc19', 'bytes': 324776449, 'epoch': 33, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-21T06:48:28.933150+00:00', 'retained': False, 'superseded_by': '/home/taeyang/MV/outputs/rt_detrv2_team111_runs/run_20261120T022604_ac728f354d724049a82564279bfac96b/epoch_0034.pt'} |
| 33 | {'path': 'epoch_0034.pt', 'sha256': '9a49105756979abf0650074fd2cced47e19fdaac1b4ff68daa6ae7c47052922b', 'bytes': 324776449, 'epoch': 34, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-21T07:39:40.675355+00:00', 'retained': False, 'superseded_by': '/home/taeyang/MV/outputs/rt_detrv2_team111_runs/run_20261120T022604_ac728f354d724049a82564279bfac96b/epoch_0035.pt'} |
| 34 | {'path': 'epoch_0035.pt', 'sha256': 'a6738357d3705b8d43e9a4a029a4489fe3679fbb1db3fcac91f1ee2bd9336636', 'bytes': 324776449, 'epoch': 35, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-21T08:31:11.105192+00:00', 'retained': False, 'superseded_by': '/home/taeyang/MV/outputs/rt_detrv2_team111_runs/run_20261120T022604_ac728f354d724049a82564279bfac96b/epoch_0036.pt'} |
| 35 | {'path': 'epoch_0036.pt', 'sha256': '8c83d643c3f5098ec6de2be2ce02124cbe29f9acf8fc683b1437ca9b8844907d', 'bytes': 324776449, 'epoch': 36, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-21T09:22:49.478248+00:00', 'retained': False, 'superseded_by': '/home/taeyang/MV/outputs/rt_detrv2_team111_runs/run_20261120T022604_ac728f354d724049a82564279bfac96b/epoch_0037.pt'} |
| 36 | {'path': 'epoch_0037.pt', 'sha256': 'fb5a0b4b5d7799fb10444e97c214d386e8f38f7dc0189b842d9116b72b6c50aa', 'bytes': 324776449, 'epoch': 37, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-21T10:14:34.905081+00:00', 'retained': False, 'superseded_by': '/home/taeyang/MV/outputs/rt_detrv2_team111_runs/run_20261120T022604_ac728f354d724049a82564279bfac96b/epoch_0038.pt'} |
| 37 | {'path': 'epoch_0038.pt', 'sha256': '8a6ba8bab37fce63741f95dd71989c90539d6297faa9083a61e769279b1cb5d7', 'bytes': 324776449, 'epoch': 38, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-21T11:06:12.186364+00:00', 'retained': False, 'superseded_by': '/home/taeyang/MV/outputs/rt_detrv2_team111_runs/run_20261120T022604_ac728f354d724049a82564279bfac96b/epoch_0039.pt'} |
| 38 | {'path': 'epoch_0039.pt', 'sha256': 'a136c1397efe3c572c23034ffd22346546e6e07c34bfa802dfcaecff33a2d1c7', 'bytes': 324776449, 'epoch': 39, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-21T11:57:53.574358+00:00', 'retained': False, 'superseded_by': '/home/taeyang/MV/outputs/rt_detrv2_team111_runs/run_20261120T022604_ac728f354d724049a82564279bfac96b/epoch_0040.pt'} |
| 39 | {'path': 'epoch_0040.pt', 'sha256': 'f62f698925a2c59bbf76d3f947abcc08ad1735c2e214ea5240d494c47b64c460', 'bytes': 324776449, 'epoch': 40, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-21T12:49:38.005780+00:00', 'retained': False, 'superseded_by': '/home/taeyang/MV/outputs/rt_detrv2_team111_runs/run_20261120T022604_ac728f354d724049a82564279bfac96b/epoch_0041.pt'} |
| 40 | {'path': 'epoch_0041.pt', 'sha256': '83d6ad844a289595bae5b64a8235043a51f252363e3f1d42a48e5c49e38aeca4', 'bytes': 324776449, 'epoch': 41, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-21T13:41:14.764296+00:00', 'retained': False, 'superseded_by': '/home/taeyang/MV/outputs/rt_detrv2_team111_runs/run_20261120T022604_ac728f354d724049a82564279bfac96b/epoch_0042.pt'} |
| 41 | {'path': 'epoch_0042.pt', 'sha256': 'f50469916c6160859c1362beffc8af10678521ceb0f9477c318f0d15e92dcde6', 'bytes': 324776449, 'epoch': 42, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-21T14:32:51.126787+00:00', 'retained': False, 'superseded_by': '/home/taeyang/MV/outputs/rt_detrv2_team111_runs/run_20261120T022604_ac728f354d724049a82564279bfac96b/epoch_0043.pt'} |
| 42 | {'path': 'epoch_0043.pt', 'sha256': 'd8f5c008050f056c4b805e6faef7c239f5b5b73eac7eef45cf878fa4ddfaf8a9', 'bytes': 324776449, 'epoch': 43, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-21T15:24:42.674345+00:00', 'retained': False, 'superseded_by': '/home/taeyang/MV/outputs/rt_detrv2_team111_runs/run_20261120T022604_ac728f354d724049a82564279bfac96b/epoch_0044.pt'} |
| 43 | {'path': 'epoch_0044.pt', 'sha256': 'f72719bc13f87ef7a56fd5fe90cff38192533e83f0e8b1272bb429c11250f4d9', 'bytes': 324776449, 'epoch': 44, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-21T16:16:07.302811+00:00', 'retained': False, 'superseded_by': '/home/taeyang/MV/outputs/rt_detrv2_team111_runs/run_20261120T022604_ac728f354d724049a82564279bfac96b/epoch_0045.pt'} |
| 44 | {'path': 'epoch_0045.pt', 'sha256': '2f04c455d96a0b32f4d9a8cdb85f70d11893406eada69c39c02479a66ae3f360', 'bytes': 324776449, 'epoch': 45, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-21T17:08:03.135585+00:00', 'retained': False, 'superseded_by': '/home/taeyang/MV/outputs/rt_detrv2_team111_runs/run_20261120T022604_ac728f354d724049a82564279bfac96b/epoch_0046.pt'} |
| 45 | {'path': 'epoch_0046.pt', 'sha256': '41b8304ecb31f39d95b36b46123c803322d34343701885a1b96a4cd436520067', 'bytes': 324776449, 'epoch': 46, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-21T17:59:15.119523+00:00', 'retained': False, 'superseded_by': '/home/taeyang/MV/outputs/rt_detrv2_team111_runs/run_20261120T022604_ac728f354d724049a82564279bfac96b/epoch_0047.pt'} |
| 46 | {'path': 'epoch_0047.pt', 'sha256': '757dd2e056878f17afcca0a9aadc053e85952d81fc902762a8d517605b58d8c2', 'bytes': 324776449, 'epoch': 47, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-21T18:50:56.739892+00:00', 'retained': False, 'superseded_by': '/home/taeyang/MV/outputs/rt_detrv2_team111_runs/run_20261120T022604_ac728f354d724049a82564279bfac96b/epoch_0048.pt'} |
| 47 | {'path': 'epoch_0048.pt', 'sha256': '21ca127049a3190ec81b4e7e81af51d60fd76903b3d523d5f9053065956e955f', 'bytes': 324776449, 'epoch': 48, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-21T19:42:30.237923+00:00', 'retained': False, 'superseded_by': '/home/taeyang/MV/outputs/rt_detrv2_team111_runs/run_20261120T022604_ac728f354d724049a82564279bfac96b/epoch_0049.pt'} |
| 48 | {'path': 'epoch_0049.pt', 'sha256': '9c495815abdd09791c7ac225d6b5d8933e07199c87b6d1369169d67f77c81f8f', 'bytes': 324776449, 'epoch': 49, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-21T20:34:21.904497+00:00', 'retained': False, 'superseded_by': '/home/taeyang/MV/outputs/rt_detrv2_team111_runs/run_20261120T022604_ac728f354d724049a82564279bfac96b/epoch_0050.pt'} |
| 49 | {'path': 'epoch_0050.pt', 'sha256': '87cbf4203c53dec42c8df2eb42d5ac55c4a2bc0bc459e0fe9b81a1ea5bd7eab3', 'bytes': 324776449, 'epoch': 50, 'role': 'VALIDATION_CANDIDATE', 'time_utc': '2026-11-21T21:25:56.606417+00:00'} |

## 6. Loss 분석

- 관측: NaN/Inf 기록 2건. 값은 결측으로 보존하며 정상 Loss로 채우지 않았다.
- 관측: loss_vfl Train 처음 0.203683 → 마지막 0.246184. Loss 감소는 모델 성능 개선 증명이 아니다.
- 관측: loss_bbox Train 처음 0.604981 → 마지막 0.0294128. Loss 감소는 모델 성능 개선 증명이 아니다.
- 관측: loss_giou Train 처음 2.41479 → 마지막 0.129436. Loss 감소는 모델 성능 개선 증명이 아니다.
- 관측: loss_vfl_aux_0 Train 처음 0.21276 → 마지막 0.550977. Loss 감소는 모델 성능 개선 증명이 아니다.
- 관측: loss_bbox_aux_0 Train 처음 0.604981 → 마지막 0.0318501. Loss 감소는 모델 성능 개선 증명이 아니다.
- 관측: loss_giou_aux_0 Train 처음 2.41479 → 마지막 0.150024. Loss 감소는 모델 성능 개선 증명이 아니다.
- 관측: loss_vfl_aux_1 Train 처음 0.259331 → 마지막 0.230793. Loss 감소는 모델 성능 개선 증명이 아니다.
- 관측: loss_bbox_aux_1 Train 처음 0.604981 → 마지막 0.029194. Loss 감소는 모델 성능 개선 증명이 아니다.
- 관측: loss_giou_aux_1 Train 처음 2.41479 → 마지막 0.129763. Loss 감소는 모델 성능 개선 증명이 아니다.
- 관측: loss_vfl_dn_0 Train 처음 0.845608 → 마지막 0.300043. Loss 감소는 모델 성능 개선 증명이 아니다.
- 관측: loss_bbox_dn_0 Train 처음 0.244061 → 마지막 0.0420008. Loss 감소는 모델 성능 개선 증명이 아니다.
- 관측: loss_giou_dn_0 Train 처음 1.40743 → 마지막 0.20891. Loss 감소는 모델 성능 개선 증명이 아니다.
- 관측: loss_vfl_dn_1 Train 처음 0.931678 → 마지막 0.228057. Loss 감소는 모델 성능 개선 증명이 아니다.
- 관측: loss_bbox_dn_1 Train 처음 0.244061 → 마지막 0.0271394. Loss 감소는 모델 성능 개선 증명이 아니다.
- 관측: loss_giou_dn_1 Train 처음 1.40743 → 마지막 0.132822. Loss 감소는 모델 성능 개선 증명이 아니다.
- 관측: loss_vfl_dn_2 Train 처음 0.766339 → 마지막 0.232866. Loss 감소는 모델 성능 개선 증명이 아니다.
- 관측: loss_bbox_dn_2 Train 처음 0.244061 → 마지막 0.0271523. Loss 감소는 모델 성능 개선 증명이 아니다.
- 관측: loss_giou_dn_2 Train 처음 1.40743 → 마지막 0.125568. Loss 감소는 모델 성능 개선 증명이 아니다.
- 관측: loss_vfl_enc_0 Train 처음 0.392463 → 마지막 0.415512. Loss 감소는 모델 성능 개선 증명이 아니다.
- 관측: loss_bbox_enc_0 Train 처음 0.604981 → 마지막 0.058913. Loss 감소는 모델 성능 개선 증명이 아니다.
- 관측: loss_giou_enc_0 Train 처음 2.41479 → 마지막 0.355535. Loss 감소는 모델 성능 개선 증명이 아니다.
- 관측: loss_total Train 처음 20.6454 → 마지막 3.68215. Loss 감소는 모델 성능 개선 증명이 아니다.
- 검토 신호: gradient_norm 최대값이 중앙값의10배 초과. 원인이나 gradient explosion을 확정하지 않는다.
- 관측: Validation map50_95 최고값 0.546151, epoch=15. Test로 선정하지 않았다.

## 7. Validation 성능

| 항목 | 관측값 |
|---|---|
| images | 3695 |
| evaluated_images | 3695 |
| map50 | 0.81267 |
| map50_95 | 0.546151 |
| precision | 0.893895 |
| recall | 0.740072 |
| f1 | 0.809743 |
| tp | 1230 |
| fp | 146 |
| fn | 432 |
| exclusions | 0 |
| threshold_policy | {'image': None, 'pixel': None, 'pixel_score_range': None, 'detection': 0.66, 'source_split': 'validation', 'validation_ids_sha256': 'eec957c52e3eb4bf48302363fb6cf139438ae0cacbf1515e225a4ec8e28c6b84', 'protocol_sha256': '582a7377118d32cb2b0397e5416211702445796d92deb4aaf11086d3a4decab7', 'data_kind': 'REAL'} |
| validation_product_count | 900 |

## 8. Test 성능

| 항목 | 관측값 |
|---|---|
| images | 3734 |
| evaluated_images | 3734 |
| map50 | 0.815605 |
| map50_95 | 0.541145 |
| precision | 0.878576 |
| recall | 0.72523 |
| f1 | 0.794572 |
| tp | 1259 |
| fp | 174 |
| fn | 477 |
| exclusions | 0 |
| threshold_policy | {'image': None, 'pixel': None, 'pixel_score_range': None, 'detection': 0.66, 'source_split': 'validation', 'validation_ids_sha256': 'eec957c52e3eb4bf48302363fb6cf139438ae0cacbf1515e225a4ec8e28c6b84', 'protocol_sha256': '582a7377118d32cb2b0397e5416211702445796d92deb4aaf11086d3a4decab7', 'data_kind': 'REAL'} |
| validation_product_count | 900 |

## 9. 클래스별 성능

| 항목 | 관측값 |
|---|---|
| audiojack/BX | {'class_id': 0, 'ap': 0.766173331618876, 'ap50': 0.9819981998199818, 'recall': 0.7999999999999999} |
| audiojack/HS | {'class_id': 1, 'ap': 0.6931920162049501, 'ap50': 1.0, 'recall': 0.76} |
| audiojack/QS | {'class_id': 2, 'ap': 0.5633144490515135, 'ap50': 0.7967596759675969, 'recall': 0.6909090909090908} |
| audiojack/ZW | {'class_id': 3, 'ap': 0.7065328898759301, 'ap50': 1.0, 'recall': 0.75} |
| bottle_cap/AK | {'class_id': 4, 'ap': 0.664873128969234, 'ap50': 0.9956683168316832, 'recall': 0.7133333333333333} |
| bottle_cap/HS | {'class_id': 5, 'ap': 0.8537682755365904, 'ap50': 0.9798679867986796, 'recall': 0.8866666666666667} |
| bottle_cap/QS | {'class_id': 6, 'ap': 0.7814280943254581, 'ap50': 0.9872701555869875, 'recall': 0.8666666666666666} |
| bottle_cap/ZW | {'class_id': 7, 'ap': 0.41091495999179084, 'ap50': 0.5023216591662734, 'recall': 0.44545454545454544} |
| button_battery/AK | {'class_id': 8, 'ap': 0.4251227541708257, 'ap50': 0.8630997715156129, 'recall': 0.54} |
| button_battery/CH | {'class_id': 9, 'ap': 0.22365309139619882, 'ap50': 0.5163659766224772, 'recall': 0.6294117647058823} |
| button_battery/HS | {'class_id': 10, 'ap': 0.6890646357093232, 'ap50': 0.8532228406808839, 'recall': 0.8239999999999998} |
| button_battery/ZW | {'class_id': 11, 'ap': 0.8099809734414425, 'ap50': 1.0, 'recall': 0.89} |
| end_cap/HS | {'class_id': 12, 'ap': 0.8873502115312203, 'ap50': 1.0, 'recall': 0.9199999999999999} |
| end_cap/PS | {'class_id': 13, 'ap': 0.4674125174390414, 'ap50': 0.7585893002255724, 'recall': 0.6727272727272727} |
| end_cap/QS | {'class_id': 14, 'ap': 0.7331193931154755, 'ap50': 0.9834983498349833, 'recall': 0.8300000000000001} |
| end_cap/ZW | {'class_id': 15, 'ap': 0.47973075308540775, 'ap50': 0.7499521788913587, 'recall': 0.588235294117647} |
| eraser/AK | {'class_id': 16, 'ap': 0.5691201299501151, 'ap50': 1.0, 'recall': 0.7} |
| eraser/HS | {'class_id': 17, 'ap': 0.7222630745099532, 'ap50': 1.0, 'recall': 0.7857142857142857} |
| eraser/QS | {'class_id': 18, 'ap': 0.5779071427342496, 'ap50': 1.0, 'recall': 0.675} |
| eraser/ZW | {'class_id': 19, 'ap': 0.5492116791329732, 'ap50': 0.8884575299635226, 'recall': 0.7} |
| fire_hood/AK | {'class_id': 20, 'ap': 0.35095762185398793, 'ap50': 0.6666666666666669, 'recall': 0.8} |
| fire_hood/HS | {'class_id': 21, 'ap': 0.8348058514738945, 'ap50': 1.0, 'recall': 0.8692307692307694} |
| fire_hood/QS | {'class_id': 22, 'ap': 0.5795430498851484, 'ap50': 0.8845900599912209, 'recall': 0.745} |
| fire_hood/ZW | {'class_id': 23, 'ap': 0.3986228369162392, 'ap50': 0.7524752475247526, 'recall': 0.625} |
| mint/QS | {'class_id': 24, 'ap': 0.05127836462812663, 'ap50': 0.2059317995045856, 'recall': 0.4444444444444445} |
| mint/YW | {'class_id': 25, 'ap': 0.30413136205464947, 'ap50': 0.5663113842862988, 'recall': 0.5821428571428571} |
| mint/ZW | {'class_id': 26, 'ap': 0.3693664587888963, 'ap50': 0.743559071824882, 'recall': 0.5310344827586208} |
| mounts/AK | {'class_id': 27, 'ap': 0.30202221418615416, 'ap50': 0.6900440044004401, 'recall': 0.5833333333333334} |
| mounts/QS | {'class_id': 28, 'ap': 0.777789377522105, 'ap50': 1.0, 'recall': 0.8571428571428571} |
| mounts/ZW | {'class_id': 29, 'ap': 0.8007633417072614, 'ap50': 1.0, 'recall': 0.8789473684210527} |
| pcb/HS | {'class_id': 30, 'ap': 0.08742725345314843, 'ap50': 0.252154571727983, 'recall': 0.5571428571428572} |
| pcb/QS | {'class_id': 31, 'ap': 0.42746227233341727, 'ap50': 0.8455518543057474, 'recall': 0.5884615384615384} |
| pcb/YW | {'class_id': 32, 'ap': 0.6924555230615671, 'ap50': 0.9248410994945648, 'recall': 0.776} |
| pcb/ZW | {'class_id': 33, 'ap': 0.8053867442349537, 'ap50': 1.0, 'recall': 0.9} |
| phone_battery/AK | {'class_id': 34, 'ap': 0.45754402764548685, 'ap50': 0.7097365597504255, 'recall': 0.69} |
| phone_battery/HS | {'class_id': 35, 'ap': 0.5883276698159695, 'ap50': 0.7663366336633664, 'recall': 0.7500000000000001} |
| phone_battery/PS | {'class_id': 36, 'ap': 0.19347637536545859, 'ap50': 0.7658140814081409, 'recall': 0.54} |
| phone_battery/ZW | {'class_id': 37, 'ap': 0.6282890541029199, 'ap50': 0.9525877587758778, 'recall': 0.7454545454545456} |
| plastic_nut/AK | {'class_id': 38, 'ap': 0.7184074289781919, 'ap50': 1.0, 'recall': 0.7555555555555555} |
| plastic_nut/HS | {'class_id': 39, 'ap': 0.8881188118811881, 'ap50': 1.0, 'recall': 0.9} |
| plastic_nut/QS | {'class_id': 40, 'ap': 0.5441413217160386, 'ap50': 0.7997394353553378, 'recall': 0.676923076923077} |
| plastic_nut/ZW | {'class_id': 41, 'ap': 0.6682853217941027, 'ap50': 0.9947194719471949, 'recall': 0.7357142857142857} |
| plastic_plug/AK | {'class_id': 42, 'ap': 0.6630515511701779, 'ap50': 0.969059405940594, 'recall': 0.7545454545454545} |
| plastic_plug/HS | {'class_id': 43, 'ap': 0.21324988643681464, 'ap50': 0.441622159821077, 'recall': 0.6399999999999999} |
| plastic_plug/QS | {'class_id': 44, 'ap': 0.3366534668888985, 'ap50': 0.7115323819515349, 'recall': 0.44666666666666666} |
| plastic_plug/ZW | {'class_id': 45, 'ap': 0.28052991916377595, 'ap50': 0.6047490151663311, 'recall': 0.4777777777777777} |
| porcelain_doll/CH | {'class_id': 46, 'ap': 0.3617788742039687, 'ap50': 0.682315645315329, 'recall': 0.58} |
| porcelain_doll/HS | {'class_id': 47, 'ap': 0.4152190182181039, 'ap50': 0.8081519806943922, 'recall': 0.611111111111111} |
| porcelain_doll/ZW | {'class_id': 48, 'ap': 0.3775550356504792, 'ap50': 0.8889674681753892, 'recall': 0.6230769230769232} |
| regulator/AK | {'class_id': 49, 'ap': 0.6784283723367365, 'ap50': 1.0, 'recall': 0.8} |
| regulator/HS | {'class_id': 50, 'ap': 0.30971389106446046, 'ap50': 0.6854473245733063, 'recall': 0.4916666666666667} |
| regulator/QS | {'class_id': 51, 'ap': 0.4613712172084598, 'ap50': 0.918801119242359, 'recall': 0.6058823529411764} |
| regulator/ZW | {'class_id': 52, 'ap': 0.34250278476123475, 'ap50': 0.8316831683168316, 'recall': 0.4833333333333333} |
| rolled_strip_base/AK | {'class_id': 53, 'ap': 0.7784416703483286, 'ap50': 1.0, 'recall': 0.86} |
| rolled_strip_base/QS | {'class_id': 54, 'ap': 0.6958968235072469, 'ap50': 1.0, 'recall': 0.7866666666666666} |
| rolled_strip_base/ZW | {'class_id': 55, 'ap': 0.7217196958822659, 'ap50': 0.9222887431811884, 'recall': 0.8032258064516128} |
| sim_card_set/CH | {'class_id': 56, 'ap': 0.6797509833441032, 'ap50': 1.0, 'recall': 0.8066666666666666} |
| sim_card_set/HS | {'class_id': 57, 'ap': 0.6017932018441874, 'ap50': 0.9158415841584159, 'recall': 0.7357142857142858} |
| sim_card_set/ZW | {'class_id': 58, 'ap': 0.75510216307611, 'ap50': 0.8962609450259448, 'recall': 0.8333333333333334} |
| switch/HS | {'class_id': 59, 'ap': 0.7386796927067287, 'ap50': 0.925858434714914, 'recall': 0.8} |
| switch/QS | {'class_id': 60, 'ap': 0.4013705221830945, 'ap50': 0.769059896279629, 'recall': 0.5818181818181818} |
| switch/ZW | {'class_id': 61, 'ap': 0.6816792996114474, 'ap50': 0.9016501650165016, 'recall': 0.7464285714285716} |
| tape/HS | {'class_id': 62, 'ap': 0.8064561652076622, 'ap50': 1.0, 'recall': 0.8666666666666666} |
| tape/PS | {'class_id': 63, 'ap': 0.46416445951391466, 'ap50': 0.8708473663065969, 'recall': 0.6} |
| tape/QS | {'class_id': 64, 'ap': 0.6379500363287937, 'ap50': 1.0, 'recall': 0.78} |
| tape/ZW | {'class_id': 65, 'ap': 0.563163004845635, 'ap50': 0.714851485148515, 'recall': 0.6857142857142857} |
| terminalblock/AK | {'class_id': 66, 'ap': 0.7098439244812086, 'ap50': 1.0, 'recall': 0.7608695652173914} |
| terminalblock/QS | {'class_id': 67, 'ap': 0.682250865588789, 'ap50': 1.0, 'recall': 0.7766666666666666} |
| terminalblock/ZW | {'class_id': 68, 'ap': 0.4489935412724018, 'ap50': 0.7811407773591619, 'recall': 0.6642857142857143} |
| toothbrush/CH | {'class_id': 69, 'ap': 0.22636587503550187, 'ap50': 0.530221392493838, 'recall': 0.6421052631578947} |
| toothbrush/QS | {'class_id': 70, 'ap': 0.27975531412737875, 'ap50': 0.580842565619882, 'recall': 0.5542857142857143} |
| toothbrush/ZW | {'class_id': 71, 'ap': 0.34492901626902145, 'ap50': 0.5892471928036304, 'recall': 0.5777777777777777} |
| toy/AK | {'class_id': 72, 'ap': 0.7013250162225525, 'ap50': 1.0, 'recall': 0.76} |
| toy/HS | {'class_id': 73, 'ap': 0.5257295150492692, 'ap50': 0.649125060122775, 'recall': 0.715} |
| toy/QS | {'class_id': 74, 'ap': 0.8426182618261826, 'ap50': 1.0, 'recall': 0.86} |
| toy/ZW | {'class_id': 75, 'ap': 0.7338072592732573, 'ap50': 0.9335020720117122, 'recall': 0.8333333333333334} |
| toy_brick/AK | {'class_id': 76, 'ap': 0.46604016642682167, 'ap50': 0.7488547702696535, 'recall': 0.71} |
| toy_brick/HS | {'class_id': 77, 'ap': 0.37065296510920226, 'ap50': 0.6576420607913016, 'recall': 0.5076923076923078} |
| toy_brick/QS | {'class_id': 78, 'ap': 0.4412620950077438, 'ap50': 0.7579610120480487, 'recall': 0.5333333333333333} |
| toy_brick/ZW | {'class_id': 79, 'ap': 0.4217787582405432, 'ap50': 0.8334577912094671, 'recall': 0.55} |
| transistor1/BX | {'class_id': 80, 'ap': 0.8575416924205911, 'ap50': 0.9802080367019212, 'recall': 0.8939393939393939} |
| transistor1/QS | {'class_id': 81, 'ap': 0.2913747565971996, 'ap50': 0.7158202161297442, 'recall': 0.46428571428571425} |
| transistor1/ZW | {'class_id': 82, 'ap': 0.408804584567622, 'ap50': 0.7072155235325512, 'recall': 0.6571428571428573} |
| u_block/CH | {'class_id': 83, 'ap': 0.2955427541132231, 'ap50': 0.42318161067935445, 'recall': 0.64} |
| u_block/HS | {'class_id': 84, 'ap': 0.9504950495049505, 'ap50': 1.0, 'recall': 0.95} |
| u_block/QS | {'class_id': 85, 'ap': 0.48186114046869055, 'ap50': 0.8706110911382962, 'recall': 0.5857142857142856} |
| u_block/ZW | {'class_id': 86, 'ap': 0.6774513951629274, 'ap50': 0.901619532582629, 'recall': 0.78} |
| usb/BX | {'class_id': 87, 'ap': 0.6510536740672929, 'ap50': 0.888036303630363, 'recall': 0.7647058823529411} |
| usb/HS | {'class_id': 88, 'ap': 0.7680864715112133, 'ap50': 0.8811881188118812, 'recall': 0.7882352941176471} |
| usb/QS | {'class_id': 89, 'ap': 0.538886566592033, 'ap50': 0.9625412541254121, 'recall': 0.6666666666666666} |
| usb/ZW | {'class_id': 90, 'ap': 0.7978200630871176, 'ap50': 1.0, 'recall': 0.8529411764705882} |
| usb_adaptor/AK | {'class_id': 91, 'ap': 0.5743224083756777, 'ap50': 0.8967725343962969, 'recall': 0.6705882352941177} |
| usb_adaptor/CH | {'class_id': 92, 'ap': 0.050562000525176426, 'ap50': 0.10683955713109979, 'recall': 0.17708333333333331} |
| usb_adaptor/HS | {'class_id': 93, 'ap': 0.25928081036314166, 'ap50': 0.4147257449827541, 'recall': 0.4875} |
| usb_adaptor/ZW | {'class_id': 94, 'ap': 0.3954383713719606, 'ap50': 0.7388117874000087, 'recall': 0.5461538461538462} |
| vcpill/AK | {'class_id': 95, 'ap': 0.6104354003596869, 'ap50': 0.8653803841922656, 'recall': 0.7538461538461539} |
| vcpill/HS | {'class_id': 96, 'ap': 0.6268976446982579, 'ap50': 0.9454659751689451, 'recall': 0.7666666666666666} |
| vcpill/QS | {'class_id': 97, 'ap': 0.5443233199230014, 'ap50': 0.8863448797946131, 'recall': 0.6842105263157895} |
| vcpill/ZW | {'class_id': 98, 'ap': 0.8524988213107025, 'ap50': 1.0, 'recall': 0.8727272727272727} |
| wooden_beads/AK | {'class_id': 99, 'ap': 0.4329244794223128, 'ap50': 0.9002822631499265, 'recall': 0.6285714285714284} |
| wooden_beads/HS | {'class_id': 100, 'ap': 0.551731376721768, 'ap50': 0.7561789512284561, 'recall': 0.7166666666666666} |
| wooden_beads/QS | {'class_id': 101, 'ap': 0.5296540392932123, 'ap50': 0.787234148209705, 'recall': 0.740909090909091} |
| wooden_beads/ZW | {'class_id': 102, 'ap': None, 'ap50': None, 'recall': None} |
| woodstick/AK | {'class_id': 103, 'ap': 0.24978348957649893, 'ap50': 0.5734914825926228, 'recall': 0.5333333333333333} |
| woodstick/HS | {'class_id': 104, 'ap': 0.3162700695905763, 'ap50': 0.4817212490479817, 'recall': 0.42727272727272725} |
| woodstick/QS | {'class_id': 105, 'ap': None, 'ap50': None, 'recall': None} |
| woodstick/ZW | {'class_id': 106, 'ap': 0.7269594663164338, 'ap50': 1.0, 'recall': 0.9} |
| zipper/BX | {'class_id': 107, 'ap': 0.635732779939495, 'ap50': 0.9434229137199429, 'recall': 0.8} |
| zipper/PS | {'class_id': 108, 'ap': 0.026328622691053006, 'ap50': 0.07338986071835943, 'recall': 0.2692307692307693} |
| zipper/QS | {'class_id': 109, 'ap': 0.1701614149090836, 'ap50': 0.4316688823181101, 'recall': 0.4203703703703704} |
| zipper/ZW | {'class_id': 110, 'ap': 0.5083124861525996, 'ap50': 0.8696621013452696, 'recall': 0.6346153846153846} |

## 10. 품목·시점별 성능

| 항목 | 관측값 |
|---|---|
| audiojack | {'n': 106, 'auroc': None, 'ap': None, 'precision': 0.8571428571428571, 'recall': 0.9375, 'f1': 0.8955223880597015} |
| bottle_cap | {'n': 123, 'auroc': None, 'ap': None, 'precision': 0.8653846153846154, 'recall': 0.8490566037735849, 'f1': 0.8571428571428571} |
| button_battery | {'n': 132, 'auroc': None, 'ap': None, 'precision': 0.8490566037735849, 'recall': 0.6716417910447762, 'f1': 0.75} |
| end_cap | {'n': 135, 'auroc': None, 'ap': None, 'precision': 0.819672131147541, 'recall': 0.7692307692307693, 'f1': 0.7936507936507936} |
| eraser | {'n': 119, 'auroc': None, 'ap': None, 'precision': 0.9361702127659575, 'recall': 0.9777777777777777, 'f1': 0.9565217391304348} |
| fire_hood | {'n': 113, 'auroc': None, 'ap': None, 'precision': 0.7674418604651163, 'recall': 0.8461538461538461, 'f1': 0.8048780487804879} |
| mint | {'n': 113, 'auroc': None, 'ap': None, 'precision': 0.803921568627451, 'recall': 0.43157894736842106, 'f1': 0.5616438356164384} |
| mounts | {'n': 107, 'auroc': None, 'ap': None, 'precision': 1.0, 'recall': 0.84375, 'f1': 0.9152542372881356} |
| pcb | {'n': 138, 'auroc': None, 'ap': None, 'precision': 0.8867924528301887, 'recall': 0.746031746031746, 'f1': 0.8103448275862069} |
| phone_battery | {'n': 116, 'auroc': None, 'ap': None, 'precision': 0.8918918918918919, 'recall': 0.7674418604651163, 'f1': 0.825} |
| plastic_nut | {'n': 109, 'auroc': None, 'ap': None, 'precision': 0.918918918918919, 'recall': 0.85, 'f1': 0.8831168831168831} |
| plastic_plug | {'n': 115, 'auroc': None, 'ap': None, 'precision': 0.8888888888888888, 'recall': 0.5333333333333333, 'f1': 0.6666666666666666} |
| porcelain_doll | {'n': 106, 'auroc': None, 'ap': None, 'precision': 0.8518518518518519, 'recall': 0.5609756097560976, 'f1': 0.6764705882352942} |
| regulator | {'n': 113, 'auroc': None, 'ap': None, 'precision': 0.9666666666666667, 'recall': 0.7631578947368421, 'f1': 0.8529411764705882} |
| rolled_strip_base | {'n': 148, 'auroc': None, 'ap': None, 'precision': 1.0, 'recall': 0.9605263157894737, 'f1': 0.9798657718120806} |
| sim_card_set | {'n': 134, 'auroc': None, 'ap': None, 'precision': 0.9333333333333333, 'recall': 0.9032258064516129, 'f1': 0.9180327868852459} |
| switch | {'n': 135, 'auroc': None, 'ap': None, 'precision': 0.9310344827586207, 'recall': 0.8571428571428571, 'f1': 0.8925619834710744} |
| tape | {'n': 120, 'auroc': None, 'ap': None, 'precision': 0.9090909090909091, 'recall': 0.8695652173913043, 'f1': 0.8888888888888888} |
| terminalblock | {'n': 141, 'auroc': None, 'ap': None, 'precision': 0.96875, 'recall': 0.9253731343283582, 'f1': 0.9465648854961832} |
| toothbrush | {'n': 126, 'auroc': None, 'ap': None, 'precision': 0.631578947368421, 'recall': 0.5, 'f1': 0.5581395348837209} |
| toy | {'n': 138, 'auroc': None, 'ap': None, 'precision': 0.9016393442622951, 'recall': 0.859375, 'f1': 0.88} |
| toy_brick | {'n': 122, 'auroc': None, 'ap': None, 'precision': 0.95, 'recall': 0.6129032258064516, 'f1': 0.7450980392156863} |
| transistor1 | {'n': 138, 'auroc': None, 'ap': None, 'precision': 0.8507462686567164, 'recall': 0.76, 'f1': 0.8028169014084507} |
| u_block | {'n': 122, 'auroc': None, 'ap': None, 'precision': 0.8775510204081632, 'recall': 0.7962962962962963, 'f1': 0.8349514563106796} |
| usb | {'n': 142, 'auroc': None, 'ap': None, 'precision': 0.9696969696969697, 'recall': 0.8888888888888888, 'f1': 0.927536231884058} |
| usb_adaptor | {'n': 124, 'auroc': None, 'ap': None, 'precision': 0.8, 'recall': 0.3404255319148936, 'f1': 0.47761194029850745} |
| vcpill | {'n': 126, 'auroc': None, 'ap': None, 'precision': 0.9545454545454546, 'recall': 0.8076923076923077, 'f1': 0.875} |
| wooden_beads | {'n': 124, 'auroc': None, 'ap': None, 'precision': 0.8974358974358975, 'recall': 0.6363636363636364, 'f1': 0.7446808510638298} |
| woodstick | {'n': 99, 'auroc': None, 'ap': None, 'precision': 0.8888888888888888, 'recall': 0.6153846153846154, 'f1': 0.7272727272727273} |
| zipper | {'n': 150, 'auroc': None, 'ap': None, 'precision': 0.6986301369863014, 'recall': 0.5204081632653061, 'f1': 0.5964912280701754} |

| 항목 | 관측값 |
|---|---|
| C1 | {'n': 723, 'auroc': None, 'ap': None, 'precision': 0.8628158844765343, 'recall': 0.6988304093567251, 'f1': 0.7722132471728594} |
| C2 | {'n': 752, 'auroc': None, 'ap': None, 'precision': 0.8491803278688524, 'recall': 0.731638418079096, 'f1': 0.7860394537177542} |
| C3 | {'n': 742, 'auroc': None, 'ap': None, 'precision': 0.9021739130434783, 'recall': 0.75, 'f1': 0.819078947368421} |
| C4 | {'n': 768, 'auroc': None, 'ap': None, 'precision': 0.9112627986348123, 'recall': 0.739612188365651, 'f1': 0.8165137614678899} |
| C5 | {'n': 749, 'auroc': None, 'ap': None, 'precision': 0.8687943262411347, 'recall': 0.7060518731988472, 'f1': 0.7790143084260731} |

## 11. 예측 이미지와 그래프

### Train / Validation loss

![Train / Validation loss](figures/report_1/loss.png)

관측 이력만 표시. 합성 Run의 곡선은 실제 학습 결과가 아니다.

### Loss components

![Loss components](figures/report_1/loss_components.png)

관측 이력만 표시. 합성 Run의 곡선은 실제 학습 결과가 아니다.

### Learning rate

![Learning rate](figures/report_1/learning_rate.png)

관측 이력만 표시. 합성 Run의 곡선은 실제 학습 결과가 아니다.

### Gradient norm

![Gradient norm](figures/report_1/gradient_norm.png)

관측 이력만 표시. 합성 Run의 곡선은 실제 학습 결과가 아니다.

### Epoch duration

![Epoch duration](figures/report_1/epoch_seconds.png)

관측 이력만 표시. 합성 Run의 곡선은 실제 학습 결과가 아니다.

### Validation metrics

![Validation metrics](figures/report_1/validation_metrics.png)

관측 이력만 표시. 합성 Run의 곡선은 실제 학습 결과가 아니다.

### Confusion matrix

![Confusion matrix](figures/report_1/validation_confusion.png)

GT행/예측열, BACKGROUND 행은FP·열은FN. 클래스무관 IoU 매칭 표다.

### validation category

![validation category](figures/report_1/validation_category.png)

고정 Validation Threshold의 그룹별 F1. 단일/소량 표본은 일반화 근거가 부족하다.

### validation view

![validation view](figures/report_1/validation_view.png)

고정 Validation Threshold의 그룹별 F1. 단일/소량 표본은 일반화 근거가 부족하다.

### Confusion matrix

![Confusion matrix](figures/report_1/test_confusion.png)

GT행/예측열, BACKGROUND 행은FP·열은FN. 클래스무관 IoU 매칭 표다.

### test category

![test category](figures/report_1/test_category.png)

고정 Validation Threshold의 그룹별 F1. 단일/소량 표본은 일반화 근거가 부족하다.

### test view

![test view](figures/report_1/test_view.png)

고정 Validation Threshold의 그룹별 F1. 단일/소량 표본은 일반화 근거가 부족하다.

### Latency distribution

![Latency distribution](figures/report_1/latency.png)

전처리/후처리를 분리했다. 다른 GPU나 batch/input 집합과 속도 순위를 합치지 않는다.

### Run / stability events

![Run / stability events](figures/report_1/stability_events.png)

NaN/Inf·중단·예외 등 관측 사건이다. 사건이 없다고 실제 학습 안정성이 입증된 것은 아니다.

## 12. FP/FN 및 실패 사례

| 항목 | 관측값 |
|---|---|
| tp | 1259 |
| fp | 174 |
| fn | 477 |
| pixel_exclusions | N/A |
| exclusions | [] |

## 13. 추론 속도 (FPS)

| 항목 | 관측값 |
|---|---|
| model_only FPS [images/s] | 148.494 |
| model_only objects/s | N/A |
| model_only mean latency [ms/batch] | 26.9371 |
| end_to_end FPS [images/s] | 29.0609 |
| end_to_end objects/s | N/A |
| end_to_end mean latency [ms/batch] | 137.642 |
| scope | End-to-end includes decode, approved crop, resize, GPU inference, original XYXY restoration |
| fps_unit | N/A |
| batch_size | 4 |
| batch_size_objects | N/A |
| warmup | 5 |
| repetitions | 20 |
| device | cuda:0 |
| precision | float16_amp |

| 항목 | 관측값 |
|---|---|
| subject | VALIDATION_IMAGES |
| model_only | {'mean_ms': 26.937084353994578, 'p50_ms': 23.750049513182603, 'p95_ms': 34.60820764594248, 'samples_ms': [24.815971992211416, 24.525776010705158, 23.933423013659194, 23.597306018928066, 23.598556988872588, 23.68157502496615, 23.641334992134944, 23.71466500335373, 23.56995499576442, 23.645634995773435, 24.083909986075014, 23.559986002510414, 28.77476901630871, 23.627132002729923, 23.653525015106425, 23.785434023011476, 23.857265012338758, 65.24353500572033, 32.99582199542783, 30.43610998429358], 'repetitions': 20, 'batch_size': 4, 'throughput_images_s': 148.49417061749776, 'fps': 148.49417061749776} |
| end_to_end | {'mean_ms': 137.64204225008143, 'p50_ms': 139.01524498942308, 'p95_ms': 148.33607405307703, 'samples_ms': [124.21014500432648, 120.89266098337248, 123.79069800954312, 129.26811701618135, 146.76293201046064, 152.01468399027362, 129.1281479934696, 143.35744600975886, 148.1424630037509, 144.38919600797817, 140.16247799736448, 137.6852469984442, 140.0004749884829, 134.96602099621668, 138.59685600618832, 140.89870202587917, 141.99975098017603, 138.54433500091545, 139.34349798364565, 138.68699199520051], 'repetitions': 20, 'batch_size': 4, 'throughput_images_s': 29.060888189470564, 'fps': 29.060888189470564} |
| stages | {'preprocess': {'mean_ms': 102.84119014686439, 'p50_ms': 101.6567339975154, 'p95_ms': 112.91313659603476, 'samples_ms': [97.95987099641934, 94.9775530025363, 97.74382199975662, 103.05221399175934, 110.12520600343123, 125.91184600023553, 102.42927598301321, 106.00402799900621, 112.22899399581365, 108.09276098734699, 103.04669599281624, 99.76981600630097, 101.86913298093714, 96.4176350098569, 99.24946801038459, 101.44433501409367, 102.52726398175582, 97.75822100345977, 99.0575979813002, 97.15806599706411], 'repetitions': 20, 'batch_size': 4, 'throughput_images_s': 38.89492132760931, 'fps': 38.89492132760931}, 'model': {'mean_ms': 31.68115810258314, 'p50_ms': 33.66744100640062, 'p95_ms': 37.63749219069723, 'samples_ms': [23.134518996812403, 23.17269900231622, 22.963110008277, 23.187377024441957, 33.2546140125487, 23.01495199208148, 23.036013008095324, 33.082806010497734, 32.8074439894408, 32.998612005030736, 34.080268000252545, 35.034518979955465, 35.240388999227434, 35.62954399967566, 36.64662400842644, 36.64816400851123, 36.64191500865854, 37.62162599014118, 37.48901700600982, 37.93895000126213], 'repetitions': 20, 'batch_size': 4, 'throughput_images_s': 126.25801074089706, 'fps': 126.25801074089706}, 'postprocess': {'mean_ms': 3.1182435021037236, 'p50_ms': 3.058585003600456, 'p95_ms': 3.6914511612849314, 'samples_ms': [3.1135249882936478, 2.741278993198648, 3.082915995037183, 3.02737599122338, 3.3814320049714297, 3.0867760069668293, 3.6610790120903403, 4.268521995982155, 3.1044650240801275, 3.2958929950837046, 3.0342540121637285, 2.879632025724277, 2.889602998038754, 2.917771984357387, 2.6995340012945235, 2.8046329971402884, 2.8289319889154285, 3.163078014040366, 2.795943000819534, 3.58822601265274], 'repetitions': 20, 'batch_size': 4, 'throughput_images_s': 1282.7734579744651, 'fps': 1282.7734579744651}} |
| model_load_seconds | 0.254036 |
| hardware_sha256 | 5a7102f38e2a211c737a18d2573ed82b7c525b0e021a0ebca268db56a6da9b47 |
| batch_size | 4 |
| warmup | 5 |
| repetitions | 20 |
| input_set_sha256 | 6c32f7b8f3a0a0c0e76d030e292088af6ffb8819d07188c1e85c54ba7ef280c0 |

## 14. 모델 크기

| 항목 | 관측값 |
|---|---|
| parameters | 20224268 |
| trainable_parameters | 0 |
| checkpoint | {'bytes': 324776449, 'sha256': '176e2615efdf3a1e01c6277182c3c442c0d38fd19af84149f867c57a1e85496a'} |
| memory_bank_bytes | N/A |
| search_index_bytes | N/A |

## 15. 메모리

| 항목 | 관측값 |
|---|---|
| peak_cpu_rss_bytes | 1296474112 |
| cpu_rss_baseline_bytes | 1269456896 |
| cpu_rss_delta_bytes | 27017216 |
| rss_measurement | sampled_process_RSS_5ms_not_exact_model_memory |
| gpu_memory | {'model_only': {'peak_allocated_bytes': 611790336, 'peak_reserved_bytes': 2021654528}, 'end_to_end': {'peak_allocated_bytes': 611790336, 'peak_reserved_bytes': 2021654528}} |

## 16. 실패와 한계

상태: COMPLETED. 실제 GPU·공식 모델 통합 여부는 별도 확인한다. 미측정 값은 N/A다.

| 항목 | 관측값 |
|---|---|
| missing_plots | [{'plot': 'gpu_memory', 'reason': 'NOT_MEASURED'}] |
| events | [{'time_utc': '2026-11-20T02:26:04.272705+00:00', 'event': 'STARTED'}, {'time_utc': '2026-11-20T14:42:58.320753+00:00', 'event': 'NONFINITE_METRIC', 'metric': 'gradient_norm', 'epoch': 15, 'step': 204400, 'phase': 'train'}, {'time_utc': '2026-11-21T05:33:52.042410+00:00', 'event': 'NONFINITE_METRIC', 'metric': 'gradient_norm', 'epoch': 32, 'step': 451100, 'phase': 'train'}, {'time_utc': '2026-11-21T21:27:57.766624+00:00', 'event': 'COMPLETED', 'training_executed': True}] |

## 17. 재현 명령어

```bash

environments/rt_detrv2_gpu/.venv/bin/python scripts/run_rt_detrv2_team111.py --config configs/experiments/rt_detrv2_r18vd_team111_gpu.json --train

```

[설정](config.json) · [환경](environment.json) · [학습 이력](training_history.csv)
