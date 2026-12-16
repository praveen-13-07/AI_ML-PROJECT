# Phase 3 Report — Multi-Label Deep Learning Models & Evaluation

## 1. Problem Setup & Beginner-Friendly ML Explanation

- **Task:** Multi-label image classification on the **Google SCIN Head-or-Neck** dataset (`1,101` train / `237` val / `237` test images; zero `case_id` or `dhash_hex` leakage).
- **Five Target Attributes:**
  1. `textures_raised_or_bumpy` (`75.0%` positive)
  2. `textures_rough_or_flaky` (`30.9%` positive)
  3. `textures_flat` (`20.1%` positive)
  4. `textures_fluid_filled` (`19.2%` positive)
  5. `symptom_darkening` (`12.9%` positive)
- **Why `BCEWithLogitsLoss(pos_weight=...)`?**
  Unlike single-label softmax classification (where classes are mutually exclusive), a skin photo can simultaneously be `raised_or_bumpy` and show `symptom_darkening`. `BCEWithLogitsLoss` treats each of the 5 outputs as an independent sigmoid probability, and `pos_weight = neg_count / pos_count` computed strictly on `train.csv` (`[0.331, 2.316, 4.145, 4.169, 7.535]`) penalizes missed minority positives more strongly.
- **Two-Stage Transfer Learning (`MobileNetV3-Large` & `EfficientNet-B0`):**
  1. **Warmup (3 epochs, `lr=3e-4`):** Freeze the ImageNet-pretrained convolutional backbone and train only the regularized classification head (`Dropout(0.50)` + `Linear`) so random head weights do not destroy pretrained filters.
  2. **Fine-tuning (up to 25 epochs, `weight_decay=1e-2`):** Unfreeze the backbone with a smaller learning rate (`5e-5` backbone, `1.5e-4` head), `ReduceLROnPlateau`, and early stopping (`patience=6`) monitoring `val_loss`.
- **Hardware Used:** `NVIDIA GeForce RTX 3050 6GB Laptop GPU` (`torch 2.14.1+cu126`, mixed-precision `torch.amp`).

---

## 2. Held-Out Test Set Model Comparison

All models were selected strictly by `val_loss` / validation macro PR-AUC. `test.csv` was evaluated once at the end.

### Macro Averages on `test.csv` (`n = 237`)

| Model | Best Epoch | Best Val Loss | Test Precision (@0.5) | Test Recall (@0.5) | Test F1 (@0.5) | Test F1 (@Val-Thr) | Test ROC-AUC | Test PR-AUC |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `custom_cnn` (Baseline) | 9 | `0.97106` | `0.3908` | `0.4869` | `0.3161` | `0.4712` | `0.5320` | `0.3839` |
| **`mobilenet_v3_large` (Best)** | **6** | **`0.98717`** | **`0.4017`** | **`0.4816`** | **`0.4176`** | `0.4700` | **`0.5939`** | **`0.4136`** |
| `efficientnet_b0` | 6 | `0.99442` | `0.3337` | `0.3488` | `0.3194` | `0.4289` | `0.5167` | `0.3533` |

### Per-Class Held-Out Test Metrics for Best Model (`mobilenet_v3_large` @ `0.50`)

| Attribute | Pos / Neg | Precision | Recall | F1 | ROC-AUC | PR-AUC | Confusion Matrix (TN / FP / FN / TP) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `textures_raised_or_bumpy` | `177 / 60` | `0.8034` | `0.5311` | `0.6395` | `0.5772` | `0.8150` | `37 / 23 / 83 / 94` |
| `textures_rough_or_flaky` | `83 / 154` | `0.3824` | `0.4699` | `0.4216` | `0.5538` | `0.3915` | `91 / 63 / 44 / 39` |
| `textures_flat` | `46 / 191` | `0.3299` | `0.6957` | `0.4476` | `0.7282` | `0.4206` | `126 / 65 / 14 / 32` |
| `textures_fluid_filled` | `49 / 188` | `0.2623` | `0.3265` | `0.2909` | `0.5263` | `0.2437` | `143 / 45 / 33 / 16` |
| `symptom_darkening` | `39 / 198` | `0.2308` | `0.3846` | `0.2885` | `0.5839` | `0.1970` | `148 / 50 / 24 / 15` |

