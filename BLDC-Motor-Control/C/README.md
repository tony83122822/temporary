# 三相 BLDC 控制實驗

## 第 21–26 章｜滑行、保護、飛車、閉迴路比較及觀測器

[研究入口](../research/README.md) · [滑行](../21.md) · [保護狀態機](../22.md) · [Flying Start](../23.md) · [閉迴路比較](../24.md) · [DPWM](../25.md) · [觀測器](../26.md)。在本目錄各自編譯 `coast_lab.c`、`stop_lab.c`、`predict_lab.c`、`control_compare.c`、`modulation_lab.c`、`observer_lab.c`：

    cc -std=c11 -Wall -Wextra -Werror -O2 coast_lab.c -lm -o coast_lab
    ./coast_lab

其餘檔案替換名稱即可，或從上層執行 `python setup/check.py --profile sim --test` 一次驗證。所有門檻均為合成，禁止直接移植成實際保護韌體。

## 第 19 章｜反電動勢與母線能量

[實驗講義與預期數值](../19.html#check) · [drive_lab.c](drive_lab.c)

```sh
cc -std=c11 -Wall -Wextra -Werror -O2 drive_lab.c -lm -o drive_lab
./drive_lab
```

本機算例先比較同一組線電壓的 SPWM 與 SVPWM，再驗證五個短時間窗的電感、電容、軸功與銅損平衡，最後檢查量測失效和 HFI 的極性歧義。這裡的電阻與電感取兩相迴路值，定速軸可交換能量。原 `motor.c` 保留三相與定母線模型，兩個範例互相獨立。

在本目錄用 GCC 或 Clang 編譯。Windows 可將 ./motor 改成 .\motor.exe。

    cc -std=c11 -O2 motor.c -lm -o motor
    ./motor > run.csv
    ./motor 0.5 0.0006 0 > mismatch.csv
    python3 check.py

依序可指定觀測器相電阻 (Ω)、有效電感 (H)、A 相偏移 (A)。輸入應為有限數值，電阻及電感取正。check.py 使用 cc 和 Python 3 標準函式庫。results.txt 是基準輸出。run.csv 為已生成的基準資料。

|欄位|說明|
|---|---|
|t|取樣時間 s|
|rpm, estimate, target|軸速、濾波估速、速度命令 rpm|
|ia, ib, ic, adcA|模型相電流及 A 相 ADC 換算值 A|
|amp|帶正負號的六步電流幅值指令 A|
|ua, ub, uc|扣除平均值的橋臂命令 V，於本拍施加|
|torque, load|上一子步起點電磁力矩、本拍負載 N m|
|sector, angle|理想扇區 0–5、電角 rad|
|rawRPM|未濾波的反電動勢估速 rpm|

motor.c 只供正轉數值模擬。未包含實機驅動、硬體保護、反轉與無位置感測啟動。

## 第 9–12 章的啟動與故障事件重播

在本目錄執行

    cc -std=c11 -Wall -Wextra startup.c -o startup
    ./startup normal > normal.csv
    ./startup lost > lost.csv
    python3 verify_startup.py

模式有 normal、noise、lost、stall、oc、uv、ov、hot。範例只輸出初始、換相、事件、狀態切換和結束列。tick 和 period 單位為 50 µs，edge 為帶方向的相別編號，streak 為連續接受次數，enable_request 是使能要求，fault 為鎖存的首個故障。ALIGN 期間 period 是加速排程初值。保護門檻只供練習。

main 產生預編事件，tick 執行控制決策。輸入不包含真實角度，但也沒有物理轉子、電流控制或類比比較器模型。RUN 代表事件定時換相。無實體閘極輸出，不可將本程式直接作為硬體保護韌體。

## 舊版理想化對照（不適用 STM32F401、F429 或 #2507）

    cc -std=c11 -O2 pad.c -lm -o pad
    ./pad 1000 0.5 24 > baseline.csv
    python3 verify_pad.py

依序指定外力維持的軸速 rpm、RC 時間常數 µs 和測試台母線 V。控制器固定以 24 V 計算。預設輸出見 [pad.csv](pad.csv)。[五組對照](pad-results.csv) 的統計取最後 50 ms，取樣前最短低側導通時間則掃描整段。

|欄位|含義|
|---|---|
|tick|每拍 50 µs，起點同時取樣|
|ca, cb, cc|本拍生效的 Timer 比較值，除以 250 得占空比|
|adcA, adcB|兩個有號差動碼，乘以 -3.3 / 32768 / 0.02 得安培|
|ia, ib, ic|測試台記錄用的瞬時電流 A，未回授給控制器|
|estimatedRPM|依上拍比較值與 ADC 碼估測的濾波速率|

不含外部放大器、偏壓或位置輸入。假設 MCU 允許低於地電位的輸入及同時取樣，需核對實際腳位與共模規格。使用理想 3-PWM 驅動器、零電流命令及強制定速，不可直接拿來驅動硬體。

## 第 13–15 章 STM32F401RE、F429ZI 與 Pololu #2507

    cc -std=c11 -O2 vnh.c -lm -o vnh
    ./vnh 401 > f401.csv
    ./vnh 429 > f429.csv
    python3 verify_vnh.py

[硬體來源](../SOURCES.md)。主機 C11 計算模型，無須 STM32 開發板。沒有燒錄、驅動 GPIO 或機械模型。控制只有兩路 Timer PWM，方向由固定接線選定，回授限於兩路板載 CS 加被動分壓後送入 MCU ADC。

每列為一個橋的一個週期。arr、ccr、cc3 為 TIM1 計數值，sample_us 為本週期內取樣結束時間，drive_A 是假設的導通電流幅度，非導通時不使用。adc_V 是分壓後的電壓，code 是 12 位元理想碼，indicated_A 是以 56 mV/A 換算的濾波指示值。不可將它當作瞬時相電流或安全保護依據。

## 第 16–18 章的雙板離線檢查

    cc -std=c11 -Wall -Wextra multiboard.c -lm -o multi
    ./multi star 4 500 > star-test.csv
    ./multi isolated 4 500 > isolated-test.csv
    python3 verify_multi.py

依序指定拓撲、極對數、正向機械 rpm。參考輸出為 [star.csv](star.csv) 與 [isolated.csv](isolated.csv)。pulse 0、1 表示載波關閉或導通時段，並非時間序列。每列列出相別、板號、M 通道、三個輸入及兩個理想輸出。stress_fraction 為 1600 µs 除以扇區時間。H、L、Z 僅為穩定邏輯命令。

**兩種模式的實體配線互斥。** star 假設三顆晶片各等效一個半橋且無有效 CS。isolated 要求分離的六個繞組端點與獨立的 OUTA、OUTB。若在輸出相連時執行相反電位命令會短路。程式不含 GPIO 操作、過渡態、電磁模型或轉速觀測器。
