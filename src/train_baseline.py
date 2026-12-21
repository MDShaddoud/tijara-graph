import os
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, URL
import lightgbm as lgb
from sklearn.metrics import average_precision_score, f1_score, precision_recall_curve
import mlflow
load_dotenv()

url = URL.create(
    "postgresql+psycopg",
    username=os.environ["POSTGRES_USER"],
    password=os.environ["POSTGRES_PASSWORD"],
    host="localhost",
    port=5433,
    database=os.environ["POSTGRES_DB"],
)
engine = create_engine(url)

query = """
select tx_id, ts,
       amount_paid::float8      as amount_paid,
       amount_received::float8  as amount_received,
       payment_currency, receiving_currency, payment_format,
       is_self, in_tail, is_laundering
from transactions
order by ts, tx_id
"""

df = pd.read_sql(query, engine)

print(df.shape)
print(df.dtypes)
print(round(df.memory_usage(deep=True).sum() / 1e6), "MB in memory")





import numpy as np

# --- Block B: time split, IBM protocol (60/20/20 by transaction order) ---
n = len(df)
train_end = int(n * 0.6)
val_end = int(n * 0.8)

position = np.arange(n)
df["split"] = np.where(position < train_end, "train",
              np.where(position < val_end, "val", "test"))

summary = df.groupby("split").agg(
    rows=("tx_id", "size"),
    laundering=("is_laundering", "sum"),
    start=("ts", "min"),
    end=("ts", "max"),
    tail_rows=("in_tail", "sum"),
)
summary["pct"] = (100 * summary["laundering"] / summary["rows"]).round(3)
print(summary.loc[["train", "val", "test"]])


# --- Block C: transaction-only features (no accounts, no dates) ---
df["log_amount_paid"] = np.log1p(df["amount_paid"])
df["log_amount_received"] = np.log1p(df["amount_received"])
df["currency_mismatch"] = (df["payment_currency"] != df["receiving_currency"]).astype("int8")
df["is_self"] = df["is_self"].astype("int8")
df["hour"] = df["ts"].dt.hour

for col in ["payment_currency", "receiving_currency", "payment_format"]:
    df[col] = df[col].astype("category")

FEATURES = [
    "log_amount_paid", "log_amount_received", "currency_mismatch",
    "is_self", "hour",
    "payment_currency", "receiving_currency", "payment_format",
]

train = df[df["split"] == "train"]
val = df[df["split"] == "val"]
test = df[df["split"] == "test"]

X_train, y_train = train[FEATURES], train["is_laundering"]
X_val, y_val = val[FEATURES], val["is_laundering"]
X_test, y_test = test[FEATURES], test["is_laundering"]

print(len(FEATURES), "features")
print(X_train.dtypes)

# --- Block F: 5 seeds, logged in MLflow ---
mlflow.set_tracking_uri("sqlite:///mlflow.db")
mlflow.set_experiment("baseline-transaction-only")

PARAMS = dict(n_estimators=2000, learning_rate=0.05, num_leaves=63,
              min_child_samples=50, subsample=0.8, subsample_freq=1,
              colsample_bytree=0.8, n_jobs=-1, verbose=-1)
clean = ~test["in_tail"]


def evaluate(model, threshold, X, y):
    scores = model.predict_proba(X)[:, 1]
    pred = (scores >= threshold).astype(int)
    return {"pr_auc": average_precision_score(y, scores),
            "f1": f1_score(y, pred),
            "alerts": int(pred.sum()),
            "caught": int((pred & y.values).sum())}


results = []
for seed in [42, 7, 123, 2024, 99]:
    with mlflow.start_run(run_name=f"lgbm-seed-{seed}"):
        model = lgb.LGBMClassifier(**PARAMS, random_state=seed)
        model.fit(X_train, y_train, eval_set=[(X_val, y_val)],
                  eval_metric="average_precision",
                  callbacks=[lgb.early_stopping(100, verbose=False)])

        val_scores = model.predict_proba(X_val)[:, 1]
        prec, rec, thr = precision_recall_curve(y_val, val_scores)
        f1s = 2 * prec * rec / (prec + rec + 1e-12)
        threshold = thr[np.argmax(f1s[:-1])]

        row = {"seed": seed, "best_iter": model.best_iteration_, "threshold": threshold}
        for name, X, y in [("val", X_val, y_val),
                           ("test_ibm", X_test, y_test),
                           ("test_clean", X_test[clean], y_test[clean])]:
            for key, value in evaluate(model, threshold, X, y).items():
                row[f"{name}_{key}"] = value

        mlflow.log_params({**PARAMS, "seed": seed, "features": ",".join(FEATURES)})
        mlflow.log_metrics({k: float(v) for k, v in row.items() if k != "seed"})
        results.append(row)
        print(f"seed {seed}: test_ibm F1 {row['test_ibm_f1']:.4f}   "
              f"test_clean F1 {row['test_clean_f1']:.4f}")

res = pd.DataFrame(results)
print()
for col in ["test_ibm_f1", "test_clean_f1", "test_ibm_pr_auc", "test_clean_pr_auc"]:
    print(f"{col:18s} {100 * res[col].mean():.2f} ± {100 * res[col].std():.2f}")