# OmniManuscript Studio (OMS) — 3-Minute Video Pitch Script
> **Target**: Google AI Challenge 2026 Submission  
> **Format**: 3-minute video presentation (Screen capture + Voiceover)  
> **Language**: Bilingual (Japanese & English)

---

## 🎬 Video Overview & Timeline (3分構成タイムライン)

| Time | Scene | Focus & Screen Action | Key Message / Value |
| :--- | :--- | :--- | :--- |
| **0:00 - 0:35** (35s) | **Scene 1: The Critical Dilemma** | Slide / Head-to-Head Comparison: Generic LLMs vs. Academic Rigor | 既存の生成AIでは査読付き論文が書けない致命的理由（ハルシネーション・知財漏洩・規程違反） |
| **0:35 - 1:20** (45s) | **Scene 2: Table Studio & Code Inspector** | Browser: Drop CSV -> Booktabs Preview -> 100% MATCH Audit. Drop Python -> AST Leak Detection | 表数値と本文記述の100%厳密突合、交差検証前データリークの事前遮断 |
| **1:20 - 2:05** (45s) | **Scene 3: Arbitrary Asset Swapping & Clean UI** | Browser: Open Swap Modal -> Table/Figure 1 ⇄ 2 Swap. Observe synced in-text, headings & blocks | 査読対応で頻発する図表入替作業の自動同期。洗練された新UIによる高い作業性 |
| **2:05 - 2:40** (35s) | **Scene 4: Multi-format Export & Evidence Certificate** | Browser: One-click export Word (.docx with high-res figures & AMA citations) + Evidence Certificate | 共同研究者・投稿先へ直行できる清書出力と改ざん防止監査証明 |
| **2:40 - 3:00** (20s) | **Scene 5: 100% Reproducibility & Closing** | Terminal: `check_code_health.py` (45 tests passed in 0.8s) + GitHub Open Source | オープンデータによる完全追試性と、ゼロバグ・ゼロトラストの信頼性 |

---

## 🎙️ Detailed Scene Script (台本＆画面操作詳細)

### Scene 1: 課題提起 — なぜ汎用生成AIでは学術論文が書けないのか？ (0:00 - 0:35)

#### 🖥️ 画面演出:
- スライドまたは比較アニメーション：
  - 左: 一般的なチャットAI（文章は流暢だが、文献の捏造、表数値の改ざん、未発表データのサーバー送信リスク）。
  - 右: 学術査読・特許の厳格な要件（数値の一致率100%、AMA/TRIPOD規程、データリーク排除、知財保護）。

#### 🗣️ ナレーション (Voiceover):
- **JP (日本語)**:
  「ChatGPTやNotebookLMなどの生成AIは素晴らしい文章を作ります。しかし、査読付き学術論文や特許の執筆ではどうでしょうか？
  たった1箇所の数値ハルシネーションや、交差検証前のデータリーク、未発表患者データのクラウド漏洩は、論文の即座リジェクトや知財喪失に直結します。
  研究者にいま必要なのは、『文章をでっち上げるAI』ではなく、**『本文と一次資料・コード・集計表をリアルタイムで監査し、厳格な投稿規程を保証するAIエージェント』**です。
  それが、**OmniManuscript Studio (OMS)** です。」
- **EN (English)**:
  "Generative LLMs write brilliantly. But in peer-reviewed scientific publishing or patent applications, a single fabricated number, an unnoticed data leakage bug, or uploading confidential clinical data means immediate rejection or lost IP.
  Researchers don't need an AI that hallucinates plausible drafts. They need an **active evidence-grounding engine** that audits every claim against raw tables, Python code, and primary literature.
  Introducing **OmniManuscript Studio (OMS)**."

---

### Scene 2: 学術表スタジオ＆再現性コード監査 (0:35 - 1:20)

#### 🖥️ 画面演出:
1. OMSのクリーンなバイリンガル画面（`http://localhost:5055` または `http://192.168.68.51:5055`）を表示。
2. 右側パネルの「📊 表データスタジオ」を開き、`table1_model_comparison.csv` をドラッグ＆ドロップ。
   - トップジャーナル標準の「学術三本線表（Booktabs）」がHTML・LaTeX・Markdownで即座にレンダリングされる。
   - 「数値自動突合（Numerical Cross-Audit）」エリアに緑色のバッジ **「✓ 82.5% MATCH」** **「✓ 83.8% MATCH」** が並び、Results本文との100%一致を可視化。
3. 「💻 コード監査」タブに切り替え、`train_heart_disease_benchmark.py` をドロップ。
   - Python AST解析により、構文エラー0、交差検証前のスケーラー漏洩なし（データリーク0件）、乱数シード固定、Methodsセクションの「5-fold cross-validation」と引数 `n_splits=5` の完全合致を瞬時に実証。

#### 🗣️ ナレーション (Voiceover):
- **JP (日本語)**:
  「OMSの『学術表スタジオ』に集計CSVを落とすだけで、世界標準の学術三本線テーブル（Booktabs）が自動生成されます。
  さらに『数値自動突合』機能が、表中のモデル精度と本文の記述を自動照合。1字の食い違いも許しません。
  続いて『コード監査』では、Python AST静的解析により、最も発見が難しい『交差検証前のデータリーク』や乱数シードの固定漏れを投稿前に検知。本文の実験設定パラメータとコード定数が一致しているかも瞬時に監査します。」
