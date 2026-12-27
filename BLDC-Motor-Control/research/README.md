# BLDC 延伸研究銜接紀錄

## 基準與版本

原 Codex 教材「建立 BLDC 控制與電流觀測教材」已核對可讀紀錄與 GitHub 既有成果：
- eafc24a13e1d73eb77a1c21a715edc9038e8f55c：18 章、各章硬體實驗、四款 MCU 及三座三相功率級，主機驗證。
- 8fcdc7c34d63fec3dd63730ada6012170df409b6：Local PC 環境清單與檢查入口。
- 5dc6a26b7a5ab5313a776f4a79b36ae057d2e592：第 20 章，3S LiPo 煞車能量、回生風險及離線試算。

原第 1–20 章與 PDF/ZIP 保持原樣；本輪整合只採技術摘要與新增章節、程式、測試結果，不複製私人對話或未確認的工作區內容。第 19、20 章以 GitHub 為準。遠端內容使用版本固定的 GitHub 讀取及提交，不需要本機完整 clone。

|原本研究站|MCU|驅動板|
|---|---|---|
|A|STM32G474VET6|DRV8302|
|B|TMS320F28379D|DRV8305|
|C|STM32H723ZGT6|DRV8353HR|
|D|TMS320F28P55X|共用 DRV8305|

維持拆槳、獨立供電、不並聯 3S、板級接頭與完整料號先核對，控制基線 PWM + 電流 ADC；擴充感測另列實驗組。

## 新增內容

- [第 21 章](../21.md) · [PDF](../21.pdf)：Coast、續流及非受控整流， [C 模型](../C/coast_lab.c) · [結果](coast-results.csv)
- [第 22 章](../22.md) · [PDF](../22.pdf)：停止狀態機、硬體保護分流、故障鎖存， [C 模型](../C/stop_lab.c) · [結果](stop-results.txt)
- [第 23 章](../23.md) · [PDF](../23.pdf)：Flying Start 授權與觀測品質實驗，與第 22 章共用事件重播。
- [第 24 章](../24.md) · [PDF](../24.pdf)：FCS-MPC 單步功率限制及閉迴路 FOC/DTC/MPC 比較，[預測模型](../C/predict_lab.c) · [單步結果](predict-results.txt) · [閉迴路 C 模型](../C/control_compare.c) · [結果](control-compare.csv)
- [第 25 章](../25.md) · [PDF](../25.pdf)：DPWM/SVPWM、ADC 窗口掃描，[C 模型](../C/modulation_lab.c) · [結果](modulation-results.csv)
- [第 26 章](../26.md) · [PDF](../26.pdf)：SMO/PLL、EKF、額外被動 EMF 觀測，[C 模型](../C/observer_lab.c) · [結果](observer-results.csv)
- 本輪完成其他軟體研究範圍，依使用者要求跳過硬體、實板接線、目標韌體及待驗證部分；不將主機算例宣稱為實物驗收。模型限制與差異見各章。

## 更新流程

在本機 repo 根目錄執行：

    git pull --ff-only
    python BLDC-Motor-Control/setup/check.py --profile sim --test

Windows 可執行 `BLDC-Motor-Control\setup\check.cmd --profile sim --test`。要求執行測試前核對最新版本；新增研究附來源、假設、可重現測試、放行條件及尚未完成事項，維持原有資料及不覆寫歷史。後續有明確新研究更新時同步提交至同一 repo；不宣稱背景自動同步。

## 第 27 章

[全橋與六端繞組](../27.md) · [PDF](../27.pdf) · [C11 實驗](../C/topology.c)。銜接第 16–18 章拓撲與第 25–26 章觀測條件，僅做主機驗證。
