# OmniManuscript Studio (OMS) — 3分ピッチ動画 公式ナレーション原稿（日本語版）
> **ターゲット**: Google AI Challenge 2026 提出用プレゼンテーション動画  
> **所要時間**: 約2分45秒〜3分00秒  
> **対応音声ファイル**: [`demo/pitch_video/audio_ja/full_pitch_voiceover_ja.m4a`](file:///Users/katsuhiro/omni-manuscript-studio/demo/pitch_video/audio_ja/full_pitch_voiceover_ja.m4a)  
> **本番デモURL**: [https://omni-manuscript-studio-120216671514.asia-northeast1.run.app](https://omni-manuscript-studio-120216671514.asia-northeast1.run.app)  
> **審査員ログイン**: ユーザー名: `reviewer` / パスワード: `demo2026`

---

## 🎬 タイムライン早見表

| シーン | 時間配分 | 音声ファイル名 | 主な画面操作 |
| :--- | :---: | :--- | :--- |
| **Scene 1: 課題提起** | 0:00 - 0:35 (35秒) | `scene1_the_dilemma_ja.m4a` | Cloud Run 本番画面を開き、審査員IDでログイン。美しいエディタを展開。 |
| **Scene 2: 表スタジオ＆コード監査** | 0:35 - 1:20 (45秒) | `scene2_table_and_code_audit_ja.m4a` | 原稿読込 → `[📊 Table 1]` ボタンで三本線表＆100% MATCH監査 → コード監査。 |
| **Scene 3: アセット相互スワップ** | 1:20 - 2:05 (45秒) | `scene3_asset_swapping_ja.m4a` | 「🔄 別の表/図と入替...」から Table 1 ⇄ Table 2 入替 → 図表プレビュー。 |
| **Scene 4: 多系統出力＆ゼロトラスト** | 2:05 - 2:40 (35秒) | `scene4_export_and_zerotrust_ja.m4a` | 「📝 Word原稿」ダウンロード＆開く → ゼロトラスト知財保護の説明。 |
| **Scene 5: 100%追試性＆まとめ** | 2:40 - 3:00 (20秒) | `scene5_cloudrun_and_closing_ja.m4a` | GitHub の全45テスト合格マーク＆Cloud Run 本番URLを表示して締めくくり。 |

---

## 🎙️ 各シーン詳細台本（画面操作 ＆ ナレーション原稿）

### 【Scene 1: 課題提起 — 既存の生成AIでは査読付き論文が書けない】
- **⏱️ 想定時間**: 0:00 〜 0:35（35秒）
- **🎧 個別音声**: `demo/pitch_video/audio_ja/scene1_the_dilemma_ja.m4a`

#### 🖥️ 画面操作ガイド:
1. ブラウザで本番URL（`https://omni-manuscript-studio-120216671514.asia-northeast1.run.app`）を開く。
2. 認証画面で ユーザー名 `reviewer` / パスワード `demo2026` を入力してログイン。
3. 洗練された日英バイリンガルエディタがパッと展開される様子を映す。

#### 🗣️ ナレーション原稿:
> 「チャットジーピーティーや一般的な生成エーアイは、流暢な文章を作ります。  
> しかし、査読付き学術論文や特許の執筆ではどうでしょうか？  
> たった1箇所の数値のハルシネーションや、交差検証前のデータリーク、未発表患者データのクラウド漏洩は、論文の即座リジェクトに直結します。  
> 研究者にいま必要なのは、文章をでっち上げるエーアイではなく、本文と一次資料、解析コード、集計表をリアルタイムで監査するエージェントです。  
> それが、オムニ・マニュスクリプト・スタジオ、オーエムエスです。」

#### 🌐 英語字幕（YouTube CC用）:
> *"Generative LLMs write brilliantly. But in peer-reviewed scientific publishing, a single fabricated number, an unnoticed data leakage bug, or uploading confidential clinical data means immediate rejection. Researchers don't need an AI that hallucinates plausible drafts. They need an active evidence-grounding engine. Introducing OmniManuscript Studio (OMS)."*

---

### 【Scene 2: 学術表スタジオ＆コード再現性監査】
- **⏱️ 想定時間**: 0:35 〜 1:20（45秒）
- **🎧 個別音声**: `demo/pitch_video/audio_ja/scene2_table_and_code_audit_ja.m4a`

#### 🖥️ 画面操作ガイド:
1. 画面上部の **「📂 ファイル読込」** に `heart_disease_manuscript.md` をドラッグ＆ドロップ。
   - 英文・和文対訳・AMA文献リストが瞬時に各カードへ展開される。
2. 右パネルの **「表スタジオ」** タブを開き、青い **`[📊 Table 1]`** ボタンをクリック。
   - トップジャーナル標準の三本線テーブル（Booktabs）が生成される。
   - 下部の緑色のバッジ **「✓ 82.5% MATCH」「✓ 83.8% MATCH」** をカーソルで少し示して強調する。
3. 右パネルの **「コード監査」** タブに切り替え、`train_heart_disease_benchmark.py` をドロップ。
   - 構文エラー0、データリーク0件、シード固定、Methods本文との「5-fold CV一致」が瞬時に判定される様子を映す。

#### 🗣️ ナレーション原稿:
> 「オーエムエスの表スタジオなら、ワンクリックで世界標準の学術三本線テーブル、ブックタブズを自動生成。  
> さらに、数値自動突合エンジンが、表中のモデル精度と本文の記述が1字の狂いもなく合致しているかを自動監査します。  
> 続いてコード監査では、パイソン・エーエスティ静的解析により、最も発見が難しい交差検証前のデータリークを検知し、論文本文の実験パラメータとの一致を投稿前に実証します。」

#### 🌐 英語字幕（YouTube CC用）:
> *"Simply open OMS Table Studio to generate publication-grade Booktabs. Its Numerical Cross-Audit engine instantly verifies that every model metric in the table matches the manuscript text with 100% fidelity. Next, the Code Inspector performs Python AST static analysis to catch subtle data leakage before cross-validation and reconciles Methods text parameters with the code."*

---

### 【Scene 3: 任意アセット相互スワップ＆図表プレビュー】
- **⏱️ 想定時間**: 1:20 〜 2:05（45秒）
- **🎧 個別音声**: `demo/pitch_video/audio_ja/scene3_asset_swapping_ja.m4a`

#### 🖥️ 画面操作ガイド:
1. 右パネルのアセット配置カードから **「🔄 別の表/図と入替...」** をクリック。
2. モーダルで Table 1 と Table 2 を選び、「本文ブロック位置も物理入替する」にチェックを入れて実行。
3. 本文中の `Table 1` ⇄ `Table 2` の言及、見出し `**Table 1.**`、およびエディタ上の表ブロックの位置が一斉に美しく入れ替わる様子を見せる。
4. 画面上部の **「👁️ 図表プレビュー」** に切り替え、グラフ画像（Figure 1: ROC曲線）が実際の学術誌のように美しくレイアウトされている状態を映す。

#### 🗣️ ナレーション原稿:
> 「学術論文の改訂で最も神経を使うのが、査読者の指示による図や表の入れ替えです。  
> 新設された任意アセットスワップならワンクリック。  
> 本文中の日英の言及テキストはもちろん、見出し、画像マークダウン、アンカーリンク、さらにはエディタ上の配置ブロック自体まで、完全な整合性を保ったままアトミックに同期反転します。  
> 不要な装飾を削ぎ落としたクリーンな画面により、執筆に深く集中できます。」

#### 🌐 英語字幕（YouTube CC用）:
> *"Revising manuscripts upon reviewer comments often requires swapping figures or tables—a tedious, error-prone task. With OMS's Arbitrary Asset Swapping modal, swapping Table 1 and Table 2 is achieved in one click. In-text citations, markdown headings, image tags, HTML anchors, and even document blocks are atomically synchronized."*

---

### 【Scene 4: 多系統エクスポート＆知財ゼロトラスト】
- **⏱️ 想定時間**: 2:05 〜 2:40（35秒）
- **🎧 個別音声**: `demo/pitch_video/audio_ja/scene4_export_and_zerotrust_ja.m4a`

#### 🖥️ 画面操作ガイド:
1. 画面上部ヘッダーの **「保存 ▾」** から **「📝 Word原稿 (.docx)」** をクリックしてダウンロード。
2. ダウンロードされた Word ファイルを開く：
   - 高解像度インライン図表、三本線表、AMA文献リストが1インチ余白で美しく組版されている実物を見せる。
3. （余裕があれば）「エビデンス監査証明書」の印刷プレビューをサッと見せる。

#### 🗣️ ナレーション原稿:
> 「執筆が完了したら、ワンクリックでワード原稿を直接出力。  
> 高解像度図表、三本線表、アメリカ医師会スタイルの文献リストが美しくレイアウトされた清書原稿が得られます。  
> ゼロトラスト設計により、機微な患者データや未発表知財が外部サーバーに送信・記録されることは一切ありません。」

#### 🌐 英語字幕（YouTube CC用）:
> *"When ready, export directly to Microsoft Word. High-resolution figures, three-line tables, and AMA-formatted citations are natively embedded. Our zero-trust, client-first architecture guarantees that sensitive clinical data and unpatented IP never leave your machine."*

---

### 【Scene 5: 100%再現性と本番Cloud Run稼働・まとめ】
- **⏱️ 想定時間**: 2:40 〜 3:00（20秒）
- **🎧 個別音声**: `demo/pitch_video/audio_ja/scene5_cloudrun_and_closing_ja.m4a`

#### 🖥️ 画面操作ガイド:
1. GitHub リポジトリ（Actions タブ）画面を映す：
   - 全45テスト合格の緑のチェックマーク（`✓ Passed`）を映す。
2. ブラウザのアドレスバーに Cloud Run の本番URL（`https://omni-manuscript-studio-120216671514.asia-northeast1.run.app`）を大きく表示し、審査員アカウント（`reviewer` / `demo2026`）の案内スライドまたはテキストを表示して締めくくる。

#### 🗣️ ナレーション原稿:
> 「オーエムエスは、公認オープンデータを用いたデモを同梱しており、誰でも手元で完全追試が可能です。  
> グーグル・クラウド・ランにて本番稼働中、オープンソースとしてギットハブで公開しています。  
> 学術研究の厳密性と計算再現性を支える新時代のパートナー、オムニ・マニュスクリプト・スタジオをぜひご体験ください。」

#### 🌐 英語字幕（YouTube CC用）:
> *"OMS includes an end-to-end demo using open UCI data, enabling anyone to reproduce every single step for free. Live on Google Cloud Run and fully open-source on GitHub. Empower your scientific rigor and computational reproducibility with OmniManuscript Studio."*

---

## 💡 動画収録のワンポイントアドバイス
1. **ブラウザズーム**: 110%〜125% に設定すると、文字や数値バッジが動画内でくっきり大きく見えます。
2. **カーソルの動き**: バッジ（✓ 82.5% MATCH）やスワップボタンを押す際、1秒ほどタメを作ってからクリックすると、審査員の視線が誘導されて非常に見やすくなります。
3. **BGM**: 静かで知的なピアノ・アンビエント（BGM音量-22dB、音声-3dB程度）をうっすら重ねると、一気にプロのPVのような仕上がりになります。
