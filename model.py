import json
from pathlib import Path

MODEL_FILE = Path("model.json")

DEFAULT_MODEL = {
    "intercept": 150.0,
    "weights": {
        "fan_hours": 18.0,
        "pc_hours": 25.0,
        "cooker_hours": 35.0,
        "other_hours": 15.0,
    },
    "samples_used": 0,
}


def _solve_linear_system(a, b):
    n = len(b)
    aug = [row[:] + [b[i]] for i, row in enumerate(a)]

    for col in range(n):
        pivot = max(range(col, n), key=lambda r: abs(aug[r][col]))
        aug[col], aug[pivot] = aug[pivot], aug[col]
        if abs(aug[col][col]) < 1e-9:
            continue

        pivot_val = aug[col][col]
        for j in range(col, n + 1):
            aug[col][j] /= pivot_val

        for r in range(n):
            if r != col:
                factor = aug[r][col]
                for j in range(col, n + 1):
                    aug[r][j] -= factor * aug[col][j]

    return [aug[i][n] for i in range(n)]


def train_model(rows):
    if len(rows) < 6:
        MODEL_FILE.write_text(json.dumps(DEFAULT_MODEL, indent=2), encoding="utf-8")
        return DEFAULT_MODEL

    features = ["fan_hours", "pc_hours", "cooker_hours", "other_hours"]
    x_rows = [[1.0] + [float(r[f]) for f in features] for r in rows]
    y_vals = [float(r["actual_bill"]) for r in rows]

    cols = len(x_rows[0])
    xtx = [[0.0] * cols for _ in range(cols)]
    xty = [0.0] * cols

    for x, y in zip(x_rows, y_vals):
        for i in range(cols):
            xty[i] += x[i] * y
            for j in range(cols):
                xtx[i][j] += x[i] * x[j]

    for i in range(1, cols):
        xtx[i][i] += 1e-4

    beta = _solve_linear_system(xtx, xty)
    model_data = {
        "intercept": round(max(0.0, beta[0]), 4),
        "weights": {
            "fan_hours": round(max(0.0, beta[1]), 4),
            "pc_hours": round(max(0.0, beta[2]), 4),
            "cooker_hours": round(max(0.0, beta[3]), 4),
            "other_hours": round(max(0.0, beta[4]), 4),
        },
        "samples_used": len(rows),
    }
    MODEL_FILE.write_text(json.dumps(model_data, indent=2), encoding="utf-8")
    return model_data


def load_model():
    if MODEL_FILE.exists():
        return json.loads(MODEL_FILE.read_text(encoding="utf-8"))
    return DEFAULT_MODEL


def predict_bill(fan_hours, pc_hours, cooker_hours, other_hours, model_data=None):
    if model_data is None:
        model_data = load_model()

    w = model_data["weights"]
    estimate = (
        model_data["intercept"]
        + w["fan_hours"] * float(fan_hours)
        + w["pc_hours"] * float(pc_hours)
        + w["cooker_hours"] * float(cooker_hours)
        + w["other_hours"] * float(other_hours)
    )
    return round(max(0.0, estimate), 2)