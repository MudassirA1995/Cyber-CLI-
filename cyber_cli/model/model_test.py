import os
import re
import json
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import Dataset, DataLoader
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report
from tqdm import tqdm

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# ==========================================
# 1. Configuration & Paths
# ==========================================
DATA_PATH = os.path.join(os.getcwd(), "data", "scm_siem_logs_dataset.csv")
MODEL_DIR = os.path.join(os.getcwd(), "models")
RESULTS_DIR = os.path.join(os.getcwd(), "results")
os.makedirs(RESULTS_DIR, exist_ok=True)

TEST_SAMPLE_SIZE = 2000  # Number of unseen rows to test on
BATCH_SIZE = 64
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

# ==========================================
# 2. Preprocessing & Model Definition
#    (Must match the training script)
# ==========================================
def normalize_and_tokenize(log_text: str) -> list[str]:
    text = str(log_text).lower()
    text = re.sub(r"\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}", " <TS> ", text)
    text = re.sub(r"\b(?:\d{1,3}\.){3}\d{1,3}\b", " <IP> ", text)
    text = re.sub(r"\b[a-f0-9]{10,64}\b", " <HASH> ", text)
    text = re.sub(r"\b\d+\b", " <NUM> ", text)
    return re.findall(r"<[a-z]+>|[a-z0-9_]+", text)

def encode_log(tokens: list[str], token2idx: dict, max_len: int) -> list[int]:
    ids = [token2idx.get(t, 1) for t in tokens[:max_len]]  # 1 = <UNK>
    if len(ids) < max_len:
        ids += [0] * (max_len - len(ids))                  # 0 = <PAD>
    return ids

class TestLogDataset(Dataset):
    def __init__(self, sequences):
        self.X = torch.tensor(sequences, dtype=torch.long)

    def __len__(self):
        return len(self.X)

    def __getitem__(self, idx):
        return self.X[idx]

class SecurityLogRNN(nn.Module):
    def __init__(self, vocab_size: int, num_classes: int, rnn_type: str, hp: dict):
        super().__init__()
        self.rnn_type = rnn_type.upper()
        self.bidirectional = hp["bidirectional"]
        self.embedding = nn.Embedding(vocab_size, hp["embed_dim"], padding_idx=0)

        rnn_cls = nn.LSTM if self.rnn_type == "LSTM" else nn.GRU
        self.rnn = rnn_cls(
            input_size=hp["embed_dim"],
            hidden_size=hp["hidden_dim"],
            num_layers=hp["num_layers"],
            batch_first=True,
            bidirectional=self.bidirectional,
            dropout=hp["dropout"] if hp["num_layers"] > 1 else 0.0
        )

        fc_in = hp["hidden_dim"] * 2 if self.bidirectional else hp["hidden_dim"]
        self.dropout = nn.Dropout(hp["dropout"])
        self.fc = nn.Linear(fc_in, num_classes)

    def forward(self, x):
        embedded = self.embedding(x)
        if self.rnn_type == "LSTM":
            _, (hidden, _) = self.rnn(embedded)
        else:
            _, hidden = self.rnn(embedded)

        feat = torch.cat((hidden[-2], hidden[-1]), dim=1) if self.bidirectional else hidden[-1]
        return self.fc(self.dropout(feat))

