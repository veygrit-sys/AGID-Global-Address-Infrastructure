# AGID 国・地域判定の方針と検証

## 目的と採用条件

住所登録時にピンから正しい国・地域の住所フォームを提案する。国境、海岸、係争地、測位精度の不足で一国に絞れない場合は、利用者が選択する。配送国は受取人が指定できる。測位点と配送先が異なる場合にも、その指定を保持する。

実装前の main（9e3c533e）では、アルマトイのピンに発行したAGIDの先頭は KG だった。地理評価にも国候補がなく、住所フォームはキルギスを選んだ。修正の順序を、①この経路を断つ、②複数資料が一致する内陸部を補う、③国境・海岸・既存IDを回帰試験する、と定めた。採用条件は固定標本で根拠付きの正答を増やすこと、誤った単一判定を増やさないこと、保存済みセルと本人の配送国を保つこと。

## 判定の順序

| 条件 | 挙動 |
| --- | --- |
| 地域別の詳細境界、飛地、海外領、島嶼、内水面、係争地に専用の資料がある | 既存の詳細判定とその出典を優先する。所属の不一致や要確認も引き継ぐ。 |
| 詳細資料で決まらない陸の内部 | Natural Earth の Map Units と FieldMaps の国・地域コードが一致し、GSHHGで陸と判定できる区画だけを追加の根拠にする。海外領は資料の地域コードを使う。 |
| 境界、水際、湖、主要河川の線、係争ポリゴン、資料の欠落・重複 | 該当区画を補完データから除外する。データの空白から水陸や国を推定しない。南極にはこの方法で国を付けない。 |
| 端末の測位またはAGIDセル | 測位誤差と設定した境界誤差、またはセル全体を含む外接円を用いる。補完データから一国を確定するには、円を囲む矩形全体が同じ国の確定区画に入る必要がある。 |
| 精度の半径が国境に届く | 実際の円内に確定区画の中心を観測できた国を候補に加える。候補が一つ残っても範囲全体を確認できない場合は保留する。端末の精度が不明な場合も保留する。 |
| 保存済みID、住所フォーム | 12文字・16文字のIDは元のセルを復号し、現在の資料で再評価する。地域の接頭辞は配送国の根拠に使わない。フォームは本人の明示指定、保存済みの配送国、確認できた地理候補の順で選択する。 |

1度を64分割した補完用区画は、赤道で一辺約1.7 km。AGIDのセルサイズは別に定義される。海岸線や国境線が区画の一部を横切ると、区画全体を除外する。小さな穴や飛地が区画の中心から外れていても同様に扱う。GSHHG全解像度の海岸と湖、Natural Earthの河川を使い、湖の中の島は地域別の詳細資料に委ねる。追加データは228か国・地域の59,875,384区画。7個のJSONは合計4,070,176バイトで、行は照会時に復号する。

## 修正前後の実測

表の各欄は「正しい単一判定 / 資料と異なる単一判定 / 保留」の件数。地理判定では陸地かつ候補が一つで判定済みのときだけ数えた。住所フォームは、国別書式の読み込みに実際に渡されたコードを集計した。既存の個別境界資料で行政上の所属だけを裏付けられる場合もあるため、地理判定と住所フォームの件数は異なる。

| 固定標本 | 照会方法 | 修正前 | 修正後 |
| --- | --- | ---: | ---: |
| IANA tzdb 2026c・247か国地域・418地点 | 手動ピン | 162 / 0 / 256 | 285 / 0 / 133 |
| 同上 | AGIDセル全体 | 160 / 0 / 258 | 283 / 0 / 135 |
| 同上 | 住所フォーム | 324 / 64 / 30 | 289 / 0 / 129 |
| OurAirports・232か国地域・定期便の空港232地点 | 手動ピン | 123 / 0 / 109 | 188 / 0 / 44 |
| 同上 | AGIDセル全体 | 123 / 0 / 109 | 188 / 0 / 44 |
| 同上 | 住所フォーム | 202 / 16 / 14 | 191 / 0 / 41 |
| OurAirports・同じ232か国地域の条件該当全3,268空港 | 手動ピン | 1,244 / 2 / 2,022 | 2,819 / 2 / 447 |
| 同上 | AGIDセル全体 | 1,215 / 2 / 2,051 | 2,790 / 2 / 476 |
| 同上 | 住所フォーム | 2,712 / 503 / 53 | 2,876 / 2 / 390 |

