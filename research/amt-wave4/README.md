# 候補外を含むAGID確信度

正答1件、候補内誤答1件、候補漏れ2件なら、候補内の正答率は1/2、全体では1/4となる。候補を返せなかった依頼も母数に残す。集団内の候補数が0のときは条件付き率を未定義にする。

0〜10件の3種類の件数の組合せ1,331通りで、候補内正答率と候補被覆率の積が全正答率に等しいことを確認した。

[住所写像論のLean証明](https://github.com/veygrit-sys/Address-Mapping-Theory/blob/50c660942c6abe9ae1a410305d8ef23718534cd7/formal/CalibrationSemantics.lean) の `world_calibration_iff` と [原命題対応表](https://github.com/veygrit-sys/Address-Mapping-Theory/blob/50c660942c6abe9ae1a410305d8ef23718534cd7/research/volume-wave4/claims.psv) を参照。

再現にはリポジトリ直下で `python3 research/amt-wave4/check.py` を実行する。標準ライブラリのみを用いた合成例の検査で、外部通信や本番データの変更は行わない。実サービスでの条件成立は別途検証を要する。
