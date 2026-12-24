# AMT Lean 完全形式化 第1回の専門領域還元
2026-12-23 JST / 固定基準 e2009e45a21df27cb28a2c299512c2622eacd359

共通正本（未マージPRの固定commit）: [CompletionWave1.lean](https://github.com/veygrit-sys/Address-Mapping-Theory/blob/331fafcd84060738aab2d987acdd026756f9be18/formal/CompletionWave1.lean) • [再検証結果](https://github.com/veygrit-sys/Address-Mapping-Theory/blob/331fafcd84060738aab2d987acdd026756f9be18/research/completion-wave1/repair-results.md)。

## 接続する定理
future_decoder_iff / signature_minimal

用途・版を固定した観測の復元可能性。AGID一致から建物・住戸・受取人・認可の一致を無条件に導かない。既存GIS証明書の数値比較をnative_decideからdecideへ置換し、生成器も一致させた。原データの検証やGIS幾何の再実行は行っていない。

## 実検証
修正後 AMTCore 56 / AMTPaperExtensions 40 / GeneratedGisCertificate 5 theorem定数、公理監査合格。合成JSON fixtureで生成コードを実行し生成Leanファイルbyte一致。
実行条件: Lean 4.30.0、warningAsError=true、collectAxiomsでpropext、Classical.choice、Quot.soundのみを許可。定理定数の件数は独立主張数ではない。

## 実装境界
共通定理を複製せずAMT正本への参照を使用。実データの正確性、サービス統合、本番性能をこの定理から推定しない。未検証項目は別タスクに残す。Mathlib全体のCIは未完了。既存本番処理に影響する変更は行わない。
