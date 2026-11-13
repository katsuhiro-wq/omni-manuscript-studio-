# 🏥 OmniManuscript Studio (OMS) — 実戦オープンデータデモ

本デモは、公認オープンデータ（**UCI Cleveland Heart Disease Dataset**）を用いて、機械学習モデルの比較評価から学術論文執筆・再現性監査・各種エクスポートまでを一気通貫で実証する公式ショーケースです。

研究知財や未発表患者データを一切使用しないゼロトラスト設計のため、**誰でも・手元で・完全無料（0円）で 100% 再現・追試が可能**です。

---

## 📂 デモ用アセット構成

```
demo/heart_disease/
├── data/
│   ├── heart_disease_raw.csv        # UCI公式のクリーブランド心疾患データ (N=303, 14変数)
│   └── table1_model_comparison.csv  # 5分割CVの性能比較表 (Accuracy, Sens, Spec, F1, ROC-AUC)
├── figures/
│   ├── figure1_roc_curves.png       # 4モデルのROC曲線 (高解像度 300 DPI, AUC明記)
│   └── figure2_feature_importance.png # LightGBM 特徴量重要度ランキング (胸痛, 最大心拍数等)
├── scripts/
│   ├── generate_demo_assets.py      # データ取得から全アセットを一括自動生成する再現性スクリプト
│   └── train_heart_disease_benchmark.py # コード監査用スクリプト (リークなし・シード固定)
└── manuscript/
    └── heart_disease_manuscript.md  # 日英対訳・TRIPOD/AMA準拠の完成論文マークダウン原稿
```

---

## ⚡ 1分で全アセットを再生成する（ワンコマンド完全再現）

手元のターミナルで以下のコマンドを実行するだけで、UCI公式サーバーからのデータ取得、5分割交差検証、表CSV、Figure 1/2（PNG画像）、監査用コード、および論文原稿Markdownが一瞬で自動生成されます。

```bash
python3 demo/heart_disease/scripts/generate_demo_assets.py
```

---

## 🧪 OMS上での実戦活用ステップ（審査員・ユーザー向け体験手順）

OMSを起動（`python3 run.py`）し、ブラウザ（`http://localhost:5055` または `http://192.168.68.51:5055`）で以下の操作を体験できます：

### 1. 📂 原稿の一発インポート
- 画面上部の **「📂 ファイル読込」** をクリックし、`demo/heart_disease/manuscript/heart_disease_manuscript.md` をドラッグ＆ドロップ。
- Introduction, Methods, Results, Discussion, References が自動で日英対訳エディタに展開されます。

### 2. 📊 学術表スタジオ（Table Studio）での三本線表＆数値監査
- 右パネル **「📊 表データスタジオ」** を開き、`demo/heart_disease/data/table1_model_comparison.csv` をドロップ。
- **三本線（Top/Mid/Bottom rule）Booktabs** のHTML、LaTeX、Markdownが即座に生成されます。
- **「数値自動突合（Numerical Cross-Audit）」**:
  - 表中の数値（LightGBM 82.5%、Random Forest 83.8%等）がResults本文と **100% MATCH** していることを確認できます。
- 「⚡ 本文に表を挿入」ボタンでResults末尾にインライン挿入可能。

### 3. 💻 コード＆再現性監査（Code Inspector）
- 右パネル **「💻 コード監査」** を開き、`demo/heart_disease/scripts/train_heart_disease_benchmark.py` をドロップ。
- **Python AST構文検査**: 構文エラー 0 件。
- **データリーク監査**: 交差検証前のスケーラー漏洩なし（0件）。
- **再現性監査**: `random_state=42` による決定論的シード固定確認。
- **Methodsパラメータ突合**: 本文の「5-fold cross-validation」とコードの `n_splits=5` が **MATCH** 判定。

### 4. 🖼️ 図表インスペクター（Figure Inspector & Vision OCR）
- 右パネル **「🖼️ 図表」** タブから `demo/heart_disease/figures/figure1_roc_curves.png` を追加。
- 「🖼️ 本文挿入」でResultsセクションにワンクリック埋め込み。
- Gemini Vision OCRにより、グラフ内のAUC数値（0.903等）と本文の整合性を自動照合。

### 5. ✨ 学術添削スタジオ（Proofreading Studio）
- Discussionセクションの「✨ 学術添削」ボタンをクリック。
- **「🛡️ 控えめ表現＆客観性（hedging_objective）」** モードを選択すると、過大主張が是正され、赤取り消し線 `<del>` と緑下線 `<ins>` のビジュアルDiffで確認できます。

### 6. 🔄 任意アセット相互スワップ（Table / Figure Swap）
- 査読対応で表や図の番号・配置を入れ替えたい場合、右側アセット配置カードの **「🔄 別の表/図と入替...」** をクリック。
- モーダルで「表」または「図」、入れ替え対象の番号（例: Table 1 ⇄ Table 2）を選択し、**「本文ブロック位置も物理入替する」** にチェックを入れて実行。
- 本文中の言及（`Table 1`, `Table 2` / `表1`, `表2`）、見出し（`**Table 1.**`）、画像タグ、HTMLアンカー、およびエディタ上の表ブロックの位置が、1クリックで完全に同期反転することを確認できます。

### 7. 📝 多系統エクスポート
- ヘッダーの **「保存 ▾」** メニューから以下を直接ダウンロード：
  - **📝 Word原稿 (`.docx`)**: 高解像度図表とAMA文献リストが埋め込まれた清書Word文書。
  - **🖼️ 図表入りHTML**: Base64データURI内包で、オフラインでも印刷・PDF保存が可能。
  - **🛡️ 監査証明書 (Certificate)**: SHA-256エビデンス検証証明書を発行。