# ==========================================
# 3. Plot Predicted vs. Actual Performance
# ==========================================
def plot_predicted_vs_actual(df_results: pd.DataFrame, model_name: str, overall_acc: float, save_path: str):
    classes = sorted(df_results["actual_attack_type"].unique())
    actual_counts = [int((df_results["actual_attack_type"] == c).sum()) for c in classes]
    pred_counts = [int((df_results["predicted_attack_type"] == c).sum()) for c in classes]

    # Per-class accuracy (Recall per class)
    per_class_acc = []
    for c in classes:
        subset = df_results[df_results["actual_attack_type"] == c]
        acc = (subset["actual_attack_type"] == subset["predicted_attack_type"]).mean() * 100
        per_class_acc.append(acc)

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 11), dpi=300, gridspec_kw={"height_ratios": [1.3, 1]})

    # --- Top Plot: Grouped Bar Chart (Actual vs Predicted Counts) ---
    x = np.arange(len(classes))
    width = 0.38

    bars_actual = ax1.bar(x - width / 2, actual_counts, width, label="Actual Count", color="#2c3e50", alpha=0.9)
    bars_pred = ax1.bar(x + width / 2, pred_counts, width, label="Predicted Count", color="#1abc9c", alpha=0.9)

    ax1.set_title(
        f"Unseen Test Set: Actual vs. Predicted Attack Counts — Bi-{model_name} (Overall Accuracy: {overall_acc*100:.2f}%)",
        fontsize=13, fontweight="bold", pad=12
    )
    ax1.set_ylabel("Number of Logs", fontsize=11)
    ax1.set_xticks(x)
    ax1.set_xticklabels(classes, rotation=30, ha="right", fontsize=10)
    ax1.legend(fontsize=11)
    ax1.grid(axis="y", linestyle="--", alpha=0.5)

    for bar in bars_actual:
        h = bar.get_height()
        ax1.annotate(f"{h}", xy=(bar.get_x() + bar.get_width() / 2, h),
                     xytext=(0, 3), textcoords="offset points", ha="center", va="bottom", fontsize=8)
    for bar in bars_pred:
        h = bar.get_height()
        ax1.annotate(f"{h}", xy=(bar.get_x() + bar.get_width() / 2, h),
                     xytext=(0, 3), textcoords="offset points", ha="center", va="bottom", fontsize=8)

    # --- Bottom Plot: Per-Class Prediction Accuracy (%) ---
    colors = ["#27ae60" if a >= 95 else "#f39c12" if a >= 85 else "#e74c3c" for a in per_class_acc]
    bars_acc = ax2.barh(classes, per_class_acc, color=colors, alpha=0.9)
    ax2.set_title("Per-Class Detection Accuracy (%)", fontsize=13, fontweight="bold", pad=10)
    ax2.set_xlabel("Accuracy (%)", fontsize=11)
    ax2.set_xlim(0, 108)
    ax2.grid(axis="x", linestyle="--", alpha=0.5)

    for bar, acc in zip(bars_acc, per_class_acc):
        ax2.text(bar.get_width() + 1, bar.get_y() + bar.get_height() / 2,
                 f"{acc:.1f}%", va="center", fontsize=9, fontweight="bold")

    plt.tight_layout()
    plt.savefig(save_path, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved Predicted vs. Actual graph to: {save_path}")

# ==========================================
# 4. Main Testing Pipeline
# ==========================================
if __name__ == "__main__":
    # Load saved model metadata, vocabulary, and label map
    with open(os.path.join(MODEL_DIR, "best_model_meta.json"), "r") as f:
        meta = json.load(f)
    with open(os.path.join(MODEL_DIR, "vocab.json"), "r") as f:
        token2idx = json.load(f)
    with open(os.path.join(MODEL_DIR, "idx2label.json"), "r") as f:
        idx2label = {int(k): v for k, v in json.load(f).items()}

    model_type = meta["selected_model"]
    hp = meta["hyperparams"]
    train_sample_size = meta.get("sample_size", 2000)

    # Load full dataset and isolate the UNSEEN portion
    full_df = pd.read_csv(DATA_PATH)
    _, unseen_df = train_test_split(
        full_df,
        train_size=train_sample_size,
        stratify=full_df["predicted_attack_type"],
        random_state=42
    )

    # Sample a stratified test chunk from the unseen data
    if TEST_SAMPLE_SIZE and TEST_SAMPLE_SIZE < len(unseen_df):
        test_df, _ = train_test_split(
            unseen_df,
            train_size=TEST_SAMPLE_SIZE,
            stratify=unseen_df["predicted_attack_type"],
            random_state=99
        )
    else:
        test_df = unseen_df.copy()

    test_df = test_df.reset_index(drop=True)
    print(f"Testing Bi-{model_type} on {len(test_df)} completely unseen logs (Device: {DEVICE})")

    # Transform unseen logs into numerical sequences
    encoded_logs = [
        encode_log(normalize_and_tokenize(log), token2idx, hp["max_len"])
        for log in test_df["log_text"]
    ]
    test_loader = DataLoader(TestLogDataset(encoded_logs), batch_size=BATCH_SIZE, shuffle=False)

    # Initialize and load best model weights safely
    model = SecurityLogRNN(
        vocab_size=len(token2idx),
        num_classes=len(idx2label),
        rnn_type=model_type,
        hp=hp
    ).to(DEVICE)

    model_path = os.path.join(MODEL_DIR, "best_security_model.pt")
    model.load_state_dict(torch.load(model_path, map_location=DEVICE, weights_only=True))
    model.eval()

    # Run batch inference with progress bar
    pred_labels = []
    confidences = []

    with torch.no_grad():
        for batch_X in tqdm(test_loader, desc=f"Testing Bi-{model_type}", unit="batch"):
            logits = model(batch_X.to(DEVICE))
            probs = F.softmax(logits, dim=1)
            confs, pred_idxs = torch.max(probs, dim=1)

            pred_labels.extend([idx2label[idx.item()] for idx in pred_idxs])
            confidences.extend([round(c.item() * 100, 2) for c in confs])

    # Build results DataFrame and save to CSV
    results_df = pd.DataFrame({
        "timestamp": test_df["timestamp"],
        "log_source": test_df["log_source"],
        "log_text": test_df["log_text"],
        "actual_attack_type": test_df["predicted_attack_type"],
        "predicted_attack_type": pred_labels,
        "confidence_pct": confidences,
        "is_correct": test_df["predicted_attack_type"] == pred_labels
    })

    csv_out_path = os.path.join(RESULTS_DIR, "test_predictions.csv")
    results_df.to_csv(csv_out_path, index=False, encoding="utf-8")
    print(f"\nSaved predicted output CSV to: {csv_out_path}")

    # Print classification metrics
    overall_acc = accuracy_score(results_df["actual_attack_type"], results_df["predicted_attack_type"])
    print(f"\nOverall Unseen Test Accuracy: {overall_acc*100:.2f}%\n")
    print(classification_report(results_df["actual_attack_type"], results_df["predicted_attack_type"], zero_division=0))

    # Export Predicted vs. Actual Matplotlib chart
    plot_path = os.path.join(RESULTS_DIR, "test_predicted_vs_actual.png")
    plot_predicted_vs_actual(results_df, model_type, overall_acc, plot_path)