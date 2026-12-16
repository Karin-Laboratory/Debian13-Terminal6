# Terminal Pi 6 — Debian 13 development pre-release

**2026-12-16 | Development preview / 開発状況の先行公開**

> This is a development status page, not a downloadable firmware release or a validated installation guide.
> 本ページは開発状況の告知です。配布用ファームウェアや検証済みの導入手順は含みません。

## Overview / 概要

Terminal Pi 6 is an experimental community project to run Debian 13 (arm64) on SoftBank Air Terminal 6. The goal is to reuse the hardware as a general-purpose Linux device.

SoftBank Air ターミナル6を汎用Linux機として活用する研究です。Debian 13の起動に加え、各種ハードウェア機能の実用化と、安全で再現性のある初期導入を目指しています。

## Development status / 開発状況

The following reflects the project owner's development reports as of 2026-12-16. These are observations on development units, not a guarantee of compatibility for other units or firmware versions.

| Feature / 機能 | Reported status / 報告状況 |
| --- | --- |
| Debian 13 arm64 | Booted on development hardware / 開発機で起動済み |
| AP: 2.4 / 5 / 6 GHz | Achieved / 達成 |
| EEPROM calibration application | Achieved / 達成（効果量の評価は未完） |
| Per-device MAC | Achieved / 達成 |
| LED state control | Achieved / 達成 |
| Management services | Achieved / 達成 |
| Bluetooth LE communication | Achieved / 実通信達成 |
| MLO authentication | Achieved / 認証達成 |
| Deployment to second development unit | Achieved / B号機展開達成 |

## Remaining work / 残課題

- Modem HS1
- SSP 10 Gbps
- MLO uplink performance
- Quantitative evaluation of calibration
- Bluetooth GATT write
- GNSS

## Installation research / 導入の研究

A simplified installation experience is under development. A candidate design has passed reported simulation tests. Booting an existing Debian installation is not evidence that a fresh installation works. Fresh-install reproducibility, interruption recovery, and independent validation remain open gates.

簡単な導入を目標に開発中です。候補設計のシミュレーション合格が報告されていますが、既存環境からの起動と新規導入の成功は区別します。新規導入の再現性、安全な復旧、独立検証は今後の確認事項です。

## Availability / 配布について

**No installation binaries are attached to this preview. / 本ページでは導入用バイナリを配布しません。**

Distribution is subject to safety review, resolution of relevant security issues, redistributability and licensing review, device-specific initial authentication, and hardware validation. No release date has been set.

配布は関連するセキュリティ上の問題への対応、再配布権・ライセンスの確認、個体別初期認証、安全性および実機検証を条件とします。配布時期は未定です。

Radio operation is subject to applicable laws and certification conditions. This is an independent experimental project, not an official SoftBank or Debian product.

無線利用は適用法令と認証条件に従ってください。本研究は独立した実験プロジェクトであり、SoftBankまたはDebianの公式製品ではありません。

Karin Laboratory / カリン研究所
