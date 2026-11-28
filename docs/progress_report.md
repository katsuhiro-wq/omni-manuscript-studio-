# OmniManuscript Studio (OMS) — 開発進捗レポート

## 1. プロジェクト概要
- **プロジェクト名**: OmniManuscript Studio (OMS)
- **ターゲット**: Google AI Challenge 2026
- **リポジトリ**: `https://github.com/katsuhiro-wq/omni-manuscript-studio-`
- **概要**: 学術論文・技術白書・法的準備書面の執筆において、未発表データ・研究知財を厳格に保護しつつ、引用クレームの一次資料（PubMed/Crossref/判例）双方向ファクトチェック、図表（Figure）の視覚OCR照合、自動ナンバリング再計算、および高解像度図表内包のWord（.docx）/HTML/Markdown出力を一貫提供する統合オーサリング＆エビデンス監査エンジン。

---

## 2. 本日完了した主要開発マイルストーン

### ① 3大ドメイン・プリセット＆日英対訳オーサリング基盤
- **医療・臨床AI (Medical/Clinical AI)**: シャント音響解析と血管狭窄スクリーニング（STARD/TRIPOD規定監査、AMA第11版引用準拠）。
- **AI・機械学習 (AI/ML Benchmarks)**: 視覚言語モデル（DocVQA）ベンチマーク論文（NeurIPS/ICLRスタイル、ArXiv/DOI引用照合）。
- **法務・特許 (Legal/Patent Compliance)**: 生成AI学習データとフェアユース判例準備書面（Bluebookスタイル、連邦裁判所提出基準）。
- **リアルタイム表示切替**:
  - `🌐 日英対訳`: 左右2カラムで英文と和文対訳をパラレル編集。
  - `🇺🇸 英文のみ`: 海外ジャーナル投稿原稿の集中執筆。
  - `🇯🇵 和文のみ`: 国内学会・国内準備書面の推敲。
  - `👁️ 図表プレビュー`: 本文中に埋め込まれた図表やマークダウン、引用番号が論文誌風にレンダリングされるリアルタイム閲覧モード。

### ② 厳格な研究知財・未発表データの保護アーキテクチャ
- **ゼロデータ初期化**: 実研究（シャント音響研究等）の臨床画像や患者生データは初期状態で完全ゼロ件（0バイト）。
- **安全なデモ用合成図表生成 (`create_synthetic_demo_figure`)**: 研究知財を含まないMatplotlib生成の非臨床ダミーROC曲線/ベンチマークグラフをオンデマンドで生成。
- **個別図表の完全消去 (`delete_figure`)**: 不要になった図表をディスク上の実画像ファイルごと即座に抹消し、残存図表の番号（Figure 1, Figure 2...）を自動再採番。
- **一括全消去 (`clear_all_figures`)**: アップロードされた全画像ファイルとメタデータを一括で完全消去し、いつでもクリーンな初期状態に復帰可能。

### ③ 図表（Figure）の本文統合執筆環境
- **ワンクリック本文挿入 (`🖼️ 図表挿入`)**:
  - 各セクションカードのツールバー、および図表インスペクターの双方から呼び出し可能。
  - モーダルで図表を選択すると、指定セクションのカーソル位置・末尾に Markdown 画像記法とキャプション（`![Figure 1: Title](url)` + `*Figure 1. Caption*`）を英文・和文の両方に自動挿入。
- **マルチモーダル視覚照合 (Gemini 1.5 Flash Vision)**:
  - グラフ画像内の数値（AUC、感度、特異度等）をOCR解析し、Resultsセクションの記述と突合して不整合を検知。

### ④ 万全の4系統エクスポートシステム
1. **📝 Word原稿 (`.docx`) 直接ダウンロード**:
   - `python-docx` エンジンにより、登録された図表画像を高解像度インライン画像としてWord内部に完全埋め込み。
   - タイトル、日英対訳セクション、キャプション（Figure Legend）、およびAMA第11版スタイルの参考文献リストを標準学術マージン（1インチ）で自動レイアウト。
   - 外部変換ツールを使わず、共同研究者や投稿先へ直接送付可能。
