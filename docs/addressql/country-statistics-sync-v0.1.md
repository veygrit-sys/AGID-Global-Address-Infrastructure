# 国別プロフィール公開データ自動取得 v0.1

最新版：[公開データ取得 v0.2（98種類・250地域）](country-statistics-sync-v0.2.md)。

## 対象と用途
BID・AGIDの稼働APIに依存せず、ISO 249 + XKの250地域の軽量研究プロフィールを生成する。既存のAddressQL PreloadとPCR-042制度評価はそのまま維持。人口や面積だけから郵便番号制度の成否や最適桁数を断定しない。GeoNamesの郵便形式・言語は候補情報、CLDRは機能的な言語利用推定（住所言語や母語とは異なる）。

## 実行
Python 3.10以上、標準ライブラリ。リポジトリ直下:
```sh
python3 scripts/test_country_profile_sync.py
python3 scripts/country_profile_sync.py --out /tmp/country-profiles.json
```
出力はローカル研究用の独立したJSON。外部APIを呼ぶのは更新時だけ。以降は country code でローカル検索する。全取得に成功してからアトミックに置換するので失敗時に既存スナップショットを壊さない。ライセンス審査前の出力を公開リポジトリにコミットしない。PC用に必要な解像度のデータのみ利用し、制度の有無はPCR-042の根拠と照合する。

## 取得元
- GeoNames countryInfo: https://download.geonames.org/export/dump/countryInfo.txt — CC BY、出典 https://www.geonames.org/export/
- Unicode CLDR 48.0.0 territoryInfo（固定版）— https://www.unicode.org/license.txt 、再配布時は通知を保持
- World Bank WDI: 14指標、最新利用可能な値（指標ごとに観測年が違う）。https://data.worldbank.org/summary-terms-of-use 。既定CC BY 4.0と追加条件があるが、第三者提供指標は別条件の場合がある。指標ID、基準年、取得URL、取得時点、SHA-256を記録し、公開・製品組込前に指標単位で原提供者・利用条件を審査する。

## 実行結果
2026-12-21、Python 3.12.16を用いた実取得。250地域、16データフィード（GeoNames・CLDR・世界銀行14指標）、30フィールド、6,776個の非空観測。7ユニットテスト成功。人口はWDI未収録時に年版不明GeoNames観測があるか確認する（同一品質とは扱わない）。地理面積と陸地面積も混同しない。人口の値が確認できるのは246、面積は249。出典がない値は欠測のまま。

|項目|非空地域数|
|---|---:|
|area_km2_unspecified|249|
|capital|244|
|cldr_language_estimates|250|
|continent|250|
|country_name|250|
|currency_code|249|
|currency_name|249|
|electricity_access_pct|215|
|forest_area_pct|213|
|gdp_current_usd|213|
|gdp_per_capita_current_usd|213|
|geoname_id|250|
|internet_users_pct|213|
|iso_alpha3|250|
|iso_numeric|250|
|land_area_km2|215|
|language_locale_hint|247|
|mobile_subscriptions_per_100|214|
|neighbor_codes_hint|163|
|phone_prefix|245|
|population|216|
|population_density_per_km2|215|
|population_growth_pct|216|
|population_unversioned|246|
|postal_format_hint|200|
|postal_regex_hint|200|
|rural_population_pct|216|
|surface_area_km2|215|
|trade_pct_gdp|194|
|urban_population_pct|216|

## 次段階
- UN WPP（人口・予測）、GHSL（都市化と人口分布）、Natural Earth（概略地理）、WorldPop（人口グリッド）、UPU/各国郵便当局、各国統計局から取得可能な項目を順次アダプター化し、出典別にライセンス・版・範囲を管理。
- 国独自フィールド、公式採番データ、配達成績、費用など別途収録。学習用ラベルと入力特徴の分離、国単位holdout、BIDとの必要時照合を追加。
- 自動定期実行は未設定。運用開始前に取得頻度と再配布ポリシーを決める。