- **EN (English)**:
  "Simply drop raw CSV data into OMS Table Studio to generate publication-grade Booktabs with automated HTML, LaTeX, and Markdown.
  Its Numerical Cross-Audit engine verifies that every metric in the table matches the manuscript text with 100% fidelity.
  Next, the Code Inspector performs Python AST static analysis to catch subtle data leakage before cross-validation, verifies deterministic random seeds, and reconciles Methods text parameters with the underlying code."

---

### Scene 3: 任意アセット相互スワップ＆洗練されたクリーンUI (1:20 - 2:05)

#### 🖥️ 画面演出:
1. 画面上部の洗練されたツールバーと、エディタ上部のドメインセレクタを映す。
2. アセット管理エリアから「🔄 別の表/図と入替...」をクリック。
   - `#swapAssetModal` が滑らかにポップアップ。
   - Table 1 と Table 2 を選択し、「本文ブロック位置も物理入替する」にチェックを入れて実行。
   - 本文中の `Table 1` ⇄ `Table 2` の言及、見出し `**Table 1.**`、HTMLアンカー、およびエディタ上の表ブロックの位置が一斉に美しく入れ替わる様子をデモ。
3. Figure（図表）についても同様に Figure 1 ⇄ Figure 2 の相互スワップを実演。

#### 🗣️ ナレーション (Voiceover):
- **JP (日本語)**:
  「学術論文の改訂作業で最も神経をすり減らすのが、査読者の指示による『図や表の入れ替え』です。
  OMSなら、新設された『任意アセットスワップ』モーダルからワンクリック。
  本文中の『Table 1』や『図2』といった日英の言及テキストはもちろん、見出し、画像マークダウン、HTMLアンカー、さらには原稿内の配置ブロック自体まで、完全な整合性を保ったままアトミックに同期反転します。
  不要な装飾を削ぎ落としたクリーンな新UIにより、執筆と推敲に深く集中できます。」
- **EN (English)**:
  "Revising manuscripts upon reviewer comments often requires swapping figures or tables—a tedious, error-prone task.
  With OMS's Arbitrary Asset Swapping modal, swapping Table 1 and Table 2 (or any figure) is achieved in one click.
  In-text citations (in both English and Japanese), markdown headings, image tags, HTML anchors, and even the physical document blocks are atomically synchronized.
  Combined with our streamlined, clutter-free academic UI, researchers can maintain absolute focus."

---

### Scene 4: 多系統エクスポート＆エビデンス監査証明書 (2:05 - 2:40)

#### 🖥️ 画面演出:
1. ヘッダーの「保存 ▾」メニューから「📝 Word原稿 (.docx)」をクリック。
   - ダウンロードされたWordファイルを開く：高解像度のインライン図表、三本線表、AMA第11版引用リストが1インチ余白で美しく組版されている。
2. 「エビデンス監査証明書」を表示：
   - 全引用文献のPubMed/Crossrefファクトチェック結果、SHA-256ハッシュID、検証タイムスタンプが記録された印刷用証明書を提示。

#### 🗣️ ナレーション (Voiceover):
- **JP (日本語)**:
  「執筆が完了したら、ワンクリックでWord原稿（.docx）を直接出力。
  外部ツールを介さず、高解像度インライン画像、三本線表、AMA文献リストが美しくレイアウトされた完成原稿が得られます。
  さらに、一次資料照合のファクトチェック所見とハッシュIDを刻印した『エビデンス監査証明書』も発行。
  ゼロトラスト設計により、機微な患者データや未発表知財が外部に漏れることは一切ありません。」
- **EN (English)**:
  "When ready, export directly to Microsoft Word (.docx). High-resolution figures, three-line tables, and AMA-formatted citations are natively embedded with standard academic margins.
  OMS also generates an Evidence Grounding Certificate stamped with primary literature verification findings and SHA-256 hashes.
  Our zero-trust, client-first architecture guarantees that sensitive clinical data and unpatented IP never leave your machine."

---

### Scene 5: オープンデータ追試性とまとめ (2:40 - 3:00)

#### 🖥️ 画面演出:
1. ターミナルを表示し、`python3 check_code_health.py` を実行。
   - 「全42ファイル合格、全45テスト合格（0.85秒）、0バグ」のグリーンスクリーンを表示。
2. GitHubリポジトリ画面（オープンソース、MITライセンス、UCI心疾患デモ同梱）を映して締めくくる。

#### 🗣️ ナレーション (Voiceover):
- **JP (日本語)**:
  「OMSは、公認オープンデータ（UCI心疾患データセット）を用いたE2Eデモを同梱しており、誰でも今すぐ無料かつ1分で完全追試が可能です。
  全45個のテストをパスした堅牢なコードベースとともに、オープンソースとしてGitHubで公開中。
  学術研究の厳密性と計算再現性を支える新時代のパートナー、OmniManuscript Studioをぜひ体験してください。」
- **EN (English)**:
  "OMS includes an end-to-end demo using the open UCI Heart Disease dataset, enabling anyone to reproduce every single step in under one minute for free.
  Backed by a rock-solid codebase passing all 45 automated tests with zero bugs, OMS is open source on GitHub.
  Empower your scientific rigor and computational reproducibility with OmniManuscript Studio."

---

## 💡 Production Tips for Recording (動画収録のポイント)
1. **解像度**: 1920x1080 (Full HD) 60fps。
2. **ブラウザズーム**: 110%〜125% に設定し、UIの文字やコード・表の数値を明瞭に映す。
3. **カーソル演出**: アセットスワップ時や数値突合の一致表示（緑色のMATCHバッジ）で少しタメを作り、確実に視線を誘導する。
4. **音声**: BGMは静かで知的なミニマル・テクノまたはピアノ・アンビエント（BGM音量-22dB、音声-6dB）。
