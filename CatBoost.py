import pandas as pd
import numpy as np
import warnings
from sklearn.model_selection import train_test_split, GridSearchCV
from sklearn.metrics import precision_recall_curve, accuracy_score, classification_report, confusion_matrix
from imblearn.over_sampling import SMOTE
from imblearn.pipeline import Pipeline as ImbPipeline
from catboost import CatBoostClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer

# خاموش کردن هشدارها
warnings.filterwarnings("ignore", category=RuntimeWarning)

# 1) بارگذاری داده
df = pd.read_csv("/Users/shayan/University/Project/Datas/Credit Risk/german_credit_data.csv") 

if "Unnamed: 0" in df.columns:
    df = df.drop(columns=["Unnamed: 0"])
df = df.replace(["NA","Na","na","none","None"], np.nan)

X = df.drop(columns=["Risk"])
y = df["Risk"].map({"good":0, "bad":1})

num_cols = X.select_dtypes(include=["int64","float64"]).columns.tolist()
cat_cols = X.select_dtypes(include=["object","category"]).columns.tolist()

# 2) Preprocessing pipeline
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

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.3, random_state=42, stratify=y
)

X_train_prepared = preprocessor.fit_transform(X_train)
X_test_prepared = preprocessor.transform(X_test)

# 3) SMOTE
smote = SMOTE(random_state=42)

# 4) CatBoost Pipeline
pipeline = ImbPipeline([
    ('smote', smote),
    ('classifier', CatBoostClassifier(
        iterations=200,
        depth=5,
        learning_rate=0.05,
        l2_leaf_reg=5,
        eval_metric='F1',
        random_seed=42,
        verbose=0
    ))
])

# 5) GridSearch روی پارامترهای کلیدی
param_grid = {
    'classifier__depth': [4,5,6],
    'classifier__iterations': [200, 300],
    'classifier__learning_rate': [0.01, 0.05, 0.1],
    'classifier__l2_leaf_reg': [3,5,7]
}

grid = GridSearchCV(pipeline, param_grid, cv=5, scoring='f1', n_jobs=-1, verbose=1)
grid.fit(X_train_prepared, y_train)

best_model = grid.best_estimator_

print("\n=== CatBoost (Improved) ===")
print("Best parameters:", grid.best_params_)

# پیش‌بینی probabilities
y_probs = best_model.predict_proba(X_test_prepared)[:,1]

# پیدا کردن بهترین threshold بر اساس F1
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