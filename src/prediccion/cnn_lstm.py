"""Red híbrida CNN-LSTM compacta (CPU) para pronóstico por celda."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, TensorDataset


class CNNLSTM(nn.Module):
    def __init__(self, n_features: int = 4, hidden: int = 32):
        super().__init__()
        self.conv = nn.Conv1d(n_features, 16, kernel_size=3, padding=1)
        self.relu = nn.ReLU()
        self.lstm = nn.LSTM(input_size=16, hidden_size=hidden, batch_first=True)
        self.fc = nn.Linear(hidden, 1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # x: (B, T, F) -> conv over time with channels=F
        x = x.transpose(1, 2)  # (B, F, T)
        x = self.relu(self.conv(x))
        x = x.transpose(1, 2)  # (B, T, C)
        out, _ = self.lstm(x)
        return self.fc(out[:, -1, :]).squeeze(-1)


def _construir_ventanas(
    series: np.ndarray,
    ventana: int = 7,
) -> tuple[np.ndarray, np.ndarray]:
    """series: (N_celdas, T, F) -> ventanas (M, ventana, F), y (M,)"""
    n, t, f = series.shape
    xs: list[np.ndarray] = []
    ys: list[float] = []
    for i in range(n):
        for t0 in range(0, t - ventana):
            xs.append(series[i, t0 : t0 + ventana, :])
            ys.append(float(series[i, t0 + ventana, 0]))
    if not xs:
        return np.zeros((0, ventana, f), dtype=np.float32), np.zeros((0,), dtype=np.float32)
    return np.stack(xs).astype(np.float32), np.asarray(ys, dtype=np.float32)


def entrenar_cnn_lstm(
    tensor_celdas: np.ndarray,
    *,
    epocas: int = 5,
    lr: float = 1e-3,
    semilla: int = 42,
) -> tuple[CNNLSTM, dict[str, Any]]:
    """Entrena modelo compacto. tensor_celdas: (N, T, F) con F>=1 (conteo + features)."""
    torch.manual_seed(semilla)
    np.random.seed(semilla)

    X, y = _construir_ventanas(tensor_celdas, ventana=min(7, max(3, tensor_celdas.shape[1] // 3)))
    n_features = int(tensor_celdas.shape[2])
    modelo = CNNLSTM(n_features=n_features, hidden=32)

    if len(X) < 8:
        return modelo, {"loss_final": None, "n_muestras": int(len(X))}

    ds = TensorDataset(torch.from_numpy(X), torch.from_numpy(y))
    loader = DataLoader(ds, batch_size=32, shuffle=True)
    opt = torch.optim.Adam(modelo.parameters(), lr=lr)
    loss_fn = nn.MSELoss()
    modelo.train()
    last_loss = 0.0
    for _ in range(epocas):
        for xb, yb in loader:
            opt.zero_grad()
            pred = modelo(xb)
            loss = loss_fn(pred, yb)
            loss.backward()
            opt.step()
            last_loss = float(loss.item())

    return modelo, {"loss_final": last_loss, "n_muestras": int(len(X))}


def predecir_horizonte(
    modelo: CNNLSTM,
    historial: np.ndarray,
    horizonte: int = 7,
) -> np.ndarray:
    """historial: (N, T, F) -> (N, horizonte) riesgo normalizado aproximado."""
    modelo.eval()
    n, t, f = historial.shape
    ventana = min(7, t)
    preds = np.zeros((n, horizonte), dtype=np.float32)
    with torch.no_grad():
        for i in range(n):
            seq = historial[i].copy()
            for h in range(horizonte):
                x = torch.from_numpy(seq[-ventana:][None, ...].astype(np.float32))
                yhat = float(modelo(x).item())
                preds[i, h] = max(0.0, yhat)
                # append prediction as next conteo, keep other features constant
                nxt = seq[-1].copy()
                nxt[0] = yhat
                seq = np.vstack([seq, nxt[None, :]])
    # normalizar por celda
    mx = preds.max(axis=1, keepdims=True)
    mx[mx <= 1e-9] = 1.0
    return preds / mx


def guardar_modelo(modelo: CNNLSTM, ruta: Path) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    torch.save({"state_dict": modelo.state_dict(), "n_features": modelo.conv.in_channels}, ruta)


def cargar_modelo(ruta: Path) -> CNNLSTM:
    payload = torch.load(ruta, map_location="cpu", weights_only=False)
    modelo = CNNLSTM(n_features=int(payload.get("n_features", 4)), hidden=32)
    modelo.load_state_dict(payload["state_dict"])
    modelo.eval()
    return modelo
