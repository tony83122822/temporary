# 三相 BLDC 馬達控制與轉速觀測

[完整教材 PDF](BLDC.pdf) · [下載教材與程式 ZIP](BLDC.zip) · [C 實驗說明](C/README.md)

1. [C 模擬與電角度](01.pdf)
2. [三相繞組與梯形反電動勢](02.pdf)
3. [力矩、換相與逆變器](03.pdf)
4. [離散時間與 C 模擬核心](04.pdf)
5. [電流感測與 ADC 重建](05.pdf)
6. [由電流和電壓觀測轉速](06.pdf)
7. [電流與速度 PI](07.pdf)
8. [驗證、辨識與模型擴充](08.pdf)

進入本目錄的 C 子目錄後執行

```sh
cc -std=c11 -O2 motor.c -lm -o motor
./motor > experiment.csv
python3 check.py
```

比較 [基準波形](C/run.csv) 與 [參數敏感度測試](C/results.txt)。範例採正轉、平均電壓與理想換相扇區，速度回授來自電流和電壓估測。未涵蓋無感啟動與硬體保護。