2. **🖼️ 図表入り論文HTML (印刷・PDF保存可)**:
   - 全図表画像を Base64 データURIとしてHTML内部にインライン包含。
   - 外部サーバーに接続できないオフライン環境でも画像抜けせず、ブラウザの印刷機能（Ctrl+P / ⌘P）から論文PDFを直接発行可能。
3. **📄 Markdown原稿 (`.md`) ダウンロード**:
   - 本文埋め込みに加え、文末に `## Figures and Tables` セクションを自動付与したポータブルな標準テキスト。
4. **🛡️ エビデンス監査証明書 (Evidence Grounding Certificate)**:
   - 全引用文献のファクトチェック所見、SHA-256ハッシュID、検証タイムスタンプを明記した印刷対応の証明書を発行。

### ⑤ 外部文献APIリアルタイム連携
- **NCBI PubMed (E-utilities)**: PMID指定による実時間書誌メタデータ（著者・タイトル・ジャーナル・DOI）の自動取得およびキーワード検索。
- **Crossref API**: DOIからのメタデータ自動取得と引用情報補完。
- **Vancouver/AMA 引用番号自動ソート**: 本文の出現順序に合わせて引用番号（`[1]`, `[2]`...）と参考文献リストを自動整合。

### ⑥ GitHub リモートリポジトリ開設・初期プッシュ完了
- ローカルリポジトリを初期化し、GitHubアカウント（`katsuhiro-wq`）に新設した `omni-manuscript-studio-` へ全ソースコード・設定ファイルをプッシュ完了。

### ⑦ 文献力学ネットワークグラフ & BibTeX 統合スタジオ
- **力学ネットワークグラフ（Connected Papers / Litmaps風）**: `vis-network.min.js` を統合し、文献間の共引用関係（太線）、同一著者関係（破線）、引用関係を物理シミュレーションで可視化。章（セクション）ノード表示切替、物理挙動トグル、全体フィット機能を完備。
- **BibTeX / RIS 双方向連携**: 各種学術ポータルからコピーした BibTeX エントリーを貼り付けるだけで自動解析・グラフ再構築。また現在の文献リストをワンクリックで `.bib` ファイルとしてダウンロード可能。

### ⑧ テキストマイニング & 論文品質リアルタイム診断
- **学術可読性評価 (Flesch Reading Ease)**: 平均文長・音節数から査読基準（Target: 30〜50）で判定。
- **難解長文自動検知 (Overly Complex Sentences)**: 1文35語以上の長文を自動検出し、校正マーキングへ連携。
- **未根拠数値主張の検出 (Unanchored Claims)**: 数値や比率を含みながら引用 `[X]` や図表アンカーを持たない文章をハイライト。
- **頻出キーワード統計**: 論文中の主要学術キーワードを頻度順に可視化。

### ⑨ 校正マーキング & AIプロンプト直接修正 (Prompt-driven AI Revision)
- **校正マーキング（Annotations）**: 本文の気になる箇所をカテゴリ別（事実照合/未根拠数値/難解長文/文法/メモ）にカード保存し、後からワンクリックで本文一括置換。
- **自然言語指示プロンプト**: 「一次文献に合わせて12.1%にして」「簡潔にして」等の著者の意図を入力し、Gemini が学術トーンを保持したまま修正案と解説メモを生成。「⚡ 本文を直接修正」でその場での直接置換にも対応。

### ⑩ 管理者 (Admin) RBAC 権限によるホストAIアンロック & 監査台帳 (Audit Trail)
- **RBAC（ロールベースアクセス制御）**: サーバー提供のホスト Gemini API キー利用を、管理者アカウント（ID: `admin` / パスワード: `oms2026`）認証に限定。一般ユーザーは自身の BYOK キーを使用。
- **改ざん防止・作業監査台帳**: ログイン、マーキング登録、修正適用・却下の全履歴をタイムスタンプ・IP・ユーザーロール（`admin` / `author`）とともに記録し、CSVファイル（`/api/audit/export/csv`）として即座にエクスポート可能。

