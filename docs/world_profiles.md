# 国別プロフィールの互換運用

国別プロフィールの取得処理は [World-Profiles](https://github.com/veygrit-sys/World-Profiles) の `legacy/` を正本とする。AGID の `scripts/` には旧コマンド、既存 import、オフライン再実行用に検証済みのコピーを残す。移管元のコミットは `efa97e9a07715bbb35be4c5f4bbfe72b1b24fb89`。旧コマンドも引き続き使える。定期取得は World-Profiles で一度行い、AGID ではその結果を再利用する。

## 既存の入力形式に戻す

検証済みの公開世代に対応するファイルと、その世代の管理記録で確認した SHA-256 を指定する。出力は非公開の作業領域にある未使用のディレクトリを指定する。

```sh
python scripts/world_profiles_bridge.py export \
  --snapshot "$SNAPSHOT" --sha256 "$SNAPSHOT_SHA256" --out "$NEW_PRIVATE_DIR"
```

v1 の 250 地域、3 文字コード、各項目の件数、旧版ヘッダを検査する。成功すると `expanded.json`（v0.2）と `supplement.json`（v0.3）の組を新規作成し、両ファイルの SHA-256 を表示する。過去系列、欠測、出典、取得失敗、未照合名を保持する。新しい参照先や独自拡張は v1 に残す。失敗時は新しい世代へ切り替えず、直前の検証済み版を使用する。元データと復元結果は利用条件の確認前に Git へ登録しない。

## 手元の互換コピーを検証する

```sh
python scripts/world_profiles_bridge.py verify --legacy ../World-Profiles/legacy
python -m unittest discover -s scripts -p 'test_country_profile*.py'
python -m unittest discover -s scripts -p 'test_world_profiles_bridge.py'
```

正本の更新時は差分を確認し、橋渡しスクリプトの `PREVIOUS` に置換前、`APPROVED` に承認済みの置換後の SHA-256 を登録する。作業ブランチで `sync --legacy ../World-Profiles/legacy` を実行し、再度検証した上で PR にまとめる。更新処理は許可リストの 6 ファイルだけを扱い、対象外のローカル編集や想定外の正本があれば書き込み前に停止する。途中で中断した場合は同じ操作で続行できる。
