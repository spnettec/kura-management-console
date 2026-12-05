# R306 · `handover review` 的两条准入条件与以太网型 profile 的 `CONFLICT`：VLAN 假设被修正

父项 #6（受托接管），关联 #3/#12。在未动过的 `yofc-gw-2`（全新首装、本版发行集）上做 VLAN-only 正面验证，并把 R305 的结论修正为可复现的规则。完整父项仍 **5/12**。

## 结果矩阵（`yofc-gw-2`，前置同 R304：普通 profile 参数、观察包、writer root）

| Kura 配置（REST PUT 均 200） | 观察包接口 | `review` |
| --- | --- | --- |
| 零 Kura 所属接口 | `["y306vlan"]`（接口尚不存在） | `UNSUPPORTED` [日志](evidence/vlan-rest3.log) |
| 零 Kura 所属接口 | `["eth0"]` / `["eth0","y306trunk"]` / `["y306trunk"]`（均存在） | **result（`UNMANAGED`）** [日志](evidence/obs-gw2.log) |
| `y306vlan`（VLAN LAN on `y306trunk` 1306，v4/v6 + DHCP/DNS + 67/53），无 WAN | `["y306trunk"]` / `["y306vlan","y306trunk"]` | `UNSUPPORTED` [日志](evidence/vlan-rest5.log) |
| + `y306wan`（VLAN WAN on `y306trunk` 1307，手工 `198.51.100.1/24`，LAN `nat.enabled=true`） | `["y306trunk"]` | `UNSUPPORTED` |
| 同上 | `["y306vlan","y306wan","y306trunk"]` | **result** [日志](evidence/add-wan-vlan.log) |
| + `y306eth`（普通以太网 LAN） | 完整（含 `y306eth`） | **`CONFLICT: native writer broker review`**，30 s 内三次相同 [日志](evidence/add-eth.log) · [复测](evidence/eth-retry.log) |
| 同上 | 不含 `y306eth` | `UNSUPPORTED` |

## 规则（修正 R305）

1. **观察包必须列出每个 Kura 所属接口**（且接口须存在）：缺一个即 `UNSUPPORTED: registered Kura handover source unavailable`。R305 在 gw-1 上的全部 `UNSUPPORTED` 都满足“观察包缺 eth0”，其“以太网型即 UNSUPPORTED”的读法**撤回**；R303 的 R277b 不适用此条（其观察包已覆盖全部三个 `y277*`）[R277b 读回](evidence/r277-interfaces.log)。
2. **Kura 配置须含 WAN**：只有 LAN（即便是 VLAN）→ `UNSUPPORTED`；补 WAN 后通过。这解释了 R297（有 WAN）通过。
3. **以太网型 Kura profile 仍阻塞**：在通过态上追加一个普通以太网 LAN（观察包完整）→ 稳定 `CONFLICT: native writer broker review`（agent 侧原生评审阶段）。与 R277b（以太网 + 双 WAN，观察包完整 → `UNSUPPORTED`）一起指向：**受托接管的原生评审不支持普通以太网型 Kura profile**；失败码不同（`CONFLICT` / `UNSUPPORTED`）说明具体子因不同，待分别定位。
4. gw-1 上 eth0 一旦被 Kura 持有，经 REST 退出不生效（PUT 200、读回不变）[日志](evidence/step1.log)。

## 下一步

- 在 gw-2 的通过态（VLAN LAN + VLAN WAN、观察包完整）走完 commissioning（fence probe → startup probe → COMMITTED）→ 受托冷启，证明发行集整条接管链可用；注意 gw-2 现在多了 `y306eth`，需先用 REST 移除（若与 eth0 同样不可移除，则改用 `yofc-gw-3` 重做通过态）。
- 定位以太网型 profile 的两个失败子因（`CONFLICT: native writer broker review` 与 R277b 的 `UNSUPPORTED`），若确认是模型不支持，登记为产品缺口（#3/#6）：真实以太网口（非 VLAN）的 Kura 配置无法被受托接管。

## 现场

- `yofc-gw-2`：普通模式，Kura 持有 `y306vlan`（LAN/DHCP/DNS）、`y306wan`、`y306eth`，前置齐全，接管未开始；已停放，再开机需重建 `y306trunk`/`y306eth` veth 与命名空间。`yofc-gw-1` 停放（eth0 + y304lan 为 Kura 所属）。R21 仍唯一运行 VM。
