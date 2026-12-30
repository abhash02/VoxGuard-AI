import csv

import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader, Dataset

from .audio import activity, decode, windows
from .features import mel


class MelCNN(nn.Module):
    def __init__(self):
        super().__init__()
        layers = []
        prev = 1
        for n in [16, 32, 64, 128]:
            layers.extend(
                [
                    nn.Conv2d(prev, n, 3, padding=1, bias=False),
                    nn.BatchNorm2d(n),
                    nn.GELU(),
                    nn.MaxPool2d(2),
                    nn.Dropout2d(0.15),
                ]
            )
            prev = n
        self.net = nn.Sequential(
            *layers, nn.AdaptiveAvgPool2d(1), nn.Flatten(), nn.Dropout(0.3), nn.Linear(128, 1)
        )

    def forward(self, x):
        return self.net(x).flatten()


def transform(wave, name):
    if name == "cnn":
        return torch.from_numpy(mel(wave)[None].astype("float32"))
    x = (wave - wave.mean()) / np.sqrt(wave.var() + 1e-7)
    # Repeat short utterances, consistently during training and deployment.
    return torch.from_numpy(np.resize(x, 64000).astype("float32"))


def network(name, folder, train=False):
    if name == "cnn":
        net = MelCNN()
        if not train:
            net.load_state_dict(
                torch.load(folder / "cnn.pt", map_location="cpu", weights_only=True)
            )
        return net
    from transformers import Wav2Vec2ForSequenceClassification

    if train:
        model = Wav2Vec2ForSequenceClassification.from_pretrained(
            "facebook/wav2vec2-base",
            num_labels=2,
            id2label={0: "real", 1: "fake"},
            label2id={"real": 0, "fake": 1},
            revision="0b5b8e868dd84f03fd87d01f9c4ff0f080fecfe8",
            use_safetensors=False,
            weights_only=True,
        )
        model.freeze_feature_encoder()
        model.gradient_checkpointing_enable()
        return model
    return Wav2Vec2ForSequenceClassification.from_pretrained(
        str(folder / name), local_files_only=True, use_safetensors=True
    )


def logits(model, inputs, name):
    if name == "cnn":
        return model(inputs)
    z = model(inputs).logits
    return z[:, 1] - z[:, 0]


class Clips(Dataset):
    def __init__(self, rows, name, train):
        self.rows, self.name, self.train = rows, name, train

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, i):
        row = self.rows.iloc[i]
        x = decode(row.path)[0]
        chunks = list(windows(x, activity(x)[0]))
        _, w = chunks[np.random.randint(len(chunks)) if self.train else len(chunks) // 2]
        return transform(w, self.name), float(row.label)


def train_neural(train, val, name, folder, cfg):
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = network(name, folder, True).to(device)
    lr = cfg[name + "_lr"]
    opt = torch.optim.AdamW(model.parameters(), lr=lr)
    sched = torch.optim.lr_scheduler.ReduceLROnPlateau(opt, patience=1, factor=0.5)
    weight = (len(train) - train.label.sum()) / train.label.sum()
    loss = nn.BCEWithLogitsLoss(pos_weight=torch.tensor(float(weight), device=device))
    loaders = [
        DataLoader(Clips(rows, name, i == 0), batch_size=cfg["batch"], shuffle=i == 0)
        for i, rows in enumerate([train, val])
    ]
    best = float("inf")
    stale = 0
    with (folder / (name + ".csv")).open("w", newline="") as log:
        writer = csv.writer(log)
        writer.writerow(["epoch", "train_loss", "val_loss", "lr"])
        for epoch in range(cfg["epochs"]):
            losses = []
            for i, loader in enumerate(loaders):
                model.train(i == 0)
                total = 0
                with torch.set_grad_enabled(i == 0):
                    for x, y in loader:
                        if i == 0:
                            opt.zero_grad(set_to_none=True)
                        batch_loss = loss(logits(model, x.to(device), name), y.float().to(device))
                        if i == 0:
                            batch_loss.backward()
                            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                            opt.step()
                        total += batch_loss.item() * len(y)
                losses.append(total / len(loader.dataset))
            writer.writerow([epoch + 1, *losses, opt.param_groups[0]["lr"]])
            log.flush()
            print(name, epoch + 1, losses, flush=True)
            sched.step(losses[1])
            if losses[1] < best:
                best = losses[1]
                stale = 0
                if name == "cnn":
                    torch.save(model.state_dict(), folder / "cnn.pt")
                else:
                    model.save_pretrained(folder / name, safe_serialization=True)
            else:
                stale += 1
                if stale >= cfg["patience"]:
                    break
