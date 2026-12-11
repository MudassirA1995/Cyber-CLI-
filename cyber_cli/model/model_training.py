import os
import re
import json
import time
from collections import Counter
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import Dataset, DataLoader
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import (
    classification_report,
    precision_recall_fscore_support,
    confusion_matrix,
    ConfusionMatrixDisplay
)

import matplotlib
matplotlib.use("Agg")  # Non-interactive backend for saving images directly
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec

# ==========================================
# 1. Hyperparameters & Directories
# ==========================================
DATA_PATH = os.path.join(os.getcwd(), "data", "scm_siem_logs_dataset.csv")
MODEL_DIR = os.path.join(os.getcwd(), "models")
RESULTS_DIR = os.path.join(os.getcwd(), "results")
os.makedirs(MODEL_DIR, exist_ok=True)
os.makedirs(RESULTS_DIR, exist_ok=True)

HYPERPARAMS = {
    "max_len": 40,
    "min_freq": 2,
    "embed_dim": 64,
    "hidden_dim": 128,
    "num_layers": 2,
    "bidirectional": True,
    "dropout": 0.3,
    "batch_size": 64,
    "epochs": 10,
    "lr": 1e-3,
    "weight_decay": 1e-4,
    "grad_clip": 1.0
}

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

# ==========================================
# 2. Data Transformation (Text -> Numbers)
# ==========================================
def normalize_and_tokenize(log_text: str) -> list[str]:
    text = str(log_text).lower()
    text = re.sub(r"\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}", " <TS> ", text)
    text = re.sub(r"\b(?:\d{1,3}\.){3}\d{1,3}\b", " <IP> ", text)
    text = re.sub(r"\b[a-f0-9]{10,64}\b", " <HASH> ", text)
    text = re.sub(r"\b\d+\b", " <NUM> ", text)
    return re.findall(r"<[a-z]+>|[a-z0-9_]+", text)

class LogVocabulary:
    def __init__(self, min_freq: int = 2):
        self.min_freq = min_freq
        self.token2idx = {"<PAD>": 0, "<UNK>": 1}

    def build(self, tokenized_logs: list[list[str]]):
        counts = Counter(tok for seq in tokenized_logs for tok in seq)
        for tok, freq in counts.items():
            if freq >= self.min_freq and tok not in self.token2idx:
                self.token2idx[tok] = len(self.token2idx)

    def encode(self, tokens: list[str], max_len: int) -> list[int]:
        ids = [self.token2idx.get(t, 1) for t in tokens[:max_len]]
        if len(ids) < max_len:
            ids += [0] * (max_len - len(ids))
        return ids

    def __len__(self):
        return len(self.token2idx)

class LogDataset(Dataset):
    def __init__(self, sequences, labels):
        self.X = torch.tensor(sequences, dtype=torch.long)
        self.y = torch.tensor(labels, dtype=torch.long)

    def __len__(self):
        return len(self.y)

    def __getitem__(self, idx):
        return self.X[idx], self.y[idx]

