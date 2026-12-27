# 從模擬到量測｜四款 MCU、三座功率板

## 第 21–24 章｜停止與重啟延伸

[研究入口](../research/README.md) · [四款 MCU 的保護驗收](../22.md#224-四款-mcu-同步驗證指引) · [Flying Start 試驗](../23.md)。以功率級禁止及主機合成資料為限；不要按模擬閾值設定實板。

## 第 20 章｜減速與回生的放行條件

[各站限制](../20.html#boards) · [離線試算](../20.html#model) · [替代方案](../20.html#counter) · [驗收表](../20.pdf)

延續拆槳、斷電核線及硬體故障測試。一般限流電源只能保證供電側的限流功能，需另查吸收能力。未驗證回充條件時，電池吸收預算取零。短接、回生及高速反向先留在離線模型。第 19 章的主機算例可用來驗證電流正負號。

## 第 19 章｜B 站接頭與控制方法

[板卡決策與供電](../19.html#fit) · [逐腳核線表](../19.html#map) · [電流取樣修正](../19.html#sense) · [控制比較](../19.html#control) · [離線回生實驗](../19.html#check) · [列印核對單](../19.pdf)

F28379D 上排對原廠 BOOSTXL-DRV8305EVM 可有條件直插。F28P55X 上排的 BP7 是 GPIO24，無法直接輸出 SPIA_CLK。改用轉接板隔開 BP7 再引出時鐘，或另驗證 GPIO 模擬 SPI。兩者都須核實供電；復刻板先比對原理圖與導通。若舊講義有不同的 B 站假設，先依第 19 章檢查。

## 選修起點：先學會量轉速

[列印講義與課堂紀錄表](motor-lab.pdf) · 計時器與接線在第 3 頁，正反向溢位算例在第 4 頁，試算輸入範例在第 6 頁。

[N20 與 A2212 實驗補篇](motor-lab.html) 可離線開啟、列印與試算。先做 01–03 的訊號及計數驗證，再決定能否進入 04–06 的有刷控制。07 只做無槳 ESC 觀測，08 接回第 17 章。L298 接有刷馬達，SkyWalker 接一顆無刷馬達，原三相橋實驗另行驗收。

[encoder_lab.c](encoder_lab.c) 是獨立的主機練習，涵蓋正反向溢位、量化、輸入錯誤和取樣歧義。原有七項主機測試維持原範圍。

各章最後一頁收錄實驗，另有 [18 頁實驗手冊](bench.pdf)、[C11 範例](examples.c) 與 [ADC 擷取器](capture.c)。所有數字都是算例，尚未實機測試。不要將範例視為可直接驅動 MOSFET 的韌體。

## 先決條件與順序

1. 拆槳、固定外轉子底座，斷開三顆 3S。先做 1、2、8 量測。完成 3、4、7、11、12、13、16、17 純邏輯測試。6、9、10、18 可先重播合成資料。
2. 查明每塊板的電源、控制真值表、保護、量測範圍。先不接馬達，以限流電源及硬體禁止閘極做 5、14、15。用外部訊號模擬故障，確認斷電、重設、除錯暫停、拔控制線皆安全。示波器地夾不可接相線或高側源極。沒有合適差動探棒就停在邏輯測試。
3. 必須先有經審核的驅動韌體、快速硬體過流切斷、保險絲、急停及能吸收回生能量的供電方案。電流上限取馬達、驅動、配線、電源和散熱條件允許值中的最低值並留裕量。1400KV 及 15A 刊登值無法決定此值。先空載限流驗證 9，再擷取 6、10 的真實資料，最後做 7、12、18 回放比較。任何異常先斷能，母線放電後才改線。
4. 改用電池前核對 3S 滿電 12.6 V、負載壓降、單節低壓保護、放電能力、回生過壓。電池不並聯。沒有確認資料的站只做邏輯測試。控制只用計時器 PWM 與 RC 後的電流 ADC，外部轉速、相電壓及母線量測僅作參考。固定電壓模型不可當成電池即時電壓。

## 逐線核對

|站|輸出與回授配置|上電前檢查|
|---|---|---|
|A · G474VET6 + DRV8302|TIM1 CH1/1N、2/2N、3/3N 逐對接 U、V、W 高低輸入。IOUTA/B/C 各經 RC 至三個 ADC 腳，故障接 BKIN|對照實板查 6PWM、EN、增益、外部放大器與電源下限。不要用 DRV8301 資料代填|
|B · F28379D + DRV8305 復刻|以 BoosterPack 原理圖逐腳查 ePWM A/B 三對、ADC、EN_GATE、WAKE、nFAULT、SPI。故障經 X-BAR 至三組 Trip Zone|原廠與復刻可能不同。先確認跳線與 3.3 V 供電方向，禁止兩個穩壓器互相回灌。SPI 僅作初始化與診斷，若完全禁用需先證實預設模式符合要求|
|B 替換 · F28P55X|第一排座 BP40 至 BP35 優先核對 ePWM1、2、6 的 A/B。查 BP27–29、S6 的 BP Headers 選擇與 ADC 模組|逐腳導通及量測，未確認勿直插。若 ADC 分散在不同模組，改用各自結果暫存器並等全部 EOC|
|C · H723ZGT6 + DRV8353HR|TIM1 三對、IOUTA/B/C、DRV_EN、FAULT、CAL、類比地逐項核線。STLINK-V2 接 SWDIO、SWCLK、GND 及相容的電壓參考|確認 HEXMOVR V1.02 實際晶片、模式、整板最低電壓、輸出擺幅及偏壓。VREF3.3 方向未查明不可接電源。未證實 3S 相容前不接電池|

## 可重現的 ADC 擷取

**B 站適用範圍：** 下列 ADCA 三個 SOC 的範例只適用三個輸入皆進 ADCA 的接法。原廠 F28379D 上排電流 A/B/C 分別接 ADCC2、ADCB2、ADCA2。F28P55X 須先處理 S6、PGA3 負端參考和 ADC 路由。兩者都要按實際 ADC 模組、SOC 編號讀取，確認全部完成且同屬一個觸發週期，才可傳入 `record()`。主機假資料通過無法驗證板上接法。

在 bench 目錄執行下列指令。第一個程式逐章執行正例或邊界斷言，第二個產生 128 筆假資料，第 11 筆只有 A/B 有效，末筆故障。主機版本不存取硬體。

```sh
cc -std=c11 -Wall -Wextra -Werror examples.c -lm -o /tmp/examples
/tmp/examples
cc -std=c11 -Wall -Wextra -Werror capture.c -o /tmp/capture
/tmp/capture > /tmp/trace.csv
```

- STM32CubeIDE 定義 STM_CAPTURE。在 CubeMX 配 TIM2 自由運行，ADC1 injected 三個 rank 選實際引出的輸入，使用該晶片支援的 TIM1 比較觸發，每 PWM 週期一次。設序列末 JEOS 中斷，讀完三路才清旗標，於回呼執行 `capture_stm(mask,fault)`。先以直流測試電壓驗證順序。此例不使用 DMA。
- CCS + C2000Ware 定義 TI_CAPTURE。CPU Timer0 由全 1 向下計數，ePWM SOCA 同時請求 ADCA SOC0/1/2，設順序優先、延遲中斷脈衝及 EOC2 中斷。ISR 呼叫 `capture_ti(mask,fault)`，之後清 ADCINT、溢位及 PIE 群組旗標。只有三路都能路由至 ADCA 時才用此配置。
- 兩者都先讓輸出維持硬體禁止，使用對應函式宣告。mask 位元 0/1/2 代表 A/B/C 實際可見且無削波，未知填 0。fault 為已正規化的故障旗標。順序 ADC 不是同步採樣，三路時間差須計入第 15 章。tick 是 ISR 讀值時刻，非取樣瞬間。以計數頻率換算相鄰無號差值。used 到 128 後停止寫入，斷能再從除錯器匯出 trace。停用生產者後才可清 used。20 kHz 時只涵蓋 6.4 ms，長期估速請另存降頻摘要。
- 每次存檔附上 MCU、板號、馬達、p、時脈、RC、零點、碼/A、母線、負載、溫度及韌體版號。切勿混合實測與合成資料。SDK 分支需在目標工程編譯，且不包含時鐘、GPIO、中斷及功率驅動初始化。

[TI F28P55X](https://www.ti.com/lit/pdf/sprujc0) · [F28379D](https://www.ti.com/tool/LAUNCHXL-F28379D) · [DRV8305 原版](https://www.ti.com/lit/ug/slvuai8a/slvuai8a.pdf) · [DRV8302](https://www.ti.com/product/DRV8302) · [DRV8353](https://www.ti.com/product/DRV8353) · [G474](https://www.st.com/resource/en/datasheet/stm32g474ve.pdf) · [H723](https://www.st.com/resource/en/datasheet/stm32h723zg.pdf)
