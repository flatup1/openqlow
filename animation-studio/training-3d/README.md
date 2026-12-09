# FLAT UP GYM 3Dトレーニングアニメ量産パイプライン

柔術テクニックを「3Dキャラクター＋ステップ別テロップ」の縦型ショート動画（1080×1920 / 30fps）に量産するためのパイプライン。
ポーズはJSONで定義するだけなので、Blenderを触らなくても新技を追加できる。

## 構成

```
training-3d/
├── run_blender.sh          # Blender headless起動ラッパー（EGL/llvmpipe環境固定）
├── build_characters.py     # キャラクター＋スタジオ生成 → scene.blend / hero-reference.png
├── render.py               # ポーズJSON → キーフレーム補間 → 静止画/全フレーム描画
├── compose.sh              # ffmpegでテロップ焼き込み → MP4
├── themes.json             # スタジオテーマ（dark / flatup-white-green）
├── poses/
│   └── triangle-choke.json # 三角絞め 5ステップ定義
├── textures/               # マテリアル用テクスチャ（単色＋ストライプ）
├── grid_dark.png / grid_light.png  # グリッド床テクスチャ
├── hero-reference.png      # 主人公 基準画像（正面・全身）
├── triangle-choke.mp4      # サンプル動画（18秒）
└── renders/                # stills（姿勢確認用）/ frames（全フレーム）
```

## キャラクター

- **主人公（hero）**: オリジナルの女性ファイター。アッシュシルバーのボブヘア、角度をつけた眉＋細めた目、ゴールドのフープイヤリング、黒ベスト＋黒白ストライプ長袖、ベルト（ゴールドバックル）、ダークパンツ、ブーツ、FLAT UPグリーンのグローブ。
- **相手役（opponent）**: 男性ファイター。短髪キャップ、がっしり体格、赤トップス、青グローブ。
- 両者ともプリミティブ合成＋アーマチュア（hips/spine/chest/neck/head/upperarm/forearm/hand/thigh/shin/foot ×左右）。
  各パーツはボーンにBONEペアレント（リジッド方式、ウェイト不要）なので、ボーン回転だけで姿勢が決まる。
- スタジオ: 発光グリッド床＋暗背景＋スポットライト。テーマは `themes.json` で切替（`dark` / `flatup-white-green`）。

## 使い方

```bash
cd training-3d

# 1) キャラクター生成（初回のみ／デザイン変更時）
./run_blender.sh -b --python build_characters.py

# 2) 姿勢確認（各ステップの静止画を renders/stills/ に出力）
./run_blender.sh -b scene.blend --python render.py -- poses/triangle-choke.json stills

# 3) 全フレーム描画（renders/frames/）
./run_blender.sh -b scene.blend --python render.py -- poses/triangle-choke.json full

# 4) テロップ合成 → MP4
./compose.sh
```

> レンダリングエンジン: Eeveeはheadless環境（llvmpipe）で 320×240 でも約100秒/枚と実用不能だったため **Workbench** を使用。
> GPUのある環境では `FORCE_ENGINE=BLENDER_EEVEE_NEXT ./run_blender.sh ...` でEeveeに切り替え可能（マテリアルはPrincipled併記のためそのまま使える）。

## ポーズ追加手順（JSONの書き方）

`poses/` に新しいJSONを作り、`render.py` と `compose.sh` の対象を差し替えるだけ。

```json
{
  "technique_jp": "三角絞め",
  "technique_en": "Triangle Choke",
  "theme": "dark",
  "fps": 30,
  "steps": [
    {
      "duration_sec": 3.6,
      "telop_jp": "クローズドガード：脚で相手の腰をロック",
      "telop_en": "Closed guard: lock your legs around the waist",
      "hero": {
        "root_loc": [0, -0.12, 0.32],
        "root_rot": [90, 0, 0],
        "bones": { "thigh.L": [98, 0, 18], "shin.L": [-118, 0, -24] }
      },
      "opponent": { "root_loc": [0, -0.45, -0.56], "root_rot": [0, 0, 180], "bones": {} },
      "camera": { "azimuth_deg": 70, "distance": 3.6, "height": 1.7, "look_at": [0, -0.8, 0.45] }
    }
  ]
}
```

- `root_loc` / `root_rot`: キャラクター全体の位置[m]・回転[度]。仰向けは `root_rot: [90,0,0]`、相手（向かい合う）は `[0,0,180]`。
- `bones`: ボーン名 → `[rx, ry, rz]`（度）。省略したボーンは0（直立）扱い。
  目安: 大腿 `rx` +90前後＝脚を前に上げる / 脛 `rx` マイナス＝膝を曲げる / 脊柱・胸 `rx` マイナス＝前屈 / 腕 `rx` プラス＝前に上げる。
- `camera`: `azimuth_deg`（0=正面、±で回り込み）、`distance`、`height`、`look_at`。
- ステップ間は自動で約1.1秒のスムーズ遷移＋保持になる。まず `stills` で姿勢確認し、脚の掛かり・腕の位置が破綻していれば角度を直して再確認する。

## 制作時間・費用

- 費用: **¥0**（Blender / ffmpeg / フォントすべて無料。追加課金なし）
- 1本あたり: ポーズJSON作成 30〜60分（慣れれば15分）＋ 姿勢確認 10分 ＋ 全フレーム描画 約10分（本VM実測 581.7秒/540枚）＋ 合成 1分
- 月10本への道筋:
  1. 技JSONをテンプレート化（ガード系／パス系／サブミッション系の骨格ポーズを使い回す）
  2. 描画は夜間・空き時間にバッチ実行（`full` を複数技分まとめて回す）
  3. テロップ文は技ごとに5ステップ×日英を事前にリスト化しておく
  4. 週3本ペースで月12本 → 投稿はFLAT UP GYM（キッズ中心）とJAPAN MMA JIU-JITSU（外国人向け柔術）に振り分け

## 技リスト案（10技）

| # | 技 | 開始ポジション | 主なステップ |
|---|----|--------------|------------|
| 1 | 三角絞め（完成） | クローズドガード | 姿勢崩し→角度→ロック→フィニッシュ |
| 2 | 腕十字（アームバー） | クローズドガード | 腕コントロール→脚を顔へ→腰を切る→伸ばす |
| 3 | キムラロック | クローズドガード | 手首掴み→四の字→腰をずらす→捻る |
| 4 | ギロチンチョーク | クローズドガード | 頭を抱える→ガードを閉じる→腰を上げる |
| 5 | バックチョーク（RNC） | バックコントロール | フック→シートベルト→腕を首へ→締める |
| 6 | 十字絞め | マウント | 襟掴み→肘を締める→体重を乗せる |
| 7 | ヒールフック | シングルレッグX | 脚を絡める→踵を抱える→回す |
| 8 | ストレートアンクルロック | オープンガード | 足首を脇へ→脚を閉じる→反らす |
| 9 | オモプラッタ | クローズドガード | 腕を流す→腰を切る→起き上がって締める |
| 10 | トレアドールパス | オープンガード | 脚を捌く→回り込む→サイドコントロール |

## 注意点

- fightrr.ai等の他社素材・ロゴは使用していない（キャラクターはオリジナルデザイン）。
- 柔術の形の正確さは静止画で確認しているが、プリミティブ体型のため関節の細部（足首のロック位置など）は簡略化されている。
- 本番投稿前に、技の形を指導者目線で最終確認すること。
