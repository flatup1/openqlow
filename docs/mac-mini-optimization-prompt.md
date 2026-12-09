# Mac mini 総合診断・最適化プロンプト（2026-12-09作成）

出典：@studio_yebisu のWindows版プロンプト（https://x.com/studio_yebisu/status/2129865272408604831）をMac mini（Apple M6 / macOS 27）用に書き換えたもの。AIKA（LINE AI）の24時間稼働ホストであることを前提に、安全範囲を厳しく設定している。

---

私の Mac mini を「AIKA（LINE AI）が24時間稼働するサーバーとして安全な範囲」で総合診断・最適化してください。
ただし**最初は読み取り専用で診断だけ行い、変更前に必ず承認を取ってください**。

【前提条件】
- このMac miniは ~/aika-runtime（launchd + gunicorn + Cloudflare Tunnel）でLINE AI「AIKA」を24時間稼働させている
- スリープ無効（pmset sleep 0）、FileVault OFF＋自動ログイン、無人復旧が検証済みの構成
- TailscaleでSSH／画面共有／Playwright MCP（8931）に接続している
- 最適化でAIKAの稼働・無人復旧・Tailscale接続を壊してはいけない

【診断する6項目】
1. システム状態：CPU / メモリ圧力 / SSD空き容量とSMART / 重いプロセス（launchd常駐含む）/ 熱暴走の兆候
2. 通信：Wi-Fi電波強度・リンク速度・Ping・Bufferbloat（ダウンロード中の遅延悪化）・DNS応答・Tailscaleの接続品質（直接接続かDERP経由か、レイテンシ）・裏で帯域を食う常駐
3. ブラウザ（Chrome）：メモリ内訳（タブ/拡張/GPU）・キャッシュ肥大・不要常駐・重い拡張の重複
4. 入力/引っかかり：Bluetooth・USB省電力まわり・マウス/キーボードの遅延要因・GPUエラーログ
5. 自動起動：ログイン項目とlaunchd（LaunchAgents/LaunchDaemons）を「維持 / 要確認 / 停止推奨」に分類
6. 容量：一時ファイル・巨大キャッシュ・Docker/開発ツールの肥大確認

【絶対守る安全ルール】
- AIKA関連（aika-runtime、Cloudflare Tunnel、watchdog）の設定・プロセスは絶対に止めない・変更しない
- pmsetのスリープ無効・自動ログイン・無人復旧に関わる設定は変更しない
- macOSのセキュリティ機能（Gatekeeper、XProtect、ファイアウォール）は切らない
- 個人データ・ログイン情報・Cookieは消さない
- 変更前に必ず現状の記録（設定値・プロセス一覧）と復元手順を作成する
- 適用後は同じ条件で Before / After を数値比較し、復元手順も最後に提示する

まず Phase 1（診断結果と「ノーリスク枠 / 要確認枠 / 手動おすすめ枠」の提案リスト）を出して、実行確認で止まってください。
