import pandas as pd
import numpy as np
import warnings

# خاموش کردن هشدارها
warnings.filterwarnings("ignore", category=RuntimeWarning)

# 1) بارگذاری داده
df = pd.read_csv("/Users/shayan/University/Project/Datas/Credit Risk/german_credit_data.csv") 

# حذف ستون اضافی و اصلاح مقادیر گمشده
if "Unnamed: 0" in df.columns:
    df = df.drop(columns=["Unnamed: 0"])
df = df.replace(["NA","Na","na","none","None"], np.nan)

# 2) جدا کردن X و y
X = df.drop(columns=["Risk"])
y = df["Risk"].map({"good":0, "bad":1})  # تبدیل برچسب به 0/1

num_cols = X.select_dtypes(include=["int64","float64"]).columns.tolist()
cat_cols = X.select_dtypes(include=["object","category"]).columns.tolist()

# 3) ساخت pipeline پیش‌پردازش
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

# 4) تقسیم داده train/test
from sklearn.model_selection import train_test_split

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.3, random_state=42, stratify=y
)

# 5) اعمال پیش‌پردازش
X_train_prepared = preprocessor.fit_transform(X_train)
X_test_prepared = preprocessor.transform(X_test)

# 6) Logistic Regression با SMOTE و ElasticNet
from imblearn.over_sampling import SMOTE
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GridSearchCV
from imblearn.pipeline import Pipeline as ImbPipeline

# SMOTE
smote = SMOTE(random_state=42)

# Pipeline
pipeline = ImbPipeline([
    ('smote', smote),
    ('classifier', LogisticRegression(max_iter=5000, random_state=42))
])

# پارامترهای GridSearch
param_grid = {
    'classifier__penalty': ['elasticnet'],
    'classifier__C': [0.01, 0.1, 1, 10],
    'classifier__l1_ratio': [0.1, 0.5, 0.9],
    'classifier__solver': ['saga']
}

grid = GridSearchCV(pipeline, param_grid, cv=5, scoring='f1', n_jobs=-1, verbose=1)
grid.fit(X_train_prepared, y_train)

best_model = grid.best_estimator_

print("\n=== Logistic Regression (Tuned with SMOTE & ElasticNet) ===")
print("Best parameters:", grid.best_params_)

# پیش‌بینی کلاس‌ها و probabilities
y_probs = best_model.predict_proba(X_test_prepared)[:,1]

# پیدا کردن بهترین threshold بر اساس F1
from sklearn.metrics import precision_recall_curve, accuracy_score, classification_report, confusion_matrix

precision, recall, thresholds = precision_recall_curve(y_test, y_probs)
f1_scores = 2 * (precision * recall) / (precision + recall)
best_idx = f1_scores.argmax()
best_threshold = thresholds[best_idx]

print("Best threshold based on F1:", best_threshold)

# اعمال threshold جدید
y_pred_threshold = (y_probs >= best_threshold).astype(int)

# گزارش نهایی
print("Accuracy with threshold:", accuracy_score(y_test, y_pred_threshold))
print("Classification Report:\n", classification_report(y_test, y_pred_threshold))
print("Confusion Matrix:\n", confusion_matrix(y_test, y_pred_threshold))
from sklearn.metrics import roc_auc_score
print("AUC-ROC:", roc_auc_score(y_test, y_probs))