# OmniManuscript Studio (OMS)
> **Active Scientific Authoring, Evidence Grounding & Computational Reproducibility Engine**  
> *Google AI Challenge 2026 Submission Entry*

[![Python](https://img.shields.io/badge/Python-3.10%20%7C%203.11%20%7C%203.12-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![TRIPOD](https://img.shields.io/badge/Compliance-TRIPOD%20%26%20STARD-orange.svg)](https://www.tripod-statement.org/)
[![Code Health](https://img.shields.io/badge/Health%20Check-42%20Files%20Passed%20(45%20Tests%20%7C%200%20Bugs)-brightgreen.svg)](check_code_health.py)
[![Open Data](https://img.shields.io/badge/Demo-UCI%20Heart%20Disease%20(100%25%20Reproducible)-blueviolet.svg)](demo/README.md)

---

## 🌟 開発の背景とコンセプト (Executive Summary)

一般的な生成AIや要約ツール（Google NotebookLM等）は、既存資料の読解・アイデア発想・草稿生成に極めて優れています。しかし、**査読付き学術論文・技術白書・法的準備書面の執筆では、まったく逆の厳密性**が求められます：

1. **数値の改ざん・ハルシネーション（幻覚）の絶対的不許容**: 本文の主張が一次資料や集計表の数値と1字たりとも乖離してはならない。
2. **厳格な投稿規程への準拠**: AMA第11版スタイル、TRIPOD声明（予測モデル透明性）、三本線表（Booktabs）、Vancouver引用順序。
3. **計算再現性とデータリークの事前排除**: 交差検証分割前のスケーリング適用などの潜在的バグを投稿前に検知。
4. **未発表データ・研究知財の完全保護**: 機微な患者データや特許出願前の知財が外部サーバーへ漏洩しないゼロトラスト設計。

**OmniManuscript Studio (OMS)** は、著者と学術ジャーナル／特許庁の間に立ち、執筆中の文章を一次文献（PubMed/Crossref）・図表（Figure OCR）・集計表（Booktabs）・解析コードとリアルタイムで双方向照合する**統合学術オーサリング＆エビデンス監査エンジン**です。

---

## 🏥 実戦オープンデータ・デモ（1クリックで完全再現）

研究知財を一切漏洩させずに誰でも追試できるよう、世界標準の公認医療オープンデータ（**UCI Cleveland Heart Disease**）を用いた機械学習モデル評価論文の公式デモを同梱しています。

詳細は **[`demo/README.md`](demo/README.md)** をご覧ください。

```bash
# わずか数秒でデータ取得、5分割CV、三本線表CSV、高解像度ROC図、監査コード、完成論文原稿を一括自動生成
python3 demo/heart_disease/scripts/generate_demo_assets.py
```

- **三本線表**: `demo/heart_disease/data/table1_model_comparison.csv` (Results本文と数値突合 MATCH率100%)
- **高解像度図表**: `demo/heart_disease/figures/figure1_roc_curves.png` (AUC数値をVision OCR照合)
- **再現性監査スクリプト**: `demo/heart_disease/scripts/train_heart_disease_benchmark.py` (データリーク0件、シード固定)
- **日英対訳論文原稿**: `demo/heart_disease/manuscript/heart_disease_manuscript.md` (TRIPOD/AMA準拠)

---

## 🔬 7大コア・プラグイン＆スタジオ機能

### 1. 📊 学術表スタジオ＆数値自動監査 (Academic Table Studio)
- 生データ（CSV/TSV）を貼り付けるかドロップするだけで、トップジャーナル標準の**学術三本線テーブル（Booktabs: Top/Mid/Bottom rule）**を自動生成。
- `👁️ 三本線HTMLプレビュー`、`📑 LaTeX booktabsコード`、`📋 Markdown表` をワンクリック生成・コピー可能。
- **数値自動突合（Numerical Cross-Audit）**: 表中の数値（%、平均値±SD、p値など）を抽出し、本文の記述と整合しているか（MATCH）、未言及か（UNANCHORED）を自動監査。

### 2. 💻 論文コード＆再現性監査 (Code Quality & Reproducibility Inspector)
- **Python AST静的構文解析**: Pythonスクリプト (`.py`) および Jupyter Notebook (`.ipynb`) のセルを自動抽出し構文エラーを即時検出。
- **データリーク（Data Leakage）検知**: 交差検証（K-Fold）の分割前にデータセット全体 `X` に対するスケーラー（fit_transform）適用をクリティカル警告。
- **乱数シード監査**: `random_state` や `np.random.seed` の固定漏れを検知（TRIPOD/NeurIPS再現性対策）。
- **Methodsパラメータ自動突合**: 本文の記述（サンプリング周波数 44,100 Hz、5分割交差検証等）とコード内の引数・定数値が一致しているかを自動突合。

### 3. ✨ 学術文書添削スタジオ (Academic Proofreading Studio)
- **4大推敲モード**:
  - `✨ 学術トーン＆語彙向上 (tone_precision)`: 口語を排し、格式高い学術語彙に洗練。
  - `🛡️ 控えめ表現＆客観性 (hedging_objective)`: 過大主張（undeniably proves等）を科学的ヘッジング表現に是正。
  - `✂️ 簡潔化＆文長圧縮 (conciseness)`: 論旨を保ったまま単語数を15〜25%圧縮。
  - `🔍 明確化＆能動態 (clarity_active)`: 曖昧な受動態を著者主体の能動態に転換し、35語以上の長文を明瞭化。
- **インライン・ビジュアル差分（Visual Diff）**:
  - 単語レベルの削除箇所（赤取り消し線 `<del>`）と追加箇所（緑下線 `<ins>`）をハイライト表示。
  - 変更単語数、増減パーセント、削除・追加トークン数をリアルタイム集計。

### 4. 🖼️ 図表インスペクター＆マルチモーダル視覚照合 (Figure Studio & Gemini Vision)
- 登録されたグラフ画像を **Google Gemini 1.5 Flash Vision** がマルチモーダルOCR解析。
- グラフ内の数値（ROC-AUC、感度、特異度等）を読み取り、Resultsセクションの記述と突合して不整合を検知。
- ワンクリックで本文にマークダウン画像記法とキャプションを自動挿入。

### 5. 🌐 力学文献ネットワークグラフ＆双方向ファクトチェック (Citation Studio)
- **力学ネットワークグラフ（Connected Papers / Litmaps風）**: `vis-network` を統合し、文献間の共引用関係、同一著者関係を物理シミュレーションで可視化。
- **PubMed / Crossref API 連携**: PMID/DOIから実時間メタデータ（著者・論文名・誌名・巻号・ページ）を自動取得。
- **AMA/Vancouver 引用番号自動ソート**: 本文の出現順序に合わせて引用番号（`[1]`, `[2]`...）と参考文献リストを自動整合。

### 6. 📝 万全の多系統エクスポートシステム
1. **Word原稿 (`.docx`)**: 高解像度インライン画像、日英対訳、AMA文献リストを内包した清書原稿。
2. **図表入り論文HTML**: 全画像を Base64 データURIとしてインライン包含し、オフラインでも印刷・PDF保存が可能。
3. **Markdown原稿 (`.md`)**: 本文埋め込みに加え、文末に `## Figures and Tables` を自動付与した標準テキスト。
4. **エビデンス監査証明書 (Evidence Grounding Certificate)**: 全引用文献のファクトチェック所見、SHA-256ハッシュID、検証タイムスタンプを明記した証明書。
5. **ポータブルバックアップ (`.oms`)**: 原稿・文献・図表・マーキングを1ファイルに完全バックアップ。

### 7. 🛡️ ゼロトラストBYOK＆研究知財保護 (Zero-Trust Privacy)
- **ゼロデータ初期化**: 初期状態で未発表画像・生データは完全0件（0バイト）。
- **Google Drive (BYOS) 連携**: サーバーディスクを介さず、ユーザー自身のGoogle Driveとブラウザが直結通信。
- **管理者RBAC＆監査台帳**: ホストAPIキーの利用制限と、改ざん防止の操作履歴台帳（CSV出力対応）。

---

## 🚀 クイックスタート & ローカル実行

### 1. 依存パッケージのインストール
```bash
pip install -r requirements.txt
```

### 2. ワンコマンド包括的ヘルスチェック
ターミナルで実行すると、全42ファイルの構文検査、知財プライバシー検証、全45個の単体・統合テストが**約0.8秒**で一括実行されます。
```bash
python3 check_code_health.py
```

### 3. アプリケーション起動
```bash
python3 run.py
```
ブラウザで **[http://localhost:5055](http://localhost:5055)** （または同一LAN上の別端末から **http://192.168.68.51:5055**）を開きます。  
*(管理者アカウント: `admin` / パスワード: `oms2026`)*

---

## ☁️ Google Cloud Run デプロイ

同梱の [Dockerfile](Dockerfile) を使用し、1コマンドで本番デプロイが可能です。

```bash
gcloud run deploy omni-manuscript-studio \
  --source . \
  --platform managed \
  --region asia-northeast1 \
  --allow-unauthenticated
```

---

## 🏗️ システム構成

```text
omni-manuscript-studio/
├── app/
│   ├── main.py                     # Flask アプリケーションファクトリ
│   ├── routes/                     # REST API エンドポイント
│   │   ├── manuscript.py           # 原稿CRUD・セクション操作
│   │   ├── table.py                # 学術表スタジオAPI (Booktabs & 数値突合)
│   │   ├── code_inspector.py       # コード監査API (AST構文・リーク・Methods整合)
│   │   ├── proofreading.py         # 学術添削スタジオAPI (4モード・Visual Diff)
│   │   ├── citation.py             # 文献照合・AMA番号自動整合
│   │   ├── upload.py               # 図表アップロード・安全消去
│   │   ├── export.py               # Word / HTML / OMS / 証明書エクスポート
│   │   └── audit.py                # RBAC認証・改ざん防止監査台帳
│   ├── services/                   # コアビジネスロジック
│   │   ├── table_service.py        # Booktabs生成・数値突合エンジン
│   │   ├── code_inspector_service.py # AST解析・再現性・データリーク監査
│   │   ├── proofreading_service.py # 4モード添削・単語レベルDiffエンジン
│   │   ├── export_service.py       # python-docx / Base64 HTML エンジン
│   │   ├── figure_service.py       # 画像知財保護・オンデマンド生成
│   │   ├── graph_service.py        # 力学ネットワークグラフ構築
│   │   └── gemini_service.py       # Gemini 1.5 Flash / Pro 連携
│   ├── static/                     # UIスタイルシート・フロントエンドJS
│   └── templates/index.html        # バイリンガル統合オーサリングSPA
├── demo/                           # 🏥 実戦オープンデータデモ (100%再現可能)
│   ├── heart_disease/              # UCI Cleveland 心疾患データセット
│   └── README.md                   # デモ再現手順ガイド
├── tests/                          # 自動テストスイート (E2E & 単体テスト)
├── check_code_health.py            # ワンコマンド高速セルフ診断ランナー
├── Dockerfile                      # Cloud Run 向けコンテナイメージ
└── requirements.txt                # 実行依存ライブラリ
```

---

## 📄 ライセンス

本プロジェクトは [MIT License](LICENSE) のもとで公開されています。
同梱のデモ用データセット（UCI Heart Disease Dataset）は、Cleveland Clinic Foundation および UCI Machine Learning Repository により学術オープンライセンス（CC BY 4.0）で提供されています。