---

## 3. Overfitting, Failure Cases & Skin-Tone Fairness

- **Overfitting Observation:**
  - `custom_cnn` (`train_ROC=0.5870` vs `test_ROC=0.5320`): small capacity limits overfitting, but lacks representational power for subtle textures.
  - `mobilenet_v3_large` (`train_ROC=0.7752` vs `test_ROC=0.5939`) and `efficientnet_b0` (`train_ROC=0.8062` vs `test_ROC=0.5167`): both pretrained backbones memorize training patterns rapidly after ~6 epochs on `1,101` images, so early stopping and strong regularization (`Dropout(0.50)`, `weight_decay=1e-2`) were essential.
- **Class-Specific Failures:**
  - `textures_fluid_filled` (`PR-AUC=0.2437`) and `symptom_darkening` (`PR-AUC=0.1970`) remain challenging due to scarce positives (`213` and `129` in train), variable smartphone lighting, and subjective self-reported labels.
- **Skin-Tone Subgroup Evaluation on `test.csv` (`mobilenet_v3_large` @ `0.50`):**
  - **Monk Skin Tone (US):**
    - `Light (MST 1-2, n=120)`: Macro F1 `0.3758`, ROC-AUC `0.6247`, PR-AUC `0.4014`
    - `Medium (MST 3-4, n=79)`: Macro F1 `0.3962`, ROC-AUC `0.5698`, PR-AUC `0.4416`
    - `Darker (MST 5-8, n=38)`: Macro F1 `0.4665`, ROC-AUC `0.5503`, PR-AUC `0.5073` (lower ROC-AUC on darker tones highlights the impact of training data imbalance in MST 5–9).
  - **Self-Reported Fitzpatrick (where provided):**
    - `FST 1-2 (n=46)`: F1 `0.3729`, ROC-AUC `0.5222`, PR-AUC `0.4225`
    - `FST 3-4 (n=66)`: F1 `0.3685`, ROC-AUC `0.6411`, PR-AUC `0.4385`
    - `FST 5-6 (n=22)`: F1 `0.4586`, ROC-AUC `0.5863`, PR-AUC `0.5414`

---

## 4. Saved Artifacts & Visual Figures

- Best model & config: `ml/saved_models/mobilenet_v3_large_best.pt` and [best_model_config.json](file:///c:/Users/Praveen/OneDrive/Documents/Anti%20gravity/AI_ML%20PROJECT/ml/saved_models/best_model_config.json)
- Full metrics JSON: [evaluation_report.json](file:///c:/Users/Praveen/OneDrive/Documents/Anti%20gravity/AI_ML%20PROJECT/ml/evaluation/evaluation_report.json)
- Visualizations in `ml/evaluation/figures/`:
  - [training_curves.png](file:///c:/Users/Praveen/OneDrive/Documents/Anti%20gravity/AI_ML%20PROJECT/ml/evaluation/figures/training_curves.png)
  - [model_comparison_macro.png](file:///c:/Users/Praveen/OneDrive/Documents/Anti%20gravity/AI_ML%20PROJECT/ml/evaluation/figures/model_comparison_macro.png)
  - [per_class_pr_roc_auc.png](file:///c:/Users/Praveen/OneDrive/Documents/Anti%20gravity/AI_ML%20PROJECT/ml/evaluation/figures/per_class_pr_roc_auc.png)
  - [best_model_skin_tone_fairness.png](file:///c:/Users/Praveen/OneDrive/Documents/Anti%20gravity/AI_ML%20PROJECT/ml/evaluation/figures/best_model_skin_tone_fairness.png)
  - Confusion matrices: `custom_cnn_confusion_matrices.png`, `mobilenet_v3_large_confusion_matrices.png`, `efficientnet_b0_confusion_matrices.png`

---

## 5. Honest Scope & Limitations

- The trained model estimates **5 observable SCIN attributes** (`raised_or_bumpy`, `rough_or_flaky`, `flat`, `fluid_filled`, `symptom_darkening`) with modest real-world smartphone discrimination (`macro ROC-AUC = 0.5939`), **not** clinical accuracy.
- It does **not** predict oily, dry, or combination skin type, nor blackheads, enlarged pores, or wrinkles.
