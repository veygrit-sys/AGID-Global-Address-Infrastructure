# 国別プロフィール公開データ取得 v0.2
2026-12-21 / Python 3.12.16 / BID非依存。v0.1のGeoNames、CLDR、世界銀行に加えて、UN WPP 2024、WorldPop v3、Natural Earth、GHSL R2025A、GeoNames cities15000、IANA TZ、Wikidata、libaddressinput、OurAirports、UN世帯規模、Geofabrik OSM配布索引、Overture STAC、UPU統計ページと追加WDI16指標を収集。合計45フィード（うちカタログのみ2）。OSM/Overtureの全地物は取得していない。geoBoundaries ADM1/2 APIはHTTP403のため未収録・回避しない。

## 実行
```sh
python3 scripts/test_country_profile_sync.py
python3 scripts/test_country_profile_expand.py
python3 scripts/country_profile_expand.py --out /tmp/country-profile-v2.json
# 既取得v0.1スナップショットから再開可:
python3 scripts/country_profile_expand.py --base-snapshot /tmp/base.json --previous /tmp/previous-v2.json --out /tmp/country-profile-v2.json
```
GHSL/UN世帯表の解析には openpyxl が必要（今回ローカルで検証済み）。各ソースは独立に成功または失敗を記録、前回スナップショットが渡された場合は失敗したソースの既存値を維持。ベース取得の失敗時は公開出力を書き換えない。取得元、観測年、版、ハッシュ、条件、出典の出所を別々に保存し、ライセンス審査前のスナップショットは公開GitHubに置かない。更新時の基準年は原資料に従う（WPP 2025以降は中位推計、WorldPop/GHSLはモデル推計、旧道路データは歴史値）。地理のポリゴン数を島数と同一視しない。

## 実測
250地域、98種類、20,320の値、45フィード、追加取得失敗0（geoBoundariesは別試行403）。取得元・カバレッジは [実行集計](country-statistics-sync-v0.2-result.json)。世界銀行のGDP成長率が負の場合に許容する修正も実データで検証。国別の実測制度品質を意味しない。100共通項目への意味上の対応と、成功条件学習・設計の実験は[Postal-Code-Research PCR-042](https://github.com/veygrit-sys/Postal-Code-Research/blob/main/research/PCR-042/profile-design.md)に分離した。

## 今後
OSM/Overtureの道路・建物集計は国別に小さな地域と資源上限を設定して実行。UPU各国の郵便実績は公開・再利用条件とデータ取得手段を確認。必要な国別統計・公式住所言語・制度の理由は原典を追加調査する。週次研究の定期更新を開始した（GitHub Actionsを新設しない）。

再取得検証：v0.1固定スナップショットを入力に、拡張版の全29追加フィードを再取得。失敗0、250地域の観測値・カバレッジ・学習評価が初回と完全一致。UPU・Wikidataの応答ハッシュは変化したが、抽出値は同一。初回スナップショットは個人Libraryに保存。
