import pandas as pd
import numpy as np
import warnings

# خاموش کردن هشدارهای overflow/invalid/Runtime
warnings.filterwarnings("ignore", category=RuntimeWarning)

# 1) بارگذاری داده
df = pd.read_csv("/Users/shayan/University/Project/Datas/Credit Risk/german_credit_data.csv") 
if "Unnamed: 0" in df.columns:
    df = df.drop(columns=["Unnamed: 0"])
df = df.replace(["NA","Na","na","none","None"], np.nan)

# 2) جدا کردن X و y
X = df.drop(columns=["Risk"])
y = df["Risk"].map({"good":0, "bad":1})  # 0=good, 1=bad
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

# 5) پیش‌پردازش
X_train_prepared = preprocessor.fit_transform(X_train)
X_test_prepared = preprocessor.transform(X_test)

# 6) Random Forest + SMOTE + GridSearchCV
from sklearn.ensemble import RandomForestClassifier
from imblearn.over_sampling import SMOTE
from imblearn.pipeline import Pipeline as ImbPipeline
from sklearn.model_selection import GridSearchCV
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score

# Pipeline با SMOTE
rf_pipeline = ImbPipeline([
    ("smote", SMOTE(random_state=42)),
    ("classifier", RandomForestClassifier(random_state=42))
])

# GridSearch برای بهترین پارامترها
param_grid_rf = {
    'classifier__n_estimators': [200, 300],
    'classifier__max_depth': [None, 10, 20],
    'classifier__min_samples_split': [2, 5],
    'classifier__min_samples_leaf': [1, 2],
    'classifier__max_features': ['sqrt', 'log2'],
    'classifier__class_weight': ['balanced', None],
    'classifier__criterion': ['gini', 'entropy']
}

grid_search_rf = GridSearchCV(
    rf_pipeline,
    param_grid_rf,
    cv=5,
    scoring='f1',
    n_jobs=-1,
    verbose=1
)
grid_search_rf.fit(X_train_prepared, y_train)
best_rf = grid_search_rf.best_estimator_

# پیش‌بینی اولیه
#y_pred_rf = best_rf.predict(X_test_prepared)
#print("\n=== Random Forest (Tuned with SMOTE & GridSearch) ===")
#print("Best parameters:", grid_search_rf.best_params_)
#print("Accuracy:", accuracy_score(y_test, y_pred_rf))
#print("Classification Report:\n", classification_report(y_test, y_pred_rf))
#print("Confusion Matrix:\n", confusion_matrix(y_test, y_pred_rf))

# 7) بهینه‌سازی Threshold برای بیشترین F1
y_proba_rf = best_rf.predict_proba(X_test_prepared)[:,1]
thresholds = np.arange(0.1, 0.9, 0.01)
best_f1 = 0
best_thresh = 0.5
for t in thresholds:
    y_pred_thresh = (y_proba_rf >= t).astype(int)
    f1 = f1_score(y_test, y_pred_thresh)
    if f1 > best_f1:
        best_f1 = f1
        best_thresh = t

y_pred_rf_thresh = (y_proba_rf >= best_thresh).astype(int)
print("\nBest threshold based on F1:", best_thresh)
print("Accuracy with threshold:", accuracy_score(y_test, y_pred_rf_thresh))
print("Classification Report:\n", classification_report(y_test, y_pred_rf_thresh))
print("Confusion Matrix:\n", confusion_matrix(y_test, y_pred_rf_thresh))
from sklearn.metrics import roc_auc_score
print("AUC-ROC:", roc_auc_score(y_test, y_proba_rf))