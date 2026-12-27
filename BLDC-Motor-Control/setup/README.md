# BLDC 開發電腦環境檢查

使用完整 Git 工作目錄。檢查時不必接開發板、STLINK、馬達或電池。工具不安裝軟體、不燒錄、不上傳報告。從 repo 根目錄開啟終端機。

## Windows 開發機現況（2026-12-26）

**原本 Local PC 檢查：四款 MCU 的工具與函式庫均已找到，當時七項主機測試全部通過。** 本次在完整的 Git 工作目錄執行兩個 bench 範例與五項 C 回歸測試。擷取範例輸出標題列與 128 筆模擬資料。目標建置與實板驗證仍待完成。

| 平台 | 已確認 |
| --- | --- |
| 主機 | Git 2.56.1、Python 3.14.10、原生 Clang 23.1.8 |
| TI C2000 | CCS 21.1.0、C28x/CLA 編譯器 25.11.1.LTS、SysConfig 1.29.1、C2000Ware 26.02.00.00。兩款 MCU 均有 DriverLib 標頭、函式庫與 CLA 範例。選配 MotorControl SDK 6.00.00.00 也已安裝。 |
| STM32 | CubeIDE 2.2.0、Arm GNU 14.3、CubeMX 6.18.1、CubeProgrammer 2.23.0、CubeG4 1.6.3、CubeH7 1.13.0 |

### 本機檢查設定

本機 SDK 在 D 槽。測試時只在該程序設定六個[路徑變數](bldc-setup-checklist.html)。`TI_F28P55X`、`TI_F2837XD` 指向 C2000Ware 的 `device_support/<晶片系列>/common/include/driverlib.h`，`HAL_G4`、`HAL_H7` 指向各自的 HAL 主標頭，`TI_MOTOR` 指向 SDK 的 `release_notes.html`，`STM_MX` 指向 `STM32CubeMX.exe`。

### 接下來的驗證順序

1. **逐板建置與除錯。** 確認 CCS 選用的 C2000Ware 版本，分別建置 F28P55X、F28379D、G474 和 H723 範例。功率板保持分離，用 XDS110、XDS100v2 或 ST-LINK 驗證斷點、單步與 RAM 讀取。
2. **驗證擷取。** 各板整合 [capture.c](../bench/capture.c)，核對觸發次數、通道順序與 128 筆資料，再進行保護測試。

## Windows 10 / 11 · PowerShell

```powershell
git pull --ff-only
.\BLDC-Motor-Control\setup\check.cmd --test
```

需要保留報告時可執行以下指令。檔案含本機路徑，分享前請遮蔽帳號。

```powershell
.\BLDC-Motor-Control\setup\check.cmd --test 2>&1 | Tee-Object "$env:TEMP\bldc-check.txt"
```