### ⑪ ゼロトラスト外部資料インポート & 個人Google Drive (BYOS: Bring Your Own Storage) 連携
- **多形式ローカルインポート (Local-First)**:
  - お手持ちの Word (`.docx`)、Markdown (`.md`)、テキスト (`.txt`)、および OMS プロジェクト完全バックアップ (`.oms` / `.json`) をドラッグ＆ドロップで即座に解析・エディタへ展開。
  - セクション（Introduction, Methods, Results, Discussion等）や見出し、文献リスト（AMA番号・DOI等）を自動構造化。
  - サーバーディスクへは永続化せず、ブラウザ作業領域のみで完結する完全ゼロトラスト設計。
- **プロジェクト完全バックアップ (`.oms`)**:
  - 原稿、対訳、文献ライブラリ、図表メタデータ、校正マーキングを1つのポータブルファイルとして手元PCへダウンロード保存。
- **個人Google Drive (BYOS) ゼロトラスト連携**:
  - Google Drive API（`drive.file` 最小権限スコープ）によるクライアント直結の安全な読み書き。
  - サーバーを介さずブラウザとユーザー自身のGoogle Driveが直接通信するため、第三者によるデータ傍受や知財漏洩を物理的に排除。
  - 審査員・デモ体験用のサンドボックスシミュレーションモードも完備。

### ⑫ 学術文書添削スタジオ (Academic Proofreading & Polishing Studio) プラグイン
- **4大推敲モード**:
  - `✨ 学術トーン＆語彙向上 (tone_precision)`: 口語や稚拙な言い回しを排し、トップジャーナル水準の格調高い学術語彙に洗練。
  - `🛡️ 控えめ表現＆客観性 (hedging_objective)`: 査読者から反論されやすい過大主張・誇張（proves, undeniably等）を是正し、適切な科学的ヘッジングを付与。
  - `✂️ 簡潔化＆文長圧縮 (conciseness)`: 論旨を保ったまま冗長修辞を削ぎ落とし、単語数を約15〜25%圧縮。
  - `🔍 明確化＆能動態 (clarity_active)`: 曖昧な受動態を著者主体の能動態へ転換し、35語以上の難解長文を明瞭に再構成。
- **インライン・ビジュアル差分（Visual Diff）エンジン**:
  - `difflib` による単語レベルの差分抽出（削除箇所の赤取り消し線 `<del>` と追加箇所の緑下線 `<ins>`）。
  - 原文単語数、修正後単語数、増減パーセント、削除・追加トークン数のリアルタイム集計。
- **マルチビュー & シームレス操作**:
  - `🔍 ビジュアル差分`、`📄 修正後テキスト`、`⚖️ 原文 vs 修正後 (Side-by-Side)` の3つの表示をワンクリック切替。
  - 各セクションカードの `✨ 学術添削` ボタン、および右インスペクターパネル常設タブ（`✨ 学術文書添削`）の双方から利用可能。
  - `⚡ 本文に適用`、`📝 校正マーキングとして保存`、`📋 クリップボードコピー` をサポート。
  - Gemini APIキー設定時は本番LLM推論、未設定時もサンプル原稿に対する精緻なデモ添削が即座に動作。

### ⑬ 論文コード・エラーチェック＆再現性検証 (Code & Reproducibility Inspector) プラグイン
- **Python AST静的構文解析**:
  - Pythonスクリプト (`.py`) および Jupyter Notebook (`.ipynb`) のコードセルを自動抽出し、構文エラー（SyntaxError）を行番号・該当コードとともに即座に検出。
- **学術・データサイエンス特有の再現性リスク監査**:
  - **乱数シード未固定監査**: `random_state` や `np.random.seed` の固定漏れを警告（TRIPOD/NeurIPS再現性規定対策）。
  - **データリーク（Data Leakage）検知**: 交差検証（K-Fold）の分割前にデータセット全体 `X` に対するスケーラー（fit_transform）適用をクリティカル警告。
  - **可搬性リスク**: ローカル固有の絶対パス（`/Users/...`）の混入を検知。
- **Methods本文とのパラメータ突合 (Cross-Alignment)**:
  - 論文のMethodsセクション記載のパラメータ（サンプリング周波数 44,100 Hz、5分割交差検証等）と、コード内の引数・定数値が一致しているかを自動突合。
- **スマート・ドロップハブ連携**:
  - 「📂 ファイル読込」モーダルに `.py` または `.ipynb` をドロップすると自動でコード監査スタジオへルーティング。