全空港の集計には上記232地点も含む。残る2件はマリエハムン空港（空港資料 FI、AGID AX）とロングイェールビーン空港（同 NO、SJ）。国連の国・地域一覧にAXとSJがあり、空港運営者もそれぞれの位置を確認している。集計では元資料との不一致として残し、CIは地点・コード・照会方法を照合する。これらの地域に送るときも、受取人が指定した配送国を優先する。[国連統計部](https://unstats.un.org/unsd/methodology/m49/overview/) ・ [Finavia](https://www.finavia.fi/en/airports/mariehamn/airport/about) ・ [Avinor](https://www.avinor.no/en/airport/Svalbard/about-svalbard-airport/contact-information/)

IANAはタイムゾーンの代表座標で、一部は分単位。空港は定期便のある中・大型空港から各国で識別子のSHA-256が最小の1件を採った。どちらの地点も生成には使用していない。これらは固定地点での正答と保留の比較で、世界の住所や配送件数を母集団とした正答率ではない。国境、湖、海上、係争地、測位誤差、旧ID、保存済み住所は個別の回帰試験を併用する。

次に着手するのは、国・地域を均等にした空港232地点とIANAの418地点のうち住所フォームが保留した170地点を海岸・河川・小島・行政界の資料不足別に調べること。地域ごとの追加は、独立した実地点、両岸または両国の対照地点、境界をまたぐ測位円を同時に検証できた範囲から行う。実配送で評価する際は受取人の指定と照合し、フォームの誤選択、確認を求めた割合、利用者が訂正した割合を別々に数える。

## 再現

通常の検証は Node.js 22 で実行する。

```sh
npm ci
npm run verify:agid-country
npm run verify:agid-geography
npm run verify:agid16
npm run verify:agid-islands
```

補完データの再生成には Python 3.11以降、NumPy、GDAL/OGR、C99コンパイラを使う。入力は生成スクリプトのSHA-256と照合される。CIでは代表650地点で資料と異なる単一判定が0件であること、全空港では上記2地点の地域コード差だけが記録されることを検証する。各行の正答数も下限にしている。

```sh
/usr/bin/python3 scripts/test-country-interiors.py
/usr/bin/python3 scripts/build-country-interiors.py ne_10m_admin_0_map_units.geojson adm0_polygons.gpkg ne_10m_admin_0_disputed_areas.geojson ne_10m_rivers_lake_centerlines.geojson gshhg-shp-2.3.7.zip
python3 scripts/sample-country-airports.py airports.csv > scripts/data/country-interiors/airports.tsv
```

行政界、係争地、河川にはv5.1.2のGeoJSONを使う。FieldMapsはUSGS海岸線による国際版のGeoPackage（2025-07-29）、GSHHGは2.3.7のshapefile版を使う。GSHHG由来の部分はLGPL v3以降。[Natural Earth](https://github.com/nvkelso/natural-earth-vector/tree/v5.1.2/geojson) ・ [FieldMaps](https://data.fieldmaps.io/adm0/usgs/intl/adm0_polygons.gpkg.zip) ・ [GSHHG](https://github.com/GenericMappingTools/gshhg-gmt/releases/tag/2.3.7) ・ [ライセンス](../DATA_LICENSES.md)

検証資料は IANA の zone.tab と OurAirports の固定したCSV。いずれもパブリックドメイン。空港の抽出スクリプトは元CSVのチェックサムを検査し、検証コマンドは両方の固定標本のチェックサムを確認する。[IANA 2026c](https://data.iana.org/time-zones/releases/tzdata2026c.tar.gz) ・ [OurAirports の元CSV](https://github.com/davidmegginson/ourairports-data/blob/a61474221b74d1acec6871f8fd18303127723c98/airports.csv)
