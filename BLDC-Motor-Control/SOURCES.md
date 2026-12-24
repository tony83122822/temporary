# 第 13–15 章硬體依據

|原廠文件|核對項目|
|---|---|
|[Pololu #2507](https://www.pololu.com/product/2507)|雙有刷直流全橋、5.5–24 V、24 V 電池警告、20 kHz 上限、Current sense outputs|
|[Pololu 使用手冊 0J49](https://www.pololu.com/docs/0J49/all)|板邊邏輯接線、VDD、EN/DIAG、PWM 關閉時的真值表|
|[ash02b 原理圖 0J740](https://www.pololu.com/file/0J740/dual-vnh5019-motor-driver-shield-schematic-diagram.pdf)|M1 的 R6、R8、C9，M2 的 R15、R17、C12。R7、R16 是 PWM 下拉|
|[ST VNH5019A-E](https://www.st.com/resource/en/datasheet/vnh5019a-e.pdf)|晶片感測比例與公差、正常與故障真值表、PWM 限制。裸晶片 CS 為電流輸出，板端 CS 為電壓|
|[STM32F401RE](https://www.st.com/resource/en/datasheet/stm32f401re.pdf) · [RM0368](https://www.st.com/resource/en/reference_manual/rm0368-stm32f401xbc-and-stm32f401xde-advanced-armbased-32bit-mcus-stmicroelectronics.pdf)|AF1、ADC1 通道與電氣限制、RCC、TIM1、ADC 規則掃描|
|[STM32F429ZI](https://www.st.com/resource/en/datasheet/stm32f429zi.pdf) · [RM0090](https://www.st.com/resource/en/reference_manual/rm0090-stm32f405415-stm32f407417-stm32f427437-and-stm32f429439-advanced-armbased-32bit-mcus-stmicroelectronics.pdf)|AF1、ADC123、TIMPRE、TIM1、雙 ADC 同步模式|

## 範例設定與資料表規格的界線

選擇 3.3 V 參考、外加兩顆 22 kΩ 分壓、84 拍取樣、5 µs 觸發、固定方向與兩組理想負載做教學。這些是設計假設。未加分壓時請勿使用 56 mV/A。原廠 140 mV/A 為近似值，並未保證在每個占空比下都能準確量到瞬時電流。

移植前比對實際 MCU 完整料號、板級腳位衝突、時鐘樹、ADC 工作電壓和採樣阻抗。EN/DIAG 與輸入故障的安全處理須另行設計。

## 第 16–18 章的證據與推論

- [Pololu 0J49 §7](https://www.pololu.com/docs/0J49/7) 示範以兩個等效半橋驅動**一個有刷負載**，明載單通道模式停用電流回授。官方例子共用 PWM。本教材的三個獨立 PWM 是工程推論，非 Pololu 參考設計。第七節表格下方關於 EN 低有效的括註與 [邏輯說明](https://www.pololu.com/docs/0J49/all) 及 ST 表 12 不一致。依 ST，EN 高才是正常使能，故障可由晶片拉低。
- [ST VNH5019A-E Rev 11](https://www.st.com/resource/en/datasheet/vnh5019a-e.pdf) 第 2.4 節指出 PWM 低關閉 LSA、LSB。這比一般將 PWM 關閉簡稱為滑行更精確。圖 14 是半橋組態，圖 15 是多馬達分時應用，均未驗證 BLDC。表 8 與圖 7 的 1600 µs 為指定條件下的模式變換延遲最大值，僅用於壓力比較。
- [ash02b 電路圖](https://www.pololu.com/file/0J740/dual-vnh5019-motor-driver-shield-schematic-diagram.pdf) 用於判讀控制腳預設接線與各板供電隔離。跨板聯鎖、回生、線束與散熱需實測。
- 第 17 章依前述 STM32 資料表列出 AF1、AF2 候選腳位。未指定開發板，請另外比對實際板級連線。六端方案的九路同步與 ADC 排程仍需硬體設計。