### ⑭ 包括的コードヘルス＆高速セルフ診断基盤 (`check_code_health.py` & Web API)
- **ワンコマンド高速ヘルスチェッカー (`python3 check_code_health.py`)**:
  - 全30個のPythonソースコードに対する構文解析・コンパイルチェック（Syntax Error 検証）。
  - アップロード領域・知財プライバシーの未消去データ残存ゼロ検証。
  - `tests/` 配下の単体・統合テストスイートを一括自動実行（所要時間: わずか 0.15 秒）。
- **Web UI セルフ診断連携 (`POST /api/code/self_diagnose`)**:
  - 右インスペクター「💻 コード監査」タブ内の「🧪 OMS自己診断」ボタンから、ターミナルを開かずにブラウザ上でワンクリックで全コードの合格状況を即時検証・トースト表示。

### ⑮ 学術表スタジオ＆数値監査 (Academic Table Studio & Inspector) プラグイン
- **CSV/TSVからの学術三本線テーブル (Booktabs) マルチ出力**:
  - 生集計データを貼り付けるかドロップするだけで、トップジャーナル標準の三本線テーブル（Top rule, Mid rule, Bottom rule）を自動生成。
  - `👁️ 三本線HTMLプレビュー`、`📑 LaTeX booktabsコード`、`📋 Markdown表` をワンクリック生成・コピー可能。
- **本文（Results/Methods）との数値自動突合 (Numerical Cross-Audit)**:
  - 表中の各メトリクス（%、平均値±SD、p値など）を抽出し、本文の記述と整合しているか（MATCH）、未言及か（UNANCHORED）を自動監査。
- **ワンクリック本文挿入**:
  - 生成された学術表を、Resultsセクション等の末尾に Markdown 形式で即座にインライン挿入・自動保存。
- **スマート・ドロップハブ連携**:
  - 「📂 ファイル読込」に `.csv` または `.tsv` をドロップすると自動で表データスタジオへルーティング。

### ⑯ 実戦オープンデータ（UCI Heart Disease）による学術報告書デモ＆E2E検証完了
- **公認・完全無料の医療オープンデータ採用**:
  - カリフォルニア大学アーバイン校（UCI）およびクリーブランド・クリニック財団の公認オープンデータ（N=303, 14変数）を採用。
  - 患者未発表データや知財を一切含まず、誰でも・手元で・完全無料（0円）で追試可能なゼロトラスト・ショーケースを構築。
- **ワンコマンド全アセット自動生成 (`demo/heart_disease/scripts/generate_demo_assets.py`)**:
  - UCI公式からのデータ取得、5分割交差検証、4モデル（LightGBM, Random Forest, SVM, Logistic Regression）評価。
  - 三本線表CSV（`table1_model_comparison.csv`）、300 DPI 高解像度ROC曲線（`figure1_roc_curves.png`）、特徴量重要度（`figure2_feature_importance.png`）、監査用スクリプト（`train_heart_disease_benchmark.py`）、日英対訳TRIPOD準拠原稿（`heart_disease_manuscript.md`）を一瞬で自動生成。
- **全スタジオ機能の一気通貫E2E自動テスト (`tests/test_demo_e2e_validation.py`)**:
  - 表スタジオの数値突合（MATCH率100%）、コード監査（データリーク0件・Methodsパラメータ一致）、学術添削（客観性ヘッジング）、Word(`.docx`)および自己完結HTMLエクスポートの全連動を検証・合格。
  - 全36ファイル・全25テストが 0.25 秒でオールグリーン合格。


### ⑰ プロジェクト別完全独立ストレージ (`ProjectStorage`) & 英和対訳自動分離インポーター
- **ドメイン別独立サンドボックス (`ProjectStorage`)**:
  - 原稿・文献・図表をドメイン別（`custom`, `medical`, `ai_ml`, `legal`）の完全独立ディレクトリ（`/tmp/oms_storage/projects/<domain_id>/`）へ隔離。
  - プリセット切り替えや一時保存を実行しても、外部インポート原稿が消失したり既存プリセットが破損したりしない強固なデータ永続性を確立。
  - ドロップダウン先頭に「📄 外部インポート原稿」を常時保持し、いつでもワンクリックで往復可能。
