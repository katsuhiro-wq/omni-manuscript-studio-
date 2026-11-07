# Heart Disease Stenosis Prediction & Reproducibility Benchmark
# Dataset: UCI Cleveland Clinic Foundation (N=303)
# Compliance: TRIPOD Guideline & Standardized ML Verification

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedKFold
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.svm import SVC
import lightgbm as lgb
from sklearn.metrics import accuracy_score, recall_score, f1_score, roc_auc_score

# 1. Hyperparameters & Deterministic Random Seeds (TRIPOD Compliance)
RANDOM_SEED = 42
np.random.seed(RANDOM_SEED)

# Cross-Validation specification (Matched with Methods section: 5-fold cross-validation)
n_splits = 5
cv = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=RANDOM_SEED)

# 2. Model Definitions
models = {
    'LightGBM': lgb.LGBMClassifier(n_estimators=100, learning_rate=0.05, random_state=RANDOM_SEED, verbose=-1),
    'Random Forest': RandomForestClassifier(n_estimators=100, random_state=RANDOM_SEED),
    'SVM': SVC(C=1.0, kernel='rbf', probability=True, random_state=RANDOM_SEED),
    'Logistic Regression': LogisticRegression(C=1.0, solver='liblinear', random_state=RANDOM_SEED)
}

def evaluate_models(X, y):
    """Strict Zero-Leakage cross-validation evaluation."""
    metrics_summary = {}
    
    for name, clf in models.items():
        oof_probs = np.zeros(len(y))
        oof_preds = np.zeros(len(y))
        
        # Zero Data Leakage: Scaler is strictly fitted inside training fold
        for train_idx, val_idx in cv.split(X, y):
            scaler = StandardScaler()
            X_train = scaler.fit_transform(X[train_idx])
            X_val = scaler.transform(X[val_idx])
            
            clf.fit(X_train, y[train_idx])
            probs = clf.predict_proba(X_val)[:, 1]
            oof_probs[val_idx] = probs
            oof_preds[val_idx] = (probs >= 0.5).astype(int)
            
        acc = accuracy_score(y, oof_preds)
        sens = recall_score(y, oof_preds)
        auc = roc_auc_score(y, oof_probs)
        metrics_summary[name] = {'acc': acc, 'sens': sens, 'auc': auc}
        print(f'{name} -> Acc: {acc*100:.1f}%, Sens: {sens*100:.1f}%, AUC: {auc:.3f}')
        
    return metrics_summary

if __name__ == '__main__':
    from pathlib import Path
    data_path = Path(__file__).parent.parent / 'data' / 'heart_disease_raw.csv'
    if data_path.exists():
        df = pd.read_csv(data_path)
        df['ca'] = df['ca'].fillna(df['ca'].median())
        df['thal'] = df['thal'].fillna(df['thal'].mode()[0])
        X = df.drop(columns=['num']).values
        y = (df['num'] > 0).astype(int).values
        evaluate_models(X, y)
