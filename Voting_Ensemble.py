import pandas as pd
import numpy as np
import warnings
warnings.filterwarnings("ignore", category=RuntimeWarning)

# 1) بارگذاری داده
df = pd.read_csv("/Users/shayan/University/Project/Datas/Credit Risk/german_credit_data.csv")
if "Unnamed: 0" in df.columns:
    df = df.drop(columns=["Unnamed: 0"])
df = df.replace(["NA","Na","na","none","None"], np.nan)

# 2) جدا کردن X و y
X = df.drop(columns=["Risk"])
y = df["Risk"].map({"good":0, "bad":1})

num_cols = X.select_dtypes(include=["int64","float64"]).columns.tolist()
cat_cols = X.select_dtypes(include=["object","category"]).columns.tolist()

# 3) پیش‌پردازش
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.compose import ColumnTransformer

cat_pipeline = Pipeline([
    ("imputer", SimpleImputer(strategy="constant", fill_value="missing")),
    ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False))
])
num_pipeline = Pipeline([
    ("imputer", SimpleImputer(strategy="median")),
    ("scaler", StandardScaler())
])
preprocessor = ColumnTransformer([
    ("num", num_pipeline, num_cols),
    ("cat", cat_pipeline, cat_cols)
])

# 4) تقسیم داده
from sklearn.model_selection import train_test_split
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.3, random_state=42, stratify=y
)

X_train_prepared = preprocessor.fit_transform(X_train)
X_test_prepared = preprocessor.transform(X_test)

# 5) SMOTE
from imblearn.over_sampling import SMOTE
smote = SMOTE(random_state=42)
X_train_bal, y_train_bal = smote.fit_resample(X_train_prepared, y_train)

# 6) آموزش سه مدل برتر با بهترین پارامترها
from sklearn.linear_model import LogisticRegression
from xgboost import XGBClassifier
from catboost import CatBoostClassifier

lr = LogisticRegression(
    penalty='elasticnet', C=0.1, l1_ratio=0.1,
    solver='saga', max_iter=5000, random_state=42
)

xgb = XGBClassifier(
    n_estimators=100, max_depth=4, learning_rate=0.05,
    subsample=0.7, colsample_bytree=1.0,
    objective='binary:logistic', eval_metric='logloss',
    random_state=42, verbosity=0
)

cat = CatBoostClassifier(
    iterations=300, depth=5, learning_rate=0.01,
    l2_leaf_reg=7, eval_metric='F1',
    random_seed=42, verbose=0
)

lr.fit(X_train_bal, y_train_bal)
xgb.fit(X_train_bal, y_train_bal)
cat.fit(X_train_bal, y_train_bal)

# 7) Soft Voting — میانگین احتمالات
lr_probs = lr.predict_proba(X_test_prepared)[:,1]
xgb_probs = xgb.predict_proba(X_test_prepared)[:,1]
cat_probs = cat.predict_proba(X_test_prepared)[:,1]

y_probs_ensemble = (lr_probs + xgb_probs + cat_probs) / 3

# 8) بهینه‌سازی threshold
from sklearn.metrics import f1_score, accuracy_score, classification_report, confusion_matrix, roc_auc_score

thresholds = np.arange(0.1, 0.9, 0.01)
best_f1 = 0
best_threshold = 0.5

for t in thresholds:
    y_pred_t = (y_probs_ensemble >= t).astype(int)
    f1 = f1_score(y_test, y_pred_t)
    if f1 > best_f1:
        best_f1 = f1
        best_threshold = t

y_pred_final = (y_probs_ensemble >= best_threshold).astype(int)

# 9) نتایج
print("\n=== Voting Ensemble (LR + XGBoost + CatBoost) ===")
print("Best threshold based on F1:", best_threshold)
print("Accuracy:", accuracy_score(y_test, y_pred_final))
print("Classification Report:\n", classification_report(y_test, y_pred_final))
print("Confusion Matrix:\n", confusion_matrix(y_test, y_pred_final))
print("AUC-ROC:", roc_auc_score(y_test, y_probs_ensemble))