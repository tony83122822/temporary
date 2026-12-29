# 三相 BLDC 馬達控制與轉速觀測

**第 27 章｜全橋、三相逆變器與六端繞組** · [閱讀教材](27.md) · [獨立 PDF](27.pdf) · [C11 電流重建實驗](C/topology.c)

**[第 19–27 章合訂本（PDF）](BLDC-19-27.pdf)** · [研究與測試入口](research/README.md) · [第 26 章觀測器推導（PDF）](26.pdf)

- 停止與再接管：先算母線能量（19–21），再檢查故障鎖存與飛車許可（22–23）。
- 控制與量測：用同一工作循環比較控制器（24），確認 ADC 取樣窗口（25），再驗算 SMO、PLL 與 EKF（26）。
- 回到接線與量測：用第 27 章檢查橋臂數、繞組與電流重建假設。

原版 PDF 與 ZIP 收錄第 1–18 章。延伸教材的 C11 數據來自主機離線模型。

**要做減速或急停前，先讀 [第 20 章｜煞車風險與能量去向](20.pdf) · [離線回生電流試算](20.html#model)。** 3S 的 30C 放電和 5C 充電標示無法證實允許的煞車回灌條件。保留拆槳限制，先比較自然滑行、繞組耗能與母線回送。

**第 19 章｜[接頭判讀與控制方法（PDF）](19.pdf) · [離線網頁](19.html) · [C11 能量實驗](C/drive_lab.c)**
拿到 DRV8305 先看第 1–4 頁的實板限制與接頭表。第 5–7 頁拆解六步、六相、FOC、SVPWM 與 Silent HFI；第 8–10 頁用母線能量、電流取樣與回放檢驗模型。原 18 章 PDF 合訂本維持原版。

[實驗補篇 PDF｜8 頁 A4，含紀錄表](bench/motor-lab.pdf)

**現有器材從這裡開始：** [從 N20 到三相控制｜八堂離線實驗與轉速試算](bench/motor-lab.html) · [編碼器 C11 自測](bench/encoder_lab.c)。先斷電拆下三具 GWS8040HD 槳。配槳表轉速高於同名槳通路標示，帶槳實驗暫停。可先做 STM32F103CB／F401RE 的 PWM、AB 計數與速度回授，再用無槳 ESC 觀察命令與轉速。下載或在本機瀏覽器開啟 HTML。

[本機軟體需求與環境檢查（Windows / Linux / macOS）](setup/README.md) · [Windows 檢查入口](setup/check.cmd)

[離線環境清單](setup/bldc-setup-checklist.html) · [STM32Cube 原始碼索引與晶片資料表](../STM32Cube/README.md)

[硬體實驗入口與上電順序](bench/README.md) · [18 章實驗手冊](bench/bench.pdf) · [C 範例](bench/examples.c) · [ADC 擷取](bench/capture.c)

各章末頁新增四款 MCU 與三座三相橋的實驗。先讀安全順序，再依章節實作。以下 Pololu 限制適用於原有雙全橋案例。
[台灣硬體選購指南（單檔 HTML）](hardware-guide.html) · 下載後用瀏覽器開啟，可離線比較 10 款 MCU、篩選通路及匯出預算 CSV。價格與庫存為歷史查詢紀錄。

**硬體讀者請先讀第 13–15 章。** Pololu #2507 為雙有刷直流馬達驅動板。第 1–12 章的三相模型與感測條件不可直接套用。

[第 1–18 章 PDF](BLDC.pdf) · [原版教材與程式 ZIP](BLDC.zip) · [C 實驗說明](C/README.md)

1. [C 模擬與電角度](01.pdf)
2. [三相繞組與梯形反電動勢](02.pdf)
3. [力矩、換相與逆變器](03.pdf)
4. [離散時間與 C 模擬核心](04.pdf)
5. [電流感測與 ADC 重建](05.pdf)
6. [由電流和電壓觀測轉速](06.pdf)
7. [電流與速度 PI](07.pdf)
8. [驗證、辨識與模型擴充](08.pdf)
9. [無感啟動與開迴路加速](09.pdf)
10. [浮相過零與換相定時](10.pdf)
11. [逆變器硬體保護](11.pdf)
12. [失鎖診斷與驗收實驗](12.pdf)
13. [STM32 與雙全橋的介面](13.pdf)
14. [板載 CS 與單端 ADC](14.pdf)
15. [計時器同步與量測驗證](15.pdf)
16. [兩塊雙全橋的可行性](16.pdf)
17. [六步換相與時間預算](17.pdf)
18. [多板驗證與決策](18.pdf)
19. [從接頭到控制迴路：DRV8305、調變、估角與回生](19.pdf) · [HTML](19.html)
20. [煞車時，能量回到哪裡？馬達、驅動板與 3S LiPo](20.pdf) · [離線試算與驗收表](20.html)
21. [零轉矩不等於零回生：滑行邊界與控制技術](21.md) · [PDF](21.pdf)
22. [停止狀態機：回生保護與故障鎖存](22.md) · [PDF](22.pdf)
23. [Flying Start：滑行中的無感重新接管](23.md) · [PDF](23.pdf)
24. [閉迴路控制比較、預測控制與母線功率限制](24.md) · [PDF](24.pdf)
25. [DPWM、SVPWM 與 ADC 取樣窗口](25.md) · [PDF](25.pdf)
26. [SMO、PLL、EKF 與飛車觀測](26.md) · [PDF](26.pdf)
27. [全橋、三相逆變器與六端繞組](27.md) · [PDF](27.pdf)
28. [DC-link 回生吸收：架構選型、容量及失效邊界](28.md) · [PDF](28.pdf) · [Lesson 51 SPICE](../course/lessons/lesson-51-bldc-brake-chopper/README.md)
29. [低能量斬波器：焊接、安裝、操作與驗收手冊](29.md) · [PDF](29.pdf) · [100Y 採購](brake-lab/procurement.md) · [BOM CSV](brake-lab/bom.csv) · [驗收表](brake-lab/acceptance.md)
30. [電磁鐵：從斬波電流控制到吸合力](30.md) · [PDF](30.pdf)

第 28–30 章有獨立圖解 PDF，未收錄於舊 PDF 合訂本，未放行實機煞車。

[本趟百年電子門市採購補充](brake-lab/shopping-guide.md) · [採購指南 PDF](brake-lab/shopping-guide.pdf)（線材、洞洞板、端子、MCU 選配模組）。

進入本目錄的 C 子目錄後執行

```sh
cc -std=c11 -O2 motor.c -lm -o motor
./motor > experiment.csv
python3 check.py
```

比較 [基準波形](C/run.csv) 與 [參數敏感度測試](C/results.txt)。第 1–8 章的 motor.c 採正轉、平均電壓與理想換相扇區，速度回授來自電流和電壓估測。

第 9–12 章使用獨立的 [startup.c](C/startup.c) 重播無感換相與保護事件。在 C 目錄執行 `python3 verify_startup.py`，可重現 [八組測試結果](C/startup-results.txt) 與檢查 [正常時序](C/startup.csv)。事件來源假設轉子跟隨命令，未與 motor.c 耦合，無法證明實機可起轉或及時關斷。教材中的保護數值只供演算。

第 13–15 章以 STM32F401RE、F429ZI 與 Pololu #2507 ash02b 為例。[原廠資料與假設](SOURCES.md) · [C 模擬](C/vnh.c) · [測試](C/verify_vnh.py)。兩個有刷 DC 全橋與兩路 CS 無法直接取代前述三相模型的逆變器與相電流回授。舊版 pad.c 保留為理想化對照。


**[回生優先整合採購與研究缺口總盤點](brake-lab/master-plan.md)** · [圖解 PDF](brake-lab/master-plan.pdf) · [合併 BOM CSV](brake-lab/master-bom.csv)。包含既有 Full H-bridge、有刷馬達、電磁鐵及流體電磁閥的分組預算；本版優先於舊採購總額。

## 兩板驅動三相的研究結論

|馬達|兩塊 2507 的候選分工|板載 CS|目前判定|
|---|---|---|---|
|三線星接|每相一顆等效半橋|原廠半橋模式無有效回授|六步邏輯可表示，未驗證硬體，無法依此實作原電流觀測器|
|六端獨立繞組|每組一座完整 H 橋|驅動期間的濾波指示|可研究分相控制，缺少可靠的雙向瞬時相電流|

[離線 C 模型](C/multiboard.c) · [驗證](C/verify_multi.py) · [證據與假設](SOURCES.md)。上述皆為推演，未實測或通過原廠三相認證。兩種配線互斥。若目標是一般三線 BLDC 電流估速，建議使用具相電流輸出的專用三相功率級。
