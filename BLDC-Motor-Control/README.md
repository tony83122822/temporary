# 三相 BLDC 馬達控制與轉速觀測

**硬體讀者請先讀第 13–15 章。** Pololu #2507 為雙有刷直流馬達驅動板。第 1–12 章的三相模型與感測條件不可直接套用。

[完整教材 PDF](BLDC.pdf) · [下載教材與程式 ZIP](BLDC.zip) · [C 實驗說明](C/README.md)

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

進入本目錄的 C 子目錄後執行

```sh
cc -std=c11 -O2 motor.c -lm -o motor
./motor > experiment.csv
python3 check.py
```

比較 [基準波形](C/run.csv) 與 [參數敏感度測試](C/results.txt)。第 1–8 章的 motor.c 採正轉、平均電壓與理想換相扇區，速度回授來自電流和電壓估測。

第 9–12 章使用獨立的 [startup.c](C/startup.c) 重播無感換相與保護事件。在 C 目錄執行 `python3 verify_startup.py`，可重現 [八組測試結果](C/startup-results.txt) 與檢查 [正常時序](C/startup.csv)。事件來源假設轉子跟隨命令，未與 motor.c 耦合，無法證明實機可起轉或及時關斷。教材中的保護數值只供演算。

第 13–15 章以 STM32F401RE、F429ZI 與 Pololu #2507 ash02b 為例。[原廠資料與假設](SOURCES.md) · [C 模擬](C/vnh.c) · [測試](C/verify_vnh.py)。兩個有刷 DC 全橋與兩路 CS 無法直接取代前述三相模型的逆變器與相電流回授。舊版 pad.c 保留為理想化對照。
