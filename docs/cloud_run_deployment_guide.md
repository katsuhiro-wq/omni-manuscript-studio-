# OmniManuscript Studio (OMS) — Google Cloud Run デプロイガイド
> **Target**: Google AI Challenge 2026 審査用公開環境構築  
> **Container**: [Dockerfile](file:///Users/katsuhiro/omni-manuscript-studio/Dockerfile) (Python 3.12-slim + Gunicorn)

---

## 🌟 概要

OmniManuscript Studio (OMS) は、ステートレスかつ軽量な Flask + Gunicorn コンテナとして設計されており、**Google Cloud Run（フルマネージド・サーバーレス）** に最適化されています。

デプロイ完了後は、世界中からアクセス可能な HTTPS URL（例: `https://omni-manuscript-studio-xxxxx-an.a.run.app`）が即時発行され、審査員がログイン不要ですぐにフル機能を試行できます。

---

## 🚀 デプロイ方法（選べる3つの手順）

最も手軽でおすすめなのは **【方法1: Google Cloud Shell（ブラウザのみ・最速3分）】** です。ローカル環境への SDK インストールが不要です。

---

### 【方法1】 Google Cloud Shell を使ったワンコマンドデプロイ（推奨・最速）

PCに `gcloud` がインストールされていなくても、ブラウザだけで完結します。

1. **Google Cloud Console を開く**:
   - ブラウザで [https://console.cloud.google.com/](https://console.cloud.google.com/) にアクセスし、GCPプロジェクトを選択。
2. **Cloud Shell を起動**:
   - 画面右上の **「Cloud Shell をアクティブにする」アイコン（`>_`）** をクリック。
3. **リポジトリをクローンしてデプロイ**:
   - 開いたターミナルに以下を貼り付けて実行します：

```bash
# 1. リポジトリのクローン
git clone https://github.com/katsuhiro-wq/omni-manuscript-studio-.git
cd omni-manuscript-studio-

# 2. Cloud Run へワンコマンドでソースデプロイ (コンテナ自動ビルド)
gcloud run deploy omni-manuscript-studio \
  --source . \
  --platform managed \
  --region asia-northeast1 \
  --allow-unauthenticated \
  --memory 1Gi \
  --cpu 1 \
  --set-env-vars DISABLE_AUTH=true
```

4. **デプロイ完了**:
   - 数分でビルドと配備が完了し、ターミナルに以下のようなサービスURLが表示されます：
   - `Service URL: https://omni-manuscript-studio-xxxx-an.a.run.app`
   - このURLをブラウザで開けば、直ちに審査用OMSが稼働します。

---

### 【方法2】 GitHub Actions による継続的自動デプロイ（CI/CD）

`main` ブランチへのコミットや、GitHubのボタン操作で自動デプロイさせたい場合の手順です。  
※ リポジトリ内に [`.github/workflows/deploy-cloud-run.yml`](file:///Users/katsuhiro/omni-manuscript-studio/.github/workflows/deploy-cloud-run.yml) を配備済みです。

1. **GCPサービスアカウントの作成**:
   - ロール: `Cloud Run 管理者`, `ストレージ管理者`, `サービス アカウント ユーザー` を付与。
   - キー（JSON）を発行・ダウンロード。
2. **GitHub Secrets の設定**:
   - GitHubリポジトリの **Settings > Secrets and variables > Actions** に以下を登録：
     - `GCP_PROJECT_ID`: ご利用のGCPプロジェクトID（例: `my-oms-project-2026`）
     - `GCP_SA_KEY`: 先ほど取得したサービスアカウントのJSONキー内容全体
3. **デプロイ実行**:
   - GitHubの **Actions** タブ > **Deploy to Google Cloud Run** > **Run workflow** をクリックすると、自動ビルド＆デプロイが走ります。

---

### 【方法3】 Google Cloud Console (Web GUI) からのデプロイ

コマンドを使わず、Web画面のクリック操作だけでデプロイする場合：

1. **Cloud Run 画面を開く**:
   - GCP コンソールのナビゲーションメニューから **Cloud Run** を選択し、**「サービスの作成」** をクリック。
2. **ソースの指定**:
   - **「ソース リポジトリから継続的に新しいリビジョンをデプロイする」** を選択。
   - **Cloud Build の設定** をクリックし、GitHubアカウントと `katsuhiro-wq/omni-manuscript-studio-` リポジトリを連携。
   - ビルドタイプ: `Dockerfile` を選択。
3. **サービス設定**:
   - リージョン: `asia-northeast1 (東京)`
   - 認証: **「未認証の呼び出しを許可」**（審査員公開用）をチェック。
   - コンテナポート: `8080`
   - 環境変数:
     - 名前: `DISABLE_AUTH` / 値: `true`
4. **「作成」** をクリック：
   - 数分後にデプロイが完了し、公開URLが発行されます。

---

## ⚙️ 環境変数設定一覧

| 環境変数名 | デフォルト値 | 説明 |
| :--- | :---: | :--- |
| `PORT` | `8080` | コンテナがリッスンするポート（Cloud Run 自動設定） |
| `DISABLE_AUTH` | `true` | `true` の場合、審査員がパスワードなしで全機能を即座に利用可能。`false` の場合はログイン画面（`admin` / `oms2026`）を要求 |
| `GEMINI_API_KEY` | *(任意)* | ホスト側で提供する Gemini API キー（未設定でもユーザーがブラウザ上で各自のBYOKを入力可能） |

---

## 🧪 デプロイ後の稼働確認チェックリスト

デプロイ完了後、発行されたURLにアクセスして以下の3点を確認します：

- [ ] **トップ画面表示**: ログイン画面をスキップして即座にバイリンガルエディタが表示されるか。
- [ ] **UCIデモ確認**: 上部メニューから「ファイル読込」や表データ・コード監査が正常に動作するか。
- [ ] **ヘルスチェックAPI**: `https://<発行URL>/api/code/self_diagnose` を叩いて `{ "status": "ok", "tests_passed": 45, "bugs_detected": 0 }` が返るか。