# ==========================================
# 3. Bidirectional LSTM & GRU Architecture
# ==========================================
class SecurityLogRNN(nn.Module):
    def __init__(self, vocab_size: int, num_classes: int, rnn_type: str = "LSTM", hp: dict = HYPERPARAMS):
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
# 4. Training & Metrics Collection
# ==========================================
def train_and_evaluate(rnn_type: str, train_loader, val_loader, vocab_size: int, label_encoder: LabelEncoder):
    print(f"\n{'='*55}\nTraining Bidirectional {rnn_type} on {DEVICE}\n{'='*55}")
    model = SecurityLogRNN(vocab_size, len(label_encoder.classes_), rnn_type, HYPERPARAMS).to(DEVICE)
    criterion = nn.CrossEntropyLoss()
    optimizer = torch.optim.AdamW(model.parameters(), lr=HYPERPARAMS["lr"], weight_decay=HYPERPARAMS["weight_decay"])
    scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(optimizer, mode="max", factor=0.5, patience=2)

    history = {"train_loss": [], "val_acc": []}
    best_val_acc = 0.0
    best_state = None
    start_time = time.time()

    for epoch in range(1, HYPERPARAMS["epochs"] + 1):
        model.train()
        total_loss = 0.0
        for batch_X, batch_y in train_loader:
            batch_X, batch_y = batch_X.to(DEVICE), batch_y.to(DEVICE)
            optimizer.zero_grad()
            loss = criterion(model(batch_X), batch_y)
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), HYPERPARAMS["grad_clip"])
            optimizer.step()
            total_loss += loss.item()

        avg_loss = total_loss / len(train_loader)

        model.eval()
        correct, total = 0, 0
        with torch.no_grad():
            for batch_X, batch_y in val_loader:
                batch_X, batch_y = batch_X.to(DEVICE), batch_y.to(DEVICE)
                preds = model(batch_X).argmax(dim=1)
                correct += (preds == batch_y).sum().item()
                total += batch_y.size(0)

        val_acc = correct / total
        scheduler.step(val_acc)

        history["train_loss"].append(avg_loss)
        history["val_acc"].append(val_acc)
        print(f"[{rnn_type}] Epoch {epoch:02d}/{HYPERPARAMS['epochs']} | Loss: {avg_loss:.4f} | Val Acc: {val_acc:.4f}")

        if val_acc >= best_val_acc:
            best_val_acc = val_acc
            best_state = {k: v.cpu().clone() for k, v in model.state_dict().items()}

    train_time = time.time() - start_time

    # Restore best epoch weights for final evaluation
    model.load_state_dict(best_state)
    model.to(DEVICE)
    model.eval()

    all_preds, all_true = [], []
    with torch.no_grad():
        for batch_X, batch_y in val_loader:
            all_preds.extend(model(batch_X.to(DEVICE)).argmax(dim=1).cpu().tolist())
            all_true.extend(batch_y.tolist())

    precision, recall, f1, _ = precision_recall_fscore_support(
        all_true, all_preds, average="macro", zero_division=0
    )

    print(f"\n{rnn_type} Classification Report:")
    print(classification_report(all_true, all_preds, target_names=label_encoder.classes_, zero_division=0))

    metrics = {
        "model": rnn_type,
        "val_acc": best_val_acc,
        "macro_precision": precision,
        "macro_recall": recall,
        "macro_f1": f1,
        "train_time_sec": train_time,
        "history": history,
        "y_true": all_true,
        "y_pred": all_preds
    }
    return model, metrics

