# STM32Cube source maps

Open the [offline index](index.html) from the checkout to compare the four firmware libraries. The [lab checklist](../BLDC-Motor-Control/setup/bldc-setup-checklist.html) lists the Windows tools and remaining bench checks.

| Family | Cube version | Device focus | Local reference |
| --- | --- | --- | --- |
| F1 | 1.8.7 | STM32F103C8T6 | Cortex-M3 |
| F4 | 1.28.3 | Family-wide | Cortex-M4 |
| G4 | 1.6.3 | STM32G474VET6 | [G474 family datasheet, DS12288 Rev 6](references/stm32g474cb.pdf) |
| H7 | 1.13.0 | STM32H723ZGT6 | [H723 family datasheet, DS13313 Rev 5](references/stm32h723zg.pdf) |

## Rebuild the maps

The [builder](build_graphs.py) uses the installed Graphify Python package and NetworkX. It reads the Cube packages and the ST X-CUBE-ALGOBUILD 1.5.0 pack from the same repository. From the checkout root, run the following in the Python environment containing Graphify.

```powershell
python STM32Cube/build_graphs.py --repository 'D:\MCU\STM32Cube\Repository' G4 H7
```

Omit the family arguments to rebuild all four. Each run replaces the selected package's root-level `graphify-out/graph.html`, `graph.json`, `GRAPH_REPORT.md` and `manifest.json`. The HTML shows communities for large graphs. The JSON contains the full graph.

The index expects the checkout at `D:\VibeCoding\1222_MCU` and the packages under `D:\MCU\STM32Cube\Repository`, or the equivalent relative layout on another drive. For a different layout, adjust the repository links in the index to match the value of `--repository`. The ST firmware packages and generated files stay in the local Cube repository.