- **インポータースキーマ統一と英和対訳の自動分離**:
  - `ImportService._build_section_dict` により、エディタ標準プロパティ（`text`, `text_ja`, `heading`）への完全適合を実施。
  - Markdown本文内の `【和文対訳 / Japanese Translation】` などの見出しタグを正規表現で自動検知し、英文カラム（`text`）と和文カラム（`text_ja`）に自動で分離展開。
  - フロントエンド側にも `sec.text || sec.content_en` のフォールバック保護を実装し、空表示バグを根絶。

### ⑱ 原稿（ドメイン）別テーブル完全分離・永続化＆自動同期
- **ドメイン別テーブル独立管理 (`tables.json`)**:
  - 画像図表（Figure）と同様に、学術テーブル（Table）も `ProjectStorage` のプロジェクト別独立ディレクトリ（`/tmp/oms_storage/projects/<domain_id>/tables.json`）で完全永続化。
  - 医療（透析患者背景・狭窄予測精度）、AI・ML（DocVQAベンチマーク・アブレーション解析）、法務・特許（フェアユース司法判断・損害賠償類型）、インポート原稿（UCI心疾患コホート背景・ML診断精度）の各分野に最適化された Table 1 / Table 2 を初期配備。
- **原稿切替時のテーブル自動同期**:
  - 分野切替（`onDomainChange`）時に、開いた原稿に紐づく専用テーブル一覧を瞬時に取得・展開。他分野の表が混入する違和感を根絶。
  - Table Studio で生成・更新した表も現在アクティブなプロジェクト内に自動保存（`POST /api/tables/save`）。
  - Table 1 ⇄ Table 2 の1クリックスワップ時も、原稿本文の引用・タイトルとサーバー側のテーブルメタデータが完全連動。

### ⑲ 任意アセット（表・図）相互スワップ＆UI/UX洗練（OMS-022）
- **任意ナンバリングの表・図スワップ (`POST /api/manuscript/swap-assets`)**:
  - 従来の固定 Table 1 ⇄ Table 2 を汎用化し、登録された任意の表（例: Table 1 ⇄ Table 3）や図（例: Figure 1 ⇄ Figure 2）の相互入れ替えに対応。
  - **本文言及同期**: 英語記法（`Table X`, `Figure X`, `Fig. X`, `Fig X`）および日本語記法（`表X`, `図X`）の正確な正規表現トークナイズ置換により、誤爆や二重反転のない安全な一括置換を実現。
  - **見出し・アンカー・物理ブロック同期**: 見出し（`**Table X.**`）、画像マークダウン記法（`![Figure X:`）、HTMLアンカー（`id="table-X"`）、さらにオプション（`swap_positions=True`）によるエディタ内ブロック配置の物理入れ替えをサポート。
  - **メタデータ自動同期**: `ProjectStorage` 内の `tables.json` / `figures.json` のメタデータ（ID、タイトル、番号、表示順）も同時にアトミック更新。
- **UI/UXデクラッター（視覚ノイズの徹底排除）**:
  - **ヘッダー整理**: 最重要ボタン（監査実行）のプライマリ強調、操作ボタン（読込、保存、ソート、文献グラフ）のテキスト簡素化、`.header-divider` による視覚的グループ化を実施。
  - **帯バナーの撤去とツールバー統合**: ワークスペース上部を圧迫していた60pxの青色プリセットバナーを廃止し、ドメイン選択セレクタをエディタツールバー内にスマートに統合。
  - **インスペクタータブの統一デザイン**: 9個のタブにあったバラバラなインライン文字色スタイルを排し、シンプルで洗練されたモダンな Material/Linear タブに刷新。
  - **スワップ専用モーダルの新設**: アセット管理カードから直接呼び出せる `#swapAssetModal` を導入し、対象種別（表/図）、スワップ番号、物理位置入替トグルを直感的に指定可能に。
- **セキュリティ＆ストレージ整合性の是正**:
  - 文献再採番・BibTeXインポート時の `ProjectStorage` 永続化バイパスを修正。
  - `.oms` 完全エクスポートおよびインポートにおける `tables` データの完全同期。
  - `domain_id` への英数字・アンダースコア正規表現バリデーション導入によるパストラバーサル防止。
  - ファイルアップロード時の `werkzeug.utils.secure_filename` 適用。