# ==========================================
# 5. Export Graphs & Comparative Table (PNG)
# ==========================================
def save_comparison_dashboard(lstm_m: dict, gru_m: dict, winner_name: str, save_path: str):
    epochs = range(1, len(lstm_m["history"]["train_loss"]) + 1)

    fig = plt.figure(figsize=(14, 9), dpi=300)
    gs = gridspec.GridSpec(2, 2, height_ratios=[1.2, 0.8], hspace=0.35, wspace=0.25)

    # Subplot 1: Training Loss
    ax1 = fig.add_subplot(gs[0, 0])
    ax1.plot(epochs, lstm_m["history"]["train_loss"], marker="o", linewidth=2, label="Bi-LSTM", color="#1f77b4")
    ax1.plot(epochs, gru_m["history"]["train_loss"], marker="s", linewidth=2, label="Bi-GRU", color="#ff7f0e")
    ax1.set_title("Training Loss per Epoch", fontsize=12, fontweight="bold")
    ax1.set_xlabel("Epoch")
    ax1.set_ylabel("Cross-Entropy Loss")
    ax1.grid(True, linestyle="--", alpha=0.5)
    ax1.legend()

    # Subplot 2: Validation Accuracy
    ax2 = fig.add_subplot(gs[0, 1])
    ax2.plot(epochs, [a * 100 for a in lstm_m["history"]["val_acc"]], marker="o", linewidth=2, label="Bi-LSTM", color="#1f77b4")
    ax2.plot(epochs, [a * 100 for a in gru_m["history"]["val_acc"]], marker="s", linewidth=2, label="Bi-GRU", color="#ff7f0e")
    ax2.set_title("Validation Accuracy per Epoch (%)", fontsize=12, fontweight="bold")
    ax2.set_xlabel("Epoch")
    ax2.set_ylabel("Accuracy (%)")
    ax2.grid(True, linestyle="--", alpha=0.5)
    ax2.legend()

    # Subplot 3: Comparative Performance Table
    ax3 = fig.add_subplot(gs[1, :])
    ax3.axis("off")
    ax3.set_title(f"Model Performance Comparison (Selected Best: {winner_name})", fontsize=13, fontweight="bold", pad=10)

    col_labels = ["Model", "Val Accuracy", "Macro Precision", "Macro Recall", "Macro F1-Score", "Train Time (s)", "Status"]
    table_data = []
    for m in [lstm_m, gru_m]:
        status = "SELECTED (BEST)" if m["model"] == winner_name else "Runner-up"
        table_data.append([
            f"Bi-{m['model']}",
            f"{m['val_acc']*100:.2f}%",
            f"{m['macro_precision']*100:.2f}%",
            f"{m['macro_recall']*100:.2f}%",
            f"{m['macro_f1']*100:.2f}%",
            f"{m['train_time_sec']:.2f}s",
            status
        ])

    table = ax3.table(cellText=table_data, colLabels=col_labels, cellLoc="center", loc="center")
    table.auto_set_font_size(False)
    table.set_fontsize(11)
    table.scale(1.0, 2.2)

    # Style header & highlight winner row
    for (row, col), cell in table.get_celld().items():
        if row == 0:
            cell.set_facecolor("#2c3e50")
            cell.set_text_props(color="white", fontweight="bold")
        elif (row == 1 and winner_name == "LSTM") or (row == 2 and winner_name == "GRU"):
            cell.set_facecolor("#d4efdf")
            if col == 6:
                cell.set_text_props(fontweight="bold", color="#1e8449")

    plt.suptitle("SIEM & SCM Log Classification — LSTM vs. GRU Performance", fontsize=15, fontweight="bold", y=0.98)
    plt.savefig(save_path, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved comparison dashboard to: {save_path}")

def save_confusion_matrix(y_true, y_pred, class_names, winner_name: str, save_path: str):
    cm = confusion_matrix(y_true, y_pred)
    fig, ax = plt.subplots(figsize=(11, 9), dpi=300)
    disp = ConfusionMatrixDisplay(confusion_matrix=cm, display_labels=class_names)
    disp.plot(ax=ax, cmap="Blues", xticks_rotation=45, colorbar=True)
    ax.set_title(f"Confusion Matrix — Best Model (Bi-{winner_name})", fontsize=14, fontweight="bold", pad=15)
    plt.tight_layout()
    plt.savefig(save_path, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved confusion matrix to: {save_path}")

# ==========================================
# 6. Inference & Readable Translation
# ==========================================
def predict_attack_type(raw_log: str, model: nn.Module, vocab: LogVocabulary, idx2label: dict) -> tuple[str, float]:
    model.eval()
    tokens = normalize_and_tokenize(raw_log)
    encoded = vocab.encode(tokens, HYPERPARAMS["max_len"])
    tensor_in = torch.tensor([encoded], dtype=torch.long).to(DEVICE)

    with torch.no_grad():
        probs = F.softmax(model(tensor_in), dim=1)
        conf, pred_idx = torch.max(probs, dim=1)

    return idx2label[pred_idx.item()], conf.item()

# ==========================================
# 7. Main Execution
# ==========================================
if __name__ == "__main__":
    df = pd.read_csv(DATA_PATH)

    le = LabelEncoder()
    y = le.fit_transform(df["predicted_attack_type"])
    idx2label = {idx: label for idx, label in enumerate(le.classes_)}

    X_train_raw, X_val_raw, y_train, y_val = train_test_split(
        df["log_text"].tolist(), y, test_size=0.2, random_state=42, stratify=y
    )

    X_train_tok = [normalize_and_tokenize(log) for log in X_train_raw]
    X_val_tok = [normalize_and_tokenize(log) for log in X_val_raw]

    vocab = LogVocabulary(min_freq=HYPERPARAMS["min_freq"])
    vocab.build(X_train_tok)

    X_train_ids = [vocab.encode(seq, HYPERPARAMS["max_len"]) for seq in X_train_tok]
    X_val_ids = [vocab.encode(seq, HYPERPARAMS["max_len"]) for seq in X_val_tok]

    train_loader = DataLoader(LogDataset(X_train_ids, y_train), batch_size=HYPERPARAMS["batch_size"], shuffle=True)
    val_loader = DataLoader(LogDataset(X_val_ids, y_val), batch_size=HYPERPARAMS["batch_size"], shuffle=False)

    # Train both models
    lstm_model, lstm_metrics = train_and_evaluate("LSTM", train_loader, val_loader, len(vocab), le)
    gru_model, gru_metrics = train_and_evaluate("GRU", train_loader, val_loader, len(vocab), le)

    # Select best model (Primary: Macro F1-Score, Tie-breaker: Val Accuracy)
    if (lstm_metrics["macro_f1"], lstm_metrics["val_acc"]) >= (gru_metrics["macro_f1"], gru_metrics["val_acc"]):
        best_model, best_metrics = lstm_model, lstm_metrics
    else:
        best_model, best_metrics = gru_model, gru_metrics

    winner_name = best_metrics["model"]
    print(f"\n>>> Best Performing Model Selected: Bi-{winner_name} (Macro F1: {best_metrics['macro_f1']*100:.2f}%, Val Acc: {best_metrics['val_acc']*100:.2f}%)")

    # Save best model weights, metadata, vocabulary, and label mapping
    best_model_path = os.path.join(MODEL_DIR, "best_security_model.pt")
    torch.save(best_model.state_dict(), best_model_path)

    with open(os.path.join(MODEL_DIR, "best_model_meta.json"), "w") as f:
        json.dump({
            "selected_model": winner_name,
            "val_acc": round(best_metrics["val_acc"], 4),
            "macro_f1": round(best_metrics["macro_f1"], 4),
            "hyperparams": HYPERPARAMS
        }, f, indent=2)

    with open(os.path.join(MODEL_DIR, "vocab.json"), "w") as f:
        json.dump(vocab.token2idx, f, indent=2)
    with open(os.path.join(MODEL_DIR, "idx2label.json"), "w") as f:
        json.dump(idx2label, f, indent=2)

    print(f"Saved best model weights to: {best_model_path}")

    # Export visual reports as PNG images
    save_comparison_dashboard(
        lstm_metrics,
        gru_metrics,
        winner_name,
        os.path.join(RESULTS_DIR, "model_comparison_dashboard.png")
    )
    save_confusion_matrix(
        best_metrics["y_true"],
        best_metrics["y_pred"],
        le.classes_,
        winner_name,
        os.path.join(RESULTS_DIR, f"best_model_{winner_name.lower()}_confusion_matrix.png")
    )

    # Live Inference using the selected best model
    sample_logs = [
        "2026-12-07 23:10:05 FW-EDGE-01 sshd[8821]: [SIEM] HIGH - Failed password for invalid user root from 185.12.44.9 port 22 (92 attempts in 60s)",
        "ts=\"2026-12-07 23:12:18\" host=ERP-APP-01 src_sys=SCM sev=CRITICAL proc=scm-monitor msg=\"Unauthorized sudoers rule added on ERP-APP-01 by user=jdoe file=/etc/sudoers\"",
        "[2026-12-07 23:15:40] [SIEM:CRITICAL] (FW-CORE-02/ngfw) SYN flood threshold exceeded on interface eth0 src=91.44.12.8 dst=10.1.2.15 rate=420000pps action=DROP",
        "2026-12-07 23:18:02 SCM-NODE-04 CEF:0|SecOps|SCM|1.0|scm-agent|INFO|msg=Baseline compliance check PASSED for /etc/nginx/nginx.conf hash=a1b2c3d4e5f6 drift=0"
    ]

    print(f"\n{'='*55}\nPredictions Using Best Model (Bi-{winner_name})\n{'='*55}")
    for log in sample_logs:
        pred_label, conf = predict_attack_type(log, best_model, vocab, idx2label)
        print(f"Log  : {log[:90]}...")
        print(f"Pred : {pred_label:<25} (Confidence: {conf*100:.2f}%)\n")