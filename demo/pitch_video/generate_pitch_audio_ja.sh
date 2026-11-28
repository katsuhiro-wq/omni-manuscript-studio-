#!/usr/bin/env bash
# Generate Japanese AI Voiceover Audio for OMS 3-Minute Pitch Video using Kyoko (macOS)
set -e

AUDIO_DIR="$(cd "$(dirname "$0")" && pwd)/audio_ja"
mkdir -p "$AUDIO_DIR"

echo "=========================================================="
echo "🎙️ 日本語 AI ナレーション音声の自動生成 (Kyoko 音声)"
echo "=========================================================="

# Scene 1
echo "▶ Scene 1 生成中..."
say -v Kyoko -r 185 "チャットジーピーティーや一般的な生成エーアイは、流暢な文章を作ります。しかし、査読付き学術論文や特許の執筆ではどうでしょうか？たった1箇所の数値のハルシネーションや、交差検証前のデータリーク、未発表患者データのクラウド漏洩は、論文の即座リジェクトに直結します。研究者にいま必要なのは、文章をでっち上げるエーアイではなく、本文と一次資料、解析コード、集計表をリアルタイムで監査するエージェントです。それが、オムニ・マニュスクリプト・スタジオ、オーエムエスです。" -o "$AUDIO_DIR/scene1_the_dilemma_ja.aiff"
afconvert -f m4af -d aac "$AUDIO_DIR/scene1_the_dilemma_ja.aiff" "$AUDIO_DIR/scene1_the_dilemma_ja.m4a"
rm -f "$AUDIO_DIR/scene1_the_dilemma_ja.aiff"

# Scene 2
echo "▶ Scene 2 生成中..."
say -v Kyoko -r 185 "オーエムエスの表スタジオなら、ワンクリックで世界標準の学術三本線テーブル、ブックタブズを自動生成。さらに、数値自動突合エンジンが、表中のモデル精度と本文の記述が1字の狂いもなく合致しているかを自動監査します。続いてコード監査では、パイソン・エーエスティ静的解析により、最も発見が難しい交差検証前のデータリークを検知し、論文本文の実験パラメータとの一致を投稿前に実証します。" -o "$AUDIO_DIR/scene2_table_and_code_audit_ja.aiff"
afconvert -f m4af -d aac "$AUDIO_DIR/scene2_table_and_code_audit_ja.aiff" "$AUDIO_DIR/scene2_table_and_code_audit_ja.m4a"
rm -f "$AUDIO_DIR/scene2_table_and_code_audit_ja.aiff"

# Scene 3
echo "▶ Scene 3 生成中..."
say -v Kyoko -r 185 "学術論文の改訂で最も神経を使うのが、査読者の指示による図や表の入れ替えです。新設された任意アセットスワップならワンクリック。本文中の日英の言及テキストはもちろん、見出し、画像マークダウン、アンカーリンク、さらにはエディタ上の配置ブロック自体まで、完全な整合性を保ったままアトミックに同期反転します。不要な装飾を削ぎ落としたクリーンな画面により、執筆に深く集中できます。" -o "$AUDIO_DIR/scene3_asset_swapping_ja.aiff"
afconvert -f m4af -d aac "$AUDIO_DIR/scene3_asset_swapping_ja.aiff" "$AUDIO_DIR/scene3_asset_swapping_ja.m4a"
rm -f "$AUDIO_DIR/scene3_asset_swapping_ja.aiff"

# Scene 4
echo "▶ Scene 4 生成中..."
say -v Kyoko -r 185 "執筆が完了したら、ワンクリックでワード原稿を直接出力。高解像度図表、三本線表、アメリカ医師会スタイルの文献リストが美しくレイアウトされた清書原稿が得られます。ゼロトラスト設計により、機微な患者データや未発表知財が外部サーバーに送信・記録されることは一切ありません。" -o "$AUDIO_DIR/scene4_export_and_zerotrust_ja.aiff"
afconvert -f m4af -d aac "$AUDIO_DIR/scene4_export_and_zerotrust_ja.aiff" "$AUDIO_DIR/scene4_export_and_zerotrust_ja.m4a"
rm -f "$AUDIO_DIR/scene4_export_and_zerotrust_ja.aiff"