### ⑳ 本番Cloud Runデプロイ成功・CIオールグリーン合格・表スタジオ改善 (OMS-024)
- **Google Cloud Run 本番デプロイ完了**:
  - 審査員専用Basic認証（`reviewer` / `demo2026`）および最大2インスタンス課金上限ガードを適用し、東京リージョン（`asia-northeast1`）へ公開配備完了。
  - 公開URL: `https://omni-manuscript-studio-120216671514.asia-northeast1.run.app`
- **GitHub Actions CI（Code Health）完全合格**:
  - `requirements.txt` への `matplotlib`, `numpy`, `markdown` 依存関係追加。
  - `.gitignore` のデモアセット追跡ルール（`!demo/**`）改善により、クリーンなLinux環境での全45テスト一括パス（0バグ・100%合格・緑バッジ）を達成。
- **表スタジオ・クイック読込プリセットの導入**:
  - Table 1（心疾患モデル比較）および Table 2（患者背景）の1クリック読込ボタンを新設し、ファイル選択の手間を完全排除。

---

## 3. システムアーキテクチャ

```mermaid
flowchart TD
    subgraph UI ["フロントエンド (Bilingual Studio UI)"]
        A["日英対訳エディタ<br>(Markdown / Preview)"]
        B["図表インスペクター<br>(Upload / Clear / Insert)"]
        C["文献照合パネル<br>(PubMed / Crossref)"]
        D["エクスポートメニュー<br>(Word / HTML / MD / Cert)"]
    end

    subgraph Backend ["バックエンド (Flask Application Server)"]
        E["manuscript_bp / upload_bp"]
        F["FigureService<br>(Image storage & IP Privacy)"]
        G["CitationChecker<br>(Regex Parser & Sequence Sorter)"]
        H["GeminiService<br>(Claim Extraction & Grounding)"]
        I["ExportService<br>(python-docx / Base64 HTML Engine)"]
    end

    subgraph External ["外部API & クラウド連携"]
        J["Google Gemini 1.5 Flash<br>(BYOK Zero-Trust REST API)"]
        K["NCBI PubMed E-utilities"]
        L["Crossref DOI REST API"]
        M["GitHub Repository<br>(katsuhiro-wq/omni-manuscript-studio-)"]
    end

    A --> E
    B --> F
    C --> G
    D --> I
    F --> H
    G --> H
    H --> J
    C --> K
    C --> L
    Backend --> M
```

---

## 4. 検証・テスト結果サマリー

