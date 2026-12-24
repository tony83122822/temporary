# 三相 BLDC 控制實驗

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

只供正轉數值模擬。未包含實機驅動、硬體保護、反轉與無位置感測啟動。
