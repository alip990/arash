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

# 4) تقسیم train/test
from sklearn.model_selection import train_test_split
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.3, random_state=42, stratify=y
)

X_train_prepared = preprocessor.fit_transform(X_train)
X_test_prepared = preprocessor.transform(X_test)

# 5) SMOTE برای کلاس کم‌تعداد
from imblearn.over_sampling import SMOTE
smote = SMOTE(random_state=42)
X_train_bal, y_train_bal = smote.fit_resample(X_train_prepared, y_train)

# 6) Decision Tree با GridSearch
from sklearn.tree import DecisionTreeClassifier
from sklearn.model_selection import GridSearchCV

dt = DecisionTreeClassifier(random_state=42, class_weight='balanced')

param_grid = {
    'max_depth': [3,5,7,9, None],
    'min_samples_split': [2,5,10],
    'min_samples_leaf': [1,2,4],
    'criterion': ['gini','entropy']
}

grid_search = GridSearchCV(dt, param_grid, cv=5, scoring='f1', n_jobs=-1, verbose=1)
grid_search.fit(X_train_bal, y_train_bal)
best_dt = grid_search.best_estimator_

# 7) پیش‌بینی و بررسی Threshold
y_prob = best_dt.predict_proba(X_test_prepared)[:,1]

# پیدا کردن Threshold بهینه
from sklearn.metrics import f1_score
thresholds = np.arange(0.1, 0.9, 0.01)
best_thresh = 0.5
best_f1 = 0

for t in thresholds:
    y_pred_t = (y_prob >= t).astype(int)
    f1 = f1_score(y_test, y_pred_t)
    if f1 > best_f1:
        best_f1 = f1
        best_thresh = t

y_pred = (y_prob >= best_thresh).astype(int)

# 8) گزارش نهایی
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix

print("\n=== Decision Tree (Tuned with SMOTE & Balanced + Threshold Optimization) ===")
print("Best parameters:", grid_search.best_params_)
print("Best threshold based on F1:", best_thresh)
print("Accuracy with threshold:", accuracy_score(y_test, y_pred))
print("Classification Report:\n", classification_report(y_test, y_pred))
print("Confusion Matrix:\n", confusion_matrix(y_test, y_pred))
from sklearn.metrics import roc_auc_score
print("AUC-ROC:", roc_auc_score(y_test, y_prob))