| テスト項目 | 検証内容 | 結果 | 判定 |
| :--- | :--- | :--- | :---: |
| **知財保護検証** | 実画像パージ確認、初期uploadsディレクトリ容量 | 0 files (0 bytes) | **合格** |
| **図表削除API** | `POST /api/figures/delete` による実ファイル削除と再採番 | 正常削除・Figure番号自動更新 | **合格** |
| **図表一括全消去** | `POST /api/figures/clear` によるクリーン初期化 | 全画像消去・登録リスト空 | **合格** |
| **本文挿入機能** | `openInsertFigureModal` からセクションへのマークダウン挿入 | 英文・和文欄への自動反映 | **合格** |
| **リアルタイムプレビュー** | `viewModePreview` による画像・引用レンダリング | インライン画像・引用表示確認 | **合格** |
| **Wordエクスポート** | `/api/export/docx` による `.docx` 生成と中身検証 | インライン画像2件・AMA文献正常 | **合格** |
| **HTMLエクスポート** | `/api/export/html` による Base64 画像内包確認 | `data:image/png;base64` 包含確認 | **合格** |
| **GitHub連携** | `git push -u origin main` によるリモート同期 | 全75オブジェクト正常プッシュ | **合格** |
| **OMS完全エクスポート** | `/api/export/oms` による原稿・文献・図表の一括出力 | 12KB `.oms` バックアップ生成 | **合格** |
| **Word/MDインポート** | `/api/manuscript/import` による .docx / .md 解析 | セクション構造・見出し・文献自動抽出 | **合格** |
| **Google Drive連携** | BYOSクライアント直結 & サンドボックスモード | ゼロトラスト保存・一覧・復元動作確認 | **合格** |
| **学術文書添削API** | `POST /api/proofread/inspect` による4モード添削 | 全モード差分・語数統計・エディター講評正常生成 | **合格** |
| **ビジュアルDiff描画** | 単語レベル `<del>` / `<ins>` 差分ハイライト | インライン差分・左右比較・即時適用確認 | **合格** |
| **コード監査API** | `POST /api/code/inspect` による構文・リーク・再現性診断 | AST解析・データリーク検出・Methods突合確認 | **合格** |
| **スマートコード読込** | ドラッグ＆ドロップによる .py / .ipynb 自動ルーティング | Jupyterセル自動抽出・即座に監査実行確認 | **合格** |
| **コードヘルス診断** | `check_code_health.py` による全ファイル構文＆単体テスト一括実行 | 全30ファイル・全15テスト合格 (0.15秒) | **合格** |
| **Web自己診断API** | `POST /api/code/self_diagnose` によるブラウザ即時自己テスト | 0バグ・再現性100%返却確認 | **合格** |
| **学術表スタジオAPI** | `POST /api/table/process` による三本線生成＆数値監査 | HTML/LaTeX/MD自動生成・本文突合確認 | **合格** |
| **スマート表データ読込** | ドラッグ＆ドロップによる .csv / .tsv 自動ルーティング | 表データ自動展開・即時プレビュー確認 | **合格** |
| **オープンデータデモE2E** | UCI Heart Disease による表・コード・添削・エクスポート通し検証 | 全5項目E2Eテスト・MATCH率100% | **合格** |
| **独立サンドボックス** | `ProjectStorage` による原稿・文献・図表のドメイン完全分離 | プリセット切替・一時保存によるデータ破壊ゼロ | **合格** |
| **英和対訳自動分離** | `ImportService` によるセクション本文と和文対訳の自動抽出 | `text` / `text_ja` 完全構造化・空表示解消 | **合格** |
| **ドメイン別テーブル分離** | `ProjectStorage.get_tables/save_tables` による原稿別永続化 | ドメイン切替時の専用表同期・漏洩ゼロ | **合格** |
| **任意表スワップAPI** | `POST /api/manuscript/swap-assets` による任意表の本文言及・見出し・実ブロック入替 | Table 1 ⇄ Table 3 相互置換・物理配置反転確認 | **合格** |
| **任意図スワップAPI** | `POST /api/manuscript/swap-assets` による任意図の本文言及・画像タグ・実ブロック入替 | Figure 1 ⇄ Figure 2 相互置換・物理配置反転確認 | **合格** |
| **ストレージ整合性・セキュリティ** | `domain_id` トラバーサル検証 & `.oms` テーブル内包検証 | 不正パス拒絶・エクスポート/インポート完全同期 | **合格** |
| **統合コードヘルス診断 (OMS-022)** | `check_code_health.py` による全ファイル構文＆全45テスト一括実行 | 全42ファイル・全45テスト合格 (0.85秒) | **合格** |

---

## 5. 今後のタスク・ロードマップ
1. **実戦デモデータの実機インポート＆使用感検証 (完了)**:
   - `demo/heart_disease`（UCI Cleveland心疾患データセット）の原稿・集計表・図表・解析コードを実際にブラウザからインポート。
   - 「任意アセット相互スワップ」「学術三本線表＆数値自動突合」「Python ASTコード監査」「Word/HTMLエクスポート」の全機能を一気通貫で実走検証・合格。
2. **Google Cloud Run 公開環境構築 (完了)**:
   - 審査員専用アクセス統制（Basic認証）＆課金上限ガード付きで東京リージョンに本番稼働完了。
   - 公開URL: `https://omni-manuscript-studio-120216671514.asia-northeast1.run.app`
3. **審査員向けデモ動画（3分ピッチ）の収録・提出 (次回実施予定)**:
   - [3分ピッチ台本 (demo_pitch_script_3min.md)](file:///Users/katsuhiro/omni-manuscript-studio/docs/demo_pitch_script_3min.md) に基づく画面録画（Full HD）とナレーション収録。
4. **審査員向け提出パッケージ・最終チェック**:
   - Google AI Challenge 2026 公式応募フォームへのリポジトリURL、デモURL、ピッチ動画リンクの登録。