缺 Python 時先裝 [Python 3](https://www.python.org/downloads/windows/) 並勾選 PATH，重開終端機。缺 Git 可裝 [Git for Windows](https://git-scm.com/download/win)。缺主機編譯器可裝 [MSYS2](https://www.msys2.org/)，在 UCRT64 終端執行 `pacman -S --needed mingw-w64-ucrt-x86_64-gcc`。回到 PowerShell，在當前工作階段設定：

```powershell
$env:Path = "C:\msys64\ucrt64\bin;" + $env:Path
$env:CC = "gcc"
.\BLDC-Motor-Control\setup\check.cmd --profile sim --test
```

## Linux / macOS

```sh
git pull --ff-only
python3 BLDC-Motor-Control/setup/check.py --test
```

Debian / Ubuntu 可用 `sudo apt install git python3 build-essential`。macOS 可用 Xcode Command Line Tools 的 Clang，另確認 Python 版本。各廠 IDE 的作業系統支援依下載版本核對。WSL 只代表其 Linux 環境，請另在 Windows 原生終端檢查 Windows IDE。

## 讀取結果

- 預設 all。加 `--profile sim` 只查 Git、Python 3.9+、主機 GCC / Clang。加 `--profile stm` 或 `--profile ti` 則在共同項目上追加該平台。僅用 Python 標準庫，不需 pip、MATLAB、SPICE 或模擬器授權。
- 預設只查檔案。加 `--test` 才會在暫存目錄編譯執行 bench 兩個範例及 C 目錄五支既有回歸測試、drive_lab、coast_lab、stop_lab、predict_lab、control_compare、modulation_lab、observer_lab（共 14 項），不改動教材 CSV。主機編譯器必須能產生本機執行檔並支援 C11、數學函式庫與 GCC 風格選項。CC 只填命令或完整檔案路徑，不含旗標。
- FOUND 代表找到檔案，PASS 代表執行通過。CHECK 可能是未安裝或路徑不同，FAIL 要查看編譯或測試錯誤。OPTION 不影響結果。退出碼 0 代表所選檢查通過，1 有待處理項目，2 為啟動或參數錯誤。若未找到主機編譯器會略過編譯。
- 工具依 PATH、常見安裝位置與使用者家目錄查找。自訂路徑請依 CHECK 提示設環境變數，值為完整檔名，例如 `$env:TI_CGT = 'D:\TI\bin\cl2000.exe'`。多版本共存時另在 IDE 確認實際工具鏈。不要把 ARM 或 TI 編譯器填入 CC。

## 七項硬體的軟體需求

|目標|推薦安裝與用途|檢查後仍須手動驗證|
|---|---|---|
|STM32G474VET6|[CubeIDE](https://www.st.com/en/development-tools/stm32cubeide.html)、Arm GNU、[CubeG4](https://www.st.com/en/embedded-software/stm32cubeg4.html)|選精確料號，建置 TIM1、ADC injected、CORDIC、FMAC 專案|
|STM32H723ZGT6|同一 IDE、[CubeH7](https://www.st.com/en/embedded-software/stm32cubeh7.html)|核對板載晶振、啟動檔、記憶體配置，使用 DMA 時驗證快取一致性|
|LAUNCHXL-F28P55X|[CCS](https://www.ti.com/tool/CCSTUDIO)、[C28x 編譯器](https://www.ti.com/tool/C2000-CGT)、[C2000Ware](https://www.ti.com/tool/C2000WARE) 含 f28p55x|選板上實際 MCU，確認 XDS110、DriverLib、CLA 工程及 SysConfig 元件支援|
|LAUNCHXL-F28379D|同一 TI 工具鏈，另確認 f2837xd|先建 CPU1 範例，確認板載 XDS100v2，再分開測 CPU2、CLA 及共享記憶體|
|DRV8302 15A|硬體設定，無需獨立 PC 驅動程式|對照實板設定 6PWM、使能、故障極性及三路 ADC 比例|
|BOOSTXL-DRV8305EVM 復刻|CCS SPI / GPIO，選配 [MotorControl SDK](https://www.ti.com/tool/C2000WARE-MOTORCONTROL-SDK)|核對復刻板接腳、SPI 寄存器與增益，勿直接套用原廠功率參數|
|DRV8353HR|先核對實裝料號與硬體或 SPI 版本，無需預設購買 GUI|核對供電、CAL、FAULT、電流增益與偏壓，未確認前禁止接電池|

### 除錯與驗收

1. STM32 依 IDE 版本安裝 [CubeMX](https://www.st.com/en/development-tools/stm32cubemx.html) 產生初始化，也可使用既有 HAL 工程。Windows 安裝 [ST-LINK USB 驅動](https://www.st.com/en/development-tools/stsw-link009.html)，選配 [CubeProgrammer](https://www.st.com/en/development-tools/stm32cubeprog.html) 檢查 STLINK-V2 及目標識別。TI 安裝 CCS 的 C2000 裝置支援及 XDS 驅動，確認 [SysConfig](https://www.ti.com/tool/SYSCONFIG) 與匯入範例相容。Linux 另依廠商指引設 USB 權限。
2. 功率板完全分離。逐板建置空白或 LED 工程，用相應探針連線、停在 main、單步並讀 RAM。只在允許覆寫的開發板測試。記錄 IDE、編譯器、SDK、探針版本與 build log。檢查程式不偵測 USB 驅動、韌體版本、授權或板級相容性。
3. 依 [擷取器說明](../bench/README.md) 將 capture.c 加入目標工程，分別定義 STM_CAPTURE 或 TI_CAPTURE。確認觸發次數、通道對應與 128 筆 trace 後再進行保護驗證。repo 提供可移植範例，尚無可直接燒錄的完整四板工程。主機測試全通過也不能作為上電許可。
