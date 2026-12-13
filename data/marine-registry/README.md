# 世界海域台帳 / World marine registry

[全地名と発行コードをダウンロード（CSV入りZIP・約2.7 MB）](./world_marine_names_20261213.zip?raw=1) · [発行済みの海コード一覧（CSV・29件）](./issued_codes_20261213.csv)

2026年12月13日版。湾、海峡、海など13分類のGeoNames地名153,453件を収録した。全件を地名・別名・原典IDで検索できる。対象範囲を照合した29件には6文字の海コードがあり、座標からも検索できる。残る153,424件には地名と代表点を登録した。一例として原名が Long Bay の73件には、それぞれ別の GeoNames ID がある。

AGID は地表のセルを識別し、海コードは名前の付いた海域を識別する。たとえば北海を表す海コードは `1S0001` である。海コード検索は独立したオフライン機能として利用できる。

## 検索用データベースを取得する

[取得スクリプト（Python 3.8以降）](./download_registry.py?raw=1) を保存して次のコマンドを実行する。同じ場所にある14個の分割ファイルを優先し、足りない分はGitHubから取得する。全体のSHA-256を照合して `world_marine_registry_20261213.zip`（43.1 MB）を生成する。リポジトリをクローンした場合はオフラインでも復元できる。

```sh
python download_registry.py
```

## 検索する

生成したZIPを展開したフォルダーで次のコマンドを実行する。地名・別名とコードの検索には Python 3 を使う。

```sh
python search_registry.py --name "Long Bay" --limit 100
python search_registry.py --code 1S0001
```

境界検索には追加で Shapely 2.x が必要。引数の順は経度、緯度。東経3度・北緯57度を検索すると北海が返る。共有境界では該当する海域をすべて返す。結果が空なら、この版の登録境界に一致する海域がない。

```sh
python locate.py 3 57
```

全件はZIP内の `registry.csv` からも閲覧できる。索引付きのSQLiteファイル、発行済みコード一覧、出典・検証方法も同梱した。元の境界との直接照合と索引による検索結果は、代表点・境界頂点・日付変更線などを含む659地点で一致した。

## 出典と利用条件

| 利用部分 | 原典・利用条件 |
| --- | --- |
| 地名・別名・分類・代表点 | [GeoNames](https://www.geonames.org/export/)（[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)） |
| 代表点の海洋区分 | Flanders Marine Institute (2021), [Global Oceans and Seas v1](https://doi.org/10.14284/542)（CC BY 4.0） |
| 代表点と湖・貯水池の照合 | [Natural Earth 1:10m Lakes + Reservoirs](https://www.naturalearthdata.com/downloads/10m-physical-vectors/10m-lakes/)（パブリックドメイン） |
| 登録境界29件 | Flanders Marine Institute (2018), [IHO Sea Areas v3](https://doi.org/10.14284/323)。原典から選択、可逆圧縮、索引化した境界とその派生部分には [CC BY-NC-SA 4.0（表示・非営利・継承）](https://creativecommons.org/licenses/by-nc-sa/4.0/) が適用される。 |

境界原典の最新版は [Marine Regions](https://www.marineregions.org/downloads.php) が提供する。

ZIPのSHA-256は `1d5b34f021862b96e46cd260d3b95fd357946f452a8ba1c42408dff94132998c`。