# Scene 5
echo "▶ Scene 5 生成中..."
say -v Kyoko -r 185 "オーエムエスは、公認オープンデータを用いたデモを同梱しており、誰でも手元で完全追試が可能です。グーグル・クラウド・ランにて本番稼働中、オープンソースとしてギットハブで公開しています。学術研究の厳密性と計算再現性を支える新時代のパートナー、オムニ・マニュスクリプト・スタジオをぜひご体験ください。" -o "$AUDIO_DIR/scene5_cloudrun_and_closing_ja.aiff"
afconvert -f m4af -d aac "$AUDIO_DIR/scene5_cloudrun_and_closing_ja.aiff" "$AUDIO_DIR/scene5_cloudrun_and_closing_ja.m4a"
rm -f "$AUDIO_DIR/scene5_cloudrun_and_closing_ja.aiff"

# Full Concatenated Audio
echo "▶ 全編通し音声 (full_pitch_voiceover_ja.m4a) 生成中..."
say -v Kyoko -r 185 "チャットジーピーティーや一般的な生成エーアイは、流暢な文章を作ります。しかし、査読付き学術論文や特許の執筆ではどうでしょうか？たった1箇所の数値のハルシネーションや、交差検証前のデータリーク、未発表患者データのクラウド漏洩は、論文の即座リジェクトに直結します。研究者にいま必要なのは、文章をでっち上げるエーアイではなく、本文と一次資料、解析コード、集計表をリアルタイムで監査するエージェントです。それが、オムニ・マニュスクリプト・スタジオ、オーエムエスです。

[[slnc 1000]]

オーエムエスの表スタジオなら、ワンクリックで世界標準の学術三本線テーブル、ブックタブズを自動生成。さらに、数値自動突合エンジンが、表中のモデル精度と本文の記述が1字の狂いもなく合致しているかを自動監査します。続いてコード監査では、パイソン・エーエスティ静的解析により、最も発見が難しい交差検証前のデータリークを検知し、論文本文の実験パラメータとの一致を投稿前に実証します。

[[slnc 1000]]

学術論文の改訂で最も神経を使うのが、査読者の指示による図や表の入れ替えです。新設された任意アセットスワップならワンクリック。本文中の日英の言及テキストはもちろん、見出し、画像マークダウン、アンカーリンク、さらにはエディタ上の配置ブロック自体まで、完全な整合性を保ったままアトミックに同期反転します。不要な装飾を削ぎ落としたクリーンな画面により、執筆に深く集中できます。

[[slnc 1000]]

執筆が完了したら、ワンクリックでワード原稿を直接出力。高解像度図表、三本線表、アメリカ医師会スタイルの文献リストが美しくレイアウトされた清書原稿が得られます。ゼロトラスト設計により、機微な患者データや未発表知財が外部サーバーに送信・記録されることは一切ありません。

[[slnc 1000]]

オーエムエスは、公認オープンデータを用いたデモを同梱しており、誰でも手元で完全追試が可能です。グーグル・クラウド・ランにて本番稼働中、オープンソースとしてギットハブで公開しています。学術研究の厳密性と計算再現性を支える新時代のパートナー、オムニ・マニュスクリプト・スタジオをぜひご体験ください。" -o "$AUDIO_DIR/full_pitch_voiceover_ja.aiff"

afconvert -f m4af -d aac "$AUDIO_DIR/full_pitch_voiceover_ja.aiff" "$AUDIO_DIR/full_pitch_voiceover_ja.m4a"
rm -f "$AUDIO_DIR/full_pitch_voiceover_ja.aiff"

echo "=========================================================="
echo "🎉 日本語ナレーション音声ファイルの生成が完了しました！"
echo "保存先: $AUDIO_DIR"
echo "=========================================================="
