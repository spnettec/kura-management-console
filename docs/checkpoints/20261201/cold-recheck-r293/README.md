# R293 · 全部检查点冷读复核（#12 发行门禁的既有证据面）

父项 #12，关联全部父项。从已提交树（console [提交](evidence/source-revision)）对 `docs/checkpoints/**` 下每个带 `SHA256SUMS` 和/或 `verify.py` 的检查点目录重新执行 `shasum -a 256 -c SHA256SUMS` 与 `python3 -B verify.py`：**190 个目录的 SHA256SUMS 全部通过，86 个 `verify.py` 冷读全部通过，0 失败**。[清单](evidence/cold-recheck.txt) · [脚本](verify.py)

范围说明：清单不含本目录自身（其摘要无法自含）；这是对既有证据完整性（文件未被改动、各轮自述的冷读断言仍成立）的全盘复核，不替代各父项尚未执行的验收条件；Wi-Fi/modem/物理硬件等外部延期项保持原状。本轮无源码、制品或 VM 变更。完整父项仍为 **4/12**（#2、#5、#10、#11）。
