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

## 変更に応じた検証

PR の基準コミットを指定すると、作業ツリーの差分と未追跡ファイルから検証対象を選択する。明示したパスを使う場合、削除・改名元を含む全変更を指定する。引数なしでは全検査を計画する。計画表示はテストを起動しない。

```sh
python scripts/verify_changes.py --base "$BASE_COMMIT"
python scripts/verify_changes.py --changed scripts/test_world_profiles_bridge.py
```

実行には信頼できるローカルの作業コピーを使う。親ディレクトリに `AGID-Global-Address-Infrastructure`、`World-Profiles`、`Postal-Code-Research` を置き、AGID のルートで起動する。旧形式の復元と PCR の比較には NumPy が必要。地図を比較する場合は同一の `--maps FILE` を追加する。

```sh
python scripts/verify_changes.py --changed scripts/world_profiles_bridge.py \
  --repos .. --snapshot "$SNAPSHOT" --sha256 "$SNAPSHOT_SHA256" \
  --run --out "$NEW_PRIVATE_DIR"
```

- テストや互換運用の文書だけを編集した場合は旧11件、互換4件、検証対象の選択7件と、正本の6ファイルのピン照合を行う。取得コード、変換処理、正本の変更時とスナップショット指定時には、同じ250地域の旧2形式、郵便番号設計、補助分析のバイト比較を加える。
- 直接指定のある通常の TypeScript テストだけを変更した場合は、該当する検証グループを選ぶ。実装、ID、権限、SDK、公開契約、判別できない差分は全検査に戻す。全検査は上のコマンドの `--changed scripts/world_profiles_bridge.py` を外して実行する。元の npm 検査には外部サービスの確認、ローカルサーバー、ビルド済み成果物、追加ツールが必要なものがある。使える環境で計画を確認してから起動する。
- 一つの作業コピー、依存版、プロセスで実行できる `tsx --test` の単純な TypeScript ファイル指定だけをまとめて `node --import tsx --test` で実行する。前後処理、別引数、複合コマンドは元のスクリプトのまま実行する。型検査は同じ `tsc --noEmit` を前後処理なしで使う場合だけ一回で済ませる。過去の成功は流用しない。
- 各回の非公開ディレクトリに `summary.json` と工程別ログを残す。選択範囲、元の指定数、検査対象一覧、依存定義のハッシュ、実行秒数、初回失敗までの時間を確認できる。失敗時はそこで止まり、残った検査を合格に数えない。依存定義が途中で変わった場合も再実行する。

2026年12月21日に確認した定義では全432検査のうち282本の単純指定が延べ1,260件、固有760件。残る150本は元のコマンドを維持する。この差は指定数の集計であり、実行時間の短縮率は同一環境で別途計測する。
